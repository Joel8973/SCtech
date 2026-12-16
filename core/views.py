from django.conf import settings
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .models import Publicacion
from .portal import configuracion_portal, secciones_portada
from .video_storage import servir_video_local


def inicio(request):
    return render(request, 'core/inicio.html', {
        'secciones': secciones_portada(),
        **configuracion_portal(),
    })


def nosotros(request):
    return render(request, 'core/nosotros.html')


def publicaciones(request, seccion):
    contexto_portal = configuracion_portal()
    if contexto_portal:
        return render(request, 'core/modulo.html', {
            **contexto_portal,
            'seccion': seccion,
            'titulo': Publicacion.Seccion(seccion).label,
            'publicaciones': Publicacion.objects.filter(seccion=seccion, publicada=True),
        })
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
