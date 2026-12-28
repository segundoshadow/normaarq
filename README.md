# NormaArq

Aplicación web de apoyo para consultar y organizar normativa urbanística y edilicia. La primera cobertura documental es CABA y Provincia de Buenos Aires.

## Uso de la aplicación

La aplicación organiza el trabajo en tres secciones:

- **Espacio de trabajo:** permite consultar en lenguaje natural sin crear una obra. Si se selecciona una obra, reúne sus datos, ubicación, consultas con contexto y cálculos preliminares.
- **Biblioteca normativa:** permite explorar los documentos incorporados y consultar sus datos de procedencia. La incorporación y edición de documentos requiere acceso administrativo.
- **Fuentes y criterios:** reúne los portales oficiales, las reglas de trazabilidad y las limitaciones de la plataforma.

**Mis obras** está diseñada inicialmente para un único arquitecto. Las obras, ubicaciones y conversaciones se guardan en una tabla privada de Supabase y se recuperan entre sesiones; no requiere cuentas de usuario. Al crear una obra, la dirección es el dato territorial requerido. En CABA se consulta USIG para normalizar y geocodificar la dirección e intentar recuperar el SMP; en Provincia de Buenos Aires se obtiene únicamente una ubicación aproximada mediante Nominatim. Una coordenada o un SMP no equivalen a una ficha catastral completa: superficie, medidas, geometría, zonificación, edificabilidad, usos y afectaciones solo se incorporan cuando una fuente oficial los devuelve y se conserva su procedencia. El mapa usa OpenStreetMap. Para CABA se enlaza Ciudad 3D como fuente oficial complementaria. La migración `008_single_architect_workspace.sql` crea la tabla de persistencia.

Cuando la biblioteca local no aporta coincidencias, el asistente intenta recuperar documentos de portales oficiales de CABA y Provincia de Buenos Aires. La localización web no certifica por sí sola la vigencia ni la exhaustividad normativa.

## Despliegue

La aplicación está preparada para Streamlit Community Cloud. Configurar el despliegue desde el repositorio y la rama que se quiera publicar, utilizando `app.py` como archivo principal.

En Streamlit → Settings → Secrets, configurar:

```toml
[supabase]
url = "https://TU-PROYECTO.supabase.co"
secret_key = "TU_CLAVE_SECRETA_DE_BACKEND"

[security]
admin_password = "UNA_CONTRASEÑA_LARGA_Y_UNICA"

[llm]
api_key = "TU_CLAVE_DE_GEMINI"
model = "gemini-3.5-flash-lite"
```

No guardar credenciales en el repositorio ni compartirlas con usuarios de prueba. La clave de backend de Supabase tiene privilegios elevados y debe permanecer exclusivamente en Secrets.

## Base de datos

- Para una instalación nueva, ejecutar `supabase/schema.sql`.
- Para una instalación existente, aplicar las migraciones en orden: `002` a `008`.
- La migración 007 habilita coincidencia exacta por número de artículo, incluidos sufijos como «bis».
- Los documentos, páginas, artículos, relaciones y versiones se almacenan en Supabase; los PDF originales se guardan en un bucket privado.

## Identificación parcelaria y fuentes geográficas

- USIG Geocoder CABA: https://ws.usig.buenosaires.gob.ar/geocoder/2.2
- USIG REST: https://ws.usig.buenosaires.gob.ar/rest
- Catastro CABA: https://datosabiertos-apis.buenosaires.gob.ar/BA_Root/Documentacion?schema_name=catastro (el portal informa suspensión de APIs de datos catastrales).
- Ciudad 3D: https://ciudad3d.buenosaires.gob.ar/
- Frontend abierto de Ciudad 3D (referencia de endpoints EPOK): https://github.com/gcba/Ciudad-3D
- Geocodificación aproximada PBA: https://nominatim.org/

## Alcance y límites

La identificación parcelaria automática está en desarrollo y tiene cobertura inicial desigual: CABA dispone de servicios USIG documentados para geocodificación y búsqueda de SMP; la API pública de Catastro figura suspendida en el portal BA Data, por lo que no se presupone acceso a superficie o geometría catastral. NormaArq consulta los endpoints de parcela, geometría, edificabilidad, usos y afectaciones que consume el frontend de código abierto de Ciudad 3D. La configuración pública consultada apunta a epok-qa.gcba.gob.ar (ambiente QA), no acredita disponibilidad ni estabilidad de producción; por eso cada respuesta se conserva con su procedencia y requiere validación antes de usarla como dato profesional. En Provincia de Buenos Aires no existe aquí una integración parcelaria provincial/municipal unificada: la geocodificación aproximada no recupera datos catastrales ni normativa municipal. NormaArq no debe presentar datos inferidos como oficiales, no certifica vigencia, no reconstruye por sí sola toda la cadena de modificatorias y no emite dictámenes jurídicos.

Los artículos extraídos automáticamente deben contrastarse con su fuente oficial. El análisis de proyecto es aritmético: no calcula FOS/FOT normativos, edificabilidad ni factibilidad urbanística. No hay OCR para PDF escaneados.

Antes de utilizar el sistema como archivo profesional crítico, probar periódicamente la generación y restauración de respaldos, revisar permisos y mantener copias externas de los documentos originales.

## Desarrollo y pruebas

Las pruebas unitarias están en `tests/` y se ejecutan con:

```bash
python -m unittest discover -s tests -v
```

La rama de trabajo actual es `redisenio-v1`. Mantener los cambios en esa rama hasta completar la validación del MVP; no integrar a `main` sin una decisión expresa.
