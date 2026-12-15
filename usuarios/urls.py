from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'usuarios'

urlpatterns = [
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='usuarios/login.html'
        ),
        name='login'
    ),

    path(
        'logout/',
        auth_views.LogoutView.as_view(),
        name='logout'
    ),

    path('panel/videos/', views.panel_videos, name='videos'),
    path('panel/videos/nuevo/', views.editar_video, name='nuevo_video'),
    path('panel/videos/<int:pk>/editar/', views.editar_video, name='editar_video'),
    path('panel/', views.panel, name='panel'),
]