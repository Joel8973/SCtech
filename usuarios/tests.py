from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from core.models import VideoEducativo


class PanelVideosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        usuarios = get_user_model().objects
        cls.admin = usuarios.create_superuser('admin', 'admin@example.com', 'clave-de-prueba')
        cls.miembro = usuarios.create_user('miembro', 'miembro@example.com')

    def test_panel_exige_sesion_y_permiso_para_subir(self):
        listado = reverse('usuarios:videos')
        nuevo = reverse('usuarios:nuevo_video')
        self.assertRedirects(self.client.get(listado), f"{reverse('usuarios:login')}?next={listado}")
        self.client.force_login(self.miembro)
        self.assertNotContains(self.client.get(reverse('usuarios:panel')), listado)
        self.assertEqual(self.client.post(nuevo, {'titulo': 'Video'}).status_code, 403)

    def test_admin_puede_guardar_enlace_y_editarlo_desde_su_panel(self):
        self.client.force_login(self.admin)
        listado = reverse('usuarios:videos')
        self.assertContains(self.client.get(reverse('usuarios:panel')), listado)
        datos = {
            'titulo': 'Primera clase',
            'resumen': 'Introducción al curso.',
            'enlace': 'https://www.facebook.com/watch/?v=123',
        }
        respuesta = self.client.post(reverse('usuarios:nuevo_video'), datos)
        self.assertRedirects(respuesta, listado)
        video = VideoEducativo.objects.get()
        self.assertEqual(video.seccion, VideoEducativo.Seccion.VIDEO)
        self.assertFalse(video.publicada)

        respuesta = self.client.post(reverse('usuarios:editar_video', args=[video.pk]), {
            **datos, 'publicada': 'on',
        })
        self.assertRedirects(respuesta, listado)
        detalle = self.client.get(reverse('core:videos_detalle', args=[video.slug]))
        self.assertContains(detalle, datos['enlace'])

    def test_admin_puede_subir_archivo_desde_su_panel(self):
        self.client.force_login(self.admin)
        storage = VideoEducativo._meta.get_field('archivo_video').storage
        with TemporaryDirectory() as carpeta, patch.object(storage, 'location', carpeta):
            respuesta = self.client.post(reverse('usuarios:nuevo_video'), {
                'titulo': 'Clase grabada',
                'resumen': 'Introducción al curso.',
                'archivo_video': SimpleUploadedFile('clase.mp4', b'archivo', content_type='video/mp4'),
                'publicada': 'on',
            })
            self.assertRedirects(respuesta, reverse('usuarios:videos'))
            video = VideoEducativo.objects.get()
            self.assertTrue(video.publicada)
            self.assertTrue(storage.exists(video.archivo_video.name))
