from shutil import copytree, ignore_patterns

from django.conf import settings
from django.contrib.staticfiles.storage import StaticFilesStorage
from django.core.management.base import BaseCommand
from django.template.loader import render_to_string
from django.test import override_settings


from core.models import Publicacion
from core.portal import configuracion_portal, secciones_portada


class RecursosExportados(StaticFilesStorage):
    def __init__(self, prefijo):
        super().__init__(base_url='static/')
        self.prefijo = prefijo

    def url(self, name):
        return self.prefijo + super().url(name)


class Command(BaseCommand):
    help = 'Genera la portada, los módulos y sus recursos en docs/ para GitHub Pages.'

    def handle(self, *args, **options):
        output = settings.BASE_DIR / 'docs'
        portal = configuracion_portal(prefijo='')
        self.exportar_html(output / 'index.html', 'core/inicio.html', {
            **portal,
            'secciones': secciones_portada(),
        }, '')

        if portal:
            contexto_modulos = configuracion_portal(prefijo='../')
            for seccion, titulo in Publicacion.Seccion.choices:
                self.exportar_html(output / seccion / 'index.html', 'core/modulo.html', {
                    **contexto_modulos,
                    'seccion': seccion,
                    'titulo': titulo,
                }, '../')

        copytree(
            settings.BASE_DIR / 'core' / 'static',
            output / 'static',
            dirs_exist_ok=True,
            ignore=ignore_patterns('xd'),
        )
        self.stdout.write(self.style.SUCCESS('Sitio exportado a docs/'))

    def exportar_html(self, destino, plantilla, contexto, prefijo):
        storages = {
            **settings.STORAGES,
            'staticfiles': {
                'BACKEND': 'core.management.commands.exportar_portada.RecursosExportados',
                'OPTIONS': {'prefijo': prefijo},
            },
        }
        with override_settings(STORAGES=storages):
            html = render_to_string(plantilla, {
                **contexto,
                'portada_estatica': True,
                'exportacion': True,
            })
        destino.parent.mkdir(parents=True, exist_ok=True)
        html = '\n'.join(line.rstrip() for line in html.lstrip().splitlines()) + '\n'
        destino.write_text(html, encoding='utf-8')
