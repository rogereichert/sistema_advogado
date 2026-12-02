"use strict";
(() => {
  const root = document.getElementById('lc-client-portfolio');
  const form = document.getElementById('client-search-form');
  const density = document.getElementById('lc-density');
  if (!root || !form || !density) return;
  try { density.value = localStorage.getItem('lc-client-density') === 'compact' ? 'compact' : 'normal'; } catch (_) {}
  root.dataset.density = density.value;
  density.addEventListener('change', () => {
    root.dataset.density = density.value;
    try { localStorage.setItem('lc-client-density', density.value); } catch (_) {}
  });
  form.querySelectorAll('select[name]').forEach(select => select.addEventListener('change', () => form.requestSubmit()));
})();
