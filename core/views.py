from django.conf import settings
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .models import Publicacion
from .video_storage import servir_video_local


def secciones_portada():
    publicadas = Publicacion.objects.filter(publicada=True)
    return [
        {'seccion': seccion, 'titulo': titulo, 'publicaciones': publicadas.filter(seccion=seccion)[:3]}
        for seccion, titulo in Publicacion.Seccion.choices
    ]


def inicio(request):
    return render(request, 'core/inicio.html', {'secciones': secciones_portada()})


def nosotros(request):
    return render(request, 'core/nosotros.html')


def publicaciones(request, seccion):
    plantilla = 'core/videos.html' if seccion == Publicacion.Seccion.VIDEO else 'core/publicaciones.html'
    return render(request, plantilla, {
        'titulo': Publicacion.Seccion(seccion).label,
        'publicaciones': Publicacion.objects.filter(seccion=seccion, publicada=True),
    })


def detalle(request, seccion, slug):
    publicacion = get_object_or_404(Publicacion, seccion=seccion, slug=slug, publicada=True)
    if seccion == Publicacion.Seccion.VIDEO:
        otros_videos = Publicacion.objects.filter(seccion=seccion, publicada=True).exclude(pk=publicacion.pk)[:4]
        return render(request, 'core/ver_video.html', {
            'publicacion': publicacion,
            'otros_videos': otros_videos,
        })
    return render(request, 'core/detalle.html', {'publicacion': publicacion})


@require_safe
@never_cache
def archivo_video(request, slug):
    publicacion = get_object_or_404(
        Publicacion, seccion=Publicacion.Seccion.VIDEO, slug=slug, publicada=True,
    )
    archivo = publicacion.archivo_video
    if not archivo:
        raise Http404
    if settings.SUPABASE_STORAGE_ENDPOINT:
        return redirect(archivo.url)

    return servir_video_local(request, archivo)
