# Fuentes territoriales y mapa

Revisión técnica: 27 de diciembre de 2026. Objetivo: enriquecer el contexto geográfico de cada obra sin incorporar servicios pagos ni hacer que el arquitecto tenga que conocer nomenclaturas catastrales.

## Implementado

- Mapa Leaflet/Folium con cartografía base OpenStreetMap y atribución visible.
- Geocodificación bajo demanda con Nominatim, sin autocompletado; resultado cacheado durante 24 horas.
- El arquitecto puede ajustar manualmente el punto haciendo clic en el mapa.
- En obras de CABA se ofrece un acceso directo a Ciudad 3D como verificación territorial oficial complementaria.

## Fuentes oficiales revisadas

### CABA

- **IDECABA:** portal de infraestructura de datos espaciales y catálogo de geoservicios WMS/WFS: https://idecaba.buenosaires.gob.ar/Recursos/Geoservicios
- **BA Data:** API pública CKAN, gratuita y sin API key, para consultar el catálogo y recursos: https://data.buenosaires.gob.ar/
- **Catastro:** la documentación histórica describe métodos REST de parcela, geometría e índice Sección-Manzana-Parcela: https://datosabiertos-apis.buenosaires.gob.ar/BA_Root/Documentacion?schema_name=catastro
- **Ciudad 3D:** herramienta oficial para consultar capacidad constructiva, alturas, usos y afectaciones por parcela: https://ciudad3d.buenosaires.gob.ar/

### Limitaciones detectadas

- La ficha de BA Data de la API catastral advierte que los conjuntos con formato API están suspendidos y en revisión. No se debe programar una dependencia de producción sobre esos endpoints hasta comprobar que responden y están habilitados.
- El recurso GeoJSON de parcelas es muy grande y el CDN devolvió un error 503 durante la consulta. No es adecuado descargarlo completo en cada inicio de Streamlit.
- IDECABA publica geoservicios WMS/WFS, pero antes de integrarlos hay que identificar las capas concretas, sus URL, sistema de coordenadas, campos y condiciones de uso.
- Ciudad 3D es una fuente de consulta complementaria. No se debe presentar como un cálculo generado o validado por NormaArq ni copiar resultados sin conservar fuente y fecha.
- Para Provincia de Buenos Aires la información parcelaria y urbanística es municipal y heterogénea; no existe un único endpoint que pueda darse por válido para todos los municipios.

## Próxima integración territorial

1. Probar los servicios oficiales de CABA con consultas pequeñas y repetibles.
2. Si hay un servicio estable, resolver dirección → parcela/SMP → geometría y atributos catastrales.
3. Incorporar capas visuales (parcelas, manzanas, zonificación, protección patrimonial) con fuente y fecha visibles.
4. Conectar cada dato territorial con artículos normativos aplicables; nunca inferir edificabilidad exclusivamente por cercanía o por un pin.
5. Mantener un modo manual si el servicio oficial falla: dirección, coordenadas y selección aproximada de lote.

## Criterio de gratuidad y privacidad

No se agregan proveedores pagos, claves nuevas ni registro de usuarios. La geocodificación es explícita, no se ejecuta mientras el usuario escribe y se cachea para reducir solicitudes al servicio público.
