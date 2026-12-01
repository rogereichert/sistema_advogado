(() => {
 const button = document.getElementById('lc-sidebar-collapse');
 const sidebar = document.getElementById('app-sidebar');
 if (!button || !sidebar) return;
 const key = 'lexcontrol.sidebar.collapsed';
 const root = document.documentElement;
 let collapsed = false;
 try { collapsed = localStorage.getItem(key) === 'true'; } catch (_) {}
 sidebar.querySelectorAll('nav a, form button[type="submit"]').forEach(link => {
   const label = link.querySelector('.lc-nav-label');
   if (label) { link.title = label.textContent.trim(); link.setAttribute('aria-label', link.title); }
 });
 function apply() {
   root.classList.toggle('lc-sidebar-collapsed',collapsed);
   button.setAttribute('aria-expanded',String(!collapsed));
   button.title = collapsed ? 'Expandir menu lateral' : 'Recolher menu lateral';
   button.setAttribute('aria-label',button.title);
 }
 button.addEventListener('click',() => {collapsed = !collapsed; apply(); try {localStorage.setItem(key,String(collapsed));} catch (_) {}});
 apply();
})();
