
import streamlit as st
import sqlite3, pathlib, re, io
from collections import Counter
from pypdf import PdfReader

st.set_page_config(page_title="NormaArq", page_icon="🏛️", layout="wide")
DB = pathlib.Path("/tmp/normaarq.db")

def connect():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS pages
                 (doc TEXT, jurisdiction TEXT, page INTEGER, content TEXT,
                  PRIMARY KEY(doc,page))""")
    return c

def words(s):
    return re.findall(r"[a-záéíóúñü0-9]+", s.lower())

STOP = set("el la los las de del al y o en para por con un una que es se me tengo cual cuál cuanto cuánto cómo como qué si mi su son a e i u".split())

def search(query, jurisdiction, limit):
    tokens = [w for w in words(query) if w not in STOP and len(w) > 2]
    if not tokens:
        return []
    with connect() as c:
        rows = c.execute("SELECT doc,jurisdiction,page,content FROM pages").fetchall()
    ranked = []
    for doc, jur, page, content in rows:
        if jurisdiction != "Todas" and jur != jurisdiction:
            continue
        counts = Counter(words(content))
        score = sum(min(counts[t], 4) for t in set(tokens))
        if score:
            ranked.append((score, doc, jur, page, content))
    return sorted(ranked, key=lambda x: (x[0], x[1], x[3]), reverse=True)[:limit]

st.title("🏛️ NormaArq")
st.caption("Asistente documental para normativa urbanística y de edificación · Prototipo gratuito")

with st.sidebar:
    st.header("Navegación")
    section = st.radio("Secciones", ["Consulta normativa", "Biblioteca documental", "Ficha de proyecto", "Acerca del prototipo"])
    with connect() as c:
        count_docs = c.execute("SELECT COUNT(DISTINCT doc) FROM pages").fetchone()[0]
        count_pages = c.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
    st.metric("Documentos cargados", count_docs)
    st.metric("Páginas indexadas", count_pages)
    st.info("Prototipo en alojamiento gratuito. Los archivos cargados pueden perderse al reiniciar la aplicación; conservá siempre los PDF originales.")

if section == "Consulta normativa":
    st.subheader("Consulta normativa")
    st.write("Buscá conceptos, requisitos o términos dentro de los documentos que hayas cargado.")
    jurisdiction = st.selectbox("Jurisdicción", ["Todas", "CABA", "Provincia de Buenos Aires", "Otra"])
    query = st.text_area("Consulta", placeholder="Ej.: iluminación y ventilación de locales de primera clase")
    limit = st.slider("Resultados", 3, 20, 8)
    if st.button("Buscar en la biblioteca", type="primary"):
        if not query.strip():
            st.warning("Escribí una consulta.")
        else:
            results = search(query, jurisdiction, limit)
            if not results:
                st.warning("No se encontraron coincidencias. Probá con otros términos o cargá los documentos correspondientes.")
            else:
                st.success(f"Se encontraron {len(results)} páginas con coincidencias.")
                report = ["NORMAARQ — RESULTADOS DE BÚSQUEDA", f"Consulta: {query}", f"Jurisdicción: {jurisdiction}", ""]
                for score, doc, jur, page, content in results:
                    tokens = [w for w in words(query) if w not in STOP and len(w) > 2]
                    lines = content.splitlines()
                    matches = [i for i, line in enumerate(lines) if any(t in words(line) for t in tokens)]
                    idx = matches[0] if matches else 0
                    excerpt = "\n".join(lines[max(0, idx-3):idx+14]).strip()[:4000]
                    with st.expander(f"{doc} · página {page}", expanded=True):
                        st.caption(f"{jur} · relevancia textual: {score}")
                        st.text(excerpt or "(La página no contiene texto extraíble.)")
                    report.extend([f"{doc} · página {page}", excerpt, ""])
                st.download_button("Exportar resultados (.txt)", "\n".join(report), "resultados_normaarq.txt")
    st.divider()
    st.caption("La búsqueda es textual: no interpreta la normativa ni determina por sí sola la vigencia de los artículos.")

elif section == "Biblioteca documental":
    st.subheader("Biblioteca normativa")
    st.write("Cargá PDF con texto seleccionable. Los PDF escaneados necesitarán OCR, que todavía no está incluido.")
    jurisdiction = st.selectbox("Jurisdicción del documento", ["CABA", "Provincia de Buenos Aires", "Otra"])
    uploads = st.file_uploader("Seleccionar documentos PDF", type=["pdf"], accept_multiple_files=True)
    if st.button("Procesar e indexar PDF", type="primary"):
        if not uploads:
            st.warning("Seleccioná al menos un PDF.")
        else:
            for file in uploads:
                doc = file.name
                try:
                    reader = PdfReader(io.BytesIO(file.getvalue()))
                    extracted = []
                    for number, page in enumerate(reader.pages, start=1):
                        content = page.extract_text(extraction_mode="layout") or ""
                        if content.strip():
                            extracted.append((doc, jurisdiction, number, content))
                    if not extracted:
                        st.warning(f"{doc}: no se pudo extraer texto; posiblemente sea un escaneo.")
                        continue
                    with connect() as c:
                        c.execute("DELETE FROM pages WHERE doc=?", (doc,))
                        c.executemany("INSERT INTO pages VALUES (?,?,?,?)", extracted)
                    st.success(f"{doc}: {len(extracted)} páginas indexadas.")
                except Exception as exc:
                    st.error(f"No se pudo procesar {doc}: {exc}")
    with connect() as c:
        docs = c.execute("SELECT doc, jurisdiction, COUNT(*) FROM pages GROUP BY doc,jurisdiction ORDER BY doc").fetchall()
    if docs:
        st.markdown("**Documentos disponibles**")
        for doc, jur, pages in docs:
            st.write(f"📄 **{doc}** — {jur} — {pages} páginas")
            if st.button("Eliminar documento", key=f"delete_{doc}_{jur}"):
                with connect() as c:
                    c.execute("DELETE FROM pages WHERE doc=? AND jurisdiction=?", (doc, jur))
                st.rerun()
    else:
        st.info("Todavía no hay documentos cargados.")

elif section == "Ficha de proyecto":
    st.subheader("Ficha preliminar de proyecto")
    st.warning("Esta ficha organiza datos ingresados manualmente. No calcula edificabilidad ni acredita cumplimiento normativo.")
    with st.form("project"):
        address = st.text_input("Dirección o identificación parcelaria")
        jurisdiction = st.selectbox("Jurisdicción", ["CABA", "Provincia de Buenos Aires", "Otra"])
        district = st.text_input("Distrito / unidad de edificabilidad")
        front = st.number_input("Frente (m)", min_value=0.0, step=0.1)
        depth = st.number_input("Fondo (m)", min_value=0.0, step=0.1)
        area = st.number_input("Superficie parcelaria según documentación (m²)", min_value=0.0, step=1.0)
        notes = st.text_area("Observaciones, afectaciones y cuestiones a verificar")
        submitted = st.form_submit_button("Generar ficha")
    if submitted:
        report = (f"FICHA PRELIMINAR — NORMAARQ\nDirección/parcela: {address}\nJurisdicción: {jurisdiction}\n"
                  f"Distrito: {district}\nFrente: {front:.2f} m\nFondo: {depth:.2f} m\n"
                  f"Superficie declarada: {area:.2f} m²\nProducto frente × fondo: {front*depth:.2f} m²\n"
                  f"Observaciones: {notes}\n")
        st.text(report)
        st.download_button("Descargar ficha (.txt)", report, "ficha_proyecto.txt")

else:
    st.subheader("Alcance y limitaciones")
    st.markdown("""
- Aplicación web de consulta documental.
- Carga y extracción de texto de PDF.
- Búsqueda por coincidencia de términos y referencias de página.
- Ficha básica de proyecto y exportación de resultados.
- No incluye todavía interpretación mediante IA, OCR, cálculo de indicadores urbanísticos, georreferenciación ni control automático de vigencia.
- No debe utilizarse como dictamen profesional ni reemplaza la consulta de fuentes oficiales.
    """)
    st.info("Para una versión de uso profesional habrá que incorporar almacenamiento persistente, control de versiones normativas y un motor de cálculo validado.")
