import { firmarVideo } from './videos-subidos.js';

const portal = document.querySelector('[data-portal-url]');
export const rutaPublicaciones = '/rest/v1/sctech_publicaciones';

export async function solicitar(ruta, metodo = 'GET', datos, token) {
    const headers = {apikey: portal.dataset.portalClave};
    if (datos !== undefined) headers['Content-Type'] = 'application/json';
    if (token) headers.Authorization = 'Bearer ' + token;
    if (metodo === 'PATCH' || metodo === 'DELETE') headers.Prefer = 'return=representation';
    const respuesta = await fetch(portal.dataset.portalUrl + ruta, {
        method: metodo,
        headers,
        body: JSON.stringify(datos),
        cache: 'no-store',
    });
    if (!respuesta.ok) throw new Error('Solicitud rechazada');
    const texto = await respuesta.text();
    return texto ? JSON.parse(texto) : null;
}

export function agregar(padre, etiqueta, texto = '', clase = '') {
    const elemento = document.createElement(etiqueta);
    elemento.textContent = texto;
    elemento.className = clase;
    padre.append(elemento);
    return elemento;
}

function enlaceSeguro(valor) {
    try {
        const enlace = new URL(valor);
        return enlace.protocol === 'https:' && !enlace.username && !enlace.password ? enlace : null;
    } catch {
        return null;
    }
}

function fuenteYouTube(enlace) {
    const ruta = enlace.pathname.split('/').filter(Boolean);
    let id;
    if (enlace.hostname === 'youtu.be') {
        id = ruta[0];
    } else if (['youtube.com', 'www.youtube.com', 'm.youtube.com', 'www.youtube-nocookie.com'].includes(enlace.hostname)) {
        if (ruta[0] === 'watch') id = enlace.searchParams.get('v');
        if (['shorts', 'embed', 'live'].includes(ruta[0])) id = ruta[1];
    }
    return /^[\w-]{11}$/.test(id ?? '') ? 'https://www.youtube-nocookie.com/embed/' + id : null;
}

function fuenteMultimedia(enlace) {
    const youtube = fuenteYouTube(enlace);
    if (youtube) return {tipo: 'iframe', src: youtube, clase: 'publicacion-video'};
    const spotify = enlace.hostname === 'open.spotify.com'
        && enlace.pathname.match(/^\/(?:intl-[a-z]+\/)?(?:embed\/)?((?:episode|show)\/[a-zA-Z0-9]+)\/?$/);
    if (spotify) return {tipo: 'iframe', src: 'https://open.spotify.com/embed/' + spotify[1], clase: 'publicacion-spotify'};
    if (/\.(mp4|webm)$/i.test(enlace.pathname)) return {tipo: 'video', src: enlace.href, clase: 'publicacion-video'};
    if (/\.(mp3|m4a|ogg|wav)$/i.test(enlace.pathname)) return {tipo: 'audio', src: enlace.href, clase: ''};
    return null;
}

function agregarReproductor(cuerpo, fuente, publicacion) {
    const detalle = agregar(cuerpo, 'details', '', 'publicacion-detalle');
    agregar(detalle, 'summary', publicacion.seccion === 'podcasts' ? 'Escuchar' : 'Ver video');
    let reproductor;
    let apertura = 0;
    let mensaje;
    detalle.ontoggle = async () => {
        const solicitud = ++apertura;
        mensaje?.remove();
        if (!detalle.open && reproductor) {
            if (fuente.tipo !== 'iframe') {
                reproductor.pause();
                reproductor.removeAttribute('src');
                reproductor.load();
            }
            reproductor.remove();
            reproductor = null;
        }
        if (!detalle.open || reproductor) return;
        try {
            let src = fuente.src;
            if (fuente.archivo) {
                mensaje = agregar(detalle, 'p', 'Cargando video…');
                mensaje.setAttribute('role', 'status');
                src = await firmarVideo(fuente.archivo);
            }
            if (solicitud !== apertura || !detalle.open || !detalle.isConnected) return;
            mensaje?.remove();
            reproductor = crearReproductor({...fuente, src}, publicacion);
            if (fuente.archivo) {
                reproductor.addEventListener('error', () => {
                    if (reproductor && detalle.open) {
                        mensaje = agregar(detalle, 'p', 'No se pudo reproducir. Cierra y vuelve a abrir el reproductor.');
                    }
                }, {once: true});
            }
            detalle.append(reproductor);
        } catch {
            if (solicitud === apertura && detalle.open) {
                if (!mensaje?.isConnected) mensaje = agregar(detalle, 'p');
                mensaje.textContent = 'No se pudo abrir el video. Cierra el reproductor y vuelve a intentarlo.';
            }
        }
    };
}

function crearReproductor(fuente, publicacion) {
    const reproductor = document.createElement(fuente.tipo);
    reproductor.className = ('publicacion-reproductor ' + fuente.clase).trim();
    if (fuente.tipo === 'iframe') {
        reproductor.title = 'Reproductor de ' + publicacion.titulo;
        reproductor.allow = 'encrypted-media; fullscreen; picture-in-picture';
        reproductor.allowFullscreen = true;
        reproductor.referrerPolicy = 'strict-origin-when-cross-origin';
    } else {
        reproductor.controls = true;
        reproductor.preload = 'metadata';
        reproductor.setAttribute('aria-label', publicacion.titulo);
        if (fuente.tipo === 'video') reproductor.playsInline = true;
    }
    reproductor.src = fuente.src;
    return reproductor;
}

function mostrarPublicaciones(lista, publicaciones, catalogo) {
    for (const reproductor of lista.querySelectorAll('audio, video')) reproductor.pause();
    lista.replaceChildren();
    if (!publicaciones.length) return;
    const tarjetas = agregar(lista, 'div', '', 'grid-tarjetas');
    for (const publicacion of publicaciones) {
        const tarjeta = agregar(tarjetas, 'article', '', 'tarjeta');
        const cuerpo = agregar(tarjeta, 'div', '', 'tarjeta-contenido');
        agregar(cuerpo, 'h3', publicacion.titulo);
        if (publicacion.resumen) agregar(cuerpo, 'p', publicacion.resumen);
        if (publicacion.contenido) {
            const detalle = agregar(cuerpo, 'details', '', 'publicacion-detalle');
            agregar(detalle, 'summary', 'Leer más');
            agregar(detalle, 'p', publicacion.contenido);
        }
        const enlace = enlaceSeguro(publicacion.enlace);
        if (publicacion.archivo_video) {
            agregarReproductor(cuerpo, {
                tipo: 'video',
                clase: 'publicacion-video',
                archivo: publicacion.archivo_video,
            }, publicacion);
        } else if (enlace && catalogo && ['videos', 'podcasts'].includes(publicacion.seccion)) {
            const fuente = fuenteMultimedia(enlace);
            if (fuente) agregarReproductor(cuerpo, fuente, publicacion);
        }
        if (enlace) agregar(cuerpo, 'a', 'Abrir recurso', 'enlace-contenido publicacion-externa').href = enlace.href;
    }
}

async function consultarPublicaciones(seccion, limite) {
    const consultas = new URLSearchParams({
        select: '*',
        seccion: 'eq.' + seccion,
        publicada: 'eq.true',
        order: 'creada.desc,id.desc',
        limit: String(limite || 100),
    });
    const pagina = await solicitar(rutaPublicaciones + '?' + consultas);
    if (limite) return pagina;
    const registros = [...pagina];
    let recibidas = pagina.length;
    while (recibidas === 100) {
        consultas.set('offset', String(registros.length));
        const siguiente = await solicitar(rutaPublicaciones + '?' + consultas);
        registros.push(...siguiente);
        recibidas = siguiente.length;
    }
    return registros;
}

const listas = [...document.querySelectorAll('[data-lista]')];
const modulo = document.querySelector('[data-modulo]');
const filtros = modulo?.querySelector('.filtros-modulo');
const estado = modulo?.querySelector('.estado-modulo');
const reintentar = modulo?.querySelector('.reintentar-modulo');
const termino = filtros?.querySelector('input');
const orden = filtros?.querySelector('select');
const compararTitulos = new Intl.Collator('es', {sensitivity: 'base', numeric: true});
let registrosModulo = [];
let carga = 0;

function normalizar(texto) {
    return texto.toLocaleLowerCase('es').normalize('NFD').replace(/\p{M}/gu, '');
}

function filtrar() {
    const palabras = normalizar(termino.value).trim().split(/\s+/).filter(Boolean);
    const resultados = registrosModulo.filter(({titulo, resumen, contenido}) => {
        const texto = normalizar([titulo, resumen, contenido].join(' '));
        return palabras.every(palabra => texto.includes(palabra));
    });
    if (orden.value === 'antiguas') resultados.reverse();
    if (orden.value === 'titulo') resultados.sort((a, b) => compararTitulos.compare(a.titulo, b.titulo));
    mostrarPublicaciones(listas[0], resultados, true);
    if (resultados.length) {
        estado.textContent = resultados.length === 1 ? '1 publicación' : resultados.length + ' publicaciones';
    } else {
        estado.textContent = registrosModulo.length
            ? 'No hay resultados para esta búsqueda.'
            : 'Todavía no hay publicaciones en este módulo.';
    }
}

export async function actualizarPublicaciones() {
    const solicitud = ++carga;
    if (reintentar) reintentar.hidden = true;
    const resultados = await Promise.allSettled(listas.map(lista => consultarPublicaciones(
        lista.dataset.lista, Number(lista.dataset.limite)
    )));
    if (solicitud !== carga) return false;
    resultados.forEach((resultado, indice) => {
        const lista = listas[indice];
        if (resultado.status === 'rejected') {
            if (estado) {
                estado.textContent = 'No se pudieron actualizar las publicaciones.';
                reintentar.hidden = false;
            }
            if (!lista.querySelector('article')) {
                lista.textContent = estado ? '' : 'No se pudo cargar el contenido. Recarga la página.';
            }
            return;
        }
        if (modulo) {
            registrosModulo = resultado.value;
            filtros.hidden = false;
            filtrar();
        } else {
            mostrarPublicaciones(lista, resultado.value, false);
            if (!resultado.value.length) lista.textContent = 'Todavía no hay publicaciones en esta sección.';
        }
    });
    return resultados.every(resultado => resultado.status === 'fulfilled');
}

if (modulo) {
    termino.addEventListener('input', filtrar);
    orden.addEventListener('change', filtrar);
    reintentar.addEventListener('click', actualizarPublicaciones);
}
actualizarPublicaciones();
