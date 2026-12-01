(() => {
  "use strict";
  const key = "lexcontrol.theme";
  const root = document.documentElement;
  let theme = "light";
  try { if (localStorage.getItem(key) === "dark") theme = "dark"; } catch (_) {}
  root.dataset.theme = theme;
  document.addEventListener("DOMContentLoaded", () => {
    const button = document.getElementById("theme-toggle");
    if (!button) return;
    const update = () => button.setAttribute("aria-pressed", String(root.dataset.theme === "dark"));
    update();
    button.addEventListener("click", () => {
      root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
      try { localStorage.setItem(key, root.dataset.theme); } catch (_) {}
      update();
    });
  });
})();
