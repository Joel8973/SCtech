(() => {
    const {url, clave} = document.currentScript.dataset;
    const el = id => document.getElementById(id);
    const dialog = el('gestion'), login = el('acceso'), form = el('ficha');
    const table = '/rest/v1/sctech_publicaciones';
    let token = '', editing = null;

    async function api(path, method = 'GET', data, auth = token) {
        const headers = {apikey: clave, 'Content-Type': 'application/json'};
        if (auth) headers.Authorization = 'Bearer ' + auth;
        if (method === 'PATCH' || method === 'DELETE') headers.Prefer = 'return=representation';
        const response = await fetch(url + path, {
            method, headers, body: JSON.stringify(data), cache: 'no-store'
        });
        if (!response.ok) throw new Error('Solicitud rechazada');
        const text = await response.text();
        return text ? JSON.parse(text) : null;
    }

    function add(parent, tag, text, style = '') {
        const node = document.createElement(tag);
        node.textContent = text;
        node.className = style;
        parent.append(node);
        return node;
    }

    async function portada() {
        const lists = document.querySelectorAll('[data-lista]');
        try {
            const rows = await api(table + '?publicada=eq.true&order=creada.desc', 'GET', undefined, '');
            for (const list of lists) {
                list.replaceChildren();
                const items = rows.filter(row => row.seccion === list.dataset.lista);
                if (!items.length) {
                    list.textContent = 'Todavía no hay publicaciones en esta sección.';
                    continue;
                }
                const grid = add(list, 'div', '', 'grid-tarjetas');
                for (const row of items) {
                    const body = add(add(grid, 'article', '', 'tarjeta'), 'div', '', 'tarjeta-contenido');
                    add(body, 'span', list.closest('section').querySelector('h2').textContent, 'categoria');
                    add(body, 'h3', row.titulo);
                    add(body, 'p', row.resumen);
                    if (row.contenido) {
                        const details = add(body, 'details', '');
                        add(details, 'summary', 'Leer más');
                        add(details, 'p', row.contenido);
                    }
                    if (row.enlace.startsWith('https://')) {
                        add(body, 'a', 'Abrir recurso', 'enlace-contenido').href = row.enlace;
                    }
                }
            }
            return true;
        } catch {
            lists.forEach(list => {
                if (!list.querySelector('article')) list.textContent = 'No se pudo cargar el contenido. Recarga la página.';
            });
            return false;
        }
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
        const rows = await api(table + '?order=creada.desc');
        if (!session || session !== token) return;
        const list = el('registros');
        list.replaceChildren();
        for (const row of rows) {
            const line = add(list, 'p', (row.publicada ? 'Publicada · ' : 'Borrador · ') + row.titulo);
            add(line, 'button', 'Editar').onclick = () => {
                editing = row.id;
                for (const key of ['titulo','resumen','contenido','enlace','seccion']) {
                    form.elements[key].value = row[key];
                }
                form.elements.publicada.checked = row.publicada;
                form.elements.titulo.focus();
            };
            add(line, 'button', 'Eliminar').onclick = () => {
                if (confirm('¿Eliminar «' + row.titulo + '»?')) guardar('DELETE', row.id);
            };
        }
    }

    async function guardar(method, id, data) {
        const submit = form.querySelector('button');
        if (!token || submit.disabled) return;
        submit.disabled = true;
        try {
            const result = await api(table + (id ? '?id=eq.' + id : ''), method, data);
            if (id && !result.length) throw new Error();
            if (method !== 'DELETE' || editing === id) form.reset();
            const mensaje = method === 'DELETE' ? 'Publicación eliminada.'
                : data.publicada ? 'Publicación guardada como visible al público.'
                : 'Borrador guardado. Solo es visible en Administrar.';
            const portadaActualizada = await portada();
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
    portada();
})();
