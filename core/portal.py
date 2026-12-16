import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse

from .models import Publicacion


def secciones_portada():
    publicadas = Publicacion.objects.filter(publicada=True)
    return [
        {'seccion': seccion, 'titulo': titulo, 'publicaciones': publicadas.filter(seccion=seccion)[:3]}
        for seccion, titulo in Publicacion.Seccion.choices
    ]


def configuracion_portal(prefijo=None):
    archivo = settings.BASE_DIR / 'supabase' / 'publico.json'
    if not archivo.exists():
        return {}
    datos = json.loads(archivo.read_text(encoding='utf-8'))
    url = datos['url'].rstrip('/')
    clave = datos['clave']
    if not (re.fullmatch(r'https://[a-z0-9-]+\.supabase\.co', url)
            and re.fullmatch(r'sb_publishable_[\w-]+', clave)):
        raise ImproperlyConfigured('Comprueba la URL y la clave pública de Supabase.')

    inicio = reverse('core:inicio') if prefijo is None else (prefijo or './')
    modulos = [
        {
            'seccion': seccion,
            'titulo': titulo,
            'href': reverse(f'core:{seccion}') if prefijo is None else f'{prefijo}{seccion}/',
        }
        for seccion, titulo in Publicacion.Seccion.choices
    ]
    enlaces = {modulo['seccion']: modulo['href'] for modulo in modulos}
    enlaces.update(inicio=inicio, nosotros=f'{inicio}#nosotros')
    return {
        'portada_estatica': True,
        'portal_url': url,
        'portal_clave': clave,
        'portal_modulos': modulos,
        'portal_enlaces': enlaces,
    }
