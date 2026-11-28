document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) {
    window.lucide.createIcons();
  }

  // 1. Barra de progreso y sombra de navbar al hacer scroll
  const nav = document.getElementById("land-nav");
  const progressBar = document.getElementById("scroll-progress");

  function onScroll() {
    const scrollTop = window.scrollY || document.documentElement.scrollTop;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    const pct = docHeight > 0 ? Math.min(100, (scrollTop / docHeight) * 100) : 0;
    if (progressBar) progressBar.style.width = `${pct}%`;
    if (nav) nav.classList.toggle("scrolled", scrollTop > 12);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // 2. Animaciones de entrada al hacer scroll (IntersectionObserver con escalonado)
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
      { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
    );
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add("visible"));
  }

  // 3. Resaltado de seccion activa en navbar
  const navLinks = Array.from(document.querySelectorAll(".land-nav-links a[href^='#']"));
  const sections = navLinks
    .map((a) => document.querySelector(a.getAttribute("href")))
    .filter(Boolean);
  if ("IntersectionObserver" in window && sections.length) {
    const navIo = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            const id = `#${entry.target.id}`;
            navLinks.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === id));
          }
        });
      },
      { rootMargin: "-35% 0px -55% 0px" }
    );
    sections.forEach((sec) => navIo.observe(sec));
  }

  // 4. Reloj en vivo del mockup POS del Hero
  const clockEl = document.getElementById("mock-clock");
  function updateClock() {
    if (!clockEl) return;
    clockEl.textContent = new Intl.DateTimeFormat("es-CL", {
      timeZone: "America/Santiago",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    }).format(new Date());
  }
  updateClock();
  setInterval(updateClock, 1000);

  // 5. Mockup POS interactivo en el Hero
  const mockItemsEl = document.getElementById("mock-items");
  const mockCountEl = document.getElementById("mock-count");
  const mockSubEl = document.getElementById("mock-subtotal");
  const mockIvaEl = document.getElementById("mock-iva");
  const mockTotalEl = document.getElementById("mock-total");
  const mockFeedback = document.getElementById("mock-feedback");

  let mockCart = [
    { id: "leche", name: "Leche Colun Entera 1L", price: 1190, qty: 1, unit: "UN" },
    { id: "coca", name: "Coca-Cola Sin Azúcar 1.5L", price: 1890, qty: 1, unit: "UN" },
    { id: "pan", name: "Pan Marraqueta", price: 1950, qty: 1.75, unit: "kg" },
  ];

  function fmtCLP(n) {
    return "$" + Math.round(n).toLocaleString("es-CL");
  }

  function renderMockCart(pulse = false) {
    if (!mockItemsEl) return;
    let total = 0;
    let count = 0;
    mockItemsEl.innerHTML = mockCart
      .map((item) => {
        const sub = Math.round(item.price * item.qty);
        total += sub;
        count += item.unit === "kg" ? 1 : item.qty;
        const qtyTxt = item.unit === "kg" ? `${item.qty} kg` : `${item.qty}`;
        return `
          <div class="mock-item-row">
            <div>
              <strong>${item.name}</strong>
              <small>${qtyTxt} × ${fmtCLP(item.price)}</small>
            </div>
            <span class="mono" style="font-weight:700;">${fmtCLP(sub)}</span>
          </div>`;
      })
      .join("");

    const iva = Math.round(total - total / 1.19);
    mockCountEl.textContent = `${count} items`;
    mockSubEl.textContent = fmtCLP(total);
    mockIvaEl.textContent = fmtCLP(iva);
    mockTotalEl.textContent = fmtCLP(total);

    if (pulse) {
      mockTotalEl.classList.add("pulse");
      setTimeout(() => mockTotalEl.classList.remove("pulse"), 280);
    }
  }
  renderMockCart();

  document.querySelectorAll("[data-mock-add]").forEach((tile) => {
    tile.addEventListener("click", () => {
      const id = tile.dataset.mockAdd;
      const name = tile.dataset.mockName;
      const price = Number(tile.dataset.mockPrice);
      const unit = tile.dataset.mockUnit || "UN";
      const step = unit === "kg" ? 0.5 : 1;
      const existing = mockCart.find((i) => i.id === id);
      if (existing) {
        existing.qty = Math.round((existing.qty + step) * 100) / 100;
      } else {
        mockCart.push({ id, name, price, qty: step, unit });
      }
      if (mockFeedback) mockFeedback.style.display = "none";
      renderMockCart(true);
    });
  });

  document.querySelectorAll(".mock-pay-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".mock-pay-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
    });
  });

  document.querySelectorAll(".mock-bill-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".mock-bill-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
    });
  });

  const btnMockCharge = document.getElementById("btn-mock-charge");
  if (btnMockCharge && mockFeedback) {
    btnMockCharge.addEventListener("click", () => {
      mockFeedback.textContent = "Venta cobrada en 4,2s · Ticket 80mm listo";
      mockFeedback.style.display = "block";
    });
  }

  // 6. Micro-interaccion boton oferta rapida en seccion Dolores
  const btnDemoOferta = document.getElementById("btn-demo-oferta");
  if (btnDemoOferta) {
    btnDemoOferta.addEventListener("click", () => {
      const active = btnDemoOferta.classList.toggle("done");
      btnDemoOferta.textContent = active ? "✓ Oferta activa en POS ($290)" : "Rebajar a $290";
    });
  }

  // 7. Acordeon FAQ suave
  document.querySelectorAll(".faq-q").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = btn.closest(".faq-item");
      const wasOpen = item.classList.contains("open");
      document.querySelectorAll(".faq-item").forEach((el) => el.classList.remove("open"));
      if (!wasOpen) item.classList.add("open");
    });
  });
});
