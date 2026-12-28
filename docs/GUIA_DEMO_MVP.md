# NormaArq · Guía breve para mostrar el MVP

## Objetivo de la reunión

Validar con un/a arquitecto/a si NormaArq resuelve una necesidad real de consulta normativa y qué debería priorizarse antes de ampliar el producto. No presentar esta versión como un sistema que determina automáticamente la normativa aplicable o certifica la vigencia.

## Recorrido sugerido (10–15 minutos)

1. **Inicio (1 min).** Mostrar el tamaño del corpus disponible y explicar que la primera cobertura es CABA y Provincia de Buenos Aires.
2. **Consulta documental (3 min).** Buscar un concepto concreto, por ejemplo «iluminación y ventilación». Abrir un resultado y revisar si el fragmento, documento y ubicación permiten volver a la fuente.
3. **Consulta por artículo (2 min).** Elegir «Artículos registrados» y probar «52 bis» para el Decreto-Ley 8912/77. La coincidencia exacta está habilitada por la migración Supabase 007.
4. **Consulta normativa en línea (2 min).** Buscar una norma o requisito y mostrar el enlace, el fragmento recuperado y la advertencia de que la búsqueda no acredita vigencia.
5. **Biblioteca (2 min).** Mostrar procedencia, estados de revisión, relaciones entre normas, versiones y la posibilidad de respaldo. La administración requiere contraseña.
6. **Análisis preliminar (2 min).** Cargar una parcela y superficies para obtener relaciones aritméticas. Aclarar que no calcula FOS/FOT normativos ni verifica edificabilidad.

## Preguntas para obtener feedback útil

- ¿Qué consulta normativa repetís más durante un anteproyecto?
- ¿Qué dato necesitás ver junto a cada resultado para confiar en que encontraste la disposición correcta?
- ¿Te resulta más útil buscar por tema, por número de artículo, por dirección/parcela o por tipo de trámite?
- ¿Qué parte del flujo actual te ahorraría tiempo y cuál no usarías?
- ¿Qué error sería inaceptable en una herramienta de este tipo?
- ¿Qué tres funciones priorizarías para una primera versión que usarías semanalmente?
- ¿Qué norma, caso real o parcela podríamos usar para probar la siguiente iteración?

## Qué observar durante la prueba

Anotar si el profesional puede completar la consulta sin ayuda, cuánto tarda, si identifica la fuente y su ubicación, si entiende los estados «pendiente/sin verificar», y en qué punto duda o abandona. Pedirle que piense en voz alta y no explicarle de antemano cómo debería usar cada pantalla.

## Límites conocidos del MVP

- Búsqueda textual y consulta en línea: no producen dictámenes ni interpretaciones jurídicas automáticas.
- No hay OCR para PDF escaneados ni verificación automática de vigencia.
- La cadena de modificatorias y la determinación de norma aplicable siguen requiriendo revisión profesional.
- El análisis de proyecto es aritmético; no equivale a FOS, FOT, edificabilidad ni factibilidad.
- Los artículos extraídos automáticamente deben contrastarse con la fuente oficial.
- Antes de utilizarlo como archivo profesional crítico, hay que probar restauración de respaldos y revisar la configuración de acceso y despliegue.

## Preparación técnica antes de la demo

- Confirmar que Streamlit y Supabase estén conectados.
- Confirmar que la aplicación desplegada esté conectada al proyecto Supabase actualizado.
- Probar una búsqueda por concepto y otra por número de artículo (por ejemplo, «52 bis»).
- Confirmar que los enlaces oficiales abran correctamente.
- No mostrar ni compartir credenciales administrativas.
- Tener a mano una copia local del corpus y un respaldo reciente.
