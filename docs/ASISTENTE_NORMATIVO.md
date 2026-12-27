# Asistente normativo — MVP gratuito

## Configuración

Crear una API key en https://console.groq.com/keys con una cuenta en el plan Free. No activar el plan Developer ni agregar facturación para esta prueba.

En Streamlit Community Cloud → Settings → Secrets, conservar los secretos existentes y agregar:

```toml
[llm]
api_key = "gsk_..."
model = "openai/gpt-oss-120b"
```

No publicar la clave en GitHub ni enviarla por chat. No usar datos confidenciales de clientes en el MVP sin revisar las condiciones del proveedor.

## Funcionamiento

- El modelo interpreta la pregunta, jurisdicción y conceptos de búsqueda.
- PostgreSQL recupera artículos incorporados usando búsqueda textual.
- El modelo responde únicamente sobre los artículos recuperados, con referencias numeradas.
- Si faltan datos imprescindibles, pregunta antes de buscar.
- Si no hay evidencia, no genera una conclusión normativa.
- La vigencia y exhaustividad no están certificadas automáticamente.

Esta versión todavía no usa embeddings ni pgvector: la recuperación es textual guiada por el LLM. No equivale a búsqueda semántica vectorial. La cobertura depende de los artículos efectivamente cargados y sus enlaces oficiales.

## Costos y límites

Groq publica un plan Free con límites por organización y modelo. Para GPT-OSS 120B, su tabla pública muestra 100 solicitudes diarias y 200.000 tokens diarios, sujeto a los límites efectivos de la cuenta. Cada respuesta fundamentada usa dos solicitudes (interpretación y respuesta); las aclaraciones usan una. Los límites pueden cambiar. No hay cambio automático a un servicio pago. Al agotarse la cuota, el asistente informa el bloqueo.

Supabase y Streamlit deben mantenerse en sus planes gratuitos. El MVP no tiene capacidad garantizada para uso masivo ni disponibilidad permanente.

## Validación pendiente

1. Confirmar que Streamlit despliega la rama redisenio-v1.
2. Configurar la clave en los secretos de Streamlit.
3. Verificar que Supabase contiene artículos y enlaces oficiales.
4. Probar consultas reales de CABA, repreguntas, falta de jurisdicción y falta de evidencia.
5. Comparar las respuestas con el texto oficial y revisar modificatorias.
