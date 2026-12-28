"""Identificación parcelaria asistida. Nunca confunde geocodificación con catastro."""
from __future__ import annotations

import re
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

USIG_GEOCODER = "https://ws.usig.buenosaires.gob.ar/geocoder/2.2"
USIG_REST = "https://ws.usig.buenosaires.gob.ar/rest"


def _json_get(url, params):
    response = requests.get(url, params=params, timeout=12, headers={
        "User-Agent": "NormaArq/0.2 (https://github.com/segundoshadow/normaarq)",
        "Accept": "application/json",
    })
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError("El servicio geográfico devolvió un formato inesperado.")
    return data


def _address_parts(address):
    match = re.match(r"^\s*(.+?)\s+(\d{1,6})\s*$", address or "")
    if not match:
        return None
    return match.group(1).strip(), int(match.group(2))


def _ok_result(data):
    return data.get("resultado") or data.get("result") or data


EPOK_BASE = "https://epok-qa.gcba.gob.ar"

def fetch_epok_parcel_data(smp):
    """Consulta endpoints usados por Ciudad 3D para un SMP."""
    if not smp:
        return {"status": "not_requested"}
    endpoints = {
        "parcel": "/catastro/parcela/",
        "geometry": "/catastro/geometria/",
        "buildability": "/cur3d/seccion_edificabilidad/",
        "uses": "/cur3d/mixtura_usos/",
        "affectations": "/cur3d/afectaciones/",
        "heritage": "/cur3d/fichadecatalogacion/",
        "national_heritage": "/cur3d/monumento_historico_nacional/",
        "works": "/cur3d/obras/",
        "sade": "/cur3d/sade/",
        "inspections": "/cur3d/inspecciones/",
        "parcel_status": "/cur3d/constitucion_estado_parcelario/",
    }
    result = {
        "status": "partial", "source": "Ciudad 3D / API EPOK",
        "smp": str(smp), "records": {}, "errors": {},
    }

    def request_one(item):
        key, path = item
        return key, _json_get(EPOK_BASE + path, {"smp": smp})

    # Consultas independientes en paralelo: reduce esperas si algún servicio demora.
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(request_one, item) for item in endpoints.items()]
        for future in as_completed(futures):
            try:
                key, payload = future.result()
                result["records"][key] = payload
            except (requests.RequestException, ValueError, TypeError) as exc:
                key = next(
                    name for name, path in endpoints.items()
                    if EPOK_BASE + path in str(getattr(exc, "request", None))
                ) if getattr(exc, "request", None) else "unknown"
                result["errors"][key] = type(exc).__name__

    result["status"] = (
        "complete" if result["records"] and not result["errors"]
        else ("partial" if result["records"] else "unavailable")
    )
    result["source_urls"] = [
        EPOK_BASE + path + "?smp=" + str(smp) for path in endpoints.values()
    ]
    return result


def _find_numeric_field(value, field_names):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in field_names and isinstance(item, (int, float)) and not isinstance(item, bool):
                return float(item)
        for item in value.values():
            found = _find_numeric_field(item, field_names)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _find_numeric_field(item, field_names)
            if found is not None:
                return found
    return None


def lookup_caba_parcel(address):
    """Resuelve una dirección de CABA a centroide y SMP con servicios USIG."""
    parts = _address_parts(address)
    if not parts:
        return {"status": "needs_address_number", "message": "Para identificar la parcela hace falta calle y altura."}
    street, number = parts
    normalized = _json_get(USIG_REST + "/normalizar_y_geocodificar_direcciones", {
        "calle": street, "altura": number, "desambiguar": 1,
    })
    norm = normalized.get("Normalizacion", {})
    streets = norm.get("DireccionesCalleAltura", {}).get("direcciones", [])
    if not streets:
        return {"status": "not_found", "message": "USIG no pudo normalizar esa dirección en CABA."}
    chosen = streets[0]
    street_code = chosen.get("CodigoCalle")
    normalized_street = chosen.get("Calle", street)
    normalized_number = chosen.get("Altura", number)
    geo = normalized.get("GeoCodificacion", {})
    x, y = geo.get("x"), geo.get("y")
    if not street_code or x is None or y is None:
        return {"status": "incomplete", "message": "USIG normalizó la dirección, pero no devolvió todos los datos de ubicación."}
    converted = _json_get(USIG_REST + "/convertir_coordenadas", {
        "x": x, "y": y, "output": "lonlat",
    })
    coords = _ok_result(converted)
    if not isinstance(coords, dict):
        return {"status": "incomplete", "message": "USIG devolvió coordenadas en un formato no reconocido."}
    lon, lat = coords.get("x"), coords.get("y")
    smp = None
    try:
        smp_data = _json_get(USIG_GEOCODER + "/smp", {
            "cod_calle": street_code, "altura": normalized_number,
        })
        smp_result = _ok_result(smp_data)
        if isinstance(smp_result, dict):
            smp = smp_result.get("smp") or smp_result.get("SMP")
            if not smp and all(k in smp_result for k in ("seccion", "manzana", "parcela")):
                smp = "-".join(str(smp_result[k]) for k in ("seccion", "manzana", "parcela"))
            if isinstance(smp, dict):
                smp = smp.get("smp")
    except (requests.RequestException, ValueError, TypeError):
        smp = None
    if lon is None or lat is None:
        return {"status": "incomplete", "message": "Se normalizó la dirección, pero no se pudo convertir su coordenada."}
    epok = fetch_epok_parcel_data(smp) if smp else {"status": "not_requested"}
    return {
        "status": "located" if smp else "located_without_parcel_id",
        "address_normalized": f"{normalized_street} {normalized_number}, CABA",
        "lat": float(lat), "lon": float(lon),
        "smp": str(smp) if smp else None,
        "urbanism": epok,
        "area_m2": _find_numeric_field(epok.get("records", {}).get("buildability", {}), {"superficie_parcela"}),
        "source": "USIG · Gobierno de la Ciudad de Buenos Aires",
        "source_url": "https://ws.usig.buenosaires.gob.ar/geocoder/2.2",
        "verified_at": None,
        "message": "Dirección geocodificada. La identificación catastral requiere confirmar el SMP y la parcela en la fuente oficial." if not smp else "Dirección normalizada y SMP recuperado por USIG.",
    }


def locate_project(address, jurisdiction):
    """CABA usa USIG oficial; PBA obtiene solo coordenadas aproximadas."""
    if jurisdiction == "CABA":
        return lookup_caba_parcel(address)
    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": f"{address}, Provincia de Buenos Aires, Argentina", "format": "jsonv2", "limit": 1},
        headers={"User-Agent": "NormaArq/0.2 (https://github.com/segundoshadow/normaarq)", "Accept-Language": "es"},
        timeout=12,
    )
    response.raise_for_status()
    results = response.json()
    if not results:
        return {"status": "not_found", "message": "No se encontró una ubicación aproximada. Revisá la dirección y localidad."}
    item = results[0]
    return {
        "status": "geocoded_approximate",
        "lat": float(item["lat"]), "lon": float(item["lon"]),
        "address_normalized": item.get("display_name"),
        "source": "OpenStreetMap / Nominatim",
        "source_url": "https://nominatim.org/",
        "message": "Se obtuvo una ubicación aproximada. No equivale a identificar la parcela ni sus medidas catastrales.",
    }
