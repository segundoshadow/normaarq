import streamlit as st
import re, io, hmac
from collections import Counter
from datetime import date
from pypdf import PdfReader
from online_normative import search_official_sources
from storage import all_pages, metrics, list_documents, save_document, delete_document

st.set_page_config(page_title="NormaArq | Plataforma normativa", page_icon="⌂", layout="wide", initial_sidebar_state="expanded")

NAVY = "#172B3A"
TEAL = "#2D7180"

def tokens(s):
    return re.findall(r"[a-záéíóúñü0-9]+", s.lower())

STOP = set("el la los las de del al y o en para por con un una que es se me tengo cual cuál cuanto cuánto cómo como qué si mi su son a e i u".split())

def find_pages(query, jurisdiction, limit):
    terms = [w for w in tokens(query) if w not in STOP and len(w) > 2]
    if not terms:
        return []
    rows = all_pages()
    ranked = []
    for doc, jur, page, content in rows:
        if jurisdiction != "Todas" and jur != jurisdiction:
            continue
        counts = Counter(tokens(content))
        score = sum(min(counts[t], 4) for t in set(terms))
        if score:
            ranked.append((score, doc, jur, page, content))
    return sorted(ranked, key=lambda x: (x[0], x[1], x[3]), reverse=True)[:limit]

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
    section = st.radio("ESPACIOS DE TRABAJO", ["Inicio", "Consulta normativa en línea", "Consulta documental", "Biblioteca", "Análisis de proyecto", "Acerca de"], label_visibility="visible")
    st.markdown("---")
    docs_n, pages_n, caba_n, pba_n = metrics()
    st.caption("BIBLIOTECA ACTUAL")
    st.markdown(f"**{docs_n}** documentos · **{pages_n}** páginas")
    st.markdown("---")
    admin_password = st.secrets.get("security", {}).get("admin_password", "")
    if st.session_state.get("admin_authenticated"):
        st.success("Administración habilitada")
        if st.button("Cerrar sesión", key="admin_logout"):
            st.session_state.admin_authenticated = False
            st.rerun()
    elif admin_password:
        with st.form("admin_login"):
            password_attempt = st.text_input("Contraseña administrativa", type="password")
            login_submit = st.form_submit_button("Ingresar")
        if login_submit:
            if hmac.compare_digest(password_attempt, admin_password):
                st.session_state.admin_authenticated = True
                st.rerun()
            else:
                st.error("Contraseña incorrecta.")
    else:
        st.caption("Administración no configurada.")
    st.caption("Cobertura inicial: CABA y Provincia de Buenos Aires")
    st.markdown("---")
    st.markdown('<div class="small-note">NormaArq · Herramienta de apoyo profesional</div>', unsafe_allow_html=True)

st.markdown('<div class="small-note">ARGENTINA &nbsp; / &nbsp; CABA + PROVINCIA DE BUENOS AIRES</div>', unsafe_allow_html=True)

if section == "Inicio":
    st.markdown("""
    <div class="hero">
      <div class="eyebrow">Investigación normativa · Arquitectura · Urbanismo</div>
      <h2>La normativa, ordenada para proyectar mejor.</h2>
      <p>Un espacio de trabajo para consultar códigos, organizar fuentes oficiales y analizar requisitos urbanísticos y edilicios. Cada conclusión deberá poder rastrearse hasta su documento de origen.</p>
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
        st.markdown('<div class="section-card"><h3>⌕ &nbsp; Consulta normativa</h3><p>Buscá conceptos dentro de los documentos incorporados y localizá las páginas relevantes.</p></div>', unsafe_allow_html=True)
    with cards[1]:
        st.markdown('<div class="section-card"><h3>▤ &nbsp; Biblioteca documental</h3><p>Catalogá normas por jurisdicción, tipo, número, fecha y estado de vigencia declarado.</p></div>', unsafe_allow_html=True)
    with cards[2]:
        st.markdown('<div class="section-card"><h3>⌂ &nbsp; Análisis de proyecto</h3><p>Organizá datos parcelarios, superficies y observaciones para una revisión preliminar.</p></div>', unsafe_allow_html=True)
    st.markdown(" ")
    st.info("La biblioteca todavía no incluye un corpus normativo precargado. Los documentos deben incorporarse y verificarse contra sus fuentes oficiales.")
    st.info("La biblioteca persistente utiliza Supabase: los PDF se guardan en un bucket privado y sus datos y páginas se almacenan en PostgreSQL.")

elif section == "Consulta normativa en línea":
    page_header("FUENTES OFICIALES · BÚSQUEDA EN INTERNET", "Consulta normativa en línea", "Cada búsqueda consulta sitios oficiales de CABA y Provincia de Buenos Aires y recupera las páginas o PDF disponibles en ese momento.")
    st.info("La búsqueda se realiza en cada consulta. El buscador externo ayuda a localizar documentos oficiales, pero no garantiza que todos los resultados estén indexados ni determina automáticamente la vigencia jurídica.")
    jur = st.selectbox("Jurisdicción a consultar", ["Todas", "CABA", "Provincia de Buenos Aires"], key="online_jurisdiction")
    q = st.text_area("¿Qué norma, tema o requisito necesitás investigar?", placeholder="Ej.: altura máxima y retiros para una parcela en CABA; artículo de la Ley 8912; usos permitidos...", height=110, key="online_query")
    if st.button("Buscar en fuentes oficiales", type="primary", key="online_search"):
        if not q.strip():
            st.warning("Escribí una consulta.")
        else:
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
    st.markdown("- [CABA · Códigos Urbanístico y de Edificación](https://buenosaires.gob.ar/jefatura-de-gabinete/gestion-y-desarrollo-urbano/codigo-urbanistico-y-de-edificacion)")
    st.markdown("- [CABA · Boletín Oficial](https://boletinoficial.buenosaires.gob.ar/)")
    st.markdown("- [Provincia de Buenos Aires · Sistema de Información Normativa](https://normas.gba.gob.ar/)")
    st.markdown("- [Provincia de Buenos Aires · Boletín Oficial](https://boletinoficial.gba.gob.ar/)")
    st.caption("Primera versión: recupera resultados y texto fuente; todavía no genera una interpretación jurídica con IA ni reconstruye automáticamente toda la cadena de modificatorias.")

elif section == "Consulta documental":
    page_header("BÚSQUEDA DOCUMENTAL", "Consulta normativa", "Encontrá disposiciones y fragmentos en los PDF incorporados a la biblioteca.")
    a, b = st.columns([1, 2])
    with a:
        jurisdiction = st.selectbox("Jurisdicción", ["Todas", "CABA", "Provincia de Buenos Aires", "Otra"])
        limit = st.slider("Cantidad de resultados", 3, 20, 8)
    with b:
        query = st.text_area("¿Qué necesitás consultar?", placeholder="Ej.: condiciones de iluminación y ventilación de locales de primera clase", height=100)
    if st.button("Buscar en la biblioteca", type="primary", use_container_width=False):
        if not query.strip():
            st.warning("Escribí una consulta para comenzar.")
        else:
            results = find_pages(query, jurisdiction, limit)
            if not results:
                st.warning("No se encontraron coincidencias. Revisá los términos o incorporá los documentos correspondientes.")
            else:
                st.success(f"{len(results)} páginas relevantes encontradas.")
                export = [f"NormaArq | Consulta: {query}", f"Jurisdicción: {jurisdiction}", ""]
                for score, doc, jur, page, content in results:
                    lines = content.splitlines()
                    terms = [w for w in tokens(query) if w not in STOP and len(w) > 2]
                    matches = [i for i, line in enumerate(lines) if any(t in tokens(line) for t in terms)]
                    idx = matches[0] if matches else 0
                    excerpt = "\n".join(lines[max(0, idx-3):idx+14]).strip()[:4000]
                    with st.expander(f"{doc}  ·  página {page}", expanded=True):
                        st.caption(f"{jur} · coincidencia textual: {score}")
                        st.text(excerpt or "(Sin texto extraíble)")
                    export.extend([f"{doc} · página {page}", excerpt, ""])
                st.download_button("Exportar resultados (.txt)", "\n".join(export), "consulta_normaarq.txt")
    st.caption("La búsqueda actual compara términos. No interpreta jurídicamente el texto, no confirma vigencia y puede omitir sinónimos o remisiones.")

elif section == "Biblioteca":
    if not st.session_state.get("admin_authenticated"):
        st.error("Acceso restringido. Iniciá sesión como administrador desde la barra lateral.")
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
            with right:
                status = st.selectbox("Estado de vigencia (declarado)", ["Sin verificar", "Vigente", "Modificada", "Derogada", "Texto ordenado"])
                consolidated_at = st.date_input("Fecha de corte del texto ordenado", value=None)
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
                        )
                        if saved:
                            st.success(f"{message}: {len(extracted)} páginas guardadas en Supabase.")
                        else:
                            st.info(message)
                    except Exception as exc:
                        st.error(f"No se pudo incorporar {file.name}: {type(exc).__name__}: {exc}")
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
        st.caption("Los estados de vigencia son datos declarados por quien cataloga el documento; todavía no se verifican automáticamente.")

elif section == "Análisis de proyecto":
    page_header("DATOS DEL PROYECTO", "Análisis preliminar", "Registrá información parcelaria y del proyecto. Los resultados son descriptivos, no una verificación normativa.")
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
- La búsqueda es textual y no utiliza todavía un modelo de IA.
- No hay OCR para documentos escaneados.
- No existe verificación automática de vigencia ni integración con bases oficiales.
- Los cálculos son aritméticos y no reemplazan el análisis de cada código.
- El almacenamiento documental utiliza Supabase y un bucket privado; antes de usarlo como archivo profesional crítico deben implementarse y probarse copias de seguridad y recuperación.
    """)
    st.info("NormaArq es una herramienta de apoyo. No constituye dictamen legal, certificación urbanística ni reemplaza la revisión profesional de las fuentes oficiales.")
