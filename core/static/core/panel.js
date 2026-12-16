import { actualizarPublicaciones, agregar, rutaPublicaciones, solicitar } from './publicaciones.js';

(() => {
    const el = id => document.getElementById(id);
    const dialog = el('gestion'), login = el('acceso'), form = el('ficha');
    let token = '', editing = null;

    function api(ruta, metodo, datos, sesion = token) {
        return solicitar(ruta, metodo, datos, sesion);
    }

    function salir() {
        const old = token;
        token = '';
        form.reset();
        login.reset();
        el('registros').replaceChildren();
        el('editor').hidden = true;
        login.hidden = false;
        el('estado').textContent = '';
        if (old) api('/auth/v1/logout?scope=local', 'POST', undefined, old).catch(() => {});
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
                editing = row.id;
                for (const key of ['titulo','resumen','contenido','enlace','seccion']) {
                    form.elements[key].value = row[key];
                }
                form.elements.publicada.checked = row.publicada;
                form.elements.titulo.focus();
            };
            agregar(line, 'button', 'Eliminar').onclick = () => {
                if (confirm('¿Eliminar «' + row.titulo + '»?')) guardar('DELETE', row.id);
            };
        }
    }

    async function guardar(method, id, data) {
        const submit = form.querySelector('button');
        if (!token || submit.disabled) return;
        submit.disabled = true;
        try {
            const result = await api(rutaPublicaciones + (id ? '?id=eq.' + id : ''), method, data);
            if (id && !result.length) throw new Error();
            if (method !== 'DELETE' || editing === id) form.reset();
            const mensaje = method === 'DELETE' ? 'Publicación eliminada.'
                : data.publicada ? 'Publicación guardada como visible al público.'
                : 'Borrador guardado. Solo es visible en Administrar.';
            const portadaActualizada = await actualizarPublicaciones();
            el('estado').textContent = portadaActualizada
                ? mensaje
                : mensaje + ' No se pudo actualizar la portada. Recarga la página.';
            await registros().catch(() => {
                el('estado').textContent += ' Vuelve a abrir Administrar para actualizar la lista.';
            });
        } catch {
            el('estado').textContent = 'No se pudo confirmar el cambio. Revisa tu sesión y la conexión.';
        } finally {
            submit.disabled = false;
        }
    }

    el('abrir-panel').onclick = () => dialog.showModal();
    el('cerrar').onclick = () => dialog.close();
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
            await registros();
            if (!token) return;
            login.hidden = true;
            el('editor').hidden = false;
            el('estado').textContent = '';
        } catch {
            salir();
            el('estado').textContent = 'No se pudo entrar. Comprueba tus credenciales y permisos.';
        } finally {
            button.disabled = false;
        }
    };
    form.onreset = () => editing = null;
    form.onsubmit = event => {
        event.preventDefault();
        const data = Object.fromEntries(new FormData(form));
        data.publicada = form.elements.publicada.checked;
        guardar(editing ? 'PATCH' : 'POST', editing, data);
    };
    login.querySelector('button').disabled = false;
})();
