"""Catálogo curado de portales oficiales de normativa para CABA y PBA.

Los portales se clasifican por función. La presencia en este catálogo no
implica que cada registro individual esté vigente ni que la fuente sea
jurídicamente auténtica para todos los usos.
"""

CATALOG_CHECKED_AT = "2026-12-26"

OFFICIAL_DOMAINS = {
    "CABA": [
        "buenosaires.gob.ar",
        "boletinoficial.buenosaires.gob.ar",
        "boletinoficialpdf.buenosaires.gob.ar",
        "static.buenosaires.gob.ar",
        "digesto.buenosaires.gob.ar",
    ],
    "Provincia de Buenos Aires": [
        "normas.gba.gob.ar",
        "boletinoficial.gba.gob.ar",
        "gba.gob.ar",
        "sibom.slyt.gba.gob.ar",
    ],
}

OFFICIAL_SOURCES = [
    {
        "jurisdiction": "CABA",
        "name": "Boletín Oficial de la Ciudad",
        "role": "Publicación oficial y auténtica",
        "url": "https://boletinoficial.buenosaires.gob.ar/",
        "scope": "Publicación de leyes y actos del Gobierno de la Ciudad.",
        "caveat": "Priorizar el ejemplar y la fecha de publicación para acreditar el texto publicado.",
        "priority": "primaria",
    },
    {
        "jurisdiction": "CABA",
        "name": "Servicio de Información Normativa",
        "role": "Buscador y repositorio normativo",
        "url": "https://buenosaires.gob.ar/legalytecnica/sistema-de-informacion-normativa",
        "scope": "Normas publicadas por el Boletín Oficial desde 1996, normas consolidadas por el Digesto y normas nacionales a las que la Ciudad adhirió expresamente.",
        "caveat": "El propio GCBA aclara que la información del sistema carece de valor jurídico y no sustituye la publicación auténtica en el Boletín Oficial. No contiene todas las normas históricas del Boletín Municipal.",
        "priority": "consulta",
    },
    {
        "jurisdiction": "CABA",
        "name": "Digesto Jurídico",
        "role": "Compilación normativa",
        "url": "https://digesto.buenosaires.gob.ar/",
        "scope": "Normas generales y permanentes; incluye categorías delimitadas por el régimen del Digesto.",
        "caveat": "No es un repositorio exhaustivo de toda clase de actos ni reemplaza la publicación oficial de cada norma.",
        "priority": "consulta",
    },
    {
        "jurisdiction": "CABA",
        "name": "Código Urbanístico y Código de Edificación",
        "role": "Portal temático de códigos y anexos",
        "url": "https://buenosaires.gob.ar/jefatura-de-gabinete/gestion-y-desarrollo-urbano/codigo-urbanistico-y-de-edificacion",
        "scope": "Cuerpos principales, anexos, planchetas y versiones anteriores publicadas por el GCBA.",
        "caveat": "Comprobar fecha de actualización del archivo y revisar las leyes modificatorias y decretos reglamentarios relacionados.",
        "priority": "tematica",
    },
    {
        "jurisdiction": "CABA",
        "name": "Reglamentos Técnicos del Código de Edificación",
        "role": "Portal temático de reglamentación técnica",
        "url": "https://buenosaires.gob.ar/jefatura-de-gabinete/gestion-y-desarrollo-urbano/reglamentos-tecnicos-del-codigo-de-edificacion",
        "scope": "Compilaciones de reglamentos técnicos vigentes y no vigentes, resoluciones y anexos.",
        "caveat": "El GCBA indica que la reglamentación aplicable depende de la fecha de caratulación del expediente. Conservar la compilación correspondiente y los actos modificatorios publicados en el Boletín Oficial.",
        "priority": "tematica",
    },
    {
        "jurisdiction": "Provincia de Buenos Aires",
        "name": "Boletín Oficial de la Provincia",
        "role": "Publicación oficial",
        "url": "https://boletinoficial.gba.gob.ar/",
        "scope": "Publicación digital de actos legislativos, administrativos y jurídicos provinciales.",
        "caveat": "Comprobar edición, fecha y sección. La publicación puede ser un requisito relevante para la entrada en vigencia según el tipo de norma.",
        "priority": "primaria",
    },
    {
        "jurisdiction": "Provincia de Buenos Aires",
        "name": "SINDMA · Sistema de Información Normativa y Documental",
        "role": "Buscador y repositorio normativo",
        "url": "https://normas.gba.gob.ar/",
        "scope": "Normativa provincial y documentación de distintos poderes y organismos; incluye ordenanzas y decretos municipales, y textos originales y modificatorios según la información institucional.",
        "caveat": "Usarlo para localizar documentos, relaciones y textos actualizados; contrastar la publicación y los antecedentes en el Boletín Oficial u órgano emisor cuando corresponda.",
        "priority": "consulta",
    },
    {
        "jurisdiction": "Provincia de Buenos Aires",
        "name": "SIBOM · Sistema de Boletines Oficiales Municipales",
        "role": "Publicación y consulta municipal",
        "url": "https://sibom.slyt.gba.gob.ar/cities",
        "scope": "Portal provincial que organiza boletines oficiales municipales y permite localizar publicaciones por municipio.",
        "caveat": "Verificar municipio, edición, fecha y documento completo. No todos los actos urbanísticos municipales ni sus anexos necesariamente aparecen en una búsqueda simple; contrastar con el órgano emisor y SINDMA cuando corresponda.",
        "priority": "municipal",
    },
    {
        "jurisdiction": "Provincia de Buenos Aires",
        "name": "SINDMA · Códigos provinciales",
        "role": "Índice temático de códigos",
        "url": "https://normas.gba.gob.ar/codigos-de-la-provincia-de-buenos-aires",
        "scope": "Acceso temático a códigos provinciales y sus textos disponibles.",
        "caveat": "No sustituye el análisis de las leyes modificatorias, reglamentaciones ni normativa municipal complementaria.",
        "priority": "tematica",
    },
    {
        "jurisdiction": "Provincia de Buenos Aires",
        "name": "SINDMA · Información institucional",
        "role": "Descripción institucional del sistema",
        "url": "https://normas.gba.gob.ar/institucional",
        "scope": "Identifica la dependencia institucional y el alcance del sistema SINDMA.",
        "caveat": "Es información institucional; para consultar el texto de una norma abrir su registro documental.",
        "priority": "contexto",
    },
]
