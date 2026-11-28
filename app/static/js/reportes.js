document.addEventListener("DOMContentLoaded", () => {
  const { apiFetch, showToast } = window.StockBarrio;

  const presetsEl = document.getElementById("rep-presets");
  const formRango = document.getElementById("form-rep-rango");
  const inputDesde = document.getElementById("rep-desde");
  const inputHasta = document.getElementById("rep-hasta");
  const btnExportar = document.getElementById("btn-exportar-csv");

  const elVentasTotal = document.getElementById("rep-ventas-total");
  const elVentasCant = document.getElementById("rep-ventas-cant");
  const elGanancia = document.getElementById("rep-ganancia");
  const elMargen = document.getElementById("rep-margen");
  const elTicket = document.getElementById("rep-ticket");
  const elMermasCosto = document.getElementById("rep-mermas-costo");
  const elMermasCant = document.getElementById("rep-mermas-cant");
  const elRangoLabel = document.getElementById("rep-rango-label");

  const barChartEl = document.getElementById("rep-bar-chart");
  const metodosListEl = document.getElementById("rep-metodos-list");
  const topTbody = document.getElementById("rep-top-tbody");
  const sinTbody = document.getElementById("rep-sin-tbody");

  const tabBtns = Array.from(document.querySelectorAll("[data-rep-tab]"));
  const panelTop = document.getElementById("panel-rep-top");
  const panelSin = document.getElementById("panel-rep-sin");

  function escapeHtml(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatMoney(valor) {
    return "$" + Math.round(Number(valor || 0)).toLocaleString("es-CL");
  }

  function formatCompactMoney(valor) {
    const n = Math.round(Number(valor || 0));
    if (n >= 1000000) return `$${(n / 1000000).toFixed(1)}M`;
    if (n >= 1000) return `$${Math.round(n / 1000)}k`;
    return `$${n}`;
  }

  function formatNum(valor) {
    const n = Number(valor || 0);
    return Number.isInteger(n)
      ? n.toLocaleString("es-CL")
      : n.toLocaleString("es-CL", { maximumFractionDigits: 3 });
  }

  function isoHoyChile(offsetDias = 0) {
    const d = new Date();
    d.setDate(d.getDate() - offsetDias);
    return new Intl.DateTimeFormat("en-CA", {
      timeZone: "America/Santiago",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(d);
  }

  async function cargarReporte(desde, hasta) {
    try {
      const params = new URLSearchParams();
      if (desde) params.set("desde", desde);
      if (hasta) params.set("hasta", hasta);
      const data = await apiFetch(`/api/v1/reportes/resumen?${params.toString()}`);

      inputDesde.value = data.fecha_desde;
      inputHasta.value = data.fecha_hasta;
      elRangoLabel.textContent = `${data.fecha_desde} a ${data.fecha_hasta}`;

      elVentasTotal.textContent = formatMoney(data.ventas_total);
      elVentasCant.textContent =
        data.cantidad_ventas === 1
          ? "1 venta completada"
          : `${data.cantidad_ventas} ventas completadas`;
      elGanancia.textContent = formatMoney(data.ganancia_bruta);
      elMargen.textContent = `Margen: ${data.margen_pct}% · Costo: ${formatMoney(data.costo_vendido)}`;
      elTicket.textContent = formatMoney(data.ticket_promedio);
      elMermasCosto.textContent = formatMoney(data.mermas_costo_total);
      elMermasCant.textContent =
        data.mermas_cantidad === 1
          ? "1 merma registrada"
          : `${data.mermas_cantidad} mermas registradas`;

      const maxVenta = Math.max(...data.serie_diaria.map((d) => d.ventas_total), 1);
      barChartEl.innerHTML = data.serie_diaria
        .map((d) => {
          const pct = d.ventas_total > 0 ? Math.max(8, Math.round((d.ventas_total / maxVenta) * 100)) : 3;
          return `
            <div class="rep-bar-col" title="${d.etiqueta}: ${formatMoney(d.ventas_total)} (${d.cantidad_ventas} ventas)">
              <span class="rep-bar-val">${d.ventas_total > 0 ? formatCompactMoney(d.ventas_total) : ""}</span>
              <div class="rep-bar-fill ${d.ventas_total === 0 ? "zero" : ""}" style="height:${pct}%;"></div>
              <span class="rep-bar-label">${escapeHtml(d.etiqueta)}</span>
            </div>`;
        })
        .join("");

      metodosListEl.innerHTML = data.metodos_pago
        .map(
          (m) => `
          <div class="rep-metodo-row">
            <div class="rep-metodo-top">
              <strong>${escapeHtml(m.metodo_pago)}</strong>
              <span class="tabular">${formatMoney(m.total)} (${m.porcentaje}%)</span>
            </div>
            <div class="rep-progress-track">
              <div class="rep-progress-fill" style="width:${m.porcentaje}%;"></div>
            </div>
          </div>`
        )
        .join("");

      if (!data.top_productos.length) {
        topTbody.innerHTML = `
          <tr>
            <td colspan="7" style="text-align:center; color:var(--text-muted); padding:24px;">
              Sin ventas registradas en este periodo.
            </td>
          </tr>`;
      } else {
        topTbody.innerHTML = data.top_productos
          .map(
            (p) => `
            <tr>
              <td><strong>${escapeHtml(p.nombre)}</strong></td>
              <td>${escapeHtml(p.categoria_nombre)}</td>
              <td class="tabular">${formatNum(p.unidades_vendidas)} ${escapeHtml(p.unidad)}</td>
              <td class="tabular"><strong>${formatMoney(p.ingresos)}</strong></td>
              <td class="tabular">${formatMoney(p.ganancia)}</td>
              <td class="tabular"><span class="badge ${p.margen_pct >= 20 ? "badge-ok" : "badge-warn"}">${p.margen_pct}%</span></td>
              <td class="tabular">${formatNum(p.stock_actual)} ${escapeHtml(p.unidad)}</td>
            </tr>`
          )
          .join("");
      }

      if (!data.sin_movimiento.length) {
        sinTbody.innerHTML = `
          <tr>
            <td colspan="5" style="text-align:center; color:var(--text-muted); padding:24px;">
              Todos los productos con stock tuvieron ventas en este periodo.
            </td>
          </tr>`;
      } else {
        sinTbody.innerHTML = data.sin_movimiento
          .map(
            (p) => `
            <tr>
              <td><strong>${escapeHtml(p.nombre)}</strong></td>
              <td>${escapeHtml(p.categoria_nombre)}</td>
              <td class="tabular">${formatNum(p.stock_actual)} ${escapeHtml(p.unidad)}</td>
              <td class="tabular">${formatMoney(p.precio_venta)}</td>
              <td><a href="/inventario" class="btn btn-secondary" style="padding:4px 10px; font-size:12px;">Evaluar oferta</a></td>
            </tr>`
          )
          .join("");
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  presetsEl.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-days]");
    if (!btn) return;
    presetsEl.querySelectorAll(".rep-preset-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const days = Number(btn.dataset.days);
    cargarReporte(isoHoyChile(days), isoHoyChile(0));
  });

  formRango.addEventListener("submit", (e) => {
    e.preventDefault();
    presetsEl.querySelectorAll(".rep-preset-btn").forEach((b) => b.classList.remove("active"));
    cargarReporte(inputDesde.value, inputHasta.value);
  });

  btnExportar.addEventListener("click", () => {
    const params = new URLSearchParams();
    if (inputDesde.value) params.set("desde", inputDesde.value);
    if (inputHasta.value) params.set("hasta", inputHasta.value);
    window.location.href = `/api/v1/reportes/exportar.xlsx?${params.toString()}`;
  });

  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.repTab;
      tabBtns.forEach((b) => b.classList.toggle("active", b === btn));
      panelTop.style.display = target === "top" ? "block" : "none";
      panelSin.style.display = target === "sin" ? "block" : "none";
    });
  });

  cargarReporte(isoHoyChile(6), isoHoyChile(0));
});
