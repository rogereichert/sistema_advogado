(() => {
  'use strict';
  document.querySelector('.lc-client-detail')?.addEventListener('click', async (event) => {
    const button = event.target.closest('button[data-lcd-copy]');
    if (!button) return;
    const target = document.getElementById(button.dataset.lcdCopy);
    const value = target?.innerText.trim();
    if (!value) return;
    try {
      await navigator.clipboard.writeText(value);
      window.LexToast?.show({type: 'success', title: 'Copiado com sucesso.', message: button.dataset.lcdLabel + ' copiado para a área de transferência.'});
    } catch (_) {
      window.LexToast?.show({type: 'error', title: 'Não foi possível copiar.', message: 'Selecione o texto e copie manualmente.'});
    }
  });
})();
