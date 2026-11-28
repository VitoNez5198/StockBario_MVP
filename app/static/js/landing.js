document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) {
    window.lucide.createIcons();
  }

  // 1. Scroll progress bar + Navbar transparente -> blanca
  const nav = document.getElementById("cw-nav");
  const progressBar = document.getElementById("scroll-progress");

  function onScroll() {
    const scrollTop = window.scrollY || document.documentElement.scrollTop;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    const pct = docHeight > 0 ? Math.min(100, (scrollTop / docHeight) * 100) : 0;
    if (progressBar) progressBar.style.width = `${pct}%`;
    if (nav) nav.classList.toggle("scrolled", scrollTop > 40);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // 2. Palabra rotatoria en Hero ("ordenado." / "sin mermas." / "al dia.")
  const rotateEl = document.getElementById("hero-rotate-word");
  if (rotateEl) {
    const words = ["ordenado.", "sin mermas.", "al día.", "en control."];
    let idx = 0;
    setInterval(() => {
      rotateEl.classList.add("out");
      setTimeout(() => {
        idx = (idx + 1) % words.length;
        rotateEl.textContent = words[idx];
        rotateEl.classList.remove("out");
        rotateEl.classList.add("in");
        requestAnimationFrame(() => {
          requestAnimationFrame(() => {
            rotateEl.classList.remove("in");
          });
        });
      }, 360);
    }, 3200);
  }

  // 3. Animaciones de entrada al hacer scroll
  const reveals = Array.from(document.querySelectorAll(".reveal"));
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            const delay = Number(entry.target.dataset.delay || 0);
            setTimeout(() => entry.target.classList.add("visible"), delay);
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -30px 0px" }
    );
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add("visible"));
  }

  // 4. Carrusel interactivo de 4 etapas
  const stageCards = Array.from(document.querySelectorAll(".cw-stage-card"));
  const stageDots = Array.from(document.querySelectorAll(".cw-dot"));
  let activeStage = 1;

  function setStage(index) {
    activeStage = (index + stageCards.length) % stageCards.length;
    stageCards.forEach((c, i) => c.classList.toggle("active", i === activeStage));
    stageDots.forEach((d, i) => d.classList.toggle("active", i === activeStage));
  }

  stageCards.forEach((card, i) => card.addEventListener("click", () => setStage(i)));
  stageDots.forEach((dot, i) => dot.addEventListener("click", () => setStage(i)));
  const prevBtn = document.getElementById("stage-prev");
  const nextBtn = document.getElementById("stage-next");
  if (prevBtn) prevBtn.addEventListener("click", () => setStage(activeStage - 1));
  if (nextBtn) nextBtn.addEventListener("click", () => setStage(activeStage + 1));

  // 5. Calculadora interactiva de Plan Unico + Ahorro estimado
  const sliderLocales = document.getElementById("calc-locales");
  const sliderMerma = document.getElementById("calc-merma");
  const valLocales = document.getElementById("calc-locales-val");
  const valMerma = document.getElementById("calc-merma-val");
  const planPriceEl = document.getElementById("calc-price");
  const planDescEl = document.getElementById("calc-price-desc");
  const savingEl = document.getElementById("calc-saving");

  function fmtCLP(n) {
    return "$" + Math.round(n).toLocaleString("es-CL");
  }

  function updateCalc() {
    if (!sliderLocales || !sliderMerma) return;
    const locales = Number(sliderLocales.value);
    const merma = Number(sliderMerma.value);
    const precio = 14990 + (locales - 1) * 9990;
    const ahorroMensual = Math.round(merma * 0.75) * locales;

    valLocales.textContent = locales === 1 ? "1 local" : `${locales} locales`;
    valMerma.textContent = fmtCLP(merma);
    planPriceEl.textContent = fmtCLP(precio);
    planDescEl.textContent =
      locales === 1
        ? "1 local incluido · IVA incluido · 30 días gratis"
        : `1 local base + ${locales - 1} sucursal(es) extra · 30 días gratis`;
    savingEl.innerHTML = `Con alertas FEFO y ofertas rápidas podrías recuperar aprox. <strong>${fmtCLP(ahorroMensual)}/mes</strong> en merma.`;
  }

  if (sliderLocales && sliderMerma) {
    sliderLocales.addEventListener("input", updateCalc);
    sliderMerma.addEventListener("input", updateCalc);
    updateCalc();
  }

  document.querySelectorAll(".cw-chip-opt").forEach((btn) => {
    btn.addEventListener("click", () => btn.classList.toggle("active"));
  });

  // 6. Acordeon FAQ suave
  document.querySelectorAll(".faq-q").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = btn.closest(".faq-item");
      const wasOpen = item.classList.contains("open");
      document.querySelectorAll(".faq-item").forEach((el) => el.classList.remove("open"));
      if (!wasOpen) item.classList.add("open");
    });
  });
});
