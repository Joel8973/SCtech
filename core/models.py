from django.core.validators import FileExtensionValidator
from django.db import models

from .video_storage import TIPOS_VIDEO, almacenamiento_videos, ruta_video


class Publicacion(models.Model):
    class Seccion(models.TextChoices):
        VIDEO = 'videos', 'Videos educativos'
        PODCAST = 'podcasts', 'Pódcasts'
        NOTICIA = 'noticias', 'Noticias'
        ACTIVIDAD = 'actividades', 'Actividades'

    seccion = models.CharField(max_length=12, choices=Seccion.choices)
    titulo = models.CharField(max_length=180)
    slug = models.SlugField(max_length=180, unique=True)
    resumen = models.CharField(max_length=350)
    contenido = models.TextField(blank=True)
    enlace = models.URLField(blank=True)
    archivo_video = models.FileField(
        'archivo de video',
        storage=almacenamiento_videos,
        upload_to=ruta_video,
        validators=[FileExtensionValidator(allowed_extensions=list(TIPOS_VIDEO))],
        blank=True,
    )
    publicada = models.BooleanField(default=False, db_index=True)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creada', '-pk']
        verbose_name = 'publicación'
        verbose_name_plural = 'publicaciones'

    def __str__(self):
        return self.titulo


class VideoEducativo(Publicacion):
    class Meta:
        proxy = True
        verbose_name = 'video educativo'
        verbose_name_plural = 'videos educativos'
