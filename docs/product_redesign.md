# NormaArq — Rediseño funcional y de navegación

Estado: propuesta de arquitectura de producto para el MVP.
Rama de trabajo: `redisenio-v1`.

## Problema observado

La navegación actual está organizada por módulos técnicos que se solapan: Inicio, Asistente normativo, Mis obras, Análisis de proyecto, Consulta documental, Consulta normativa en línea, Fuentes oficiales y Acerca de. El usuario debe decidir qué herramienta usar antes de formular su necesidad, y algunos flujos obligan a repetir datos que ya existen en una obra.

## Principio rector

NormaArq debe organizarse alrededor de la tarea profesional, no alrededor de los subsistemas que la implementan. El arquitecto describe el problema en lenguaje natural; el asistente decide qué fuentes consultar y qué herramientas internas utilizar. Los módulos de búsqueda y análisis deben ser capacidades internas o vistas contextuales, no destinos duplicados.

## Arquitectura de información propuesta

### 1. Espacio de trabajo (pantalla inicial)

Reemplaza Inicio, Asistente normativo y Mis obras como destinos separados.

- Lista de obras existentes, con obra activa claramente identificada.
- Crear obra sin navegar a otra sección.
- Consulta general siempre disponible, incluso sin obra seleccionada.
- Al seleccionar una obra, el asistente recibe automáticamente su jurisdicción, dirección, parcela, dimensiones, ubicación y antecedentes.
- Accesos recientes: últimas consultas y obras modificadas.
- Si no hay obras, la página ofrece crear la primera o iniciar una consulta general.

### 2. Ficha de obra

Una sola vista contextual por obra, con pestañas o secciones internas:

- **Resumen:** identificación, jurisdicción, dirección, datos cargados y alertas de información faltante.
- **Terreno y ubicación:** dirección, dimensiones, mapa, coordenadas y datos parcelarios cuando haya una fuente fiable.
- **Análisis del proyecto:** superficies y parámetros de proyecto; reutiliza los datos de la obra y distingue cálculos aritméticos de indicadores normativos verificados.
- **Consultas:** chat persistente de la obra, fuentes citadas e historial.
- **Documentación:** adjuntos y antecedentes propios de la obra, si se incorpora esta capacidad.

No debe existir una página global separada de Análisis de proyecto que vuelva a pedir los mismos datos.

### 3. Biblioteca normativa

Un espacio secundario para consultar y administrar el corpus documental.

- Explorar documentos, artículos, jurisdicción, tipo y versión.
- Buscar dentro de la biblioteca como capacidad auxiliar.
- Importar, actualizar y relacionar documentos, con acceso de administración cuando corresponda.
- Las respuestas del asistente enlazan al documento y artículo de origen.
- La biblioteca no compite con el chat como puerta principal de consulta.

### 4. Fuentes y criterios

La lista de fuentes oficiales, el alcance, las limitaciones, la metodología y la información institucional se consolidan en una sección discreta de **Fuentes y criterios** dentro de Biblioteca/Ayuda. No hay un destino independiente para lanzar búsquedas en línea.

## Comportamiento del asistente

El asistente es la interfaz principal de investigación y debe:

1. Interpretar consultas naturales, incompletas o con vocabulario no técnico.
2. Determinar jurisdicción y contexto usando la obra activa y la conversación.
3. Buscar primero en la biblioteca documental y ampliar a fuentes oficiales cuando haga falta.
4. Consultar fuentes oficiales por iniciativa propia; nunca exigir que el usuario elija un buscador.
5. Preguntar solo por datos que cambien materialmente la respuesta.
6. Separar texto normativo comprobado, interpretación, hipótesis y cálculos preliminares.
7. Citar documentos/artículos y ofrecer enlaces verificables.
8. Explicar límites de cobertura, fecha de consulta y dudas de vigencia; nunca presentar ausencia de resultados como inexistencia de norma.

La consulta documental y la consulta en línea dejan de ser páginas independientes. Sus motores permanecen como servicios internos.

## Navegación MVP propuesta

Menú principal reducido:

- **Espacio de trabajo**
- **Biblioteca normativa**

Acciones secundarias, no destinos principales:

- Fuentes y criterios
- Copias de seguridad / administración
- Acerca de

El asistente se integra en el Espacio de trabajo y en cada ficha de obra. No se duplica como una página separada.

## Reglas de diseño

- Una sola fuente de verdad para los datos de cada obra.
- No pedir dos veces dirección, jurisdicción o dimensiones si ya están cargadas.
- Evitar pantallas vacías y paneles de métricas que no ayudan a una tarea concreta.
- Priorizar el chat y la respuesta fundamentada por encima de buscadores, filtros y formularios.
- Mantener una interfaz simple, rápida y usable en escritorio.
- No agregar autenticación ni multiusuario durante esta etapa de prueba.
- Mantener servicios gratuitos y no incorporar dependencias pagas.

## Plan de implementación

1. Consolidar navegación y pantalla inicial en Espacio de trabajo, preservando datos e historial.
2. Integrar análisis del proyecto en la ficha de obra y reutilizar los campos existentes.
3. Convertir consulta documental y búsqueda online en herramientas internas del asistente.
4. Reubicar Fuentes oficiales y Acerca de en Biblioteca normativa / Fuentes y criterios.
5. Revisar estados vacíos, persistencia, navegación y compatibilidad con datos guardados.
6. Ejecutar la suite completa y validar que los cambios sigan en `redisenio-v1`; no tocar `main`.

## Fuera de alcance inmediato

- Autenticación y multiusuario.
- Cálculo urbanístico automático no respaldado por datos parcelarios y reglas oficiales verificadas.
- Afirmaciones automáticas de vigencia jurídica sin reconstrucción de modificatorias.
- Integraciones geoespaciales que no hayan sido probadas con servicios públicos estables.
