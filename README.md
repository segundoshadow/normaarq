# NormaArq — despliegue web gratuito

## Publicar en Streamlit Community Cloud

1. Crear una cuenta gratuita en GitHub: https://github.com
2. Crear un repositorio nuevo, preferentemente público, llamado `normaarq`.
3. Subir al repositorio `app.py`, `requirements.txt` y la carpeta `.streamlit`.
4. Entrar en https://share.streamlit.io e iniciar sesión con GitHub.
5. Autorizar Streamlit para acceder al repositorio.
6. Elegir **Create app** y seleccionar el repositorio `normaarq`, rama `main` y archivo `app.py`.
7. Pulsar **Deploy**.

La dirección se asigna al publicar, por ejemplo `https://usuario-normaarq.streamlit.app`.

## Archivos
- `app.py`: aplicación.
- `requirements.txt`: dependencias.
- `.streamlit/config.toml`: configuración visual.

## Importante
Esta versión es un prototipo. El almacenamiento local del servidor gratuito puede ser efímero: no usarlo como archivo maestro ni cargar documentación confidencial. Guardar siempre los PDF originales en un lugar propio. Para una versión profesional habrá que conectar almacenamiento persistente y autenticación.

La búsqueda actual es textual y no ofrece interpretación jurídica ni cálculo normativo automático.
