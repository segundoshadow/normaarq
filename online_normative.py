"""Búsqueda en línea de normativa en fuentes oficiales argentinas.

Usa dos índices públicos como localizadores (Bing RSS y DuckDuckGo HTML).
Solo acepta enlaces cuyo host pertenezca a los dominios oficiales configurados.
La búsqueda externa no certifica vigencia ni exhaustividad normativa.
"""
from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from urllib.parse import parse_qs, urlparse
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader
from source_registry import OFFICIAL_DOMAINS
from needs_search import queries

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; NormaArq/0.2; "
        "+https://github.com/segundoshadow/normaarq)"
    ),
    "Accept-Language": "es-AR,es;q=0.9,en;q=0.7",
}
MAX_RESULTS_PER_DOMAIN = 4
MAX_DOWNLOAD_BYTES = 12 * 1024 * 1024
MAX_PDF_PAGES = 40
TIMEOUT = (6, 18)


def _is_official(url: str, allowed_domains: list[str]) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    return parsed.scheme == "https" and any(
        host == domain or host.endswith("." + domain)
        for domain in allowed_domains
    )


def _unwrap_ddg(url: str) -> str:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if (host == "duckduckgo.com" or host.endswith(".duckduckgo.com")) and parsed.path.startswith("/l/"):
        target = parse_qs(parsed.query).get("uddg", [""])[0]
        if target:
            return target
    return url


def _bing_rss_search(query: str, domain: str, session: requests.Session) -> list[dict]:
    response = session.get(
        "https://www.bing.com/search",
        params={"format": "rss", "q": f"site:{domain} {query}"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    root = ET.fromstring(response.content)
    found = []
    for item in root.findall(".//item"):
        link = (item.findtext("link") or "").strip()
        if not _is_official(link, [domain]):
            continue
        found.append({
            "title": (item.findtext("title") or link).strip(),
            "url": link,
            "snippet": (item.findtext("description") or "").strip(),
            "provider": "Bing RSS",
        })
        if len(found) >= MAX_RESULTS_PER_DOMAIN:
            break
    return found


def _ddg_html_search(query: str, domain: str, session: requests.Session) -> list[dict]:
    response = session.get(
        "https://html.duckduckgo.com/html/",
        params={"q": f"site:{domain} {query}", "kl": "ar-es"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    found, seen = [], set()
    # Selectores habituales y alternativa tolerante a cambios menores del HTML.
    anchors = soup.select(".result__a")
    if not anchors:
        anchors = soup.select("a[href]")
    for anchor in anchors:
        href = anchor.get("href", "").strip()
        url = _unwrap_ddg(href)
        if not _is_official(url, [domain]) or url in seen:
            continue
        seen.add(url)
        container = anchor.find_parent(class_="result") or anchor.parent
        snippet_node = (
            container.select_one(".result__snippet")
            if container and hasattr(container, "select_one") else None
        )
        found.append({
            "title": anchor.get_text(" ", strip=True) or url,
            "url": url,
            "snippet": snippet_node.get_text(" ", strip=True) if snippet_node else "",
            "provider": "DuckDuckGo",
        })
        if len(found) >= MAX_RESULTS_PER_DOMAIN:
            break
    page_text = soup.get_text(" ", strip=True).lower()
    if not found and any(marker in page_text for marker in ("captcha", "anomaly", "unusual traffic")):
        raise RuntimeError("DuckDuckGo presentó una pantalla de bloqueo o verificación.")
    return found


# Vocabulario de necesidades profesionales, independiente de números de normas.
_TOPIC_TERMS = (
    (("cuanto puedo construir", "superficie edificable", "metros puedo construir", "edificabilidad"), ("edificabilidad", "factor de ocupacion total", "ocupacion del suelo")),
    (("subdividir", "parcelamiento", "dividir un lote"), ("subdivision parcelaria", "parcela minima frente minimo")),
    (("retiro", "retiros"), ("retiros obligatorios", "linea de edificacion")),
    (("altura maxima", "cuantos pisos", "altura puedo"), ("altura maxima edificacion", "plano limite")),
    (("vivienda multifamiliar", "varias viviendas", "varios departamentos"), ("usos admitidos vivienda multifamiliar",)),
)

def _topic_queries(query: str) -> list[str]:
    return [term for triggers, terms in _TOPIC_TERMS
            if any(trigger in query for trigger in triggers) for term in terms]


def _query_variants(query: str) -> list[str]:
    """Genera consultas equivalentes para tolerar formato, puntuación y escritura."""
    import re
    import unicodedata

    raw = " ".join((query or "").split())
    if not raw:
        return []
    variants = [raw]

    # La puntuación y los guiones suelen alterar la indexación de citas normativas.
    plain = re.sub(r"[–—‐‑-]+", " ", raw)
    plain = re.sub(r"[^\w/]+", " ", plain, flags=re.UNICODE)
    plain = " ".join(plain.split())
    if plain and plain.casefold() not in {v.casefold() for v in variants}:
        variants.append(plain)

    # Búsqueda sin acentos y en minúsculas como respaldo para índices inconsistentes.
    folded = unicodedata.normalize("NFKD", plain or raw)
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch)).casefold()
    if folded and folded.casefold() not in {v.casefold() for v in variants}:
        variants.append(folded)
    variants.extend(_topic_queries(folded))
    return list(dict.fromkeys(variants))[:8]


def _search_domain(query: str, domain: str, session: requests.Session) -> tuple[list[dict], list[str]]:
    found, diagnostics = [], []
    seen = set()
    providers = (
        ("Bing RSS", _bing_rss_search),
        ("DuckDuckGo", _ddg_html_search),
    )
    variants = queries(query)[:3]
    for provider_name, search_fn in providers:
        provider_count = 0
        provider_errors = []
        for variant in variants:
            try:
                items = search_fn(variant, domain, session)
                for item in items:
                    if item["url"] not in seen:
                        seen.add(item["url"])
                        found.append(item)
                        provider_count += 1
                if len(found) >= MAX_RESULTS_PER_DOMAIN:
                    break
            except requests.RequestException as exc:
                provider_errors.append(f"error de conexión ({type(exc).__name__})")
            except (ET.ParseError, RuntimeError, ValueError) as exc:
                provider_errors.append(str(exc) or type(exc).__name__)
        if provider_errors and provider_count == 0:
            diagnostics.append(f"{domain} · {provider_name}: " + "; ".join(dict.fromkeys(provider_errors)))
        else:
            diagnostics.append(
                f"{domain} · {provider_name}: {provider_count} resultado(s) "
                f"en {len(variants)} formato(s) de consulta"
            )
        if len(found) >= MAX_RESULTS_PER_DOMAIN:
            break
    return found[:MAX_RESULTS_PER_DOMAIN], diagnostics


def _extract_source(url: str, session: requests.Session, jurisdiction: str) -> tuple[str, str]:
    response = session.get(url, timeout=TIMEOUT, stream=True, allow_redirects=True)
    response.raise_for_status()
    final_url = response.url
    allowed_domains = OFFICIAL_DOMAINS.get(jurisdiction, [])
    if not _is_official(final_url, allowed_domains):
        raise ValueError("La dirección final no pertenece a un dominio oficial admitido.")
    content_type = response.headers.get("content-type", "").lower()
    chunks, size = [], 0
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
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages.append(page_text)
        return "PDF", "\n\n".join(pages)[:18000]

    soup = BeautifulSoup(data, "html.parser")
    for node in soup(["script", "style", "nav", "footer", "header", "noscript", "form"]):
        node.decompose()
    main = soup.find("main") or soup.find("article") or soup.body or soup
    return "HTML", main.get_text("\n", strip=True)[:18000]


def search_official_sources(query: str, jurisdiction: str = "Todas", max_results: int = 8) -> dict:
    """Busca fuentes oficiales y devuelve resultados, errores y diagnóstico por proveedor."""
    query = (query or "").strip()
    now = datetime.now(timezone.utc).isoformat()
    if len(query) < 3:
        return {
            "results": [],
            "errors": ["La consulta debe tener al menos 3 caracteres."],
            "diagnostics": [],
            "searched_at": now,
            "domains": [],
        }

    jurisdictions = list(OFFICIAL_DOMAINS) if jurisdiction == "Todas" else [jurisdiction]
    session = requests.Session()
    session.headers.update(HEADERS)
    candidates = []
    diagnostics, errors, searched_domains = [], [], []
    for jur in jurisdictions:
        for domain in OFFICIAL_DOMAINS.get(jur, []):
            searched_domains.append(domain)
            items, domain_diagnostics = _search_domain(query, domain, session)
            candidates.extend((jur, item) for item in items)
            diagnostics.extend(domain_diagnostics)

    results, seen = [], set()
    for jur, item in candidates:
        url = item["url"]
        if url in seen:
            continue
        seen.add(url)
        try:
            kind, extracted = _extract_source(url, session, jur)
            results.append({
                "jurisdiction": jur,
                "title": item["title"],
                "url": url,
                "snippet": item["snippet"],
                "provider": item["provider"],
                "content_type": kind,
                "excerpt": extracted[:6500],
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            })
        except Exception as exc:
            errors.append(f"{url}: no se pudo recuperar el documento ({type(exc).__name__}: {str(exc)[:180]}).")
            results.append({
                "jurisdiction": jur,
                "title": item["title"],
                "url": url,
                "snippet": item["snippet"],
                "provider": item["provider"],
                "content_type": "No recuperado",
                "excerpt": "",
                "retrieval_error": f"{type(exc).__name__}: {str(exc)[:180]}",
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            })
        if len(results) >= max_results:
            break

    provider_failures = sum(
        any(marker in detail.lower() for marker in ("error", "bloqueo", "verificación", "parseerror"))
        for detail in diagnostics
    )
    search_failed = bool(diagnostics) and provider_failures == len(diagnostics)
    if not candidates:
        if search_failed:
            errors.append(
                "La búsqueda no pudo completarse por fallas de los proveedores. "
                "Esto no equivale a ausencia de resultados ni demuestra que la norma no exista."
            )
        else:
            errors.append(
                "No se encontraron coincidencias en los buscadores consultados. "
                "Esto no demuestra que la norma no exista ni que no esté publicada."
            )
    return {
        "results": results,
        "errors": errors,
        "diagnostics": diagnostics,
        "search_failed": search_failed,
        "searched_at": datetime.now(timezone.utc).isoformat(),
        "domains": searched_domains,
    }
