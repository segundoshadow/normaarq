"""Interpretación acotada de consultas profesionales; no emite dictámenes."""
import re
import unicodedata

def fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))

TOPICS = (
    (("cuanto puedo construir", "metros puedo construir", "superficie edificable", "edificabilidad", "cuantos metros"), ("edificabilidad", "factor de ocupacion total", "ocupacion del suelo")),
    (("subdividir", "subdivision", "parcelamiento", "dividir un lote"), ("subdivision", "parcela minima", "frente minimo")),
    (("retiro", "retiros"), ("retiros obligatorios", "linea de edificacion")),
    (("altura", "cuantos pisos"), ("altura maxima", "plano limite", "altura edificacion")),
    (("multifamiliar", "varios departamentos", "varias viviendas"), ("vivienda multifamiliar", "usos admitidos")),
    (("iluminacion", "ventilacion"), ("iluminacion", "ventilacion")),
    (("estacionamiento", "cochera", "cocheras"), ("estacionamiento", "cochera")),
)

def terms(query):
    q = fold(query or "")
    return list(dict.fromkeys(t for triggers, values in TOPICS if any(re.search(r"(?<!\\w)" + re.escape(trigger) + r"(?!\\w)", q) for trigger in triggers) for t in values))

def queries(query):
    return list(dict.fromkeys([query.strip(), *terms(query)])) if query.strip() else []

def local_search(query, jurisdiction, limit, search):
    found = {}
    for variant in queries(query):
        for item in search(variant, jurisdiction, limit):
            key = (item.get("document_id"), item.get("article_number"), item.get("source_locator"))
            if key not in found:
                found[key] = [item, 0]
            found[key][1] += 1
    return [x[0] for x in sorted(found.values(), key=lambda x: -x[1])][:limit]
