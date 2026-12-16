import { actualizarPublicaciones, agregar, rutaPublicaciones, solicitar } from './publicaciones.js';
import { borrarVideo, prepararVideo, subirVideo } from './videos-subidos.js';

(() => {
    const el = id => document.getElementById(id);
    const dialog = el('gestion'), login = el('acceso'), form = el('ficha');
    const campoVideo = el('campo-video'), archivo = el('video-local'), retirar = el('retirar-video');
    const progreso = el('progreso-video'), estado = el('estado');
    let token = '', editing = null;
    let ocupado = false;
    let subidaHabilitada = false;
    let nuevoId = null;

    function api(ruta, metodo, datos, sesion = token) {
        return solicitar(ruta, metodo, datos, sesion);
    }

    function salir() {
        const old = token;
        token = '';
        subidaHabilitada = false;
        form.reset();
        login.reset();
        el('registros').replaceChildren();
        el('editor').hidden = true;
        login.hidden = false;
        el('estado').textContent = '';
        if (old) api('/auth/v1/logout?scope=local', 'POST', undefined, old).catch(() => {});
    }

    function actualizarCampoVideo() {
        const aceptaVideo = ['videos', 'podcasts'].includes(form.elements.seccion.value);
        const videoGuardado = Boolean(editing?.archivo_video);
        campoVideo.hidden = !aceptaVideo && !videoGuardado;
        archivo.disabled = !aceptaVideo || !subidaHabilitada;
        el('video-guardado').hidden = !videoGuardado;
        el('opcion-retirar-video').hidden = !videoGuardado;
        el('ayuda-video').textContent = !subidaHabilitada
            ? 'La subida se habilita al ejecutar videos.sql en Supabase.'
            : aceptaVideo ? 'MP4 o WebM, hasta 50 MB. El archivo se sube al guardar.'
            : 'Para mover la publicación a esta sección, retira el video guardado.';
    }

    function cambiarOcupado(guardando) {
        ocupado = guardando;
        form.inert = guardando;
        el('registros').inert = guardando;
        el('cerrar').disabled = guardando;
        el('salir').disabled = guardando;
        if (!guardando) progreso.hidden = true;
    }

    async function registros() {
        const session = token;
        const rows = await api(rutaPublicaciones + '?order=creada.desc');
        if (!session || session !== token) return;
        const list = el('registros');
        list.replaceChildren();
        for (const row of rows) {
            const line = agregar(list, 'p', (row.publicada ? 'Publicada · ' : 'Borrador · ') + row.titulo);
            agregar(line, 'button', 'Editar').onclick = () => {
                form.reset();
                editing = row;
                for (const key of ['titulo','resumen','contenido','enlace','seccion']) {
                    form.elements[key].value = row[key];
                }
                form.elements.publicada.checked = row.publicada;
                actualizarCampoVideo();
                form.elements.titulo.focus();
            };
            agregar(line, 'button', 'Eliminar').onclick = () => {
                if (confirm('¿Eliminar «' + row.titulo + '»?')) guardar('DELETE', row);
            };
        }
    }

    async function guardar(method, registro, data) {
        if (!token || ocupado) return;
        const sesion = token;
        const anterior = registro?.archivo_video;
        const seleccionado = method !== 'DELETE' && !archivo.disabled ? archivo.files[0] : null;
        const retirarVideo = method !== 'DELETE' && anterior && retirar.checked;
        if (method !== 'DELETE' && anterior && archivo.disabled && !retirarVideo && subidaHabilitada) {
            estado.textContent = 'Marca Retirar el video guardado antes de mover la publicación.';
            return;
        }
        let rutaNueva;
        try {
            if (seleccionado) rutaNueva = prepararVideo(seleccionado);
        } catch (error) {
            estado.textContent = error.message;
            return;
        }
        cambiarOcupado(true);
        try {
            if (rutaNueva) {
                progreso.value = 0;
                progreso.hidden = false;
                estado.textContent = 'Subiendo video…';
                await subirVideo(seleccionado, rutaNueva, sesion, valor => progreso.value = valor);
                data.archivo_video = rutaNueva;
            } else if (retirarVideo) {
                data.archivo_video = null;
            }
            estado.textContent = 'Guardando cambios…';
            const filtro = new URLSearchParams();
            if (registro) {
                filtro.set('id', 'eq.' + registro.id);
                if (subidaHabilitada && (method === 'DELETE' || rutaNueva || retirarVideo)) {
                    filtro.set('archivo_video', anterior ? 'eq.' + anterior : 'is.null');
                }
            } else {
                nuevoId ??= crypto.randomUUID();
                data.id = nuevoId;
            }
            const resultado = await api(rutaPublicaciones + (registro ? '?' + filtro : ''), method, data, sesion);
            if (registro && !resultado?.length) {
                throw new Error('La publicación cambió. Abre el registro actualizado antes de intentarlo otra vez.');
            }

            let avisoArchivo = '';
            if (anterior && (method === 'DELETE' || rutaNueva || retirarVideo)) {
                await borrarVideo(anterior, sesion).catch(() => {
                    avisoArchivo = ' El archivo anterior quedó pendiente de retirar de Storage.';
                });
            }
            if (method !== 'DELETE' || editing?.id === registro.id) form.reset();
            const mensaje = method === 'DELETE' ? 'Publicación eliminada.'
                : data.publicada ? 'Publicación guardada como visible al público.'
                : 'Borrador guardado. Solo es visible en Administrar.';
            const portadaActualizada = await actualizarPublicaciones();
            estado.textContent = (portadaActualizada
                ? mensaje
                : mensaje + ' No se pudo actualizar la portada. Recarga la página.') + avisoArchivo;
            await registros().catch(() => {
                estado.textContent += ' Vuelve a abrir Administrar para actualizar la lista.';
            });
        } catch (error) {
            // Storage solo permite retirar un archivo cuando ninguna publicación lo referencia.
            if (rutaNueva) await borrarVideo(rutaNueva, sesion).catch(() => {});
            estado.textContent = error.message + ' Revisa el listado antes de volver a guardar.';
        } finally {
            cambiarOcupado(false);
        }
    }

    el('abrir-panel').onclick = () => dialog.showModal();
    el('cerrar').onclick = () => dialog.close();
    dialog.oncancel = event => { if (ocupado) event.preventDefault(); };
    dialog.onclose = salir;
    el('salir').onclick = salir;
    login.onsubmit = async event => {
        event.preventDefault();
        const button = login.querySelector('button');
        button.disabled = true;
        try {
            const credentials = Object.fromEntries(new FormData(login));
            const session = await api('/auth/v1/token?grant_type=password', 'POST', credentials, '');
            token = session.access_token;
            login.reset();
            if (!dialog.open || !(await api('/rest/v1/rpc/sctech_admin', 'POST', {}))) throw new Error();
            const [habilitada] = await Promise.all([
                api(rutaPublicaciones + '?select=archivo_video&limit=1').then(() => true, () => false),
                registros(),
            ]);
            if (!token) return;
            subidaHabilitada = habilitada;
            login.hidden = true;
            el('editor').hidden = false;
            estado.textContent = '';
            actualizarCampoVideo();
        } catch {
            salir();
            el('estado').textContent = 'No se pudo entrar. Comprueba tus credenciales y permisos.';
        } finally {
            button.disabled = false;
        }
    };
    form.onreset = () => {
        editing = null;
        nuevoId = null;
        queueMicrotask(actualizarCampoVideo);
    };
    form.elements.seccion.onchange = actualizarCampoVideo;
    archivo.onchange = () => { if (archivo.files.length) retirar.checked = false; };
    retirar.onchange = () => { if (retirar.checked) archivo.value = ''; };
    form.onsubmit = event => {
        event.preventDefault();
        const data = Object.fromEntries(new FormData(form));
        data.publicada = form.elements.publicada.checked;
        guardar(editing ? 'PATCH' : 'POST', editing, data);
    };
    login.querySelector('button').disabled = false;
})();
