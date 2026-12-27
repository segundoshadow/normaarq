# Asistente normativo — MVP gratuito

## Configuración

Crear una API key en https://aistudio.google.com/api-keys si la cuenta es elegible para el nivel gratuito. No habilitar facturación para el MVP.

En Streamlit Community Cloud → Settings → Secrets, conservar los secretos existentes y agregar:

```toml
[llm]
api_key = "TU_CLAVE_GEMINI"
model = "gemini-3.5-flash-lite"
```

No publicar la clave en GitHub ni enviarla por chat. No usar datos confidenciales de clientes en el MVP sin revisar las condiciones del proveedor.

## Funcionamiento

- El modelo interpreta la pregunta, jurisdicción y conceptos de búsqueda.
- PostgreSQL recupera artículos incorporados usando búsqueda textual.
- El modelo responde únicamente sobre los artículos recuperados, con referencias numeradas.
- Si falta un dato parcelario, pide una sola aclaración en lenguaje común (calle y altura o dos esquinas); nunca exige que el usuario conozca la zonificación.
- Si no hay evidencia, no genera una conclusión normativa.
- La vigencia y exhaustividad no están certificadas automáticamente.

Esta versión todavía no usa embeddings ni pgvector: la recuperación es textual guiada por el LLM. No equivale a búsqueda semántica vectorial. La cobertura depende de los artículos efectivamente cargados y sus enlaces oficiales.

## Costos y límites

Gemini ofrece un nivel gratuito sujeto a elegibilidad y límites variables. Cada respuesta fundamentada usa dos solicitudes; las aclaraciones usan una. Al agotarse la cuota, el asistente informa el bloqueo. Verificar los límites vigentes en Google AI Studio. No se habilita un servicio pago automáticamente por esta integración.

Supabase y Streamlit deben mantenerse en sus planes gratuitos. El MVP no tiene capacidad garantizada para uso masivo ni disponibilidad permanente.

## Validación pendiente

1. Confirmar que Streamlit despliega la rama redisenio-v1.
2. Configurar la clave Gemini en los secretos de Streamlit.
3. Verificar que Supabase contiene artículos y enlaces oficiales.
4. Probar consultas reales de CABA, repreguntas, falta de jurisdicción y falta de evidencia.
5. Comparar las respuestas con el texto oficial y revisar modificatorias.
