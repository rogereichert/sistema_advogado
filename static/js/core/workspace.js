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
 chart.querySelector('.lc-donut').style.background = `conic-gradient(${stops.join(',')})`;
})();
