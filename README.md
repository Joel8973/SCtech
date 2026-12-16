# SC-TECH

Sitio de la Sociedad de Competencias Tecnológicas de la Universidad Técnica de Cotopaxi. Django sirve la portada, la página institucional y las secciones de videos, pódcasts, noticias y actividades. Las publicaciones se gestionan desde `/admin/`. Cada entrada tiene su propia página y puede incluir un enlace a un video, episodio o recurso externo.

## Desarrollo local

Con Python 3.10 o posterior, desde la raíz del repositorio:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Abre `http://127.0.0.1:8000/admin/` e inicia sesión con el correo y la contraseña del administrador. Crea una publicación, elige su sección y marca **Publicada** para hacerla visible. La portada muestra hasta tres publicaciones recientes por sección. Sin `DATABASE_URL`, Django usa el SQLite local incluido en el repositorio.

Puedes definir `DJANGO_SECRET_KEY` en el entorno para mantener las sesiones entre reinicios del servidor local. Para desplegar Django, configura una clave propia en `DJANGO_SECRET_KEY`, establece `DJANGO_DEBUG=false` y define `DJANGO_ALLOWED_HOSTS` con los dominios separados por espacios. Ejecuta `python manage.py collectstatic` y configura el alojamiento para servir esos recursos.

## PostgreSQL en Supabase

Crea un proyecto dedicado de Supabase y desactiva su Data API si solo vas a acceder a las tablas desde Django. En **Connect**, usa **Session pooler** (puerto 5432) si tu alojamiento no tiene IPv6. Usa la conexión directa si tu alojamiento admite el endpoint directo. Configura la cadena con la contraseña de la base de datos como variable de entorno del servidor `DATABASE_URL`. Codifica los caracteres reservados de la contraseña dentro de la cadena. [Conexiones PostgreSQL en Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres)

En Bash puedes cargar la URL sin mostrarla ni guardarla en el historial:

```bash
read -rs -p 'DATABASE_URL: ' DATABASE_URL
echo
export DATABASE_URL
python manage.py migrate
python manage.py createsuperuser
```

Django exige SSL para la conexión configurada mediante `DATABASE_URL`. Las migraciones crean las tablas en PostgreSQL. Las cuentas y publicaciones de SQLite requieren una transferencia de datos aparte si deseas conservarlas allí.

## Publicación automática en GitHub Pages

La portada se publica en [SC-TECH en GitHub Pages](https://joel8973.github.io/SCtech/). Configura una vez **Settings → Pages → Build and deployment → Source → GitHub Actions** en el repositorio. A partir de entonces, cada push a `main` ejecuta el flujo [Publicar portada en GitHub Pages](.github/workflows/pages.yml).

El flujo instala las dependencias, aplica las migraciones en una SQLite nueva, ejecuta las pruebas y genera el sitio con `python manage.py exportar_portada`. Publica la carpeta `docs/`. Con el panel de Supabase configurado, el sitio incluye páginas para videos educativos, pódcasts, noticias y actividades. Cada módulo consulta el contenido público al cargar. Sin esta configuración, la exportación usa `core/fixtures/portada_pages.json` para generar la portada.

GitHub Pages aloja el HTML y JavaScript del sitio. Supabase gestiona el inicio de sesión del panel compartido y las publicaciones. El administrador de Django y los archivos locales requieren el servidor Django.

## Videos educativos

Inicia sesión en SC-TECH y abre **Mi panel → Gestionar videos educativos → Añadir video**. Este panel usa la misma cuenta que el resto del sitio. También puedes administrar videos desde `/admin/`. Sube un MP4 o WebM de hasta 50 MB, o ingresa un enlace externo. Marca **Publicada** para mostrarlo en el sitio. Para modificar el acceso del personal, otorga los permisos de `Video educativo` en Django por separado de los permisos de `Publicación`. Los superusuarios tienen ambos accesos.

Para guardar los archivos en Supabase, crea un bucket **privado** llamado `videos-educativos` y habilita el protocolo S3 en **Storage → Configuration**. Configura el límite del bucket para aceptar videos de hasta 50 MB y los tipos `video/mp4` y `video/webm`.

Configura estas variables de entorno en el servidor de Django:

| Variable | Valor |
| --- | --- |
| `SUPABASE_STORAGE_ENDPOINT` | Endpoint S3 de Supabase, con `/storage/v1/s3` al final |
| `SUPABASE_STORAGE_REGION` | Región que muestra la configuración S3 |
| `SUPABASE_STORAGE_ACCESS_KEY` | ID de la clave de acceso S3 |
| `SUPABASE_STORAGE_SECRET_KEY` | Clave secreta S3 |
| `SUPABASE_STORAGE_BUCKET` | Nombre del bucket si difiere de `videos-educativos` |

Aplica la migración con `python manage.py migrate` antes de abrir el panel. Con el endpoint configurado, Django guarda la referencia del archivo en la base de datos y el archivo en Supabase Storage. La ruta de reproducción solo genera enlaces firmados para publicaciones activas. Los enlaces emitidos caducan tras una hora. Sin configurar Storage, puedes probar el flujo con archivos en `media/` localmente.

Reemplazar o eliminar un registro en Django deja el archivo previo en el bucket. Puedes retirar desde Storage los archivos que ya no estén asociados a una publicación. [Autenticación S3 para Supabase Storage](https://supabase.com/docs/guides/storage/s3/authentication)

## Panel compartido de Supabase para la portada

Esta opción usa la Data API activada en un proyecto nuevo. No requiere DATABASE_URL. En SQL Editor ejecuta supabase/panel.sql. En Authentication → Users crea la cuenta con correo confirmado. Desactiva el registro público si solo habrá administradores. Copia el UUID de la cuenta y ejecuta en SQL Editor:

```sql
insert into privado.administradores(usuario) values ('UUID-DE-LA-CUENTA') on conflict do nothing;
```

Ejecuta supabase/verificar.sql en SQL Editor para probar los permisos. Para revocar acceso elimina la fila de privado.administradores correspondiente al UUID.

Crea supabase/publico.json con la Project URL y exclusivamente la clave publicable:

```json
{"url":"https://REFERENCIA.supabase.co","clave":"sb_publishable_REEMPLAZAR"}
```

Incluye este archivo público en el commit para que Actions genere la portada y los módulos. Nunca incluyas claves secretas. La portada y los módulos de ambos entornos leen `sctech_publicaciones` al cargar. Si falla la conexión, Django conserva las tarjetas locales publicadas. Los módulos ofrecen búsqueda, orden y reproductores integrados para enlaces compatibles de YouTube, Spotify y archivos directos de audio y video. El panel acepta enlaces HTTPS y permite indicar si una entrada queda como borrador o se publica. Cerrar el panel finaliza la sesión.

Para subir archivos desde **Administrar**, ejecuta `supabase/videos.sql` una vez en el SQL Editor del mismo proyecto, después de `panel.sql`. Esto añade el campo de video y crea el bucket privado `sctech-videos`. Selecciona **Videos educativos** o **Pódcasts**, adjunta un MP4 o WebM de hasta 50 MB y guarda. Marca **Publicar en la portada** para que los visitantes puedan reproducirlo. Si retiras una publicación de la portada, deja de emitir enlaces de reproducción. Los enlaces emitidos antes de retirarla pueden seguir funcionando hasta una hora.
