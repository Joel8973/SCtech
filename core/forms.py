from pathlib import Path
from uuid import uuid4

from django import forms
from django.utils.text import slugify

from .models import Publicacion, VideoEducativo
from .video_storage import TIPOS_VIDEO


class VideoEducativoForm(forms.ModelForm):
    class Meta:
        model = VideoEducativo
        exclude = ('seccion',)
        widgets = {'archivo_video': forms.FileInput(attrs={'accept': 'video/mp4,video/webm'})}
        help_texts = {'archivo_video': 'MP4 o WebM, hasta 50 MB. Déjalo vacío para conservar el archivo guardado.'}

    def clean_archivo_video(self):
        archivo = self.files.get(self.add_prefix('archivo_video'))
        if archivo:
            if archivo.size > 50_000_000:
                raise forms.ValidationError('El archivo supera los 50 MB.')
            tipo = TIPOS_VIDEO.get(Path(archivo.name).suffix.lower().lstrip('.'))
            if tipo:
                archivo.content_type = tipo
        return self.cleaned_data['archivo_video']

    def clean(self):
        datos = super().clean()
        if datos.get('publicada') and not (datos.get('archivo_video') or datos.get('enlace')):
            raise forms.ValidationError('Sube un archivo o ingresa un enlace antes de publicar el video.')
        return datos

    def save(self, commit=True):
        self.instance.seccion = Publicacion.Seccion.VIDEO
        return super().save(commit=commit)


class VideoPanelForm(VideoEducativoForm):
    class Meta(VideoEducativoForm.Meta):
        exclude = ('seccion', 'slug')
        labels = {'enlace': 'Enlace del video'}

    def save(self, commit=True):
        if not self.instance.pk:
            titulo = slugify(self.cleaned_data['titulo'])[:147] or 'video'
            self.instance.slug = f'{titulo}-{uuid4().hex}'
        return super().save(commit=commit)
