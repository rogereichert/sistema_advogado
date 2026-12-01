/* Gaveta de navegação (< lg) */
        (function () {
            var sidebar  = document.getElementById("app-sidebar");
            var backdrop = document.getElementById("app-sidebar-backdrop");
            var toggle   = document.getElementById("app-sidebar-toggle");
            if (!sidebar || !backdrop || !toggle) return;

            var desktop = window.matchMedia("(min-width: 1024px)");

            function setOpen(open, returnFocus) {
                sidebar.dataset.open = open ? "true" : "false";
                toggle.setAttribute("aria-expanded", open ? "true" : "false");
                toggle.setAttribute(
                    "aria-label",
                    open ? "Fechar menu de navegação" : "Abrir menu de navegação"
                );
                backdrop.hidden = !open;
                document.documentElement.classList.toggle("nav-open", open);

                if (open) {
                    var first = sidebar.querySelector("a[href]");
                    if (first) first.focus({ preventScroll: true });
                } else if (returnFocus) {
                    toggle.focus();
                }
            }

            toggle.addEventListener("click", function () {
                setOpen(sidebar.dataset.open !== "true");
            });

            backdrop.addEventListener("click", function () {
                setOpen(false, true);
            });

            document.addEventListener("keydown", function (event) {
                if (event.key === "Escape" && sidebar.dataset.open === "true") {
                    setOpen(false, true);
                }
            });

            sidebar.addEventListener("click", function (event) {
                if (event.target.closest("a[href]") && !desktop.matches) {
                    setOpen(false);
                }
            });

            /* ao voltar para desktop, garante estado limpo */
            var onChange = function (e) { if (e.matches) setOpen(false); };
            if (desktop.addEventListener) desktop.addEventListener("change", onChange);
            else desktop.addListener(onChange);
        })();
