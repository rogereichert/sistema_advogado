(() => {
    "use strict";
    const baselines = new WeakMap();
    function snapshot(form) {
        return JSON.stringify(Array.from(new FormData(form).entries()).filter(([key]) => key !== 'csrfmiddlewaretoken'));
    }
    function canClose(form) {
        if (!form || !baselines.has(form)) return true;
        const baseline = baselines.get(form);
        return (baseline !== null && baseline === snapshot(form)) || window.confirm('Descartar as alterações não salvas?');
    }
    function init(form, {editing = false, focusError = false, scroll = null} = {}) {
        if (!form || form.dataset.stepper) return;
        const ids = ['personal', 'address', 'contact', 'notes'];
        const sections = ids.map(id => form.querySelector(`section[aria-labelledby="client-${id}-heading"]`));
        if (sections.some(section => !section)) return;
        const body = sections[0].parentElement;
        const save = form.querySelector('[type="submit"]');
        if (!save || sections.some(section => section.parentElement !== body)) return;
        const groups = [[sections[0]], [sections[1]], [sections[2], sections[3]]];
        const nav = document.createElement('nav');
        nav.className = 'lc-stepper';
        nav.setAttribute('aria-label', editing ? 'Seções da edição' : 'Etapas do cadastro');
        const labels = ['Dados pessoais', 'Endereço', 'Contato e observações'];
        const buttons = labels.map((label, i) => {
            const button = document.createElement('button');
            button.type = 'button';
            button.innerHTML = `<span class="lc-step-number">0${i+1}</span><span>${label}</span>`;
            button.addEventListener('click', () => show(i, true));
            button.setAttribute('aria-controls', `client-${ids[i]}-heading` + (i === 2 ? ' client-notes-heading' : ''));
            button.addEventListener('keydown', event => {
                const target = ({ArrowLeft: (i+2)%3, ArrowRight: (i+1)%3, Home: 0, End: 2})[event.key];
                if (target === undefined) return;
                event.preventDefault(); buttons[target].focus();
            });
            nav.append(button);
            return button;
        });
        const progress = document.createElement('div');
        progress.className = 'lc-step-progress';
        progress.setAttribute('aria-hidden', 'true');
        progress.append(document.createElement('span'));
        nav.append(progress);
        body.before(nav);
        body.classList.add('lc-step-body');
        const separators = Array.from(body.children).filter(el => el.matches('div.border-t'));
        separators.forEach(el => el.hidden = true);
        const back = document.createElement('button');
        const next = document.createElement('button');
        back.type = next.type = 'button';
        back.className = 'lc-step-action'; next.className = 'lc-step-action lc-step-primary';
        back.textContent = '← Voltar'; next.textContent = 'Continuar →';
        save.before(back, next);
        save.parentElement.classList.add('lc-step-actions');
        let active = 0;
        const completed = new Set();
        const refresh = () => buttons.forEach((button, i) => {
            const done = completed.has(i) && !firstInvalid(groups[i]);
            button.querySelector('.lc-step-number').textContent = done && i !== active ? '✓' : `0${i+1}`;
            button.classList.toggle('lc-step-complete', done && i !== active);
            button.setAttribute('aria-label', labels[i] + (done ? ', validada localmente' : ''));
        });
        form.addEventListener('input', () => { completed.delete(active); refresh(); });
        form.addEventListener('change', () => { completed.delete(active); refresh(); });
        function show(index, focus = false) {
            active = index;
            groups.forEach((group, i) => group.forEach(section => section.hidden = i !== index));
            buttons.forEach((button, i) => {
                if (i === index) button.setAttribute('aria-current', 'step');
                else button.removeAttribute('aria-current');
            });
            progress.firstElementChild.style.width = `${(index+1)*100/3}%`;
            body.scrollTop = 0;
            refresh();
            back.hidden = editing || index === 0;
            next.hidden = editing || index === 2;
            save.hidden = !editing && index !== 2;
            if (focus) {
                const heading = groups[index][0].querySelector('h2');
                if (heading) { heading.tabIndex = -1; heading.focus({preventScroll:true}); }
                if (scroll) scroll.scrollTop = 0;
            }
        }
        function firstInvalid(group) {
            return group.flatMap(section => Array.from(section.querySelectorAll('input,select,textarea'))).find(field => field.willValidate && !field.validity.valid);
        }
        function validate(index) {
            const field = firstInvalid(groups[index]);
            if (!field) { completed.add(index); refresh(); return true; }
            show(index); field.reportValidity(); return false;
        }
        back.addEventListener('click', () => show(active-1, true));
        next.addEventListener('click', () => { if (validate(active)) show(active+1, true); });
        form.addEventListener('submit', event => {
            if (!editing && active < 2) {
                event.preventDefault(); event.stopImmediatePropagation();
                if (validate(active)) show(active+1, true);
                return;
            }
            for (let i=0; i<groups.length; i++) {
                if (!validate(i)) { event.preventDefault(); event.stopImmediatePropagation(); return; }
            }
        }, true);
        form.dataset.stepper = 'true';
        const errorIndex = groups.findIndex(group => group.some(section => section.querySelector('[aria-invalid="true"], [role="alert"]')));
        show(focusError && errorIndex >= 0 ? errorIndex : 0);
        baselines.set(form, focusError ? null : snapshot(form));
    }


    window.FormStepper = {init, canClose};
})();
