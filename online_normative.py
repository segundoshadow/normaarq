"""Búsqueda en línea de normativa en fuentes oficiales argentinas.

MVP sin clave de API: utiliza resultados HTML de DuckDuckGo restringidos a
dominios oficiales y recupera páginas/PDF para mostrar evidencia textual.
No determina por sí solo la vigencia jurídica de una norma.
"""
from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from urllib.parse import parse_qs, unquote, urlparse

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

HEADERS = {
    "User-Agent": "NormaArq/0.1 (herramienta de investigacion normativa; contacto: administrador del sitio)"
}
OFFICIAL_DOMAINS = {
    "CABA": [
        "buenosaires.gob.ar",
        "boletinoficial.buenosaires.gob.ar",
        "static.buenosaires.gob.ar",
    ],
    "Provincia de Buenos Aires": [
        "normas.gba.gob.ar",
        "boletinoficial.gba.gob.ar",
        "gba.gob.ar",
    ],
}
MAX_RESULTS_PER_DOMAIN = 3
MAX_DOWNLOAD_BYTES = 12 * 1024 * 1024
MAX_PDF_PAGES = 40


def _is_official(url: str, allowed_domains: list[str]) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == domain or host.endswith("." + domain) for domain in allowed_domains)


def _unwrap_ddg(url: str) -> str:
    parsed = urlparse(url)
    if "duckduckgo.com" in (parsed.hostname or "") and parsed.path.startswith("/l/"):
        target = parse_qs(parsed.query).get("uddg", [""])[0]
        if target:
            return unquote(target)
    return url


def _search_domain(query: str, domain: str, session: requests.Session) -> list[dict]:
    search_url = "https://html.duckduckgo.com/html/"
    response = session.get(
        search_url,
        params={"q": f"site:{domain} {query}", "kl": "ar-es"},
        timeout=15,
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    found = []
    seen = set()
    for item in soup.select(".result"):
        anchor = item.select_one(".result__a")
        if not anchor or not anchor.get("href"):
            continue
        url = _unwrap_ddg(anchor["href"])
        if not url.startswith("https://") or not _is_official(url, [domain]) or url in seen:
            continue
        seen.add(url)
        snippet_node = item.select_one(".result__snippet")
        found.append({
            "title": anchor.get_text(" ", strip=True),
            "url": url,
            "snippet": snippet_node.get_text(" ", strip=True) if snippet_node else "",
        })
        if len(found) >= MAX_RESULTS_PER_DOMAIN:
            break
    return found


def _extract_source(url: str, session: requests.Session) -> tuple[str, str]:
    response = session.get(url, timeout=20, stream=True, allow_redirects=True)
    response.raise_for_status()
    final_url = response.url
    if not _is_official(final_url, list({d for group in OFFICIAL_DOMAINS.values() for d in group})):
        raise ValueError("La dirección final no pertenece a un dominio oficial admitido.")
    content_type = response.headers.get("content-type", "").lower()
    chunks = []
    size = 0
    for chunk in response.iter_content(65536):
        size += len(chunk)
        if size > MAX_DOWNLOAD_BYTES:
            raise ValueError("El documento supera el límite de descarga de 12 MB.")
        chunks.append(chunk)
    data = b"".join(chunks)

    if "pdf" in content_type or final_url.lower().split("?")[0].endswith(".pdf"):
        reader = PdfReader(BytesIO(data))
        pages = []
        for page in reader.pages[:MAX_PDF_PAGES]:
            text = page.extract_text() or ""
            if text.strip():
                pages.append(text)
        return "PDF", "\n\n".join(pages)[:18000]

    soup = BeautifulSoup(data, "html.parser")
    for node in soup(["script", "style", "nav", "footer", "header", "noscript", "form"]):
        node.decompose()
    main = soup.find("main") or soup.find("article") or soup.body or soup
    text = main.get_text("\n", strip=True)
    return "HTML", text[:18000]


def search_official_sources(query: str, jurisdiction: str = "Todas", max_results: int = 8) -> dict:
    """Busca documentos oficiales y devuelve fragmentos con trazabilidad."""
    query = (query or "").strip()
    if len(query) < 3:
        return {"results": [], "errors": ["La consulta debe tener al menos 3 caracteres."],
                "searched_at": datetime.now(timezone.utc).isoformat(), "domains": []}

    jurisdictions = list(OFFICIAL_DOMAINS) if jurisdiction == "Todas" else [jurisdiction]
    session = requests.Session()
    session.headers.update(HEADERS)
    candidates = []
    errors = []
    searched_domains = []

    for jur in jurisdictions:
        for domain in OFFICIAL_DOMAINS.get(jur, []):
            searched_domains.append(domain)
            try:
                candidates.extend((jur, item) for item in _search_domain(query, domain, session))
            except Exception as exc:
                errors.append(f"{domain}: no se pudo completar la búsqueda ({type(exc).__name__}).")

    results = []
    seen = set()
    for jur, item in candidates:
        url = item["url"]
        if url in seen:
            continue
        seen.add(url)
        try:
            kind, extracted = _extract_source(url, session)
            results.append({
                "jurisdiction": jur,
                "title": item["title"],
                "url": url,
                "snippet": item["snippet"],
                "content_type": kind,
                "excerpt": extracted[:6500],
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            })
        except Exception as exc:
            results.append({
                "jurisdiction": jur,
                "title": item["title"],
                "url": url,
                "snippet": item["snippet"],
                "content_type": "No recuperado",
                "excerpt": "",
                "retrieval_error": f"No se pudo recuperar el documento ({type(exc).__name__}).",
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            })
        if len(results) >= max_results:
            break

    return {
        "results": results,
        "errors": errors,
        "searched_at": datetime.now(timezone.utc).isoformat(),
        "domains": searched_domains,
    }
