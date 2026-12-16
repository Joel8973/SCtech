import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .models import Publicacion


def secciones_portada():
    publicadas = Publicacion.objects.filter(publicada=True)
    return [
        {'seccion': seccion, 'titulo': titulo, 'publicaciones': publicadas.filter(seccion=seccion)[:3]}
        for seccion, titulo in Publicacion.Seccion.choices
    ]


def portada():
    contexto = {'secciones': secciones_portada()}
    archivo = settings.BASE_DIR / 'supabase' / 'publico.json'
    if archivo.exists():
        datos = json.loads(archivo.read_text(encoding='utf-8'))
        url = datos['url'].rstrip('/')
        clave = datos['clave']
        if not (re.fullmatch(r'https://[a-z0-9-]+\.supabase\.co', url)
                and re.fullmatch(r'sb_publishable_[\w-]+', clave)):
            raise ImproperlyConfigured('Comprueba la URL y la clave pública de Supabase.')
        contexto.update(portada_estatica=True, portal_url=url, portal_clave=clave)
    return contexto
