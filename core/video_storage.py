from pathlib import Path
from uuid import uuid4

from django.core.files.storage import storages


TIPOS_VIDEO = {'mp4': 'video/mp4', 'webm': 'video/webm'}


def almacenamiento_videos():
    return storages['videos']


def ruta_video(instance, filename):
    return f'videos/{uuid4().hex}{Path(filename).suffix.lower()}'
