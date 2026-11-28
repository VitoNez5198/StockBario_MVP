document.addEventListener("DOMContentLoaded", () => {
  const { apiFetch, showToast } = window.StockBarrio;

  const elVentasTotal = document.getElementById("dash-ventas-total");
  const elVentasBadge = document.getElementById("dash-ventas-badge");
  const elEfectivo = document.getElementById("dash-efectivo");
  const elCajaBadge = document.getElementById("dash-caja-badge");
  const elFiadosTotal = document.getElementById("dash-fiados-total");
  const elFiadosBadge = document.getElementById("dash-fiados-badge");

  const elPorVencer = document.getElementById("dash-por-vencer");
  const elVencBadge = document.getElementById("dash-venc-badge");
  const elStockBajo = document.getElementById("dash-stock-bajo");
  const elStockBadge = document.getElementById("dash-stock-badge");
  const elOfertas = document.getElementById("dash-ofertas");
  const elOfertasBadge = document.getElementById("dash-ofertas-badge");

  const listVentas = document.getElementById("dash-ultimas-ventas");
  const listAlertas = document.getElementById("dash-alertas-lista");
  const btnRefrescar = document.getElementById("btn-dash-refrescar");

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

  function formatHoraChile(isoTs) {
    if (!isoTs) return "-";
    try {
      return new Intl.DateTimeFormat("es-CL", {
        timeZone: "America/Santiago",
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
      }).format(new Date(isoTs));
    } catch (_err) {
      return "";
    }
  }

  function badgeAlerta(tipo) {
    if (tipo === "VENCIDO") return '<span class="badge badge-danger">Vencido</span>';
    if (tipo === "POR_VENCER") return '<span class="badge badge-warn">Por vencer</span>';
    return '<span class="badge badge-info">Stock bajo</span>';
  }

  async function cargarResumen() {
    try {
      const data = await apiFetch("/api/v1/dashboard/resumen");

      elVentasTotal.textContent = formatMoney(data.ventas_hoy_total);
      elVentasBadge.className = `badge ${data.ventas_hoy_cantidad > 0 ? "badge-ok" : "badge-neutral"}`;
      elVentasBadge.textContent =
        data.ventas_hoy_cantidad === 1
          ? "1 venta hoy"
          : `${data.ventas_hoy_cantidad} ventas hoy`;

      elEfectivo.textContent = formatMoney(data.efectivo_esperado);
      elCajaBadge.className = `badge ${data.caja_abierta ? "badge-ok" : "badge-warn"}`;
      elCajaBadge.textContent = data.caja_abierta
        ? `Caja #${data.caja_id} abierta`
        : "Caja sin abrir";

      elFiadosTotal.textContent = formatMoney(data.fiados_total);
      elFiadosBadge.className = `badge ${data.fiados_cuentas > 0 ? "badge-info" : "badge-neutral"}`;
      elFiadosBadge.textContent =
        data.fiados_cuentas === 1
          ? "1 cuenta con saldo"
          : `${data.fiados_cuentas} cuentas con saldo`;

      elPorVencer.textContent = String(data.por_vencer);
      if (data.vencidos > 0) {
        elVencBadge.className = "badge badge-danger";
        elVencBadge.textContent = `${data.vencidos} con vencido`;
      } else if (data.por_vencer > 0) {
        elVencBadge.className = "badge badge-warn";
        elVencBadge.textContent = "Revisar vencimientos";
      } else {
        elVencBadge.className = "badge badge-ok";
        elVencBadge.textContent = "Sin alertas activas";
      }

      elStockBajo.textContent = String(data.stock_bajo);
      elStockBadge.className = `badge ${data.stock_bajo > 0 ? "badge-warn" : "badge-ok"}`;
      elStockBadge.textContent =
        data.stock_bajo > 0 ? "Pedir reposicion" : "Stock saludable";

      elOfertas.textContent = String(data.en_oferta);
      elOfertasBadge.className = `badge ${data.en_oferta > 0 ? "badge-info" : "badge-neutral"}`;
      elOfertasBadge.textContent =
        data.en_oferta > 0 ? "Activas en POS" : "Sin ofertas activas";

      if (!data.ultimas_ventas.length) {
        listVentas.innerHTML =
          '<div class="dash-empty">Todavia no hay ventas registradas hoy.</div>';
      } else {
        listVentas.innerHTML = data.ultimas_ventas
          .map(
            (v) => `
            <a href="/pos" class="dash-row">
              <div class="dash-row-main">
                <span class="dash-row-title tabular">${escapeHtml(v.folio)}</span>
                <span class="dash-row-sub">${formatHoraChile(v.creada_en)} · ${escapeHtml(v.usuario_nombre)}</span>
              </div>
              <div class="dash-row-right">
                <span class="badge badge-neutral">${escapeHtml(v.metodo_pago)}</span>
                <strong class="tabular">${formatMoney(v.total)}</strong>
              </div>
            </a>`
          )
          .join("");
      }

      if (!data.alertas.length) {
        listAlertas.innerHTML =
          '<div class="dash-empty">Todo en orden: sin productos vencidos, por vencer ni bajo minimo.</div>';
      } else {
        listAlertas.innerHTML = data.alertas
          .map(
            (a) => `
            <a href="${escapeHtml(a.enlace)}" class="dash-row">
              <div class="dash-row-main">
                <span class="dash-row-title">${escapeHtml(a.nombre)}</span>
                <span class="dash-row-sub">${escapeHtml(a.detalle)}</span>
              </div>
              <div class="dash-row-right">
                ${badgeAlerta(a.tipo)}
              </div>
            </a>`
          )
          .join("");
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  if (btnRefrescar) {
    btnRefrescar.addEventListener("click", cargarResumen);
  }

  cargarResumen();
});
