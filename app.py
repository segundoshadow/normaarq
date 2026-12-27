import streamlit as st
import re, io, hmac
from datetime import date, datetime
from pypdf import PdfReader
from online_normative import search_official_sources, _query_variants
from needs_search import local_search
from normative_assistant import consult, AssistantError, DEFAULT_MODEL
from source_registry import OFFICIAL_SOURCES, CATALOG_CHECKED_AT
from official_import import download_official_pdf, split_pdf_into_parts, OfficialDownloadError
from html_normative import download_official_html, parse_article_units, validate_article_sequence, OfficialHtmlImportError
from project_workspace import render_project_workspace
from storage import (search_pages, metrics, list_documents, save_document, delete_document,
                     list_document_relations, save_document_relation, delete_document_relation,
                     create_backup_archive, list_normative_families, save_normative_family,
                     list_normative_versions, save_normative_version, delete_normative_version,
                     list_document_articles, save_document_article, delete_document_article, search_articles,
                     save_html_source_document)

st.set_page_config(page_title="NormaArq | Plataforma normativa", page_icon="⌂", layout="wide", initial_sidebar_state="expanded")

NAVY = "#172B3A"
TEAL = "#2D7180"

def find_pages(query, jurisdiction, limit):
    """Busca en PostgreSQL y devuelve resultados con sus metadatos de cita."""
    return search_pages(query, jurisdiction, limit)

def search_local_needs(query, jurisdiction, limit=8):
    """Busca artículos incorporados por la consulta y sus conceptos equivalentes."""
    return local_search(query, jurisdiction, limit, search_articles)


def page_header(kicker, heading, intro):
    st.markdown(f'<div class="kicker">{kicker}</div><h1 class="page-title">{heading}</h1><p class="page-intro">{intro}</p>', unsafe_allow_html=True)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root { --ink:#172B3A; --muted:#687985; --line:#E3E9EC; --teal:#2D7180; --paper:#F5F7F8; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:#F5F7F8; color:var(--ink); }
[data-testid="stSidebar"] { background:#172B3A; }
[data-testid="stSidebar"] * { color:#F4F7F8 !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { padding:8px 10px; border-radius:8px; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:#294252; }
.brand { font-family:Manrope,sans-serif; font-size:25px; font-weight:800; letter-spacing:-1px; color:white; padding:12px 0 0; }
.brand-sub { color:#AFC1CA; font-size:11px; letter-spacing:1.5px; text-transform:uppercase; margin:0 0 26px; }
.kicker { color:#2D7180; font-size:11px; font-weight:700; letter-spacing:1.8px; text-transform:uppercase; margin:4px 0 8px; }
.page-title { font-family:Manrope,sans-serif; font-size:32px; font-weight:800; letter-spacing:-1.2px; color:#172B3A; margin:0; }
.page-intro { color:#687985; font-size:15px; margin:7px 0 22px; }
.hero { background:linear-gradient(115deg,#172B3A 0%,#24495A 100%); border-radius:18px; padding:30px 32px; color:white; margin:4px 0 22px; }
.hero h2 { font-family:Manrope,sans-serif; color:white; font-size:28px; margin:0 0 8px; letter-spacing:-.8px; }
.hero p { color:#D3E0E5; font-size:14px; max-width:760px; margin:0; }
.eyebrow { color:#A9D2D7; text-transform:uppercase; letter-spacing:1.8px; font-size:10px; font-weight:700; margin-bottom:10px; }
.metric-card { background:white; border:1px solid #E3E9EC; border-radius:13px; padding:17px 18px; min-height:100px; }
.metric-label { color:#687985; font-size:12px; font-weight:600; }
.metric-value { color:#172B3A; font-family:Manrope,sans-serif; font-size:27px; font-weight:800; margin-top:3px; }
.section-card { background:white; border:1px solid #E3E9EC; border-radius:14px; padding:20px; min-height:135px; }
.section-card h3 { font-family:Manrope,sans-serif; color:#172B3A; font-size:16px; margin:0 0 7px; }
.section-card p { color:#687985; font-size:13px; margin:0; }
.small-note { color:#74838C; font-size:11px; }
div[data-testid="stButton"] button[kind="primary"] { background:#2D7180; border:0; }
div[data-testid="stButton"] button { border-radius:8px; }
div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea { border-radius:8px; }
hr { border-color:#E3E9EC; }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown('<div class="brand">NormaArq</div><div class="brand-sub">Plataforma normativa</div>', unsafe_allow_html=True)
    st.markdown(" ")
    admin_password = st.secrets.get("security", {}).get("admin_password", "")
    if st.session_state.get("admin_authenticated"):
        st.success("Administración habilitada")
        if st.button("Cerrar sesión", key="admin_logout"):
            st.session_state.admin_authenticated = False
            st.rerun()
    elif admin_password:
        with st.expander("Acceso administrador"):
            with st.form("admin_login"):
                password_attempt = st.text_input("Contraseña", type="password")
                login_submit = st.form_submit_button("Ingresar")
            if login_submit:
                if hmac.compare_digest(password_attempt, admin_password):
                    st.session_state.admin_authenticated = True
                    st.rerun()
                else:
                    st.error("Contraseña incorrecta.")
    else:
        st.caption("Administración no configurada.")

    navigation = ["Espacio de trabajo", "Biblioteca normativa", "Fuentes y criterios"]
    section = st.radio("MENÚ", navigation, label_visibility="visible", key="workspace_nav")

    st.markdown("---")
    docs_n, pages_n, caba_n, pba_n = metrics()
    st.caption("BIBLIOTECA ACTUAL")
    st.markdown(f"**{docs_n}** documentos · **{pages_n}** páginas")
    st.caption("Cobertura inicial: CABA y Provincia de Buenos Aires")
    st.markdown("---")
    st.markdown('<div class="small-note">NormaArq · Herramienta de apoyo profesional</div>', unsafe_allow_html=True)

st.markdown('<div class="small-note">ARGENTINA &nbsp; / &nbsp; CABA + PROVINCIA DE BUENOS AIRES</div>', unsafe_allow_html=True)

if section == "Espacio de trabajo":
    cfg = st.secrets.get("llm", {})
    render_project_workspace(consult, cfg.get("api_key"), cfg.get("model", DEFAULT_MODEL))
    st.divider()
    page_header("CONSULTA GENERAL", "¿Qué necesitás resolver?", "Consultá en lenguaje natural, sin necesidad de crear una obra.")
    cfg = st.secrets.get("llm", {})
    api_key = cfg.get("api_key")
    model = cfg.get("model", DEFAULT_MODEL)
    if not api_key:
        st.warning("El asistente requiere configurar la clave gratuita del modelo en los secretos de Streamlit.")
    if "normative_chat" not in st.session_state:
        st.session_state.normative_chat = []
    for message in st.session_state.normative_chat:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("sources"):
                with st.expander("Fuentes normativas"):
                    for i, source in enumerate(message["sources"], 1):
                        name = source.get("norm_type") or "Norma"
                        number = source.get("norm_number") or source.get("filename") or ""
                        url = source.get("source_url") or source.get("official_source_url")
                        if source.get("source_kind") == "online":
                            st.write(f"[{i}] {source.get('article_title') or 'Fuente oficial'} · {source.get('jurisdiction', '')}")
                        else:
                            st.write(f"[{i}] {name} {number} · Art. {source.get('article_number')} · {source.get('jurisdiction', '')}")
                        if url:
                            st.link_button("Abrir fuente", url)
                        else:
                            st.caption("Sin enlace oficial catalogado.")
    if st.session_state.get("assistant_error"):
        st.error(st.session_state.pop("assistant_error"))
    question = st.chat_input("Ej.: ¿Qué altura puedo construir en mi terreno?", disabled=not bool(api_key))
    if question:
        history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.normative_chat]
        st.session_state.pop("assistant_error", None)
        st.session_state.normative_chat.append({"role":"user","content":question})
        try:
            with st.spinner("Interpretando la consulta y revisando la normativa..."):
                result = consult(question, history, api_key, search_articles, model)
            st.session_state.normative_chat.append({"role":"assistant","content":result["answer"],"sources":result["sources"]})
        except AssistantError as exc:
            st.session_state.normative_chat.pop()
            st.session_state.assistant_error = str(exc)
        except Exception:
            st.session_state.normative_chat.pop()
            st.session_state.assistant_error = "No se pudo completar la consulta. Verificá la conexión con la biblioteca y reintentá."
        st.rerun()

elif section == "Inicio":
    st.markdown("""
    <div class="hero">
      <div class="eyebrow">Normativa urbana y edilicia · Argentina</div>
      <h2>Consultá la normativa como un arquitecto.</h2>
      <p>Consultá documentos, artículos y fuentes oficiales de CABA y Provincia de Buenos Aires. Accedé al texto de origen y revisá su procedencia.</p>
    </div>
    """, unsafe_allow_html=True)
    docs_n, pages_n, caba_n, pba_n = metrics()
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Documentos", "Páginas indexadas", "Normas CABA", "Normas PBA"], [docs_n, pages_n, caba_n, pba_n]):
        with col:
            st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div></div>', unsafe_allow_html=True)
    st.markdown(" ")
    st.markdown("### Herramientas")
    cards = st.columns(3)
    with cards[0]:
        st.markdown('<div class="section-card"><h3>⌕ &nbsp; Buscar normativa</h3><p>Encontrá artículos y fragmentos por tema, palabra o número de artículo.</p></div>', unsafe_allow_html=True)
        st.button("Ir a la búsqueda", type="primary", use_container_width=True, key="home_search", on_click=lambda: st.session_state.update({"workspace_nav": "Asistente normativo"}))
    with cards[1]:
        st.markdown('<div class="section-card"><h3>↗ &nbsp; Fuentes oficiales</h3><p>Localizá portales públicos y consultá normativa publicada en línea.</p></div>', unsafe_allow_html=True)
        st.button("Consultar fuentes", use_container_width=True, key="home_sources", on_click=lambda: st.session_state.update({"workspace_nav": "Consulta normativa en línea"}))
    with cards[2]:
        st.markdown('<div class="section-card"><h3>⌂ &nbsp; Proyecto</h3><p>Calculá relaciones preliminares entre parcela y superficies proyectadas.</p></div>', unsafe_allow_html=True)
        st.button("Analizar proyecto", use_container_width=True, key="home_project", on_click=lambda: st.session_state.update({"workspace_nav": "Análisis de proyecto"}))
    st.markdown(" ")
    st.markdown("### Empezá en tres pasos")
    st.markdown("1. **Buscá** por tema, palabra clave o número de artículo.  2. **Abrí** el resultado que te interese.  3. **Contrastá** el texto con la fuente oficial enlazada.")
    if docs_n:
        st.caption(f"Biblioteca disponible: {docs_n} documentos · {pages_n} páginas indexadas. Cobertura inicial: CABA y Provincia de Buenos Aires.")
    else:
        st.info("La biblioteca todavía no tiene documentos incorporados.")

elif section == "Fuentes y criterios":
    page_header("REPOSITORIO DE REFERENCIA", "Fuentes oficiales", "Directorio curado de portales públicos para localizar, contrastar y documentar normativa de CABA y Provincia de Buenos Aires.")
    st.caption("Catálogo revisado: " + CATALOG_CHECKED_AT + ". La clasificación identifica la función de cada portal; no certifica la vigencia de cada norma.")
    for jurisdiction in ["CABA", "Provincia de Buenos Aires"]:
        st.markdown("### " + jurisdiction)
        for source in [item for item in OFFICIAL_SOURCES if item["jurisdiction"] == jurisdiction]:
            with st.container(border=True):
                st.markdown("**" + source["name"] + "** · " + source["role"])
                st.markdown("[" + source["url"] + "](" + source["url"] + ")")
                st.write(source["scope"])
                st.caption("Criterio de uso: " + source["caveat"])
    st.info("Regla de trazabilidad: usar buscadores, digestos y repositorios para localizar y relacionar normas; cuando la autenticidad, publicación o vigencia sea relevante, abrir y conservar el documento oficial correspondiente y sus antecedentes.")
    st.markdown("#### Cómo priorizar las fuentes")
    st.markdown("- **Publicación oficial:** acredita qué texto fue publicado y en qué fecha.")
    st.markdown("- **Sistema de información normativa:** facilita búsqueda, metadatos y relaciones; verificar sus avisos y limitaciones.")
    st.markdown("- **Digesto o texto consolidado:** facilita lectura sistematizada, pero comprobar alcance, fecha de corte y normas posteriores.")
    st.markdown("- **Portal temático:** sirve como índice de códigos y anexos; revisar modificatorias y reglamentaciones.")
    
elif section == "Consulta normativa en línea":
    page_header("BÚSQUEDA EN PORTALES PÚBLICOS", "Consultar fuentes oficiales", "Buscá normas y requisitos en sitios oficiales de CABA y Provincia de Buenos Aires.")
    st.info("La búsqueda se realiza en cada consulta. El buscador externo ayuda a localizar documentos oficiales, pero no garantiza que todos los resultados estén indexados ni determina automáticamente la vigencia jurídica.")
    jur = st.selectbox("Jurisdicción a consultar", ["Todas", "CABA", "Provincia de Buenos Aires"], key="online_jurisdiction")
    q = st.text_area("¿Qué norma, tema o requisito necesitás investigar?", placeholder="Ej.: ¿Cuánto puedo construir en mi terreno? ¿Puedo subdividir este lote? ¿Qué retiros debo dejar?", height=110, key="online_query")
    if st.button("Buscar en fuentes oficiales", type="primary", key="online_search"):
        if not q.strip():
            st.warning("Escribí una consulta.")
        else:
            with st.spinner("Buscando primero en la normativa incorporada..."):
                try:
                    local_results = search_local_needs(q, jur)
                except Exception as exc:
                    local_results = []
                    st.warning(f"No se pudo consultar la biblioteca: {type(exc).__name__}")
            if local_results:
                st.subheader("Artículos de la normativa incorporada")
                for item in local_results:
                    citation = f"{item.get('norm_type') or 'Norma'} {item.get('norm_number') or item.get('filename')} · Art. {item.get('article_number')}"
                    with st.expander(citation, expanded=True):
                        st.write((item.get("content") or "")[:4000])
                        st.caption(item.get("jurisdiction") or "")
                        source = item.get("source_url") or item.get("official_source_url")
                        if source:
                            st.markdown(f"[Abrir fuente oficial]({source})")
                        else:
                            st.warning("Sin enlace oficial catalogado.")
            else:
                st.info("No se encontraron artículos en la biblioteca para esta consulta. Buscamos en portales oficiales como alternativa.")
            with st.spinner("Consultando dominios oficiales y recuperando documentos..."):
                outcome = search_official_sources(q, jur, max_results=8)
            st.caption("Consulta ejecutada: " + outcome["searched_at"] + " · Dominios consultados: " + ", ".join(outcome["domains"]))
            if outcome.get("diagnostics"):
                with st.expander("Diagnóstico de proveedores de búsqueda", expanded=not bool(outcome["results"])):
                    for detail in outcome["diagnostics"]:
                        st.write("• " + detail)
            for err in outcome["errors"]:
                st.warning(err)
            if not outcome["results"]:
                if outcome.get("search_failed"):
                    st.error("La búsqueda no pudo completarse por fallas de los proveedores. Esto no equivale a ausencia de resultados ni demuestra que la norma no exista.")
                    st.info("Reintentá más tarde o consultá directamente los portales oficiales.")
                else:
                    st.warning("No se encontraron coincidencias en los buscadores consultados. Esto no demuestra que la norma no exista ni que no esté publicada.")
                    st.info("Probá con términos alternativos o verificá directamente los portales oficiales.")
            for idx, item in enumerate(outcome["results"], start=1):
                with st.expander(item["title"] + " · " + item["jurisdiction"] + " · " + item["content_type"], expanded=(idx == 1)):
                    st.markdown("**Fuente oficial:** [" + item["url"] + "](" + item["url"] + ")")
                    st.caption("Recuperado: " + item["retrieved_at"])
                    if item.get("snippet"): st.write(item["snippet"])
                    if item.get("excerpt"): st.text(item["excerpt"])
                    if item.get("retrieval_error"): st.warning(item["retrieval_error"])
            st.warning("CONTROL DE VIGENCIA: estos resultados son evidencia documental recuperada en línea, no una certificación de vigencia. Verificá modificatorias, derogaciones, texto ordenado, anexos y normativa municipal complementaria.")
    st.markdown("#### Portales oficiales de referencia")
    st.markdown("El directorio completo, con el alcance y las limitaciones de cada portal, está disponible en **Fuentes oficiales**.")
    st.caption("Primera versión: recupera resultados y texto fuente; todavía no genera una interpretación jurídica con IA ni reconstruye automáticamente toda la cadena de modificatorias.")

elif section == "Consulta documental":
    page_header("BUSCADOR NORMATIVO", "¿Qué necesitás encontrar?", "Buscá por tema, palabra clave o número de artículo en los documentos incorporados.")
    a, b = st.columns([1, 2])
    with a:
        jurisdiction = st.selectbox("Jurisdicción", ["Todas", "CABA", "Provincia de Buenos Aires", "Otra"])
        search_scope = st.selectbox("Tipo de búsqueda", ["Páginas de documentos", "Artículos registrados"], help="Usá artículos para buscar números como 52 bis; páginas para búsquedas por tema.")
        limit = st.select_slider("Resultados", options=[5, 8, 10, 15, 20], value=8)
    with b:
        query = st.text_input("Tema, palabra o artículo", placeholder="Ej.: iluminación y ventilación · 52 bis · altura máxima")
    if st.button("Buscar", type="primary", use_container_width=True):
        if not query.strip():
            st.warning("Escribí una consulta para comenzar.")
        else:
            try:
                results = (find_pages(query, jurisdiction, limit) if search_scope == "Páginas de documentos" else search_articles(query, jurisdiction, limit))
            except Exception as exc:
                st.error(f"No se pudo ejecutar la búsqueda en Supabase: {type(exc).__name__}: {exc}")
                required_migration = "005_document_articles.sql" if search_scope == "Artículos registrados" else "002_full_text_search.sql"
                st.info(f"Verificá que la migración {required_migration} esté aplicada y que el backend conserve permisos para ejecutar la búsqueda seleccionada.")
                results = None
            if results == []:
                st.warning("No se encontraron coincidencias en el conjunto seleccionado. Esto no demuestra que la disposición no exista: puede faltar incorporar el documento o registrar sus artículos.")
            elif results is not None:
                unit = "artículos" if search_scope == "Artículos registrados" else "páginas"
                st.success(f"{len(results)} {unit} relevantes encontrados.")
                export = [f"NormaArq | Consulta: {query}", f"Jurisdicción: {jurisdiction}", f"Alcance: {search_scope}", ""]
                for idx, item in enumerate(results, start=1):
                    doc_label = item.get("norm_number") or item["filename"]
                    excerpt = (item.get("content") or "").strip()[:4000]
                    if search_scope == "Artículos registrados":
                        locator = (f"PDF págs. {item['page_start']}–{item['page_end']}" if item.get("page_start") else (item.get("source_locator") or "Ubicador no disponible"))
                        citation = f"{item.get('norm_type') or 'Norma'} {doc_label} · Art. {item['article_number']} · {item['jurisdiction']} · {locator}"
                    else:
                        citation = f"{item['norm_type']} {doc_label} · {item['jurisdiction']} · página {item['page_number']}"
                    with st.expander(citation, expanded=(idx == 1)):
                        details = [item["filename"], item.get("municipality") or item["jurisdiction"]]
                        if search_scope == "Artículos registrados":
                            details.extend(["Extracción: " + item.get("extraction_status", "pendiente"), "Verificación: " + item.get("verification_status", "sin_verificar")])
                        else:
                            details.append("Estado declarado: " + (item.get("status") or "Sin verificar"))
                        st.caption(" · ".join(details))
                        st.text(excerpt or "(Sin texto extraíble)")
                        if search_scope == "Artículos registrados":
                            st.warning("La cita identifica un artículo registrado; revisá su estado de verificación antes de usarlo como fundamento.")
                        source_url = item.get("source_url") or item.get("official_source_url")
                        if source_url:
                            st.markdown("**Fuente oficial:** [" + (item.get("official_source_name") or source_url) + "](" + source_url + ")")
                        else:
                            st.warning("Este documento no tiene una URL de fuente oficial catalogada.")
                    export.extend([citation, "Archivo: " + item["filename"], excerpt, ""])
                st.download_button("Exportar resultados (.txt)", "\n".join(export), "consulta_normaarq.txt")
    st.caption("Consejo: para un número como «52 bis», elegí «Artículos registrados». Para buscar un tema o concepto, elegí «Páginas de documentos». Contrastá siempre el resultado con la fuente oficial.")

elif section == "Biblioteca normativa":
    page_header("FUENTES Y DOCUMENTACIÓN", "Biblioteca normativa", "Explorá los documentos incorporados y contrastá su estado con las fuentes oficiales.")
    try:
        documents, page_counts = list_documents()
        jurisdiction_filter = st.selectbox("Jurisdicción", ["Todas", "CABA", "Provincia de Buenos Aires", "Otra"], key="public_library_jurisdiction")
        visible_docs = [d for d in documents if jurisdiction_filter == "Todas" or d.get("jurisdiction") == jurisdiction_filter]
        if not visible_docs:
            st.info("No hay documentos incorporados para esta jurisdicción.")
        for doc in visible_docs:
            label = f'{doc.get("norm_type") or "Documento"} {doc.get("norm_number") or doc.get("filename")}'
            with st.expander(f'{label} · {doc.get("jurisdiction", "")}'):
                st.write(f'Archivo: {doc.get("filename")}')
                st.write(f'Estado declarado: {doc.get("status") or "Sin verificar"}')
                url = doc.get("source_url") or doc.get("official_source_url")
                if url:
                    st.link_button("Abrir fuente oficial", url)
                else:
                    st.caption("Sin enlace oficial catalogado.")
    except Exception as exc:
        st.error(f"No se pudo cargar la biblioteca: {type(exc).__name__}")
    if not st.session_state.get("admin_authenticated"):
        st.caption("La incorporación y edición de documentos requiere acceso de administrador.")
    else:
        page_header("FUENTES Y DOCUMENTACIÓN", "Biblioteca normativa", "Incorporá documentos y registrá sus datos de identificación y procedencia.")
        with st.form("upload_form", clear_on_submit=True):
            left, right = st.columns(2)
            with left:
                jurisdiction = st.selectbox("Jurisdicción", ["CABA", "Provincia de Buenos Aires", "Otra"])
                municipality = st.text_input("Municipio / partido (si corresponde)", placeholder="Ej.: La Plata, Tigre, Bahía Blanca")
                norm_type = st.selectbox("Tipo de documento", ["Código", "Ley", "Decreto", "Resolución", "Disposición", "Anexo", "Ordenanza", "Otro"])
                number = st.text_input("Número / identificación", placeholder="Ej.: Ley 6099 / Decreto-Ley 8912/77")
                sanction_date = st.date_input("Fecha de sanción", value=None)
                publication_date = st.date_input("Fecha de publicación oficial", value=None)
                norm_year = st.number_input("Año de la norma (0 = sin dato)", min_value=0, max_value=2200, value=0, step=1)
                issuing_authority = st.text_input("Autoridad emisora", placeholder="Ej.: Legislatura CABA / Poder Ejecutivo provincial")
                publication_reference = st.text_input("Boletín / referencia de publicación", placeholder="Ej.: BO CABA N.º ...")
            with right:
                status = st.selectbox("Estado de vigencia (declarado)", ["Sin verificar", "Vigente", "Modificada", "Derogada", "Texto ordenado"])
                consolidated_at = st.date_input("Fecha de corte del texto ordenado", value=None)
                effective_from = st.date_input("Vigencia desde", value=None)
                effective_to = st.date_input("Vigencia hasta (si corresponde)", value=None)
                status_verified_at = st.date_input("Vigencia verificada al", value=None)
                status_evidence_url = st.text_input("Fuente que acredita el estado", placeholder="URL oficial de modificatoria / derogación / texto vigente")
                source_checked_at = st.date_input("Fuente consultada el", value=None)
                source_name = st.text_input("Organismo / fuente oficial", placeholder="Ej.: Boletín Oficial / Sistema de Información Normativa")
                source_url = st.text_input("URL de fuente oficial", placeholder="https://...")
                notes = st.text_area("Notas de catalogación", placeholder="Modificatorias, alcance, anexos, observaciones...")
            uploads = st.file_uploader("Archivo PDF", type=["pdf"], accept_multiple_files=True)
            submitted = st.form_submit_button("Procesar e incorporar documentos", type="primary")
        if submitted:
            if not uploads:
                st.error("Seleccioná al menos un PDF.")
            else:
                for file in uploads:
                    try:
                        reader = PdfReader(io.BytesIO(file.getvalue()))
                        extracted = []
                        for page_num, page in enumerate(reader.pages, start=1):
                            page_text = page.extract_text(extraction_mode="layout") or ""
                            if page_text.strip():
                                extracted.append((page_num, page_text))
                        if not extracted:
                            st.warning(f"{file.name}: no se extrajo texto. Puede ser un PDF escaneado; requiere OCR.")
                            continue
                        saved, message = save_document(
                            file.name, jurisdiction, norm_type, number, sanction_date,
                            status, source_url, notes, file.getvalue(), extracted,
                            municipality=municipality,
                            publication_date=publication_date,
                            consolidated_at=consolidated_at,
                            official_source_name=source_name,
                            norm_year=int(norm_year) if norm_year else None,
                            issuing_authority=issuing_authority,
                            publication_reference=publication_reference,
                            effective_from=effective_from,
                            effective_to=effective_to,
                            status_verified_at=status_verified_at,
                            status_evidence_url=status_evidence_url,
                            source_checked_at=source_checked_at,
                        )
                        if saved:
                            st.success(f"{message}: {len(extracted)} páginas guardadas en Supabase.")
                        else:
                            st.info(message)
                    except Exception as exc:
                        st.error(f"No se pudo incorporar {file.name}: {type(exc).__name__}: {exc}")
        st.markdown("### Importación desde URL oficial")
        st.caption("Descarga únicamente desde dominios HTTPS oficiales de la jurisdicción elegida. Se comprueba cada redirección, el tipo de archivo, su firma PDF hasta 250 MiB por documento fuente. Los archivos se dividen automáticamente en partes de hasta 40 MiB para Supabase Free; los textos quedan sin verificar.")
        with st.expander("Incorporar PDF desde un portal oficial", expanded=False):
            with st.form("official_pdf_import_form", clear_on_submit=True):
                official_url = st.text_input("URL directa del PDF oficial", placeholder="https://...")
                official_filename = st.text_input("Nombre para la biblioteca", placeholder="Ej.: Codigo_Urbanistico_CABA_2026.pdf")
                imp_left, imp_right = st.columns(2)
                with imp_left:
                    official_jurisdiction = st.selectbox("Jurisdicción de la fuente", ["CABA", "Provincia de Buenos Aires"])
                    official_type = st.selectbox("Tipo normativo", ["Código", "Ley", "Decreto-Ley", "Decreto", "Resolución", "Anexo", "Reglamento técnico", "Otro"])
                with imp_right:
                    official_number = st.text_input("Número / identificación", placeholder="Ej.: Ley 6099")
                    official_name = st.text_input("Organismo / portal", value="Boletín Oficial / portal oficial")
                official_notes = st.text_area("Notas de procedencia", placeholder="Versión, fecha de corte, anexo, observaciones...")
                official_import_submit = st.form_submit_button("Descargar e incorporar PDF")
            if official_import_submit:
                try:
                    payload, final_url = download_official_pdf(official_url.strip(), official_jurisdiction)
                    reader = PdfReader(io.BytesIO(payload))
                    extracted_by_page = []
                    for page_num, page in enumerate(reader.pages, start=1):
                        page_text = page.extract_text(extraction_mode="layout") or ""
                        if page_text.strip():
                            extracted_by_page.append((page_num, page_text))
                    if not extracted_by_page:
                        st.warning("El PDF no contiene texto extraíble. No se incorporó; requiere OCR y revisión.")
                    else:
                        parts = split_pdf_into_parts(payload)
                        base_name = official_filename.strip() or "documento_oficial.pdf"
                        if len(parts) == 1:
                            parts_to_save = [(base_name, parts[0][0], parts[0][1], parts[0][2])]
                        else:
                            stem = base_name[:-4] if base_name.lower().endswith(".pdf") else base_name
                            total_parts = len(parts)
                            parts_to_save = [
                                (f"{stem}_parte_{index:02d}_de_{total_parts:02d}.pdf", part_bytes, page_start, page_end)
                                for index, (part_bytes, page_start, page_end) in enumerate(parts, start=1)
                            ]
                        saved_count = 0
                        indexed_pages = 0
                        for part_index, (part_name, part_bytes, page_start, page_end) in enumerate(parts_to_save, start=1):
                            part_pages = [
                                (number, text)
                                for number, text in extracted_by_page
                                if page_start <= number <= page_end
                            ]
                            part_notes = (
                                (official_notes.strip() + " | ") if official_notes.strip() else ""
                            ) + (
                                f"Parte {part_index}/{len(parts_to_save)} del PDF oficial original; "
                                f"páginas originales {page_start}-{page_end}. "
                                "Orden y contenido conservados; vigencia y texto pendientes de verificación."
                            )
                            saved, message = save_document(
                                part_name, official_jurisdiction, official_type, official_number,
                                None, "Sin verificar", final_url, part_notes,
                                part_bytes, part_pages,
                                official_source_name=official_name.strip() or "Portal oficial",
                                source_checked_at=date.today(),
                            )
                            if saved:
                                saved_count += 1
                                indexed_pages += len(part_pages)
                            else:
                                st.info(message)
                        if saved_count:
                            st.success(
                                f"Importación completada: {saved_count} parte(s), "
                                f"{indexed_pages} páginas indexadas de {len(reader.pages)} páginas originales. "
                                "Se conserva la numeración original y el documento queda sin verificar."
                            )
                        elif len(parts_to_save) == 1:
                            st.info("El documento ya estaba incorporado.")
                        else:
                            st.warning("No se incorporó ninguna parte nueva; verificá si ya estaban cargadas.")
                except (OfficialDownloadError, ValueError) as exc:
                    st.error(f"No se pudo incorporar el PDF oficial: {exc}")
                except Exception as exc:
                    st.error(f"Falló la importación: {type(exc).__name__}: {exc}")

        st.markdown("### Importación de texto normativo HTML")
        st.caption("Para textos oficiales publicados como HTML, NormaArq registra artículos y ubicadores textuales. No asigna páginas ficticias ni los marca como verificados.")
        with st.expander("Incorporar texto HTML desde SINDMA u otro portal oficial", expanded=False):
            with st.form("official_html_import_form", clear_on_submit=True):
                html_url = st.text_input("URL del texto HTML oficial", value="https://normas.gba.gob.ar/documentos/5B3DztjV.html")
                html_filename = st.text_input("Nombre para la biblioteca", value="Decreto-Ley_8912-77_texto_ordenado.html")
                html_jurisdiction = st.selectbox("Jurisdicción del HTML", ["Provincia de Buenos Aires", "CABA"], key="html_jurisdiction")
                html_norm_type = st.selectbox("Tipo de norma HTML", ["Decreto-Ley", "Ley", "Código", "Decreto", "Ordenanza", "Otro"], key="html_norm_type")
                html_norm_number = st.text_input("Identificación normativa", value="Decreto-Ley 8912/77")
                html_source_name = st.text_input("Portal / organismo", value="SINDMA · Sistema de Información Normativa")
                html_notes = st.text_area("Notas de procedencia", value="Texto ordenado por Decreto 3389/87 con las modificaciones identificadas en el registro SINDMA. Contrastar modificatorias y publicaciones oficiales.")
                html_submit = st.form_submit_button("Descargar, extraer artículos e incorporar")
            if html_submit:
                try:
                    with st.spinner("Descargando y estructurando el texto oficial..."):
                        html_text, final_html_url = download_official_html(html_url.strip(), html_jurisdiction)
                        units = parse_article_units(html_text)
                        if not units:
                            raise OfficialHtmlImportError("No se detectaron encabezados de artículos. No se incorporó el texto.")
                        if html_url.strip() == "https://normas.gba.gob.ar/documentos/5B3DztjV.html":
                            validate_article_sequence(units, 104, required=("52 bis",))
                        saved, source_id, message = save_html_source_document(
                            html_filename, html_jurisdiction, html_norm_type,
                            html_norm_number, final_html_url, html_source_name,
                            html_notes, html_text
                        )
                        if not saved:
                            st.info(message + " Se reintentará la incorporación de artículos.")
                        if source_id:
                            saved_articles = 0
                            for unit in units:
                                save_document_article(
                                    source_id, unit["article_number"], unit["content"],
                                    None, None, unit.get("article_title"),
                                    "html_import", "pendiente", "sin_verificar",
                                    "Extracción automática desde HTML oficial; requiere contraste.",
                                    unit["source_locator"], final_html_url
                                )
                                saved_articles += 1
                            st.success(
                                f"Fuente HTML incorporada: {message}. Se registraron {saved_articles} artículos; "
                                "sin paginación artificial y pendientes de revisión y verificación."
                            )
                except (OfficialHtmlImportError, ValueError) as exc:
                    st.error(f"No se pudo incorporar el HTML oficial: {exc}")
                except Exception as exc:
                    st.error(f"Falló la importación HTML: {type(exc).__name__}: {exc}")

        st.markdown("### Documentos incorporados")
        try:
            rows, page_counts = list_documents()
            if rows:
                for item in rows:
                    filename = item["filename"]
                    with st.expander(f"{filename} · {item['jurisdiction']} · {item['status']}"):
                        st.write(f"**Tipo:** {item['norm_type']} | **Identificación:** {item.get('norm_number') or 'Sin dato'}")
                        st.write(f"**Ámbito:** {item.get('municipality') or item['jurisdiction']}")
                        st.write(f"**Sanción:** {item.get('sanction_date') or 'Sin dato'} | **Publicación:** {item.get('publication_date') or 'Sin dato'}")
                        st.write(f"**Texto ordenado al:** {item.get('consolidated_at') or 'Sin dato'} | **Páginas indexadas:** {page_counts.get(item['id'], 0)}")
                        st.write(f"**Año / autoridad:** {item.get('norm_year') or 'Sin dato'} · {item.get('issuing_authority') or 'Sin dato'}")
                        st.write(f"**Vigencia declarada:** {item.get('effective_from') or 'Sin fecha'} a {item.get('effective_to') or 'sin fecha de cierre'}")
                        st.write(f"**Verificada al:** {item.get('status_verified_at') or 'Sin verificar'} · **Fuente consultada:** {item.get('source_checked_at') or 'Sin dato'}")
                        if item.get("status_evidence_url"):
                            st.markdown(f"[Evidencia del estado de vigencia]({item['status_evidence_url']})")
                        if item.get("official_source_name"):
                            st.write(f"**Fuente oficial:** {item['official_source_name']}")
                        if item.get("official_source_url"):
                            st.markdown(f"[Abrir fuente declarada]({item['official_source_url']})")
                        if st.button("Eliminar de la biblioteca", key=f"del_{item['id']}"):
                            delete_document(item['id'])
                            st.rerun()
            else:
                st.info("Todavía no hay documentos cargados.")
        except Exception as exc:
            st.error(f"No se pudo conectar con la biblioteca persistente: {type(exc).__name__}: {exc}")
        st.markdown("### Respaldo de la biblioteca")
        st.caption("Generá un archivo ZIP con metadatos, textos indexados, relaciones y PDFs originales. Guardalo fuera de Supabase.")
        if st.button("Preparar respaldo completo", key="create_normaarq_backup"):
            try:
                backup_bytes, backup_info = create_backup_archive()
                st.session_state["normaarq_backup_bytes"] = backup_bytes
                st.session_state["normaarq_backup_name"] = "normaarq_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".zip"
                st.success(f"Respaldo preparado: {backup_info['documents']} documentos, {backup_info['pages']} páginas, {backup_info['articles']} artículos, {backup_info['families']} familias, {backup_info['versions']} versiones y {backup_info['relations']} relaciones.")
            except Exception as exc:
                st.error(f"No se pudo generar el respaldo: {type(exc).__name__}: {exc}")
        if st.session_state.get("normaarq_backup_bytes"):
            st.download_button(
                "Descargar respaldo ZIP",
                data=st.session_state["normaarq_backup_bytes"],
                file_name=st.session_state["normaarq_backup_name"],
                mime="application/zip",
                key="download_normaarq_backup",
            )

        st.markdown("### Relaciones entre normas")
        try:
            relation_docs, _ = list_documents()
            if len(relation_docs) >= 2:
                labels = {
                    row["id"]: f'{row.get("norm_type") or "Documento"} {row.get("norm_number") or row["filename"]} · {row["jurisdiction"]}'
                    for row in relation_docs
                }
                with st.form("relation_form", clear_on_submit=True):
                    left, right = st.columns(2)
                    with left:
                        source_id = st.selectbox("Norma de origen", list(labels), format_func=lambda value: labels[value])
                        relation_type = st.selectbox("Relación", [
                            "modifica", "modificada_por", "deroga", "derogada_por",
                            "reglamenta", "reglamentada_por", "texto_ordenado_de",
                            "complementa", "relacionada"
                        ])
                    with right:
                        target_options = [key for key in labels if key != source_id]
                        target_id = st.selectbox("Norma relacionada", target_options, format_func=lambda value: labels[value])
                        relation_date = st.date_input("Fecha de la relación (si se conoce)", value=None)
                    evidence_url = st.text_input("URL oficial que acredita la relación")
                    relation_notes = st.text_input("Observaciones")
                    add_relation = st.form_submit_button("Registrar relación")
                if add_relation:
                    try:
                        save_document_relation(source_id, target_id, relation_type, relation_date, evidence_url, relation_notes)
                        st.success("Relación normativa registrada.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"No se pudo registrar la relación: {type(exc).__name__}: {exc}")
                relations = list_document_relations()
                if relations:
                    for relation in relations:
                        left_label = labels.get(relation["document_id"], relation["document_id"])
                        right_label = labels.get(relation["related_document_id"], relation["related_document_id"])
                        with st.container(border=True):
                            st.write(f"**{left_label}** → *{relation['relation_type']}* → **{right_label}**")
                            if relation.get("relation_date"):
                                st.caption(f"Fecha: {relation['relation_date']}")
                            if relation.get("evidence_url"):
                                st.markdown(f"[Abrir evidencia oficial]({relation['evidence_url']})")
                            if relation.get("notes"):
                                st.caption(relation["notes"])
                            if st.button("Eliminar relación", key=f"del_relation_{relation['id']}"):
                                delete_document_relation(relation["id"])
                                st.rerun()
            else:
                st.info("Para relacionar normas necesitás incorporar al menos dos documentos.")
        except Exception as exc:
            st.error(f"No se pudieron cargar las relaciones normativas: {type(exc).__name__}: {exc}")
        st.caption("Las relaciones se registran como datos documentales y requieren una fuente de respaldo; no se deducen automáticamente.")

        st.markdown("### Familias normativas e historial de versiones")
        st.caption("Agrupá los documentos que pertenecen a una misma norma y registrá cada original, modificatoria, texto ordenado o consolidado. Las fechas y estados son datos documentales declarados: no se infiere vigencia.")
        try:
            version_docs, _ = list_documents()
            families = list_normative_families()
            if version_docs:
                with st.expander("Crear una familia normativa", expanded=not bool(families)):
                    with st.form("normative_family_form", clear_on_submit=True):
                        f1, f2 = st.columns(2)
                        with f1:
                            family_jurisdiction = st.selectbox("Jurisdicción de la familia", ["CABA", "Provincia de Buenos Aires", "Otra"], key="family_jurisdiction")
                            family_municipality = st.text_input("Municipio / partido", key="family_municipality")
                            family_type = st.selectbox("Tipo de norma", ["Código", "Ley", "Decreto", "Resolución", "Disposición", "Ordenanza", "Otro"], key="family_type")
                        with f2:
                            family_number = st.text_input("Número / identificación", key="family_number")
                            family_year = st.number_input("Año (0 = sin dato)", min_value=0, max_value=2200, value=0, step=1, key="family_year")
                            family_title = st.text_input("Título / denominación", key="family_title")
                        family_notes = st.text_area("Notas de identificación", key="family_notes")
                        create_family = st.form_submit_button("Crear familia normativa")
                    if create_family:
                        try:
                            save_normative_family(family_jurisdiction, family_municipality, family_type, family_number, int(family_year) or None, family_title, family_notes)
                            st.success("Familia normativa creada.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"No se pudo crear la familia: {type(exc).__name__}: {exc}")
                families = list_normative_families()
                if families:
                    family_labels = {
                        row["id"]: f'{row.get("title") or row["norm_type"]} {row.get("norm_number") or ""} ({row["jurisdiction"]}{", " + row["municipality"] if row.get("municipality") else ""})'
                        for row in families
                    }
                    doc_labels = {
                        row["id"]: f'{row["filename"]} · {row["jurisdiction"]} · {row.get("norm_number") or "sin número"}'
                        for row in version_docs
                    }
                    with st.form("normative_version_form", clear_on_submit=True):
                        v1, v2 = st.columns(2)
                        with v1:
                            selected_family = st.selectbox("Familia normativa", list(family_labels), format_func=lambda value: family_labels[value])
                            selected_document = st.selectbox("Documento fuente", list(doc_labels), format_func=lambda value: doc_labels[value])
                            version_kind = st.selectbox("Tipo de versión", ["original", "modificatoria", "texto_ordenado", "texto_consolidado", "reglamentacion", "anexo", "otra"])
                            version_label = st.text_input("Identificación de esta versión", placeholder="Ej.: texto ordenado al 2026")
                        with v2:
                            version_valid_from = st.date_input("Vigencia desde (si está acreditada)", value=None)
                            version_valid_to = st.date_input("Vigencia hasta (si está acreditada)", value=None)
                            version_as_of = st.date_input("Fecha de corte del texto", value=None)
                            version_status = st.selectbox("Verificación documental", ["Sin verificar", "Verificada", "Pendiente de verificación"])
                        version_evidence = st.text_input("URL oficial que respalda esta versión")
                        version_change = st.text_area("Resumen de cambios / alcance")
                        version_notes = st.text_area("Observaciones")
                        add_version = st.form_submit_button("Asociar documento como versión")
                    if add_version:
                        try:
                            save_normative_version(selected_family, selected_document, version_kind, version_label, version_valid_from, version_valid_to, version_as_of, version_status, version_evidence, version_change, version_notes)
                            st.success("Versión asociada a la familia normativa.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"No se pudo asociar la versión: {type(exc).__name__}: {exc}")
                    for family in families:
                        family_id = family["id"]
                        versions = list_normative_versions(family_id)
                        with st.expander(f'{family_labels[family_id]} · {len(versions)} versión(es)'):
                            if not versions:
                                st.caption("Todavía no hay versiones asociadas.")
                            for version in versions:
                                source = doc_labels.get(version["source_document_id"], version["source_document_id"])
                                st.write(f'**{version["version_kind"]}** · {version.get("version_label") or source}')
                                st.caption(f'Verificación: {version["verification_status"]} · Vigencia declarada: {version.get("valid_from") or "sin fecha inicial"} a {version.get("valid_to") or "sin fecha final"} · Corte: {version.get("as_of_date") or "no indicado"}')
                                if version.get("change_summary"):
                                    st.write(version["change_summary"])
                                if version.get("evidence_url"):
                                    st.markdown(f'[Evidencia oficial]({version["evidence_url"]})')
                                if version.get("notes"):
                                    st.caption(version["notes"])
                                if st.button("Quitar asociación de versión", key=f'del_version_{version["id"]}'):
                                    delete_normative_version(version["id"])
                                    st.rerun()
                else:
                    st.info("Creá primero una familia normativa para poder asociar sus versiones.")
            else:
                st.info("Incorporá documentos PDF para comenzar a construir el historial.")
        except Exception as exc:
            st.error(f"No se pudo cargar el historial normativo: {type(exc).__name__}: {exc}")
        st.caption("La familia agrupa documentos; no reemplaza el texto fuente. Una asociación o fecha sin evidencia no certifica vigencia ni continuidad normativa.")



        st.markdown("### Artículos y unidades normativas")
        st.caption("Registrá artículos individualmente para habilitar citas precisas. La carga es manual en esta etapa: cada unidad conserva las páginas del PDF de origen y queda sin verificar hasta su contraste.")
        try:
            article_docs, _ = list_documents()
            if article_docs:
                article_labels = {
                    row["id"]: f'{row.get("norm_type") or "Documento"} {row.get("norm_number") or row["filename"]} · {row["jurisdiction"]} · {row["filename"]}'
                    for row in article_docs
                }
                with st.expander("Incorporar o corregir un artículo", expanded=False):
                    with st.form("document_article_form", clear_on_submit=True):
                        article_doc_id = st.selectbox("Documento fuente", list(article_labels), format_func=lambda value: article_labels[value])
                        article_number = st.text_input("Número / identificador del artículo", placeholder="Ej.: 7.2.1.3")
                        article_title = st.text_input("Título (si corresponde)")
                        article_content = st.text_area("Texto del artículo", height=220)
                        p1, p2 = st.columns(2)
                        with p1:
                            article_page_start = st.number_input("Página inicial del PDF", min_value=1, value=1, step=1)
                        with p2:
                            article_page_end = st.number_input("Página final del PDF", min_value=1, value=1, step=1)
                        article_method = st.selectbox("Método de incorporación", ["manual", "import", "pdf_text_heuristic", "ocr"])
                        article_review = st.selectbox("Estado de revisión de extracción", ["pendiente", "revisado", "rechazado"])
                        article_verification = st.selectbox("Verificación contra fuente oficial", ["sin_verificar", "verificado", "requiere_revision"])
                        article_note = st.text_input("Nota de contraste / evidencia (obligatoria si se marca verificado)")
                        article_submit = st.form_submit_button("Guardar artículo")
                    if article_submit:
                        try:
                            if article_verification == "verificado" and not article_note.strip():
                                raise ValueError("Para marcar un artículo como verificado, registrá la evidencia del contraste.")
                            save_document_article(
                                article_doc_id, article_number, article_content,
                                int(article_page_start), int(article_page_end),
                                article_title, article_method, article_review,
                                article_verification, article_note
                            )
                            st.success("Artículo guardado como pendiente de revisión y verificación.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"No se pudo guardar el artículo: {type(exc).__name__}: {exc}")
                selected_article_doc = st.selectbox(
                    "Ver artículos del documento",
                    list(article_labels),
                    format_func=lambda value: article_labels[value],
                    key="article_document_filter"
                )
                articles = list_document_articles(selected_article_doc)
                if articles:
                    for article in articles:
                        article_location = (f'págs. {article["page_start"]}–{article["page_end"]}' if article.get("page_start") else (article.get("source_locator") or "Ubicador no disponible"))
                        with st.expander(f'Artículo {article["article_number"]} · {article_location}'):
                            if article.get("article_title"):
                                st.write("**" + article["article_title"] + "**")
                            st.text(article["content"])
                            st.caption(
                                f'Extracción: {article["extraction_method"]} / {article["extraction_status"]} · '
                                f'Verificación: {article["verification_status"]}'
                            )
                            if article.get("evidence_note"):
                                st.caption(article["evidence_note"])
                            if st.button("Eliminar artículo", key=f'del_article_{article["id"]}'):
                                delete_document_article(article["id"])
                                st.rerun()
                else:
                    st.info("Todavía no hay artículos registrados para este documento.")
            else:
                st.info("Incorporá primero un PDF para registrar sus artículos.")
        except Exception as exc:
            st.error(f"No se pudo cargar el registro de artículos: {type(exc).__name__}: {exc}")
        st.caption("Un artículo guardado no se considera automáticamente auténtico ni vigente. La cita debe revisarse contra el PDF y la publicación oficial, especialmente si el documento contiene texto consolidado.")




elif section == "Mis obras":
    cfg = st.secrets.get("llm", {})
    render_project_workspace(consult, cfg.get("api_key"), cfg.get("model", DEFAULT_MODEL))

elif section == "Análisis de proyecto":
    page_header("HERRAMIENTA DE PROYECTO", "Análisis preliminar", "Cargá los datos de una parcela y obtené relaciones aritméticas orientativas. No verifica indicadores urbanísticos.")
    with st.form("project_form"):
        a,b = st.columns(2)
        with a:
            project = st.text_input("Nombre del proyecto")
            address = st.text_input("Dirección / nomenclatura catastral")
            jurisdiction = st.selectbox("Jurisdicción", ["CABA", "Provincia de Buenos Aires", "Otra"])
            district = st.text_input("Distrito / zona / unidad de edificabilidad")
            parcel_area = st.number_input("Superficie de parcela documentada (m²)", min_value=0.0, step=1.0)
        with b:
            front = st.number_input("Frente (m)", min_value=0.0, step=0.1)
            depth = st.number_input("Fondo (m)", min_value=0.0, step=0.1)
            footprint = st.number_input("Superficie cubierta en planta baja (m²)", min_value=0.0, step=1.0)
            total_area = st.number_input("Superficie total proyectada (m²)", min_value=0.0, step=1.0)
            levels = st.number_input("Cantidad de niveles", min_value=0, step=1)
        notes = st.text_area("Observaciones y verificaciones pendientes")
        submitted = st.form_submit_button("Generar ficha preliminar", type="primary")
    if submitted:
        rectangular = front * depth
        site = parcel_area if parcel_area > 0 else rectangular
        coverage = (footprint/site*100) if site > 0 else 0
        far = total_area/site if site > 0 else 0
        report = f"""NORMAARQ | FICHA PRELIMINAR DE PROYECTO
Proyecto: {project}
Ubicación / parcela: {address}
Jurisdicción: {jurisdiction}
Distrito declarado: {district}
Superficie de parcela documentada: {parcel_area:.2f} m²
Frente × fondo: {rectangular:.2f} m²
Superficie tomada como base para indicadores: {site:.2f} m²
Superficie cubierta PB: {footprint:.2f} m²
Superficie total proyectada: {total_area:.2f} m²
Niveles: {levels}
Ocupación PB estimada: {coverage:.2f} %
Relación superficie total/parcela (estimación aritmética): {far:.3f}
Observaciones: {notes}

ADVERTENCIA: cálculos aritméticos preliminares. No equivalen a FOS/FOT ni a indicadores oficiales. No consideran patios, vacíos, superficies computables/no computables, premios, restricciones, afectaciones ni definiciones particulares de cada normativa.
"""
        st.markdown("### Indicadores aritméticos preliminares")
        m1,m2,m3 = st.columns(3)
        m1.metric("Frente × fondo", f"{rectangular:.2f} m²")
        m2.metric("Ocupación PB estimada", f"{coverage:.1f}%")
        m3.metric("Sup. total / parcela", f"{far:.3f}")
        st.text(report)
        st.download_button("Descargar ficha (.txt)", report, "ficha_normaarq.txt")

else:
    page_header("PLATAFORMA", "Alcance y criterios", "Una herramienta de apoyo para investigación normativa y análisis preliminar de proyectos.")
    st.markdown("### Criterios de trabajo")
    st.markdown("""
- **Trazabilidad:** cada respuesta normativa deberá identificar norma, artículo, versión y página.
- **Vigencia:** diferenciar texto original, modificatorias, textos ordenados y derogaciones.
- **Jurisdicción:** separar CABA, Provincia de Buenos Aires y, en etapas posteriores, municipios y otras provincias.
- **Transparencia:** distinguir texto normativo, interpretación y dato pendiente de verificación.
- **Cálculos:** explicitar fórmulas, supuestos y superficies computables.
    """)
    st.markdown("### Limitaciones actuales")
    st.markdown("""
- La búsqueda documental utiliza texto completo en español de PostgreSQL y ordena coincidencias por relevancia. No interpreta jurídicamente los documentos ni utiliza todavía un modelo de IA.
- No hay OCR para documentos escaneados.
- No existe verificación automática de vigencia ni reconstrucción de cadenas de modificatorias. La consulta en línea localiza fuentes oficiales, pero no certifica exhaustividad.
- Los cálculos son aritméticos y no reemplazan el análisis de cada código.
- El almacenamiento documental utiliza Supabase y un bucket privado; antes de usarlo como archivo profesional crítico deben implementarse y probarse copias de seguridad y recuperación.
    """)
    st.info("NormaArq es una herramienta de apoyo. No constituye dictamen legal, certificación urbanística ni reemplaza la revisión profesional de las fuentes oficiales.")
