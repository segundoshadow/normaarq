# Consulta normativa en línea

## Qué hace esta primera versión

La sección **Consulta normativa en línea** realiza una búsqueda nueva cada vez que el usuario pulsa el botón. Busca resultados restringidos a dominios oficiales seleccionados para CABA y Provincia de Buenos Aires, intenta recuperar la página o PDF y muestra el texto extraído junto con el enlace de origen y la hora de recuperación.

Dominios iniciales:
- CABA: `buenosaires.gob.ar`, `boletinoficial.buenosaires.gob.ar`, `static.buenosaires.gob.ar`.
- Provincia de Buenos Aires: `normas.gba.gob.ar`, `boletinoficial.gba.gob.ar`, `gba.gob.ar`.

La localización utiliza dos proveedores públicos en secuencia: Bing RSS y DuckDuckGo HTML. No requiere clave de API. Cada proveedor registra su resultado o el tipo de fallo detectado; la interfaz muestra este diagnóstico cuando no encuentra enlaces y distingue un fallo técnico general de una búsqueda completada sin coincidencias. Un resultado vacío no se presenta como prueba de inexistencia de una norma. Los dominios permitidos se validan antes de recuperar y mostrar el contenido, y también se vuelve a validar el dominio después de cualquier redirección.

## Qué NO hace todavía

- No garantiza que encuentre todas las normas aplicables.
- No confirma automáticamente vigencia, derogaciones ni la cadena completa de modificatorias.
- No reemplaza el control del Boletín Oficial ni la lectura del texto consolidado.
- No genera todavía una respuesta interpretativa mediante un modelo de IA: muestra resultados, enlaces y texto recuperado.
- No cubre todavía ordenanzas y códigos de cada municipio bonaerense.
- No hace OCR de documentos escaneados.
- No guarda automáticamente las copias recuperadas como versiones históricas.

## Criterio profesional

La interfaz advierte que el contenido recuperado es evidencia documental y no certificación de vigencia. Antes de usar una disposición en un proyecto se deben comprobar jurisdicción, fecha, texto ordenado, modificatorias, derogaciones, anexos, reglamentación y normativa municipal complementaria.

## Próximas mejoras recomendadas

1. Incorporar conectores directos para APIs y catálogos oficiales cuando existan, reduciendo la dependencia del buscador general.
2. Resolver la cadena de modificatorias y registrar el texto consolidado y su fecha de corte.
3. Integrar un modelo de IA para redactar respuestas únicamente a partir de fragmentos recuperados, con citas y referencias verificables.
4. Guardar consultas, fuentes, fechas y versiones en Supabase para trazabilidad e historial.
5. Añadir cobertura por municipio, comenzando por los partidos que se prioricen.
6. Ampliar las pruebas automáticas con conectividad controlada, extracción de PDF y detección de cambios en las páginas oficiales.

## Pruebas automatizadas

El repositorio incluye pruebas unitarias para validación de dominios, redirecciones de DuckDuckGo, parseo de Bing RSS y DuckDuckGo HTML, y clasificación entre fallo del proveedor y ausencia de coincidencias. GitHub Actions compila los módulos y ejecuta la suite en cada push a las ramas principales de trabajo y en los pull requests.
