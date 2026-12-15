from django.urls import path

from . import views
from .models import Publicacion

app_name = 'core'

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('videos/<slug:slug>/archivo/', views.archivo_video, name='archivo_video'),
    path('nosotros/', views.nosotros, name='nosotros'),
]

for seccion in Publicacion.Seccion.values:
    urlpatterns += [
        path(f'{seccion}/', views.publicaciones, {'seccion': seccion}, name=seccion),
        path(f'{seccion}/<slug:slug>/', views.detalle, {'seccion': seccion}, name=f'{seccion}_detalle'),
    ]
