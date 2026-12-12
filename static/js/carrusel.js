document.addEventListener("DOMContentLoaded", function () {
    const wrapper = document.getElementById("mainCarousel");
    const track = document.getElementById("carouselTrack");
    const dots = document.querySelectorAll("#carouselDots .carousel-dot");
    const prev = document.getElementById("carouselPrev");
    const next = document.getElementById("carouselNext");
    if (!wrapper || !track) return;

    const total = track.querySelectorAll(".carousel-slide").length;
    let current = 0;
    let timer;

    function goTo(idx) {
        if (total < 2) return;
        current = (idx + total) % total;
        track.style.transform = `translateX(-${current * 100}%)`;
        dots.forEach((dot, i) => dot.classList.toggle("active", i === current));
    }

    function stopAuto() { clearInterval(timer); }
    function startAuto() {
        stopAuto();
        if (total > 1) timer = setInterval(() => goTo(current + 1), 4000);
    }

    if (prev) prev.addEventListener("click", () => { goTo(current - 1); startAuto(); });
    if (next) next.addEventListener("click", () => { goTo(current + 1); startAuto(); });
    dots.forEach(dot => dot.addEventListener("click", () => {
        goTo(Number(dot.dataset.index));
        startAuto();
    }));
    wrapper.addEventListener("mouseenter", stopAuto);
    wrapper.addEventListener("mouseleave", startAuto);
    startAuto();

    const modal = document.getElementById("modalCarrusel");
    const form = document.getElementById("formCarrusel");
    const abrir = document.getElementById("abrirModalCarrusel");
    const cerrar = document.getElementById("cerrarModalCarrusel");
    const cancelar = document.getElementById("cancelarModalCarrusel");
    const guardar = document.getElementById("guardarModalCarrusel");
    const input = document.getElementById("fotosCarrusel");
    const error = document.getElementById("errorCarrusel");
    if (!modal || !form || !abrir || !cerrar || !cancelar || !guardar || !input || !error) return;

    const checks = Array.from(form.querySelectorAll('[name="conservar_carrusel"]'));
    const max = Number(input.dataset.maxArchivos);
    let enviando = false;

    function actualizarEstado() {
        const conservadas = checks.filter(check => check.checked).length;
        input.dataset.actuales = String(conservadas);
        checks.forEach(check => {
            check.closest("[data-tarjeta-carrusel]").style.opacity = check.checked ? "1" : "0.45";
        });
        input.dispatchEvent(new Event("actualizar-selector"));
        error.textContent = "";
        return conservadas;
    }

    function reiniciar() {
        form.reset();
        input.dispatchEvent(new Event("reiniciar-selector"));
        actualizarEstado();
    }

    function cerrarEditor() {
        if (enviando) return;
        reiniciar();
        modal.style.display = "none";
        startAuto();
        abrir.focus();
    }

    abrir.addEventListener("click", () => {
        reiniciar();
        stopAuto();
        modal.style.display = "flex";
        cerrar.focus();
    });
    cerrar.addEventListener("click", cerrarEditor);
    cancelar.addEventListener("click", cerrarEditor);
    modal.addEventListener("click", event => {
        if (event.target === modal) cerrarEditor();
    });
    document.addEventListener("keydown", event => {
        if (event.key === "Escape" && modal.style.display === "flex") cerrarEditor();
    });
    checks.forEach(check => check.addEventListener("change", actualizarEstado));
    input.addEventListener("change", () => { error.textContent = ""; });

    form.addEventListener("submit", event => {
        const cantidad = checks.filter(check => check.checked).length + input.files.length;
        if (enviando || cantidad < 1 || cantidad > max) {
            event.preventDefault();
            if (!enviando) error.textContent = `Debes conservar entre 1 y ${max} imágenes.`;
            return;
        }
        if (Array.from(input.files).some(file => file.size === 0 || file.size > 10 * 1024 * 1024)) {
            event.preventDefault();
            error.textContent = "Cada imagen debe pesar como máximo 10 MB y no estar vacía.";
            return;
        }
        enviando = true;
        guardar.disabled = true;
        cancelar.disabled = true;
        cerrar.disabled = true;
        guardar.textContent = "Guardando...";
    });
});
