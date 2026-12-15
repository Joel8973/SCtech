from django.contrib import admin

from .models import Publicacion, VideoEducativo
from .forms import VideoEducativoForm


class ContenidoAdmin(admin.ModelAdmin):
    search_fields = ('titulo', 'resumen')
    prepopulated_fields = {'slug': ('titulo',)}


@admin.register(Publicacion)
class PublicacionAdmin(ContenidoAdmin):
    list_display = ('titulo', 'seccion', 'publicada', 'creada')
    list_filter = ('seccion', 'publicada')
    exclude = ('archivo_video',)

    def get_queryset(self, request):
        return super().get_queryset(request).exclude(seccion=Publicacion.Seccion.VIDEO)

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == 'seccion':
            kwargs['choices'] = [
                (value, label) for value, label in Publicacion.Seccion.choices
                if value != Publicacion.Seccion.VIDEO
            ]
        return super().formfield_for_choice_field(db_field, request, **kwargs)


@admin.register(VideoEducativo)
class VideoEducativoAdmin(ContenidoAdmin):
    form = VideoEducativoForm
    list_display = ('titulo', 'publicada', 'creada')
    list_filter = ('publicada',)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(seccion=Publicacion.Seccion.VIDEO)
