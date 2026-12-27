"""Supabase persistence layer for NormaArq. Backend credentials stay in Streamlit secrets."""
from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

import streamlit as st
from supabase import create_client


def get_client():
    cfg = st.secrets.get("supabase", {})
    url = cfg.get("url")
    key = cfg.get("secret_key")
    if not url or not key:
        raise RuntimeError(
            "Supabase no está configurado. Añadí [supabase].url y "
            "[supabase].secret_key en los secretos de Streamlit."
        )
    # Supabase Python client expects the project root URL, not the Data API
    # endpoint. Accept either form to avoid /rest/v1/rest/v1/... requests.
    url = str(url).strip().rstrip("/")
    if url.endswith("/rest/v1"):
        url = url[:-len("/rest/v1")].rstrip("/")
    if not re.match(r"^https://[^/]+$", url):
        raise ValueError(
            "La URL de Supabase debe ser la URL raíz del proyecto "
            "(https://<project-ref>.supabase.co), sin rutas como /rest/v1."
        )
    return create_client(url, key)


def list_documents():
    client = get_client()
    docs = client.table("documents").select(
        "id,filename,jurisdiction,municipality,norm_type,norm_number,norm_year,issuing_authority,publication_reference,sanction_date,publication_date,consolidated_at,effective_from,effective_to,status,status_verified_at,status_evidence_url,source_checked_at,official_source_name,official_source_url,storage_path"
    ).order("jurisdiction").order("municipality").order("filename").execute().data or []
    counts = {}
    for row in client.table("document_pages").select("document_id").execute().data or []:
        counts[row["document_id"]] = counts.get(row["document_id"], 0) + 1
    return docs, counts


def metrics():
    try:
        docs, counts = list_documents()
    except Exception:
        # La aplicación debe poder mostrar su portada aunque falte configurar
        # Supabase; las operaciones de biblioteca sí muestran el error concreto.
        return 0, 0, 0, 0
    return (
        len(docs),
        sum(counts.values()),
        sum(1 for d in docs if d["jurisdiction"] == "CABA"),
        sum(1 for d in docs if d["jurisdiction"] == "Provincia de Buenos Aires"),
    )


def all_pages():
    client = get_client()
    docs = client.table("documents").select("id,filename,jurisdiction").execute().data or []
    names = {d["id"]: (d["filename"], d["jurisdiction"]) for d in docs}
    rows = client.table("document_pages").select("document_id,page_number,content").execute().data or []
    return [
        (names[r["document_id"]][0], names[r["document_id"]][1], r["page_number"], r["content"])
        for r in rows if r["document_id"] in names
    ]


def save_html_source_document(filename, jurisdiction, norm_type, number, source_url,
                              source_name, notes, html_text):
    """Registra una fuente HTML sin fabricar PDF ni paginación."""
    client = get_client()
    raw = str(html_text).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    existing = client.table("documents").select("id,filename").eq("sha256", digest).limit(1).execute().data
    if existing:
        return False, existing[0]["id"], "La misma fuente HTML ya está incorporada como " + existing[0]["filename"]
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).name).strip("._") or "fuente_normativa.html"
    doc = client.table("documents").insert({
        "filename": safe_name, "sha256": digest, "jurisdiction": jurisdiction,
        "norm_type": norm_type, "norm_number": number or None,
        "status": "Sin verificar", "official_source_url": source_url,
        "official_source_name": source_name or None, "notes": notes or None,
        "source_format": "html", "storage_path": None,
    }).execute().data[0]
    return True, doc["id"], safe_name


def save_document(filename, jurisdiction, norm_type, number, sanction_date,
                  status, source_url, notes, pdf_bytes, pages, *,
                  municipality=None, publication_date=None, consolidated_at=None,
                  official_source_name=None, norm_year=None, issuing_authority=None,
                  publication_reference=None, effective_from=None, effective_to=None,
                  status_verified_at=None, status_evidence_url=None, source_checked_at=None):
    client = get_client()
    digest = hashlib.sha256(pdf_bytes).hexdigest()
    existing = client.table("documents").select("id,filename").eq("sha256", digest).limit(1).execute().data
    if existing:
        return False, "El mismo PDF ya está incorporado como " + existing[0]["filename"]

    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).name).strip("._") or "documento.pdf"
    storage_path = digest[:2] + "/" + digest + ".pdf"
    client.storage.from_("normaarq-pdfs").upload(
        storage_path, pdf_bytes,
        {"content-type": "application/pdf", "upsert": "false"},
    )
    doc_id = None
    try:
        doc = client.table("documents").insert({
            "filename": safe_name,
            "sha256": digest,
            "jurisdiction": jurisdiction,
            "municipality": municipality or None,
            "norm_type": norm_type,
            "norm_number": number or None,
            "norm_year": int(norm_year) if norm_year else None,
            "issuing_authority": issuing_authority or None,
            "publication_reference": publication_reference or None,
            "sanction_date": str(sanction_date) if sanction_date else None,
            "publication_date": str(publication_date) if publication_date else None,
            "consolidated_at": str(consolidated_at) if consolidated_at else None,
            "effective_from": str(effective_from) if effective_from else None,
            "effective_to": str(effective_to) if effective_to else None,
            "status": status,
            "status_verified_at": str(status_verified_at) if status_verified_at else None,
            "status_evidence_url": status_evidence_url or None,
            "source_checked_at": str(source_checked_at) if source_checked_at else None,
            "official_source_name": official_source_name or None,
            "official_source_url": source_url or None,
            "notes": notes or None,
            "storage_path": storage_path,
        }).execute().data[0]
        doc_id = doc["id"]
        rows = [{
            "document_id": doc["id"],
            "page_number": page_number,
            "content": content,
        } for page_number, content in pages]
        for start in range(0, len(rows), 250):
            client.table("document_pages").insert(rows[start:start + 250]).execute()
    except Exception:
        if doc_id:
            client.table("documents").delete().eq("id", doc_id).execute()
        client.storage.from_("normaarq-pdfs").remove([storage_path])
        raise
    return True, safe_name


def delete_document(document_id):
    client = get_client()
    docs = client.table("documents").select("id,storage_path").eq("id", document_id).limit(1).execute().data or []
    if not docs:
        return
    doc = docs[0]
    client.table("documents").delete().eq("id", document_id).execute()
    if doc.get("storage_path"):
        client.storage.from_("normaarq-pdfs").remove([doc["storage_path"]])


def search_pages(query, jurisdiction="Todas", limit=10):
    """Busca páginas con texto completo en español dentro de PostgreSQL."""
    query = (query or "").strip()
    if len(query) < 2:
        return []
    response = get_client().rpc("search_document_pages", {
        "search_query": query,
        "filter_jurisdiction": jurisdiction,
        "max_results": max(1, min(int(limit), 50)),
    }).execute()
    return response.data or []



def list_document_relations():
    client = get_client()
    rows = client.table("document_relations").select(
        "id,document_id,related_document_id,relation_type,relation_date,evidence_url,notes"
    ).order("created_at", desc=True).execute().data or []
    return rows


def save_document_relation(document_id, related_document_id, relation_type,
                           relation_date=None, evidence_url=None, notes=None):
    if not document_id or not related_document_id or document_id == related_document_id:
        raise ValueError("Seleccioná dos documentos diferentes.")
    client = get_client()
    payload = {
        "document_id": document_id,
        "related_document_id": related_document_id,
        "relation_type": relation_type,
        "relation_date": str(relation_date) if relation_date else None,
        "evidence_url": evidence_url or None,
        "notes": notes or None,
    }
    return client.table("document_relations").insert(payload).execute().data


def delete_document_relation(relation_id):
    get_client().table("document_relations").delete().eq("id", relation_id).execute()


def _backup_rows(client, table, order_column, batch_size=500):
    """Lee todas las filas sin truncar silenciosamente el respaldo."""
    rows = []
    offset = 0
    while True:
        batch = (client.table(table).select("*").order(order_column)
                 .range(offset, offset + batch_size - 1).execute().data or [])
        rows.extend(batch)
        if len(batch) < batch_size:
            return rows
        offset += len(batch)


def create_backup_archive():
    """Exporta metadatos, páginas, relaciones y PDFs a un ZIP descargable."""
    client = get_client()
    documents = _backup_rows(client, "documents", "id")
    pages = _backup_rows(client, "document_pages", "id")
    relations = _backup_rows(client, "document_relations", "id")
    articles = _backup_rows(client, "document_articles", "id")
    families = _backup_rows(client, "normative_families", "id")
    versions = _backup_rows(client, "normative_versions", "id")
    workspace = _backup_rows(client, "workspace_state", "id")
    manifest = {
        "application": "NormaArq",
        "format_version": 2,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "documents": len(documents),
        "pages": len(pages),
        "relations": len(relations),
        "articles": len(articles),
        "families": len(families),
        "versions": len(versions),
        "workspace_records": len(workspace),
        "note": "Respaldo lógico. No contiene credenciales ni configuración de Supabase.",
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2, default=str))
        archive.writestr("documents.json", json.dumps(documents, ensure_ascii=False, indent=2, default=str))
        archive.writestr("document_pages.json", json.dumps(pages, ensure_ascii=False, indent=2, default=str))
        archive.writestr("document_relations.json", json.dumps(relations, ensure_ascii=False, indent=2, default=str))
        archive.writestr("document_articles.json", json.dumps(articles, ensure_ascii=False, indent=2, default=str))
        archive.writestr("normative_families.json", json.dumps(families, ensure_ascii=False, indent=2, default=str))
        archive.writestr("normative_versions.json", json.dumps(versions, ensure_ascii=False, indent=2, default=str))
        archive.writestr("workspace_state.json", json.dumps(workspace, ensure_ascii=False, indent=2, default=str))
        for document in documents:
            path = document.get("storage_path")
            if not path:
                continue
            pdf = client.storage.from_("normaarq-pdfs").download(path)
            archive.writestr("pdfs/" + path, pdf)
    buffer.seek(0)
    return buffer.getvalue(), manifest


def list_normative_families():
    client = get_client()
    return client.table("normative_families").select("*").order("jurisdiction").order("norm_type").order("norm_number").execute().data or []


def save_normative_family(jurisdiction, municipality, norm_type, norm_number,
                          norm_year=None, title=None, notes=None):
    payload = {
        "jurisdiction": jurisdiction,
        "municipality": municipality or None,
        "norm_type": norm_type,
        "norm_number": norm_number or None,
        "norm_year": int(norm_year) if norm_year else None,
        "title": title or None,
        "notes": notes or None,
    }
    return get_client().table("normative_families").insert(payload).execute().data


def list_normative_versions(family_id=None):
    client = get_client()
    query = client.table("normative_versions").select(
        "id,family_id,source_document_id,version_kind,version_label,valid_from,valid_to,as_of_date,verification_status,evidence_url,change_summary,notes,created_at"
    ).order("created_at", desc=True)
    if family_id:
        query = query.eq("family_id", family_id)
    return query.execute().data or []


def save_normative_version(family_id, source_document_id, version_kind,
                           version_label=None, valid_from=None, valid_to=None,
                           as_of_date=None, verification_status="Sin verificar",
                           evidence_url=None, change_summary=None, notes=None):
    if not family_id or not source_document_id:
        raise ValueError("Seleccioná una familia y un documento.")
    if valid_from and valid_to and valid_to < valid_from:
        raise ValueError("La fecha final no puede ser anterior a la inicial.")
    payload = {
        "family_id": family_id,
        "source_document_id": source_document_id,
        "version_kind": version_kind,
        "version_label": version_label or None,
        "valid_from": str(valid_from) if valid_from else None,
        "valid_to": str(valid_to) if valid_to else None,
        "as_of_date": str(as_of_date) if as_of_date else None,
        "verification_status": verification_status,
        "evidence_url": evidence_url or None,
        "change_summary": change_summary or None,
        "notes": notes or None,
    }
    return get_client().table("normative_versions").insert(payload).execute().data


def delete_normative_version(version_id):
    get_client().table("normative_versions").delete().eq("id", version_id).execute()



def list_document_articles(document_id=None, query=None, limit=200):
    """Devuelve artículos con documento de origen; solo registros cargados explícitamente."""
    client = get_client()
    request = client.table("document_articles").select(
        "id,document_id,article_number,article_title,content,page_start,page_end,"
        "extraction_method,extraction_status,verification_status,evidence_note,source_locator,source_url,created_at,updated_at"
    ).order("page_start").limit(max(1, min(int(limit), 500)))
    if document_id:
        request = request.eq("document_id", document_id)
    rows = request.execute().data or []
    if query:
        needle = str(query).strip().casefold()
        rows = [row for row in rows if needle in (
            str(row.get("article_number", "")) + " " +
            str(row.get("article_title") or "") + " " +
            str(row.get("content") or "")
        ).casefold()]
    return rows


def save_document_article(document_id, article_number, content, page_start=None, page_end=None,
                          article_title=None, extraction_method="manual",
                          extraction_status="pendiente",
                          verification_status="sin_verificar", evidence_note=None,
                          source_locator=None, source_url=None):
    """Guarda una unidad normativa con páginas y estado de revisión explícitos."""
    if not document_id or not str(article_number).strip() or not str(content).strip():
        raise ValueError("El documento, número de artículo y texto son obligatorios.")
    if page_start is None and page_end is None:
        start, end = None, None
    elif page_start is None or page_end is None:
        raise ValueError("Indicá ambas páginas o ninguna; las fuentes HTML usan ubicadores.")
    else:
        start, end = int(page_start), int(page_end)
        if start < 1 or end < start:
            raise ValueError("El rango de páginas debe ser válido y comenzar en 1 o más.")
    if extraction_method not in {"manual", "pdf_text_heuristic", "ocr", "import", "html_import"}:
        raise ValueError("Método de extracción no admitido.")
    if extraction_status not in {"pendiente", "revisado", "rechazado"}:
        raise ValueError("Estado de extracción no admitido.")
    if verification_status not in {"sin_verificar", "verificado", "requiere_revision"}:
        raise ValueError("Estado de verificación no admitido.")
    payload = {
        "document_id": document_id,
        "article_number": str(article_number).strip(),
        "article_title": article_title or None,
        "content": str(content).strip(),
        "page_start": start,
        "page_end": end,
        "source_locator": source_locator or None,
        "source_url": source_url or None,
        "extraction_method": extraction_method,
        "extraction_status": extraction_status,
        "verification_status": verification_status,
        "evidence_note": evidence_note or None,
    }
    return get_client().table("document_articles").upsert(
        payload, on_conflict="document_id,article_number"
    ).execute().data


def delete_document_article(article_id):
    get_client().table("document_articles").delete().eq("id", article_id).execute()


def search_articles(query, jurisdiction="Todas", limit=20):
    """Busca unidades normativas registradas y devuelve su paginación de origen."""
    query = (query or "").strip()
    if len(query) < 2:
        return []
    response = get_client().rpc("search_document_articles", {
        "search_query": query,
        "filter_jurisdiction": jurisdiction,
        "max_results": max(1, min(int(limit), 50)),
    }).execute()
    return response.data or []


def load_single_architect_workspace():
    """Carga el espacio de trabajo único de NormaArq desde Supabase."""
    rows = get_client().table("workspace_state").select("payload").eq("id", 1).limit(1).execute().data or []
    if not rows:
        return {"projects": [], "active_project": None}
    payload = rows[0].get("payload")
    if not isinstance(payload, dict):
        return {"projects": [], "active_project": None}
    projects = payload.get("projects")
    return {
        "projects": projects if isinstance(projects, list) else [],
        "active_project": payload.get("active_project"),
    }


def save_single_architect_workspace(projects, active_project=None):
    """Guarda el espacio de trabajo único; no requiere cuentas ni login."""
    if not isinstance(projects, list):
        raise ValueError("El listado de obras debe ser una lista.")
    payload = {"projects": projects, "active_project": active_project}
    get_client().table("workspace_state").upsert({
        "id": 1, "payload": payload, "updated_at": datetime.now(timezone.utc).isoformat()
    }, on_conflict="id").execute()
    return True
