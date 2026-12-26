"""Descarga controlada de PDF desde dominios normativos oficiales.""" 
from urllib.parse import urljoin, urlparse

import requests

from source_registry import OFFICIAL_DOMAINS


# El bucket privado admite 50 MiB por objeto; dejamos 1 MiB de margen.
MAX_PDF_BYTES = 49 * 1024 * 1024
REDIRECT_STATUSES = {301, 302, 303, 307, 308}


class OfficialDownloadError(ValueError):
    """La descarga no cumple las condiciones de procedencia o formato."""


def _is_allowed(url, jurisdiction):
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return False
    host = parsed.hostname.lower().rstrip(".")
    return any(
        host == domain or host.endswith("." + domain)
        for domain in OFFICIAL_DOMAINS.get(jurisdiction, [])
    )


def download_official_pdf(url, jurisdiction, *, session=None, max_bytes=MAX_PDF_BYTES):
    """Descarga PDF solo desde hosts HTTPS oficiales de la jurisdicción indicada.

    Se validan redirecciones una a una, tamaño, MIME cuando está disponible y
    firma PDF. No se aceptan páginas HTML ni destinos externos.
    """
    if jurisdiction not in OFFICIAL_DOMAINS:
        raise OfficialDownloadError("Jurisdicción no admitida para importación oficial.")
    if not _is_allowed(url, jurisdiction):
        raise OfficialDownloadError("La URL no pertenece a un dominio oficial permitido para esa jurisdicción.")
    client = session or requests.Session()
    current = url
    response = None
    try:
        for _ in range(4):
            response = client.get(
                current, timeout=(8, 35), stream=True, allow_redirects=False,
                headers={"User-Agent": "NormaArq/1.0 (official-document-ingestion)"},
            )
            if response.status_code in REDIRECT_STATUSES:
                location = response.headers.get("Location")
                response.close()
                if not location:
                    raise OfficialDownloadError("El servidor respondió una redirección sin destino.")
                current = urljoin(current, location)
                if not _is_allowed(current, jurisdiction):
                    raise OfficialDownloadError("La redirección sale de los dominios oficiales permitidos.")
                continue
            break
        else:
            raise OfficialDownloadError("La descarga superó el máximo de redirecciones.")
        if response.status_code != 200:
            raise OfficialDownloadError(f"El servidor oficial respondió HTTP {response.status_code}.")
        content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if content_type and content_type not in {"application/pdf", "application/octet-stream", "binary/octet-stream"}:
            raise OfficialDownloadError(f"El recurso no es un PDF (Content-Type: {content_type}).")
        chunks = []
        total = 0
        for chunk in response.iter_content(chunk_size=64 * 1024):
            if not chunk:
                continue
            total += len(chunk)
            if total > min(int(max_bytes), MAX_PDF_BYTES):
                raise OfficialDownloadError("El PDF supera el límite de importación de 49 MiB (el almacenamiento admite 50 MiB por archivo).")
            chunks.append(chunk)
        payload = b"".join(chunks)
        if not payload.startswith(b"%PDF-"):
            raise OfficialDownloadError("El recurso descargado no contiene la firma de un archivo PDF.")
        return payload, current
    except requests.RequestException as exc:
        raise OfficialDownloadError(f"No se pudo descargar el documento oficial ({type(exc).__name__}).") from exc
    finally:
        if response is not None:
            response.close()
