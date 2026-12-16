from shutil import copytree, ignore_patterns

from django.conf import settings
from django.core.management.base import BaseCommand
from django.template.loader import render_to_string
from django.test import override_settings


from core.portal import portada


class Command(BaseCommand):
    help = 'Genera la portada estática y sus recursos en docs/ para GitHub Pages.'

    def handle(self, *args, **options):
        output = settings.BASE_DIR / 'docs'
        storages = {
            **settings.STORAGES,
            'staticfiles': {
                'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
                'OPTIONS': {'base_url': 'static/'},
            },
        }
        with override_settings(STORAGES=storages):
            html = render_to_string('core/inicio.html', {
                'portada_estatica': True,
                'exportacion': True,
                **portada(),
            })

        copytree(
            settings.BASE_DIR / 'core' / 'static',
            output / 'static',
            dirs_exist_ok=True,
            ignore=ignore_patterns('xd'),
        )
        html = '\n'.join(line.rstrip() for line in html.lstrip().splitlines()) + '\n'
        (output / 'index.html').write_text(html, encoding='utf-8')
        self.stdout.write(self.style.SUCCESS('Portada exportada a docs/index.html'))
