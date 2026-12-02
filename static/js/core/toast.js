(() => {
    'use strict';
    const key = 'lexcontrol.toast.pending.v1';
    const types = {success: '✓', error: '!', warning: '!', info: 'i'};
    function show(options = {}) {
        const type = Object.hasOwn(types, options.type) ? options.type : 'info';
        let region = document.getElementById('lc-toast-region');
        if (!region) {
            region = document.createElement('div');
            region.id = 'lc-toast-region';
            region.setAttribute('aria-label', 'Mensagens do sistema');
            document.body.append(region);
        }
        const card = document.createElement('section');
        card.className = `lc-toast lc-toast--${type}`;
        const symbol = document.createElement('span');
        symbol.className = 'lc-toast-symbol';
        symbol.setAttribute('aria-hidden', 'true');
        symbol.textContent = types[type];
        const content = document.createElement('div');
        content.className = 'lc-toast-content';
        const announcement = document.createElement('div');
        announcement.setAttribute('role', type === 'error' ? 'alert' : 'status');
        announcement.setAttribute('aria-atomic', 'true');
        const title = document.createElement('strong');
        const message = document.createElement('p');
        announcement.append(title, message);
        content.append(announcement);
        if (options.url) {
            try {
                const url = new URL(options.url, location.href);
                if (url.origin === location.origin && /^https?:$/.test(url.protocol)) {
                    const link = document.createElement('a');
                    link.href = url.href;
                    link.textContent = options.action || 'Visualizar';
                    content.append(link);
                }
            } catch (_) { /* Ignore invalid action URLs. */ }
        }
        const close = document.createElement('button');
        close.type = 'button';
        close.className = 'lc-toast-close';
        close.setAttribute('aria-label', 'Fechar mensagem');
        close.textContent = '×';
        card.append(symbol, content, close);
        region.append(card);
        requestAnimationFrame(() => {
            title.textContent = options.title || 'Informação';
            message.textContent = options.message || '';
        });
        let timer, remaining = 10000, started = 0, hovered = false, focused = false;
        const dismiss = () => { clearTimeout(timer); card.remove(); };
        function pause() {
            if (timer) { clearTimeout(timer); timer = null; remaining -= performance.now() - started; }
        }
        function resume() {
            if (type === 'error' || type === 'warning' || hovered || focused || timer) return;
            started = performance.now();
            timer = setTimeout(dismiss, Math.max(remaining, 0));
        }
        close.addEventListener('click', dismiss);
        card.addEventListener('mouseenter', () => { hovered = true; pause(); });
        card.addEventListener('mouseleave', () => { hovered = false; resume(); });
        card.addEventListener('focusin', () => { focused = true; pause(); });
        card.addEventListener('focusout', e => { if (!card.contains(e.relatedTarget)) { focused = false; resume(); } });
        resume();
    }
    function reloadWith(options) {
        try { sessionStorage.setItem(key, JSON.stringify(options)); }
        catch (_) {
            // If storage is unavailable, acknowledge the confirmed save before refreshing.
            window.alert(`${options.title}\n${options.message || ''}`);
        }
        location.reload();
    }
    window.LexToast = {show, reloadWith};
    try {
        const pending = sessionStorage.getItem(key);
        if (pending) { sessionStorage.removeItem(key); show(JSON.parse(pending)); }
    } catch (_) { /* Storage may be disabled. */ }
})();
