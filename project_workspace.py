"""Espacio de trabajo persistente por obra para un único arquitecto."""
from __future__ import annotations

import folium
import requests
import streamlit as st
import time
from uuid import uuid4
from storage import load_single_architect_workspace, save_single_architect_workspace
from parcel_data import locate_project
from streamlit_folium import st_folium

DEFAULT_CENTER = (-34.6037, -58.3816)
_LAST_GEOCODE_REQUEST = 0.0


@st.cache_data(ttl=86400, show_spinner=False)
def geocode_address(address: str, jurisdiction: str):
    """Geocodifica bajo demanda y cachea el resultado."""
    address = (address or "").strip()
    if len(address) < 4:
        return None
    area = "Ciudad Autónoma de Buenos Aires" if jurisdiction == "CABA" else "Provincia de Buenos Aires"
    global _LAST_GEOCODE_REQUEST
    wait = 1.1 - (time.monotonic() - _LAST_GEOCODE_REQUEST)
    if wait > 0:
        time.sleep(wait)
    _LAST_GEOCODE_REQUEST = time.monotonic()
    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": f"{address}, {area}, Argentina", "format": "jsonv2", "limit": 1},
        headers={
            "User-Agent": "NormaArq/0.1 (https://github.com/segundoshadow/normaarq)",
            "Accept-Language": "es",
        },
        timeout=12,
    )
    response.raise_for_status()
    results = response.json()
    if not results:
        return None
    return {"lat": float(results[0]["lat"]), "lon": float(results[0]["lon"]),
            "label": results[0].get("display_name", address)}


def _init_state():
    if "normaarq_projects" not in st.session_state:
        try:
            workspace = load_single_architect_workspace()
            st.session_state.normaarq_projects = workspace["projects"]
            st.session_state.normaarq_active_project = workspace.get("active_project")
            st.session_state.normaarq_workspace_error = None
        except Exception as exc:
            st.session_state.normaarq_projects = []
            st.session_state.normaarq_active_project = None
            st.session_state.normaarq_workspace_error = f"{type(exc).__name__}: {exc}"


def _save_state():
    save_single_architect_workspace(
        st.session_state.normaarq_projects,
        st.session_state.normaarq_active_project,
    )


def invalidate_parcel_data(project, message="La ubicación cambió. Actualizá la identificación parcelaria antes de consultar datos del lote."):
    """Evita reutilizar un SMP o atributos catastrales de una ubicación anterior."""
    project["parcel"] = {"status": "pending", "message": message}
    project.pop("address_normalized", None)


def render_project_workspace(consult, api_key, model):
    _init_state()
    st.markdown('<div class="kicker">ESPACIO DE TRABAJO</div><h1 class="page-title">Mis obras</h1><p class="page-intro">Seleccioná o creá una obra para reunir sus datos, ubicación y consultas.</p>', unsafe_allow_html=True)
    if st.session_state.get("normaarq_workspace_error"):
        st.error("No se pudo cargar el espacio de trabajo guardado. Revisá que esté aplicada la migración 008.")
        st.caption(st.session_state.normaarq_workspace_error)
        st.info("Por seguridad, no habilitamos la edición hasta poder guardar los cambios.")
        return
    st.caption("Tus obras y conversaciones se guardan automáticamente.")

    with st.expander("＋ Crear una obra", expanded=not bool(st.session_state.normaarq_projects)):
        with st.form("new_project_form", clear_on_submit=True):
            name = st.text_input("Nombre de la obra", placeholder="Ej.: Edificio Villa Ortúzar")
            jurisdiction = st.selectbox("Jurisdicción", ["CABA", "Provincia de Buenos Aires"])
            address = st.text_input("Dirección o referencia", placeholder="Calle, altura, localidad")
            create = st.form_submit_button("Crear obra", type="primary")
        if create:
            if not address.strip():
                st.warning("Ingresá la dirección del terreno para identificar la parcela.")
            else:
                project = {
                    "id": str(uuid4()),
                    "name": name.strip() or address.strip(), "jurisdiction": jurisdiction,
                    "address": address.strip(), "width": None, "depth": None, "parcel": {"status": "pending"},
                    "lat": None, "lon": None, "chat": [],
                }
                if address.strip():
                    try:
                        parcel = locate_project(address.strip(), jurisdiction)
                        project["parcel"] = parcel
                        project["lat"], project["lon"] = parcel.get("lat"), parcel.get("lon")
                        project["address_normalized"] = parcel.get("address_normalized")
                    except Exception as exc:
                        project["parcel"] = {"status": "error", "message": f"Servicio geográfico no disponible ({type(exc).__name__})."}
                st.session_state.normaarq_projects.append(project)
                st.session_state.normaarq_active_project = project["id"]
                st.session_state.normaarq_project_selector = project["id"]
                try:
                    _save_state()
                except Exception as exc:
                    st.error(f"No se pudo guardar la obra: {type(exc).__name__}")
                st.rerun()

    projects = st.session_state.normaarq_projects
    if not projects:
        st.info("Todavía no hay obras. Creá una para guardar allí las consultas y la ubicación del terreno.")
        return

    ids = [p["id"] for p in projects]
    if st.session_state.pop("normaarq_reset_selector", False):
        st.session_state.pop("normaarq_project_selector", None)
    active_id = st.selectbox(
        "Obra activa", ids,
        index=ids.index(st.session_state.normaarq_active_project)
        if st.session_state.normaarq_active_project in ids else 0,
        format_func=lambda value: next(p["name"] for p in projects if p["id"] == value),
        key="normaarq_project_selector",
    )
    if st.session_state.normaarq_active_project != active_id:
        st.session_state.normaarq_active_project = active_id
        try:
            _save_state()
        except Exception as exc:
            st.error(f"No se pudo guardar la obra activa: {type(exc).__name__}")
    project = next(p for p in projects if p["id"] == active_id)

    st.markdown("### " + project["name"])
    details = [project["jurisdiction"]]
    if project.get("address"):
        details.append(project["address"])
    if project.get("width") and project.get("depth"):
        details.append(f'{project["width"]:g} × {project["depth"]:g} m')
    st.caption(" · ".join(details))

    left, right = st.columns([1, 1])
    with left:
        st.markdown("**Ubicación del terreno**")
        st.caption("Buscá la dirección o acercate al mapa y hacé clic para ajustar el punto. Mapa base: OpenStreetMap.")
        center = (project.get("lat"), project.get("lon")) if project.get("lat") is not None else DEFAULT_CENTER
        zoom = 17 if project.get("lat") is not None else 12
        map_obj = folium.Map(location=center, zoom_start=zoom, control_scale=True)
        if project.get("lat") is not None:
            folium.Marker([project["lat"], project["lon"]], tooltip=project["name"]).add_to(map_obj)
        map_result = st_folium(map_obj, height=350, width=None, key=f'map_{project["id"]}', returned_objects=["last_clicked"])
        clicked = map_result.get("last_clicked") if map_result else None
        previous_click = project.get("_last_map_click")
        if clicked and (
            previous_click is None
            or clicked["lat"] != previous_click[0]
            or clicked["lng"] != previous_click[1]
        ):
            project["lat"], project["lon"] = clicked["lat"], clicked["lng"]
            project["_last_map_click"] = [clicked["lat"], clicked["lng"]]
            invalidate_parcel_data(
                project,
                "El punto se ajustó manualmente. Volvé a identificar la parcela para evitar usar datos catastrales de la ubicación anterior.",
            )
            try:
                _save_state()
            except Exception as exc:
                st.error(f"No se pudo guardar la ubicación: {type(exc).__name__}")
            st.success(f'Ubicación guardada: {project["lat"]:.6f}, {project["lon"]:.6f}')
        elif project.get("lat") is not None:
            st.caption(f'Coordenadas guardadas: {project["lat"]:.6f}, {project["lon"]:.6f}')
        else:
            st.caption("Todavía no se marcó una ubicación.")
    with right:
        st.markdown("**Datos de la obra**")
        new_address = st.text_input("Dirección / referencia", value=project.get("address", ""), key=f'addr_{project["id"]}')
        if new_address != project.get("address"):
            project["address"] = new_address
            project["lat"], project["lon"] = None, None
            # Keep the last map event marker so Streamlit cannot replay a stale click.
            invalidate_parcel_data(project)
            _save_state()
        if st.button("Actualizar identificación parcelaria", key=f'geocode_{project["id"]}'):
            try:
                with st.spinner("Consultando servicios geográficos..."):
                    parcel = locate_project(new_address, project["jurisdiction"])
                project["parcel"] = parcel
                project["lat"], project["lon"] = parcel.get("lat"), parcel.get("lon")
                project["address_normalized"] = parcel.get("address_normalized")
                _save_state()
                st.rerun()
            except Exception as exc:
                st.error(f"No se pudo identificar la parcela: {type(exc).__name__}")
        parcel = project.get("parcel") or {}
        if parcel.get("status") == "located":
            st.success("Dirección normalizada e identificador catastral recuperado.")
        elif parcel.get("status") in ("located_without_parcel_id", "geocoded_approximate"):
            st.warning("Ubicación encontrada; parcela y geometría catastral aún no verificadas.")
        elif parcel.get("message"):
            st.info(parcel["message"])
        if parcel.get("smp"):
            st.write("**SMP:** " + str(parcel["smp"]))
        if parcel.get("source"):
            st.caption("Fuente: " + parcel["source"])
        urbanism = parcel.get("urbanism") or {}
        records = urbanism.get("records") or {}
        if records:
            with st.expander("Datos parcelarios y urbanísticos recuperados de Ciudad 3D"):
                st.caption("Respuestas originales del endpoint EPOK configurado por Ciudad 3D (ambiente QA). Cada sección puede estar incompleta y requiere validación.")
                st.caption("Estado de consulta: " + str(urbanism.get("status", "sin estado")))
                for section, payload in records.items():
                    st.markdown("**" + section.replace("_", " ").title() + "**")
                    st.json(payload)
                errors = urbanism.get("errors") or {}
                if errors:
                    st.warning("Servicios sin respuesta válida en esta consulta:")
                    for section, error in errors.items():
                        st.write(f"- {section}: {error}")
                for source_url in urbanism.get("source_urls", []):
                    st.markdown("[Consultar respuesta EPOK (ambiente QA)](" + source_url + ")")
        elif parcel.get("smp"):
            st.info("Se identificó un SMP, pero Ciudad 3D no devolvió datos parcelarios en esta consulta.")

        if project.get("lat") is not None:
            st.link_button("Ver ubicación en OpenStreetMap", f'https://www.openstreetmap.org/?mlat={project["lat"]}&mlon={project["lon"]}#map=18/{project["lat"]}/{project["lon"]}')
        if project["jurisdiction"] == "CABA":
            st.link_button("Consultar esta parcela en Ciudad 3D", "https://ciudad3d.buenosaires.gob.ar/")
        if st.button("Eliminar esta obra", key=f'del_{project["id"]}'):
            st.session_state.normaarq_projects = [p for p in projects if p["id"] != active_id]
            st.session_state.normaarq_active_project = None
            st.session_state.normaarq_reset_selector = True
            try:
                _save_state()
            except Exception as exc:
                st.error(f"No se pudo eliminar la obra: {type(exc).__name__}")
            st.rerun()

    with st.expander("Análisis preliminar del proyecto"):
        st.caption("Solo se calcula con superficie catastral recuperada de una fuente oficial.")
        area = float((project.get("parcel") or {}).get("area_m2") or 0)
        st.metric("Superficie catastral verificada", f"{area:.2f} m²" if area else "Sin datos suficientes")
        with st.form(f'analysis_{project["id"]}'):
            footprint = st.number_input("Superficie cubierta en planta baja (m²)", min_value=0.0)
            total = st.number_input("Superficie total proyectada (m²)", min_value=0.0)
            submitted = st.form_submit_button("Calcular")
        if submitted:
            if area:
                st.write(f"Ocupación estimada de planta baja: {footprint / area * 100:.1f}%")
                st.write(f"Relación superficie total / parcela: {total / area:.3f}")
                st.caption("Indicadores aritméticos preliminares; no representan FOS, FOT ni edificabilidad normativa.")
            else:
                st.warning("No hay una superficie parcelaria oficial disponible para calcular estos indicadores. Consultá la parcela en la fuente catastral.")
    st.divider()
    st.markdown("### Consultar sobre esta obra")
    st.caption("NormaArq incorpora automáticamente la dirección, la ubicación y los datos parcelarios que hayan podido verificarse.")
    for message in project["chat"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("sources"):
                with st.expander("Fuentes normativas"):
                    for i, source in enumerate(message["sources"], 1):
                        if source.get("source_kind") == "online":
                            label = source.get("article_title") or "Fuente oficial en línea"
                        else:
                            label = f'{source.get("norm_type") or "Norma"} {source.get("norm_number") or source.get("filename") or ""} · Art. {source.get("article_number") or "s/n"}'
                        st.write(f'[{i}] {label}')
                        url = source.get("source_url") or source.get("official_source_url")
                        if url:
                            st.markdown(f'[Abrir fuente oficial]({url})')
    question = st.chat_input("Ej.: ¿Qué altura puedo construir acá?", key=f'project_chat_{project["id"]}', disabled=not bool(api_key))
    if question:
        history = [{"role": m["role"], "content": m["content"]} for m in project["chat"]]
        parcel_context = project.get("parcel") or {}
        context = (
            f'Contexto de la obra: {project["name"]}. Jurisdicción: {project["jurisdiction"]}. '
            f'Dirección: {project.get("address_normalized") or project.get("address") or "no informada"}. '
            f'Coordenadas de referencia: {project.get("lat")}, {project.get("lon")}. '
        )
        project["chat"].append({"role": "user", "content": question})
        try:
            with st.spinner("Revisando la normativa para esta obra..."):
                result = consult(context + "Consulta del arquitecto: " + question, history, api_key, __import__("storage").search_articles, model, parcel_context=parcel_context)
            project["chat"].append({"role": "assistant", "content": result["answer"], "sources": result["sources"]})
            _save_state()
        except Exception as exc:
            if project["chat"] and project["chat"][-1]["role"] == "assistant":
                project["chat"].pop()
            if project["chat"] and project["chat"][-1]["role"] == "user":
                project["chat"].pop()
            st.error(f"No se pudo completar o guardar la consulta: {type(exc).__name__}")
        st.rerun()
