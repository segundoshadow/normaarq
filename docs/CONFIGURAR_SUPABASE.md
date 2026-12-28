# Configurar almacenamiento persistente para NormaArq

Esta guía corresponde a la rama de prueba `redisenio-v1`. La integración de PostgreSQL y Storage ya está implementada en el código; estos pasos configuran el proyecto externo y verifican el funcionamiento.

## 1. Crear el proyecto

1. Abrir https://supabase.com/ y crear una cuenta.
2. Crear un proyecto llamado `normaarq`, elegir una región cercana (por ejemplo São Paulo si está disponible) y una contraseña robusta para la base.
3. Esperar a que termine la creación.
4. En Project Settings → API Keys (o API), copiar el Project URL y una clave secreta de backend (`sb_secret_...` o la clave heredada `service_role`). Nunca usar la clave publishable/anon como secreto de backend ni publicar la clave secreta.

El plan Free tiene cuotas, puede pausar proyectos por inactividad y no ofrece las mismas opciones de backup que los planes pagos. Consultar los límites vigentes antes de usarlo como archivo profesional crítico.

## 2. Crear tablas, permisos y bucket privado

1. En Supabase abrir SQL Editor → New query.
2. Copiar y ejecutar el contenido completo de `supabase/schema.sql` de esta rama.
3. Verificar en Table Editor que existan `documents` y `document_pages`.
4. Verificar en Storage que exista `normaarq-pdfs` y comprobar que `public = false` con:

   ```sql
   select id, name, public from storage.buckets where id = 'normaarq-pdfs';
   ```

El esquema habilita RLS y revoca permisos de `anon` y `authenticated` sobre las tablas de NormaArq. También concede al rol `service_role` los permisos de backend necesarios para las tablas y el Storage. No crear políticas públicas para este bucket.

## 3. Guardar credenciales en Streamlit Cloud

1. Abrir el panel de la app en https://share.streamlit.io/.
2. Abrir el menú de la aplicación → Settings → Secrets.
3. Pegar los valores con esta estructura (reemplazar los ejemplos):

   ```toml
   [supabase]
   url = "https://TU-PROYECTO.supabase.co"
   secret_key = "TU_CLAVE_SECRETA_DE_BACKEND"

   [security]
   admin_password = "UNA_CONTRASEÑA_LARGA_Y_UNICA"
   ```

4. Guardar y reiniciar la aplicación.

La URL debe ser la raíz del proyecto, sin rutas como `/rest/v1` ni `/storage/v1`. El código normaliza el sufijo `/rest/v1`, pero se recomienda guardar la URL raíz.

No pegar las credenciales en el chat, Issues, archivos del repositorio ni capturas. La clave secreta concede acceso elevado a la base y al almacenamiento. Si se expone, rotarla desde Supabase.

## 4. Actualizar un proyecto Supabase ya configurado

Si el proyecto ya tiene las tablas y documentos de una versión anterior, ejecutar una sola vez el archivo `supabase/migrations/002_full_text_search.sql` en SQL Editor. Esta migración crea un índice GIN de texto completo en español y la función RPC `search_document_pages`. No borra ni modifica el contenido de los documentos; PostgreSQL calcula el índice para las páginas existentes y lo mantiene al insertar nuevas páginas.

En una instalación nueva, el esquema completo `supabase/schema.sql` ya incluye esta capacidad.

## 5. Ampliar el catálogo normativo (migración 003)

La migración `supabase/migrations/003_normative_catalog.sql` agrega campos para año, autoridad emisora, referencia de publicación, período de vigencia, fecha de verificación y URL de evidencia. También crea `document_relations` para registrar vínculos entre normas (modifica, deroga, reglamenta, texto ordenado, complementa y relacionadas).

Para actualizar el proyecto existente:
1. Abrir Supabase → SQL Editor → New query.
2. Copiar y ejecutar el archivo completo `supabase/migrations/003_normative_catalog.sql` de esta rama.
3. La migración es aditiva y no elimina ni reescribe documentos existentes. Los campos nuevos quedan vacíos hasta que se cataloguen.

En instalaciones nuevas, `supabase/schema.sql` ya incluye estas estructuras.

## 6. Pruebas de aceptación

La rama `redisenio-v1` fue probada manualmente en Streamlit con:
- Inicio de sesión administrativo.
- Consulta de biblioteca inicialmente vacía.
- Carga de un PDF de prueba y extracción de 2 páginas.
- Persistencia del documento y sus páginas después de reiniciar la app.
- Búsqueda del texto incorporado (búsqueda textual inicial).
- La nueva búsqueda de texto completo en español requiere probarse desde la app después de aplicar la migración 002: buscar una frase distintiva del PDF, comprobar jurisdicción, documento y página, y confirmar que una consulta sin coincidencias no produce error.
- Eliminación del registro y del archivo asociado.

Estas pruebas validan el circuito básico de persistencia, no constituyen todavía una auditoría de seguridad ni un sistema de backup. Antes de incorporar un corpus normativo definitivo, implementar y probar una política de copias de seguridad y recuperación.

## 7. Criterios de seguridad y alcance

- Los PDF se guardan en un bucket privado.
- Las credenciales de backend permanecen exclusivamente en Streamlit Secrets.
- No habilitar acceso público a las tablas ni al bucket.
- Los estados de vigencia son datos declarados al catalogar; la aplicación todavía no reconstruye automáticamente la cadena de modificatorias ni certifica vigencia.
- La búsqueda documental usa texto completo en español de PostgreSQL, ordena coincidencias y devuelve documento, página y fuente oficial catalogada. Todavía no interpreta jurídicamente los documentos ni utiliza IA para fundamentar respuestas.

## Fuentes oficiales

- Streamlit: https://docs.streamlit.io/develop/tutorials/databases/supabase
- Supabase API keys: https://supabase.com/docs/guides/getting-started/api-keys
- Supabase Storage access control: https://supabase.com/docs/guides/storage/security/access-control
- Supabase pricing: https://supabase.com/pricing


## Relaciones entre normas

En la Biblioteca normativa, la sección **Relaciones entre normas** permite vincular dos documentos y clasificar el vínculo (modifica, deroga, reglamenta, texto ordenado, complementa o relacionada). Se puede guardar fecha, URL de evidencia y observaciones. Las relaciones no se infieren: deben respaldarse con una fuente documental. La eliminación de una relación no elimina ninguno de los documentos vinculados.


## Respaldo descargable de la biblioteca

La sección Biblioteca normativa incluye **Preparar respaldo completo**. El ZIP contiene `manifest.json`, `documents.json`, `document_pages.json`, `document_relations.json` y los PDFs originales en `pdfs/`. No incluye secretos ni credenciales. Descargá y conservá el archivo en un lugar externo y seguro. El respaldo es una exportación lógica para conservación y migración; no reemplaza un backup físico de PostgreSQL ni una prueba de restauración. Antes de uso productivo, mantener además copias independientes y verificar periódicamente que los ZIP puedan abrirse.


## 8. Historial de versiones normativas (migración 004)

La migración `supabase/migrations/004_normative_versions.sql` crea dos estructuras:
- `normative_families`: identifica una norma como unidad lógica por jurisdicción, municipio, tipo, número y año.
- `normative_versions`: asocia documentos PDF existentes a esa familia y clasifica cada pieza como original, modificatoria, texto ordenado, texto consolidado, reglamentación o anexo.

Para actualizar el proyecto existente, ejecutar una sola vez el archivo completo de migración 004 en Supabase → SQL Editor. Es aditiva y no modifica los documentos ya cargados. El historial se administra desde Biblioteca → Familias normativas e historial de versiones.

Las fechas de vigencia, fechas de corte y estados de verificación son campos explícitos y requieren respaldo documental. La aplicación no calcula ni presume vigencia por el orden cronológico de los documentos. Una familia puede contener varias piezas normativas y no equivale por sí misma a una cadena jurídica completa.


## 9. Directorio de fuentes oficiales

La sección **Fuentes oficiales** de la aplicación organiza portales por jurisdicción y función: publicación oficial, sistema de información normativa, digesto y portales temáticos. El catálogo está centralizado en `source_registry.py` y registra alcance, enlace y limitaciones de uso.

Criterio de uso:
- En CABA, el Servicio de Información Normativa facilita la consulta, pero el GCBA aclara que su contenido no sustituye la publicación auténtica en el Boletín Oficial. El Digesto reúne un universo normativo delimitado y no todas las clases de actos.
- En Provincia de Buenos Aires, SINDMA centraliza un universo amplio de normas y antecedentes, incluso municipales; el Boletín Oficial es la publicación oficial provincial. Para cada caso se deben revisar tipo de acto, publicación, órgano emisor y normativa local aplicable.

Los portales son instrumentos de localización y contraste. La app no convierte automáticamente un registro del buscador en una norma vigente ni presume que el texto consolidado incluya todas las modificaciones posteriores.


## 10. Artículos y unidades normativas (migración 005)

La migración `supabase/migrations/005_document_articles.sql` incorpora una tabla de artículos vinculados al PDF fuente, con número, título, texto, páginas de origen, método de extracción y estados separados de extracción y verificación. Esto permite construir citas a nivel de artículo sin perder la referencia al documento y las páginas originales.

Los artículos no se crean ni se consideran correctos automáticamente: una extracción heurística u OCR debe quedar pendiente hasta su revisión. El estado `verificado` debe reservarse para unidades contrastadas con el documento oficial y su paginación. Para actualizar un proyecto existente, ejecutar la migración 005 en Supabase → SQL Editor. En instalaciones nuevas, `supabase/schema.sql` ya la incluye.


## 11. Importación controlada desde fuentes oficiales

La Biblioteca incorpora una opción para descargar un PDF directamente desde una URL oficial. El módulo `official_import.py` aplica estas restricciones:

- HTTPS obligatorio y dominios permitidos según jurisdicción, tomados de `source_registry.py`.
- Validación de cada redirección; no permite que una fuente oficial redirija a un dominio ajeno.
- Solo acepta respuestas PDF o binario con firma inicial `%PDF-`; rechaza HTML.
- Límite máximo de 45 MB, compatible con el bucket privado configurado.
- Extrae texto por página con pypdf. Si no hay texto seleccionable, no incorpora el archivo y requiere OCR.
- Los documentos importados quedan con estado de vigencia "Sin verificar". La descarga desde un portal oficial no certifica vigencia, integridad jurídica ni exhaustividad de modificatorias.

El catálogo `data/catalogo_normativo_inicial.csv` registra URL directa, tipo de fuente y advertencias. Para el Decreto-Ley 8912/77, SINDMA publica el texto ordenado actualizado en HTML; el importador PDF no lo acepta como si fuera un PDF. Deben conservarse por separado el texto original PDF y la versión actualizada HTML, con su fecha de actualización visible.


## Migración 006 · Fuentes HTML y ubicadores

Para incorporar textos normativos publicados como HTML (por ejemplo, el texto ordenado de la Ley 8912/77 en SINDMA), ejecutar en Supabase SQL Editor el archivo `supabase/migrations/006_html_normative_sources.sql`.

La migración permite registrar una fuente HTML sin almacenar un PDF ficticio, conserva el URL oficial y agrega ubicadores como “Artículo 7 bis” en lugar de páginas inexistentes. Los artículos importados quedan pendientes de revisión y sin verificar. No se debe usar el estado de extracción automática como certificación de autenticidad, vigencia o integridad jurídica.
