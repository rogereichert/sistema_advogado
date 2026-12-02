(() => {
 "use strict";
 const $=id=>document.getElementById(id), modal=$('dossier-modal'), form=$('dossier-form');
 if(!modal||!form)return;
 const panel=$('dossier-modal-panel'), buttons=[...form.querySelectorAll('[data-dossier-step]')], steps=buttons.map((_,i)=>$('dossier-step-'+i)), cases=[...form.querySelectorAll('.dossier-case')], sections=[...form.querySelectorAll('.dossier-section')], standard=sections.filter(x=>x.value!=='internal_notes'), generate=$('generate-dossier-button');
 let active=0, previous=null, busy=false, hadOverflow=false;
 const checked=xs=>xs.filter(x=>x.checked), label=x=>x.closest('label').querySelector('strong').textContent;
 const error=message=>{ $('dossier-error').textContent=message; $('dossier-error').classList.toggle('hidden',!message); };
 function sync(){
  if($('dossier-count'))$('dossier-count').textContent=`${checked(cases).length} de ${cases.length} selecionados`;
  if($('toggle-dossier-cases'))$('toggle-dossier-cases').textContent=cases.every(x=>x.checked)?'Desmarcar todos':'Marcar todos';
  $('dossier-section-count').textContent=`${checked(sections).length} seções selecionadas`;
  $('dossier-summary-case-count').textContent=String(checked(cases).length).padStart(2,'0');
  $('dossier-summary-section-count').textContent=String(checked(sections).length).padStart(2,'0');
  $('dossier-summary-case-label').textContent=`Conferir casos selecionados (${checked(cases).length})`;
  $('dossier-privacy-state').classList.toggle('is-private',sections.some(x=>x.value==='internal_notes'&&x.checked));
  for(const [id,xs] of [['dossier-summary-sections',sections],['dossier-summary-cases',cases]]){const list=$(id);list.replaceChildren(...checked(xs).map(x=>{const li=document.createElement('li');if(id==='dossier-summary-sections'){const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.setAttribute('fill','none');svg.setAttribute('stroke','currentColor');svg.setAttribute('stroke-width','1.6');const path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d',({client:'M3 5h18v14H3z M6 9h4v5H6z M13 9h5 M13 13h5',cases:'M3 7h18v14H3z M8 7V4h8v3 M3 12h18',history:'M3 12a9 9 0 1 0 3-7 M3 4v8h8 M12 7v6l4 2',movements:'M8 6h13 M8 12h13 M8 18h13 M3 6h2 M3 12h2 M3 18h2',documents:'M3 6h7l2 3h9v11H3z',agenda:'M3 5h18v16H3z M7 2v6 M17 2v6 M3 10h18',internal_notes:'M5 10h14v11H5z M8 10V6a4 4 0 0 1 8 0v4'})[x.value]||'M5 3h14v18H5z');svg.append(path);li.append(svg);const span=document.createElement('span');span.textContent=label(x);li.append(span);const tick=document.createElement('span');tick.className='lcdos-review-tick';tick.setAttribute('aria-hidden','true');tick.textContent='✓';li.append(tick);}else{li.textContent=label(x);}return li;}));}
  $('dossier-summary-private').textContent=sections.some(x=>x.value==='internal_notes'&&x.checked)?'Atenção: observações internas serão incluídas.':'Observações internas não serão incluídas.';
 }
 function show(i,focus=true){active=i;steps.forEach((s,j)=>s.hidden=i!==j);buttons.forEach((b,j)=>{b.classList.toggle('lcdos-complete',j<i);if(i===j)b.setAttribute('aria-current','step');else b.removeAttribute('aria-current');});form.querySelector('.lc-step-progress span').style.width=`${(i+1)*100/3}%`;$('dossier-back').hidden=i===0;$('dossier-next').hidden=i===2;generate.hidden=i!==2;$('dossier-step-label').textContent=`Etapa ${i+1} de 3`;form.querySelector('.lcdos-body').scrollTop=0;error('');sync();if(focus)steps[i].querySelector('h3').focus({preventScroll:true});}
 function validate(){if(!checked(sections).length){show(1);error('Selecione pelo menos uma seção.');return false;}if(checked(sections).some(x=>x.value!=='client')&&!checked(cases).length){show(0);error('Selecione pelo menos um caso para incluir as informações jurídicas escolhidas.');return false;}return true;}
 function go(i){if(i===2&&!validate())return;show(i);}
 function open(){if(busy||!modal.classList.contains('hidden'))return;previous=document.activeElement;hadOverflow=document.body.classList.contains('overflow-hidden');modal.classList.remove('hidden');modal.setAttribute('aria-hidden','false');document.body.classList.add('overflow-hidden');sections.find(x=>x.value==='internal_notes').checked=false;show(0,false);panel.focus();}
 function close(){if(modal.classList.contains('hidden'))return;modal.classList.add('hidden');modal.setAttribute('aria-hidden','true');if(!hadOverflow)document.body.classList.remove('overflow-hidden');error('');previous?.focus();}
 $('open-dossier-modal')?.addEventListener('click',open);for(const id of ['close-dossier-modal','cancel-dossier-modal','dossier-modal-backdrop'])$(id)?.addEventListener('click',close);
 buttons.forEach((b,i)=>b.addEventListener('click',()=>go(i)));$('dossier-back').addEventListener('click',()=>show(active-1));$('dossier-next').addEventListener('click',()=>go(active+1));
 $('toggle-dossier-cases')?.addEventListener('click',()=>{const value=!cases.every(x=>x.checked);cases.forEach(x=>x.checked=value);error('');sync();});
 $('toggle-dossier-sections').addEventListener('click',()=>{standard.forEach(x=>x.checked=x.value==='client'||cases.length>0);error('');sync();});
 form.addEventListener('change',()=>{error('');sync();});
 $('dossier-search')?.addEventListener('input',e=>{const norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();const q=norm(e.target.value.trim());cases.forEach(x=>{const row=x.closest('label');row.hidden=!norm(row.textContent).includes(q);});$('dossier-no-results').hidden=cases.some(x=>!x.closest('label').hidden);});
 form.addEventListener('submit',e=>{if(busy){e.preventDefault();return;}if(active!==2){e.preventDefault();go(Math.min(active+1,2));return;}if(!validate()){e.preventDefault();return;}busy=true;generate.disabled=true;setTimeout(()=>{close();busy=false;generate.disabled=false;},500);});
 document.addEventListener('keydown',e=>{if(modal.classList.contains('hidden'))return;if(e.key==='Escape'){e.preventDefault();close();}if(e.key==='Tab'){const focusable=[...panel.querySelectorAll('button,input,summary,[tabindex="0"]')].filter(x=>!x.disabled&&x.getClientRects().length);if(!focusable.length)return;const first=focusable[0],last=focusable.at(-1);if(e.shiftKey&&(document.activeElement===first||document.activeElement===panel)){e.preventDefault();last.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}}});
 show(0,false);window.ClientDossier={open,close,validate,sync};
})();