# NormaArq

Aplicación web de apoyo para consultar y organizar normativa urbanística y edilicia. La primera cobertura documental es CABA y Provincia de Buenos Aires.

## Uso de la aplicación

La pantalla de inicio permite acceder a:

- **Consulta documental:** búsqueda por conceptos en páginas indexadas y por identificador en artículos registrados.
- **Asistente normativo:** interpreta consultas en lenguaje natural, busca primero artículos incorporados y, si no alcanza la biblioteca, localiza documentos en portales oficiales. Las respuestas distinguen evidencia disponible de información no verificada.\n- **Consulta normativa en línea:** localización de documentos y páginas en portales oficiales.
- **Fuentes oficiales:** directorio de organismos y repositorios públicos.
- **Mis obras:** espacio de trabajo por proyecto con ubicación en mapa OpenStreetMap, datos del terreno y consultas normativas con contexto.
- **Análisis de proyecto:** cálculos aritméticos preliminares sobre superficies y parcela.

**Mis obras** está diseñada inicialmente para un único arquitecto. Las obras, ubicaciones y conversaciones se guardan en una tabla privada de Supabase y se recuperan entre sesiones; no requiere cuentas de usuario. El mapa usa OpenStreetMap y permite ubicar una dirección con geocodificación gratuita bajo demanda. Para CABA incluye un acceso a Ciudad 3D como consulta oficial complementaria. La migración `008_single_architect_workspace.sql` crea la tabla de persistencia.

Cuando la biblioteca local no aporta coincidencias, el asistente intenta recuperar documentos de portales oficiales de CABA y Provincia de Buenos Aires. La localización web no certifica por sí sola la vigencia ni la exhaustividad normativa.\n\nLa sección **Biblioteca** es de administración y requiere contraseña. No debe compartirse el acceso administrativo con usuarios de prueba.

## Despliegue

La aplicación está preparada para Streamlit Community Cloud. Configurar el despliegue desde el repositorio y la rama que se quiera publicar, utilizando `app.py` como archivo principal.

En Streamlit → Settings → Secrets, configurar:

```toml
[supabase]
url = "https://TU-PROYECTO.supabase.co"
secret_key = "TU_CLAVE_SECRETA_DE_BACKEND"

[security]
admin_password = "UNA_CONTRASEÑA_LARGA_Y_UNICA"
```

No guardar credenciales en el repositorio ni compartirlas con usuarios de prueba. La clave de backend de Supabase tiene privilegios elevados y debe permanecer exclusivamente en Secrets.

## Base de datos

- Para una instalación nueva, ejecutar `supabase/schema.sql`.
- Para una instalación existente, aplicar las migraciones en orden: `002` a `008`.
- La migración 007 habilita coincidencia exacta por número de artículo, incluidos sufijos como «bis».
- Los documentos, páginas, artículos, relaciones y versiones se almacenan en Supabase; los PDF originales se guardan en un bucket privado.

## Alcance y límites

NormaArq facilita la localización y trazabilidad documental. No determina automáticamente la norma aplicable, no certifica vigencia, no reconstruye por sí sola toda la cadena de modificatorias y no emite dictámenes jurídicos.

Los artículos extraídos automáticamente deben contrastarse con su fuente oficial. El análisis de proyecto es aritmético: no calcula FOS/FOT normativos, edificabilidad ni factibilidad urbanística. No hay OCR para PDF escaneados.

Antes de utilizar el sistema como archivo profesional crítico, probar periódicamente la generación y restauración de respaldos, revisar permisos y mantener copias externas de los documentos originales.

## Desarrollo y pruebas

Las pruebas unitarias están en `tests/` y se ejecutan con:

```bash
python -m unittest discover -s tests -v
```

La rama de trabajo actual es `redisenio-v1`. Mantener los cambios en esa rama hasta completar la validación del MVP; no integrar a `main` sin una decisión expresa.
