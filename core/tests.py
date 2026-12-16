from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Publicacion


class PublicacionesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.noticia = Publicacion.objects.create(
            seccion=Publicacion.Seccion.NOTICIA,
            titulo='Encuentro tecnológico',
            slug='encuentro-tecnologico',
            resumen='Presentación de proyectos estudiantiles.',
            publicada=True,
        )
        cls.borrador = Publicacion.objects.create(
            seccion=Publicacion.Seccion.NOTICIA,
            titulo='Próximo anuncio',
            slug='proximo-anuncio',
            resumen='Aún en preparación.',
        )

    def test_portada_y_listado_solo_muestran_publicaciones_publicadas(self):
        detalle = reverse('core:noticias_detalle', args=[self.noticia.slug])
        for ruta in ('core:inicio', 'core:noticias'):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(reverse(ruta))
                self.assertContains(respuesta, detalle)
                self.assertNotContains(respuesta, self.borrador.titulo)

        self.assertNotContains(self.client.get(reverse('core:videos')), self.noticia.titulo)

    def test_detalle_respeta_el_estado_y_la_seccion(self):
        respuesta = self.client.get(reverse('core:noticias_detalle', args=[self.noticia.slug]))
        self.assertContains(respuesta, self.noticia.titulo)
        for ruta, slug in (
            ('core:noticias_detalle', self.borrador.slug),
            ('core:videos_detalle', self.noticia.slug),
        ):
            with self.subTest(ruta=ruta, slug=slug):
                self.assertEqual(self.client.get(reverse(ruta, args=[slug])).status_code, 404)

    def test_exportacion_conserva_rutas_relativas_desde_cada_modulo(self):
        static = Path(__file__).resolve().parent / 'static'
        with TemporaryDirectory() as temporal:
            base = Path(temporal)
            (base / 'core').mkdir()
            (base / 'core/static').symlink_to(static, target_is_directory=True)
            (base / 'supabase').mkdir()
            (base / 'supabase/publico.json').write_text(
                '{"url":"https://demo.supabase.co","clave":"sb_publishable_prueba"}',
                encoding='utf-8',
            )
            with self.settings(BASE_DIR=base):
                call_command('exportar_portada')

            docs = base / 'docs'
            inicio = (docs / 'index.html').read_text(encoding='utf-8')
            self.assertIn('src="static/core/publicaciones.js"', inicio)
            for seccion in Publicacion.Seccion.values:
                with self.subTest(seccion=seccion):
                    pagina = (docs / seccion / 'index.html').read_text(encoding='utf-8')
                    self.assertIn(f'href="{seccion}/"', inicio)
                    self.assertIn(f'href="../{seccion}/" aria-current="page"', pagina)
                    self.assertIn('src="../static/core/publicaciones.js"', pagina)
                    self.assertIn('src="../static/core/panel.js"', pagina)
                    self.assertTrue((docs / 'static/core/publicaciones.js').is_file())


class VideosEducativosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        usuarios = get_user_model().objects
        cls.admin = usuarios.create_superuser('admin', 'admin@example.com', 'clave-de-prueba')
        cls.editor = usuarios.create_user('editor', 'editor@example.com', is_staff=True)
        cls.editor.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='core', content_type__model='publicacion',
        ))

    def test_editores_de_publicaciones_no_pueden_administrar_videos(self):
        self.client.force_login(self.editor)
        alta_video = reverse('admin:core_videoeducativo_add')
        self.assertEqual(self.client.get(alta_video).status_code, 403)
        alta_publicacion = reverse('admin:core_publicacion_add')
        respuesta = self.client.post(alta_publicacion, {
            'seccion': Publicacion.Seccion.VIDEO,
            'titulo': 'Video sin permiso',
            'slug': 'video-sin-permiso',
            'resumen': 'Descripción',
        })
        self.assertIn('seccion', respuesta.context['adminform'].form.errors)
        self.assertFalse(Publicacion.objects.filter(slug='video-sin-permiso').exists())

    def test_administrador_sube_y_publica_un_video(self):
        self.client.force_login(self.admin)
        with TemporaryDirectory() as carpeta:
            storage = Publicacion._meta.get_field('archivo_video').storage
            with patch.object(storage, 'location', carpeta):
                self._comprobar_video_subido()

    def _comprobar_video_subido(self):
        archivo = SimpleUploadedFile('clase.mp4', b'archivo de prueba', content_type='video/mp4')
        respuesta = self.client.post(reverse('admin:core_videoeducativo_add'), {
            'titulo': 'Clase de prueba',
            'slug': 'clase-de-prueba',
            'resumen': 'Descripción',
            'archivo_video': archivo,
        })
        self.assertEqual(respuesta.status_code, 302)
        publicacion = Publicacion.objects.get(slug='clase-de-prueba')
        self.assertEqual(publicacion.seccion, Publicacion.Seccion.VIDEO)
        url = reverse('core:archivo_video', args=[publicacion.slug])

        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.admin)
        respuesta = self.client.post(reverse('admin:core_videoeducativo_change', args=[publicacion.pk]), {
            'titulo': publicacion.titulo,
            'slug': publicacion.slug,
            'resumen': publicacion.resumen,
            'publicada': 'on',
        })
        self.assertEqual(respuesta.status_code, 302)
        self.client.logout()
        detalle = reverse('core:videos_detalle', args=[publicacion.slug])
        self.assertContains(self.client.get(detalle), url)
        respuesta = self.client.get(url)
        self.assertEqual(respuesta['Content-Type'], 'video/mp4')
        self.assertEqual(b''.join(respuesta.streaming_content), b'archivo de prueba')
        respuesta.close()

        for rango, contenido, tramo in (
            ('bytes=8-9', b'de', '8-9'),
            ('bytes=3-6', b'hivo', '3-6'),
            ('bytes=11-', b'prueba', '11-16'),
            ('bytes=-6', b'prueba', '11-16'),
        ):
            with self.subTest(rango=rango):
                respuesta = self.client.get(url, headers={'Range': rango})
                self.assertEqual(respuesta.status_code, 206)
                self.assertEqual(respuesta['Accept-Ranges'], 'bytes')
                self.assertEqual(respuesta['Content-Range'], f'bytes {tramo}/17')
                self.assertEqual(respuesta['Content-Length'], str(len(contenido)))
                self.assertEqual(b''.join(respuesta.streaming_content), contenido)
                respuesta.close()

        respuesta = self.client.get(url, headers={'Range': 'bytes=17-'})
        self.assertEqual(respuesta.status_code, 416)
        self.assertEqual(respuesta['Content-Range'], 'bytes */17')
        respuesta = self.client.head(url, headers={'Range': 'bytes=8-'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta['Content-Length'], '17')
        respuesta.close()

        with self.settings(SUPABASE_STORAGE_ENDPOINT='https://storage.example.com/storage/v1/s3'):
            with patch.object(publicacion.archivo_video.storage, 'url', return_value='https://storage.example.com/firmado'):
                respuesta = self.client.get(url)
        self.assertRedirects(respuesta, 'https://storage.example.com/firmado', fetch_redirect_response=False)
