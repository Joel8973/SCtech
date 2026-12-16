const portal = document.querySelector('[data-portal-url]');
const rutaStorage = '/storage/v1';
const bucket = 'sctech-videos';
const limiteBytes = 50_000_000;

function validarRuta(ruta) {
    if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(mp4|webm)$/.test(ruta)) {
        throw new Error('La ruta del video no es válida.');
    }
    return bucket + '/' + ruta;
}

function cabeceras(token) {
    const headers = {apikey: portal.dataset.portalClave};
    if (token) headers.Authorization = 'Bearer ' + token;
    return headers;
}

export function prepararVideo(archivo) {
    if (archivo.size === 0 || archivo.size > limiteBytes) {
        throw new Error('Selecciona un video de hasta 50 MB que no esté vacío.');
    }
    const extension = archivo.name.toLowerCase().split('.').at(-1);
    if (!['mp4', 'webm'].includes(extension) || (archivo.type && archivo.type !== 'video/' + extension)) {
        throw new Error('Selecciona un archivo de video MP4 o WebM.');
    }
    return crypto.randomUUID() + '.' + extension;
}

export function subirVideo(archivo, ruta, token, progreso) {
    const objeto = validarRuta(ruta);
    return new Promise((resolve, reject) => {
        const subida = new XMLHttpRequest();
        subida.upload.onprogress = evento => {
            if (evento.lengthComputable) progreso(evento.loaded / evento.total);
        };
        subida.open('POST', portal.dataset.portalUrl + rutaStorage + '/object/' + objeto);
        subida.timeout = 600_000;
        for (const [nombre, valor] of Object.entries(cabeceras(token))) subida.setRequestHeader(nombre, valor);
        subida.setRequestHeader('Content-Type', 'video/' + ruta.split('.').at(-1));
        subida.setRequestHeader('x-upsert', 'false');
        subida.onload = () => {
            if (subida.status >= 200 && subida.status < 300) resolve();
            else if (subida.status === 413) reject(new Error('El video supera el límite configurado en Supabase.'));
            else reject(new Error('Supabase rechazó el video. Revisa los permisos y la configuración de Storage.'));
        };
        subida.onerror = subida.ontimeout = () => reject(new Error('La subida se interrumpió. Vuelve a intentarlo.'));
        subida.send(archivo);
    });
}

export async function borrarVideo(ruta, token) {
    const objeto = validarRuta(ruta);
    const respuesta = await fetch(portal.dataset.portalUrl + rutaStorage + '/object/' + objeto, {
        method: 'DELETE',
        headers: cabeceras(token),
    });
    if (!respuesta.ok && respuesta.status !== 404) throw new Error('No se pudo retirar el archivo anterior.');
}

export async function firmarVideo(ruta, token) {
    const objeto = validarRuta(ruta);
    const respuesta = await fetch(portal.dataset.portalUrl + rutaStorage + '/object/sign/' + objeto, {
        method: 'POST',
        headers: {...cabeceras(token), 'Content-Type': 'application/json'},
        body: JSON.stringify({expiresIn: 3600}),
        cache: 'no-store',
    });
    if (!respuesta.ok) throw new Error('No se pudo abrir el video.');
    const {signedURL} = await respuesta.json();
    if (typeof signedURL !== 'string' || !signedURL.startsWith('/object/sign/' + objeto + '?')) {
        throw new Error('Supabase no devolvió un enlace de reproducción válido.');
    }
    return portal.dataset.portalUrl + rutaStorage + signedURL;
}
