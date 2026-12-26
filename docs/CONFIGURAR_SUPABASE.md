# Configurar almacenamiento persistente para NormaArq

Esta etapa prepara Supabase (PostgreSQL + Storage). El esquema y la guía no activan por sí solos la persistencia: falta crear el proyecto y configurar los secretos de Streamlit.

## 1. Crear el proyecto

1. Abrir https://supabase.com/ y crear una cuenta.
2. Crear un proyecto llamado normaarq, elegir una región cercana (por ejemplo São Paulo si está disponible) y una contraseña robusta para la base.
3. Esperar a que termine la creación.
4. En Project Settings → API copiar el Project URL y una clave de backend secreta (service_role heredada o sb_secret_...). Nunca usar ni publicar esa clave en el repositorio.

El plan Free tiene cuotas y puede pausar proyectos con una semana de inactividad. No incluye backups automáticos del plan Pro. Consultar los límites vigentes antes de usarlo para trabajo crítico.

## 2. Crear tablas y bucket privado

1. En Supabase abrir SQL Editor → New query.
2. Copiar y ejecutar todo el archivo supabase/schema.sql de este repositorio.
3. Verificar en Table Editor que existan documents y document_pages.
4. Verificar en Storage que exista el bucket privado normaarq-pdfs.

El esquema deja las tablas sin acceso para visitantes anónimos o usuarios finales. La aplicación accederá desde el backend con una clave secreta que nunca debe exponerse en el navegador ni en GitHub.

## 3. Guardar credenciales en Streamlit Cloud

1. Abrir el panel de la app en https://share.streamlit.io/.
2. Abrir el menú de la aplicación → Settings / Edit secrets.
3. Cuando el código de integración esté incorporado, pegar los valores con esta estructura (reemplazar los ejemplos):

    [supabase]
    url = "https://TU-PROYECTO.supabase.co"
    secret_key = "TU_CLAVE_SECRETA_DE_BACKEND"

    [security]
    admin_password = "UNA_CONTRASEÑA_LARGA_Y_UNICA"

4. Guardar y reiniciar la aplicación.

No pegar las credenciales en el chat, en Issues, en archivos del repositorio ni en capturas. La clave secreta concede acceso elevado a la base y al almacenamiento. Si se expone, rotarla desde Supabase.

## 4. Qué falta para activar el servicio

- Integrar el cliente Python de Supabase en la aplicación.
- Implementar inicio de sesión administrativo antes de permitir altas, bajas o modificaciones.
- Migrar las consultas y la indexación desde SQLite a PostgreSQL.
- Guardar los PDF originales en el bucket privado y el texto extraído en document_pages.
- Probar carga, búsqueda, eliminación y persistencia después de reiniciar Streamlit.

Hasta completar esos pasos, la aplicación sigue usando su almacenamiento temporal anterior. No cargar todavía documentos únicos ni material confidencial.

## Fuentes oficiales de implementación

- Streamlit: https://docs.streamlit.io/develop/tutorials/databases/supabase
- Supabase API keys: https://supabase.com/docs/guides/getting-started/api-keys
- Supabase pricing: https://supabase.com/pricing
