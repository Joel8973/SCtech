import re
from pathlib import Path
from uuid import uuid4

from django.core.files.storage import storages
from django.http import FileResponse, Http404, HttpResponse


TIPOS_VIDEO = {'mp4': 'video/mp4', 'webm': 'video/webm'}


def almacenamiento_videos():
    return storages['videos']


def ruta_video(instance, filename):
    return f'videos/{uuid4().hex}{Path(filename).suffix.lower()}'


def servir_video_local(request, archivo):
    try:
        stream = archivo.open('rb')
    except FileNotFoundError as error:
        raise Http404 from error

    extension = Path(archivo.name).suffix.lower().lstrip('.')
    respuesta = FileResponse(stream, content_type=TIPOS_VIDEO.get(extension, 'application/octet-stream'))
    respuesta['Accept-Ranges'] = 'bytes'
    rango = None
    if request.method == 'GET' and 'If-Range' not in request.headers:
        rango = re.fullmatch(r'bytes=([0-9]{0,20})-([0-9]{0,20})', request.headers.get('Range', ''), re.I)
    if not rango or not any(rango.groups()):
        return respuesta

    total = int(respuesta['Content-Length'])
    primero, ultimo = rango.groups()
    if primero and ultimo and int(ultimo) < int(primero):
        return respuesta

    if primero:
        inicio = int(primero)
        fin = min(int(ultimo), total - 1) if ultimo else total - 1
    else:
        inicio = max(total - int(ultimo), 0)
        fin = total - 1

    if inicio > fin:
        respuesta.close()
        return HttpResponse(status=416, headers={
            'Accept-Ranges': 'bytes',
            'Content-Range': f'bytes */{total}',
            'Content-Length': '0',
        })

    cantidad = fin - inicio + 1
    stream.seek(inicio)
    # Usar un iterador acotado evita que el servidor envíe el resto del archivo.
    respuesta.streaming_content = leer_tramo(stream, cantidad, respuesta.block_size)
    respuesta.status_code = 206
    respuesta['Content-Range'] = f'bytes {inicio}-{fin}/{total}'
    respuesta['Content-Length'] = str(cantidad)
    return respuesta


def leer_tramo(stream, cantidad, bloque):
    while cantidad:
        datos = stream.read(min(cantidad, bloque))
        if not datos:
            break
        cantidad -= len(datos)
        yield datos
