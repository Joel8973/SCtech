from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from core.forms import VideoPanelForm
from core.models import Publicacion, VideoEducativo


@login_required
def panel(request):
    return render(request, 'usuarios/panel.html')


@login_required
def panel_videos(request):
    usuario = request.user
    if not usuario.is_staff or not (usuario.has_perm('core.add_videoeducativo') or usuario.has_perm('core.change_videoeducativo')):
        raise PermissionDenied
    videos = VideoEducativo.objects.filter(seccion=Publicacion.Seccion.VIDEO)
    return render(request, 'usuarios/panel_videos.html', {'videos': videos})


@login_required
def editar_video(request, pk=None):
    usuario = request.user
    permiso = 'core.add_videoeducativo' if pk is None else 'core.change_videoeducativo'
    if not usuario.is_staff or not usuario.has_perm(permiso):
        raise PermissionDenied
    video = None if pk is None else get_object_or_404(VideoEducativo, pk=pk, seccion=Publicacion.Seccion.VIDEO)
    if request.method == 'POST':
        formulario = VideoPanelForm(request.POST, request.FILES, instance=video)
        if formulario.is_valid():
            formulario.save()
            return redirect('usuarios:videos')
    else:
        formulario = VideoPanelForm(instance=video)
    return render(request, 'usuarios/editar_video.html', {'form': formulario, 'video': video})
