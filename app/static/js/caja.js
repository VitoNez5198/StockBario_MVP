document.addEventListener("DOMContentLoaded", () => {
  const { apiFetch, showToast } = window.StockBarrio;

  const metaBadge = document.getElementById("caja-turno-meta");
  const topbarBadge = document.getElementById("topbar-caja-badge");

  const tabActual = document.getElementById("tab-btn-actual");
  const tabHistorial = document.getElementById("tab-btn-historial");
  const panelActual = document.getElementById("panel-actual");
  const panelHistorial = document.getElementById("panel-historial");

  const viewCerrada = document.getElementById("caja-cerrada-view");
  const viewAbierta = document.getElementById("caja-abierta-view");
  const formAbrir = document.getElementById("form-abrir-caja-z");
  const inputFondoInicial = document.getElementById("caja-fondo-inicial");

  const kpiFondo = document.getElementById("kpi-fondo");
  const kpiAperturaInfo = document.getElementById("kpi-apertura-info");
  const kpiVentas = document.getElementById("kpi-ventas");
  const kpiVentasCant = document.getElementById("kpi-ventas-cant");
  const kpiAbonos = document.getElementById("kpi-abonos");
  const kpiAbonosCant = document.getElementById("kpi-abonos-cant");
  const kpiEsperado = document.getElementById("kpi-esperado");

  const desgloseIngresosReales = document.getElementById("desglose-ingresos-reales");
  const desgloseTbody = document.getElementById("desglose-tbody");
  const cierreEsperadoVal = document.getElementById("cierre-esperado-val");
  const formCerrar = document.getElementById("form-cerrar-caja-z");
  const inputEfectivoContado = document.getElementById("caja-efectivo-contado");
  const btnIgualEsperado = document.getElementById("btn-igual-esperado");
  const diffBox = document.getElementById("cierre-diff-box");
  const diffLabel = document.getElementById("cierre-diff-label");
  const diffVal = document.getElementById("cierre-diff-val");

  const modalConfirmar = document.getElementById("modal-confirmar-cierre");
  const cierreModalMensaje = document.getElementById("cierre-modal-mensaje");
  const tbodyHistorial = document.getElementById("caja-historial-tbody");

  let turnoActual = null;
  let contadoPendiente = null;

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

  function formatFechaHora(isoTs) {
    if (!isoTs) return "-";
    try {
      return new Intl.DateTimeFormat("es-CL", {
        timeZone: "America/Santiago",
        day: "2-digit",
        month: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
      }).format(new Date(isoTs));
    } catch (_err) {
      return escapeHtml(isoTs);
    }
  }

  function actualizarTopbar(abierta) {
    if (!topbarBadge) return;
    topbarBadge.className = `badge sidebar-caja-badge ${abierta ? "badge-caja-open" : "badge-neutral"}`;
    topbarBadge.title = abierta ? "Caja abierta" : "Caja sin abrir";
    topbarBadge.innerHTML = abierta
      ? '<span class="status-dot"></span><span class="nav-label">Caja abierta</span>'
      : '<span class="status-dot"></span><span class="nav-label">Caja sin abrir</span>';
  }

  function actualizarDiferenciaEnVivo() {
    if (!turnoActual) return;
    const raw = inputEfectivoContado.value.trim();
    if (raw === "") {
      diffBox.className = "caja-diff-box";
      diffLabel.textContent = "Ingresa el efectivo contado";
      diffVal.textContent = "$0";
      return;
    }

    const contado = Math.max(0, Number(raw));
    const diff = contado - turnoActual.efectivo_esperado;
    if (diff === 0) {
      diffBox.className = "caja-diff-box ok";
      diffLabel.textContent = "Caja cuadrada";
      diffVal.textContent = "$0";
    } else if (diff > 0) {
      diffBox.className = "caja-diff-box warn";
      diffLabel.textContent = "Sobrante en caja";
      diffVal.textContent = `+${formatMoney(diff)}`;
    } else {
      diffBox.className = "caja-diff-box danger";
      diffLabel.textContent = "Faltante en caja";
      diffVal.textContent = `-${formatMoney(Math.abs(diff))}`;
    }
  }

  function renderTurnoActual(resp) {
    actualizarTopbar(resp.abierta);
    if (!resp.abierta || !resp.turno) {
      turnoActual = null;
      metaBadge.className = "badge badge-neutral";
      metaBadge.textContent = "Sin turno abierto";
      viewCerrada.style.display = "block";
      viewAbierta.style.display = "none";
      return;
    }

    const t = resp.turno;
    turnoActual = t;
    metaBadge.className = "badge badge-ok";
    metaBadge.textContent = `Caja #${t.id} abierta`;
    viewCerrada.style.display = "none";
    viewAbierta.style.display = "block";

    kpiFondo.textContent = formatMoney(t.fondo_inicial);
    kpiAperturaInfo.textContent = `${t.usuario_apertura_nombre} · ${formatFechaHora(t.abierta_en)}`;
    kpiVentas.textContent = formatMoney(t.total_ventas);
    kpiVentasCant.textContent = `${t.ventas_completadas} completadas · ${t.ventas_anuladas} anuladas`;
    kpiAbonos.textContent = formatMoney(t.total_abonos);
    kpiAbonosCant.textContent = `${t.abonos_cantidad} abono(s) recibidos`;
    kpiEsperado.textContent = formatMoney(t.efectivo_esperado);

    desgloseIngresosReales.textContent = `Ingresos reales del turno (sin fiados): ${formatMoney(t.total_ingresos_reales)}`;
    cierreEsperadoVal.textContent = formatMoney(t.efectivo_esperado);

    const vm = t.ventas_por_metodo;
    const am = t.abonos_por_metodo;
    const filas = [
      ["Efectivo", vm.efectivo, am.efectivo, vm.efectivo + am.efectivo],
      ["Debito", vm.debito, am.debito, vm.debito + am.debito],
      ["Transferencia", vm.transferencia, am.transferencia, vm.transferencia + am.transferencia],
      ["Fiado (cuenta por cobrar)", vm.fiado, 0, vm.fiado],
    ];

    desgloseTbody.innerHTML =
      filas
        .map(
          ([nombre, vMonto, aMonto, tot]) => `
          <tr>
            <td>${escapeHtml(nombre)}</td>
            <td class="tabular">${formatMoney(vMonto)}</td>
            <td class="tabular">${formatMoney(aMonto)}</td>
            <td class="tabular"><strong>${formatMoney(tot)}</strong></td>
          </tr>`
        )
        .join("") +
      `
        <tr class="caja-row-total">
          <td>Total general</td>
          <td class="tabular">${formatMoney(t.total_ventas)}</td>
          <td class="tabular">${formatMoney(t.total_abonos)}</td>
          <td class="tabular">${formatMoney(t.total_ventas + t.total_abonos)}</td>
        </tr>`;

    actualizarDiferenciaEnVivo();
  }

  async function cargarTurnoActual() {
    const resp = await apiFetch("/api/v1/caja/actual");
    renderTurnoActual(resp);
  }

  function badgeDiferencia(diff) {
    if (diff === null || diff === undefined) return "-";
    if (diff === 0) return '<span class="badge badge-ok tabular">$0 (Cuadrada)</span>';
    if (diff > 0) return `<span class="badge badge-warn tabular">+${formatMoney(diff)}</span>`;
    return `<span class="badge badge-danger tabular">-${formatMoney(Math.abs(diff))}</span>`;
  }

  async function cargarHistorial() {
    const lista = await apiFetch("/api/v1/caja/historial?limit=30");
    if (!lista.length) {
      tbodyHistorial.innerHTML = `
        <tr>
          <td colspan="6" style="text-align:center; color:var(--text-muted); padding:24px;">
            Sin cierres Z registrados todavia.
          </td>
        </tr>`;
      return;
    }

    tbodyHistorial.innerHTML = lista
      .map(
        (c) => `
        <tr>
          <td class="tabular"><strong>#${c.id}</strong></td>
          <td>
            <div class="tabular">${formatFechaHora(c.abierta_en)}</div>
            <div class="tabular" style="font-size:12px; color:var(--text-muted);">Cierre: ${formatFechaHora(c.cerrada_en)}</div>
          </td>
          <td>
            <div>Abre: ${escapeHtml(c.usuario_apertura_nombre)}</div>
            <div style="font-size:12px; color:var(--text-muted);">Cierra: ${escapeHtml(c.usuario_cierre_nombre || "-")}</div>
          </td>
          <td>
            <div class="tabular"><strong>${formatMoney(c.total_ventas)}</strong></div>
            <div style="font-size:12px; color:var(--text-muted);">${c.ventas_completadas} ventas · ${c.abonos_cantidad} abonos</div>
          </td>
          <td class="tabular">
            <div>Esp: ${formatMoney(c.efectivo_esperado)}</div>
            <div style="font-size:12px; color:var(--text-muted);">Cont: ${formatMoney(c.efectivo_contado)}</div>
          </td>
          <td>${badgeDiferencia(c.diferencia)}</td>
        </tr>`
      )
      .join("");
  }

  tabActual.addEventListener("click", () => {
    tabActual.classList.add("active");
    tabHistorial.classList.remove("active");
    panelActual.style.display = "block";
    panelHistorial.style.display = "none";
    cargarTurnoActual().catch((err) => showToast(err.message, "error"));
  });

  tabHistorial.addEventListener("click", () => {
    tabHistorial.classList.add("active");
    tabActual.classList.remove("active");
    panelActual.style.display = "none";
    panelHistorial.style.display = "block";
    cargarHistorial().catch((err) => showToast(err.message, "error"));
  });

  document.getElementById("btn-refrescar-caja").addEventListener("click", () => {
    const req = panelHistorial.style.display === "none" ? cargarTurnoActual() : cargarHistorial();
    req.catch((err) => showToast(err.message, "error"));
  });

  formAbrir.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const turno = await apiFetch("/api/v1/caja/abrir", {
        method: "POST",
        body: JSON.stringify({ fondo_inicial: Number(inputFondoInicial.value || 0) }),
      });
      inputEfectivoContado.value = "";
      renderTurnoActual({ abierta: true, turno });
      showToast(`Turno #${turno.id} abierto`);
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  inputEfectivoContado.addEventListener("input", actualizarDiferenciaEnVivo);

  btnIgualEsperado.addEventListener("click", () => {
    if (!turnoActual) return;
    inputEfectivoContado.value = String(turnoActual.efectivo_esperado);
    actualizarDiferenciaEnVivo();
    inputEfectivoContado.focus();
  });

  formCerrar.addEventListener("submit", (e) => {
    e.preventDefault();
    if (!turnoActual) return;
    contadoPendiente = Math.max(0, Number(inputEfectivoContado.value || 0));
    const diff = contadoPendiente - turnoActual.efectivo_esperado;
    const textoDiff =
      diff === 0
        ? "cuadrada ($0)"
        : diff > 0
          ? `sobrante de +${formatMoney(diff)}`
          : `faltante de -${formatMoney(Math.abs(diff))}`;
    cierreModalMensaje.textContent = `Vas a cerrar la Caja #${turnoActual.id} con ${formatMoney(
      contadoPendiente
    )} contados frente a ${formatMoney(turnoActual.efectivo_esperado)} esperados (${textoDiff}).`;
    modalConfirmar.classList.add("open");
  });

  function cerrarModalConfirmar() {
    contadoPendiente = null;
    modalConfirmar.classList.remove("open");
  }

  document.getElementById("cierre-modal-cerrar").addEventListener("click", cerrarModalConfirmar);
  document.getElementById("cierre-modal-cancelar").addEventListener("click", cerrarModalConfirmar);
  modalConfirmar.addEventListener("click", (e) => {
    if (e.target === modalConfirmar) cerrarModalConfirmar();
  });

  document.getElementById("cierre-modal-confirmar").addEventListener("click", async () => {
    if (contadoPendiente === null) return;
    try {
      const cerrado = await apiFetch("/api/v1/caja/cerrar", {
        method: "POST",
        body: JSON.stringify({ efectivo_contado: contadoPendiente }),
      });
      cerrarModalConfirmar();
      inputEfectivoContado.value = "";
      showToast(`Caja #${cerrado.id} cerrada`);
      await cargarTurnoActual();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  cargarTurnoActual().catch((err) => showToast(err.message, "error"));
});
