"""Importación controlada de textos normativos HTML desde dominios oficiales."""
from __future__ import annotations

import re
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup

from source_registry import OFFICIAL_DOMAINS


class OfficialHtmlImportError(ValueError):
    pass


ARTICLE_RE = re.compile(
    r"^\s*ART[ÍI]CULO\s+"
    r"(?P<number>\d+(?:\s*(?:bis|ter|quater|quinquies|sexies))?)"
    r"\s*(?:[°ºo])?\s*[.\-–:]*\s*(?P<title>.*)$",
    re.IGNORECASE,
)


def _official_host(url: str, jurisdiction: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme != "https" or not host:
        return False
    return any(host == domain or host.endswith("." + domain)
               for domain in OFFICIAL_DOMAINS.get(jurisdiction, []))


def _decode_html(body: bytes, declared_encoding: str | None) -> str:
    """Prefiere la decodificación que preserve encabezados y evite mojibake."""
    candidates = []
    for encoding in (declared_encoding, "utf-8", "windows-1252", "iso-8859-1"):
        if not encoding:
            continue
        try:
            decoded = body.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
        if decoded not in candidates:
            candidates.append(decoded)
    if not candidates:
        return body.decode("utf-8", errors="replace")
    def score(decoded):
        lines = BeautifulSoup(decoded, "html.parser").get_text("\\n").splitlines()
        headings = sum(bool(ARTICLE_RE.match(line)) for line in lines)
        return (headings, -decoded.count("�"), -decoded.count("Ã"), -decoded.count("Â"))
    return max(candidates, key=score)


def download_official_html(url: str, jurisdiction: str, session=None,
                           max_bytes: int = 8 * 1024 * 1024):
    """Descarga HTML oficial, validando cada redirección y el tamaño."""
    client = session or requests.Session()
    current = url
    for _ in range(6):
        if not _official_host(current, jurisdiction):
            raise OfficialHtmlImportError("La URL o redirección no pertenece a un dominio HTTPS oficial habilitado.")
        response = client.get(current, timeout=(10, 35), allow_redirects=False,
                              headers={"User-Agent": "NormaArq/1.0"})
        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location")
            if not location:
                raise OfficialHtmlImportError("La redirección oficial no informó un destino.")
            current = urljoin(current, location)
            continue
        response.raise_for_status()
        body = response.content
        content_type = response.headers.get("Content-Type", "").lower()
        if len(body) > max_bytes:
            raise OfficialHtmlImportError("El HTML supera el límite de descarga de 8 MiB.")
        if "html" not in content_type and b"<html" not in body[:2048].lower() and b"<!doctype html" not in body[:2048].lower():
            raise OfficialHtmlImportError("La URL no devolvió un documento HTML.")
        return _decode_html(body, response.encoding), current
    raise OfficialHtmlImportError("La fuente realizó demasiadas redirecciones.")


def parse_article_units(html: str):
    """Extrae artículos en orden, sin inventar paginación ni declarar verificación."""
    soup = BeautifulSoup(html, "html.parser")
    for node in soup(["script", "style", "noscript", "svg"]):
        node.decompose()
    text = soup.get_text("\n")
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    starts = []
    for index, line in enumerate(lines):
        match = ARTICLE_RE.match(line)
        if match:
            number = match.group("number").strip()
            starts.append((index, number, match.group("title").strip()))
    articles = []
    for position, (start, number, title) in enumerate(starts):
        end = starts[position + 1][0] if position + 1 < len(starts) else len(lines)
        body_lines = lines[start:end]
        if not body_lines:
            continue
        content = "\n".join(body_lines).strip()
        articles.append({
            "article_number": number,
            "article_title": None,
            "content": content,
            "source_locator": f"Artículo {number}",
        })
    return articles
