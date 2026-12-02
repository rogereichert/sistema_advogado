(() => {
 const chart = document.getElementById('lc-portfolio-chart');
 if (!chart) return;
 const rows = [...chart.querySelectorAll('[data-count]')];
 const counts = rows.map(row => Number(row.dataset.count));
 if (counts.some(n => !Number.isFinite(n) || n < 0)) return;
 const total = counts.reduce((a,b) => a+b,0);
 if (!total) return;
 const palette = ['#b28b47','#6487ab','#9275bb','#369477','#c36b55','#81909e'];
 let start = 0;
 const stops = rows.map((row,i) => {
   const color = palette[i % palette.length];
   const end = start + counts[i] / total * 100;
   row.querySelector('.lc-swatch').style.backgroundColor = color;
   const stop = `${color} ${start}% ${end}%`;
   start = end;
   return stop;
 });
 const donut = chart.querySelector('.lc-donut');
 const center = donut.querySelector('.lc-donut-center');
 const number = center.querySelector('strong');
 const label = center.querySelector('span');
 const gradient = `conic-gradient(${stops.join(',')})`;
 donut.style.background = gradient;
 const original = number.textContent;
 rows.forEach((row,i) => {
   const button = row.querySelector('button');
   if (!button) return;
   button.addEventListener('click', () => {
     const selected = button.getAttribute('aria-pressed') === 'true';
     rows.forEach(r => r.querySelector('button')?.setAttribute('aria-pressed','false'));
     if (selected) { donut.style.background = gradient; number.textContent = original; label.textContent = 'Processos'; return; }
     button.setAttribute('aria-pressed','true');
     const pct = counts[i] / total * 100;
     donut.style.background = `conic-gradient(${palette[i % palette.length]} 0% ${pct}%, var(--lc-soft) ${pct}% 100%)`;
     number.textContent = counts[i];
     label.textContent = `${Math.round(pct)}% do total`;
   });
 });
})();
