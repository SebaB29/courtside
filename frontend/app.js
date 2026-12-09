/**
 * Lógica de interfaz y consumo de API para CourtSide (mesa de control de básquet).
 * Coordina configuración de planteles, quintetos iniciales, relojes, cambios y eventos.
 */

const API_URL = "http://127.0.0.1:8000/api";
const DURACION_MINUTO_SEG = 60;

// Coordenadas porcentuales de las 5 posiciones por mitad de cancha
const POSICIONES_LOCAL = [
    { left: "26%", top: "22%" },
    { left: "68%", top: "28%" },
    { left: "34%", top: "52%" },
    { left: "68%", top: "74%" },
    { left: "26%", top: "80%" },
];

const POSICIONES_VISITANTE = [
    { left: "74%", top: "22%" },
    { left: "32%", top: "28%" },
    { left: "66%", top: "52%" },
    { left: "32%", top: "74%" },
    { left: "74%", top: "80%" },
];

const ETIQUETAS_EVENTO = {
    PUNTOS_1: "+1 Libre",
    PUNTOS_2: "+2 Doble",
    PUNTOS_3: "+3 Triple",
    TIRO_ERRADO_1: "Erró 1",
    TIRO_ERRADO_2: "Erró 2",
    TIRO_ERRADO_3: "Erró 3",
    FALTA_P: "Falta P",
    FALTA_T: "Falta T",
    FALTA_U: "Antidep (U)",
    FALTA_D: "Desc (D)",
    REBOTE_OF: "Rebote OF",
    REBOTE_DEF: "Rebote DEF",
    ASISTENCIA: "Asistencia",
    ROBO: "Robo",
    TAPA: "Tapa",
    PERDIDA: "Pérdida",
    TIEMPO_MUERTO: "Tiempo Muerto",
    SUSTITUCION: "Cambio",
};

// Estado en memoria de la sesión actual de interfaz
let estado = {
    partidoId: null,
    tablero: null,
    jugadoresAltaLocal: [],
    jugadoresAltaVisitante: [],
    jugadorSeleccionadoId: null,
    suplenteSeleccionadoId: null,
    titularesLocal: new Set(),
    titularesVisitante: new Set(),
    segundosReloj: 600,
    intervaloReloj: null,
    segundosMinuto: 0,
    intervaloMinuto: null,
};

const $ = (id) => document.getElementById(id);

/** Formatea segundos restantes en formato MM:SS. */
function formatearReloj(seg) {
    const m = Math.floor(seg / 60).toString().padStart(2, "0");
    const s = (seg % 60).toString().padStart(2, "0");
    return `${m}:${s}`;
}

/** Pausa el reloj principal del cuarto si está corriendo. */
function pausarRelojPartido() {
    if (estado.intervaloReloj) {
        clearInterval(estado.intervaloReloj);
        estado.intervaloReloj = null;
        $("btn-reloj-toggle").textContent = "Iniciar";
    }
}

/** Habilita o deshabilita botones de minuto según cupo y temporizador activo. */
function actualizarEstadoBotonesMinuto() {
    const timerActivo = Boolean(estado.intervaloMinuto);
    const texto = timerActivo
        ? `⏱ ${formatearReloj(estado.segundosMinuto)}`
        : "⏱ Minuto";

    const tmLocal = estado.tablero?.tiempos_muertos?.LOCAL ?? 0;
    const tmVisitante = estado.tablero?.tiempos_muertos?.VISITANTE ?? 0;

    $("btn-tm-local").disabled = timerActivo || tmLocal <= 0;
    $("btn-tm-visitante").disabled = timerActivo || tmVisitante <= 0;
    $("btn-tm-local").textContent = texto;
    $("btn-tm-visitante").textContent = texto;
}

/** Limpia el intervalo de cuenta regresiva de un tiempo muerto en curso. */
function limpiarTimerMinuto() {
    if (estado.intervaloMinuto) {
        clearInterval(estado.intervaloMinuto);
        estado.intervaloMinuto = null;
    }
    estado.segundosMinuto = 0;
    actualizarEstadoBotonesMinuto();
}

/** Muestra un aviso o inicia la cuenta regresiva de un tiempo muerto (en segundos). */
function mostrarAlerta(msg, segundosTimer = 0) {
    const el = $("alerta-banner");
    limpiarTimerMinuto();

    if (!msg) {
        el.classList.add("oculto");
        el.innerHTML = "";
        return;
    }

    el.classList.remove("oculto");

    if (segundosTimer > 0) {
        estado.segundosMinuto = segundosTimer;
        actualizarEstadoBotonesMinuto();

        el.innerHTML = `
      <span>${msg}</span>
      <span id="minuto-countdown" class="alerta-timer">${formatearReloj(estado.segundosMinuto)}</span>
    `;

        estado.intervaloMinuto = setInterval(() => {
            estado.segundosMinuto -= 1;
            const badge = $("minuto-countdown");
            if (estado.segundosMinuto > 0) {
                if (badge) badge.textContent = formatearReloj(estado.segundosMinuto);
                actualizarEstadoBotonesMinuto();
            } else {
                mostrarAlerta(null);
            }
        }, 1000);
    } else {
        el.textContent = msg;
    }
}

/** Alterna entre las vistas de configuración, quintetos y tablero en vivo. */
function cambiarVista(vista) {
    $("vista-config").classList.toggle("oculto", vista !== "config");
    $("vista-quintetos").classList.toggle("oculto", vista !== "quintetos");
    $("vista-tablero").classList.toggle("oculto", vista !== "tablero");
}

/** Renderiza los 5 indicadores visuales de faltas personales del jugador. */
function renderPuntosFalta(faltas, descalificado) {
    let html = '<span class="foul-dots">';
    for (let i = 1; i <= 5; i++) {
        let cls = "foul-dot";
        if (descalificado && i <= faltas) cls += " out";
        else if (i <= faltas) cls += " on";
        html += `<span class="${cls}"></span>`;
    }
    html += "</span>";
    return html;
}

// --- ALTA DE PLANTELES ---

/** Renderiza la lista previa de jugadores cargados para un equipo. */
function renderListaAlta(equipo) {
    const esLocal = equipo === "LOCAL";
    const lista = esLocal ? estado.jugadoresAltaLocal : estado.jugadoresAltaVisitante;
    const ul = $(esLocal ? "lista-alta-local" : "lista-alta-visitante");
    ul.innerHTML = "";

    lista.forEach((j, idx) => {
        const li = document.createElement("li");
        li.className = "roster-item";

        const left = document.createElement("div");
        left.className = "roster-item-left";
        left.innerHTML = `<span class="roster-num">#${j.numero}</span><span>${j.nombre}</span>`;

        const btnDel = document.createElement("button");
        btnDel.type = "button";
        btnDel.className = "btn-remove";
        btnDel.title = "Quitar jugador";
        btnDel.textContent = "×";
        btnDel.addEventListener("click", () => {
            lista.splice(idx, 1);
            renderListaAlta(equipo);
        });

        li.appendChild(left);
        li.appendChild(btnDel);
        ul.appendChild(li);
    });
}

/** Agrega un jugador con número y nombre a la lista previa del equipo indicado. */
function agregarJugador(equipo) {
    const esLocal = equipo === "LOCAL";
    const inputNum = $(esLocal ? "num-local" : "num-visitante");
    const inputNom = $(esLocal ? "nom-local" : "nom-visitante");

    const numero = inputNum.value.trim();
    const nombre = inputNom.value.trim();

    if (!nombre) {
        inputNom.focus();
        return;
    }

    const lista = esLocal ? estado.jugadoresAltaLocal : estado.jugadoresAltaVisitante;
    lista.push({
        numero: numero || "0",
        nombre,
    });

    inputNum.value = "";
    inputNom.value = "";
    inputNum.focus();
    renderListaAlta(equipo);
}

$("btn-add-local").addEventListener("click", () => agregarJugador("LOCAL"));
$("btn-add-visitante").addEventListener("click", () => agregarJugador("VISITANTE"));

$("nom-local").addEventListener("keydown", (e) => {
    if (e.key === "Enter") agregarJugador("LOCAL");
});
$("num-local").addEventListener("keydown", (e) => {
    if (e.key === "Enter") $("nom-local").focus();
});

$("nom-visitante").addEventListener("keydown", (e) => {
    if (e.key === "Enter") agregarJugador("VISITANTE");
});
$("num-visitante").addEventListener("keydown", (e) => {
    if (e.key === "Enter") $("nom-visitante").focus();
});

// Carga rápida de ejemplo para probar el tablero sin tipear planteles
$("btn-cargar-demo").addEventListener("click", () => {
    $("nombre-local").value = "Obras";
    $("nombre-visitante").value = "Quimsa";
    estado.jugadoresAltaLocal = [
        { numero: "4", nombre: "Pedro Barral" },
        { numero: "7", nombre: "Joaquín Rodríguez" },
        { numero: "10", nombre: "Felipe Inyaco" },
        { numero: "12", nombre: "León Digón" },
        { numero: "14", nombre: "Valentino Finetti" },
        { numero: "21", nombre: "Juan Venegas" },
        { numero: "23", nombre: "Tomás Chapero" },
    ];
    estado.jugadoresAltaVisitante = [
        { numero: "5", nombre: "Agustín Pérez Tapia" },
        { numero: "8", nombre: "Franco Baralle" },
        { numero: "11", nombre: "Emiliano Basabe" },
        { numero: "13", nombre: "Sebastián Acevedo" },
        { numero: "15", nombre: "Tayavek Gallizzi" },
        { numero: "20", nombre: "Matías Solanas" },
        { numero: "22", nombre: "Eduardo Vasirani" },
    ];
    renderListaAlta("LOCAL");
    renderListaAlta("VISITANTE");
});

// --- CREACIÓN Y QUINTETOS ---

$("btn-crear-partido").addEventListener("click", async () => {
    const nombreLocal = $("nombre-local").value.trim() || "Local";
    const nombreVisitante = $("nombre-visitante").value.trim() || "Visitante";

    if (estado.jugadoresAltaLocal.length < 5 || estado.jugadoresAltaVisitante.length < 5) {
        alert("Cargá al menos 5 jugadores en cada equipo.");
        return;
    }

    const res = await fetch(`${API_URL}/partidos`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            nombre_local: nombreLocal,
            nombre_visitante: nombreVisitante,
            jugadores_local: estado.jugadoresAltaLocal,
            jugadores_visitante: estado.jugadoresAltaVisitante,
        }),
    });

    if (!res.ok) {
        const err = await res.json();
        alert(err.detail || "Error al crear el partido");
        return;
    }

    estado.tablero = await res.json();
    estado.partidoId = estado.tablero.partido_id;
    estado.titularesLocal.clear();
    estado.titularesVisitante.clear();

    renderQuintetos();
    cambiarVista("quintetos");
});

/** Renderiza la selección de 5 titulares iniciales para ambos equipos. */
function renderQuintetos() {
    const jugadores = estado.tablero.jugadores;
    const locales = jugadores.filter((j) => j.equipo === "LOCAL");
    const visitantes = jugadores.filter((j) => j.equipo === "VISITANTE");

    $("titulo-quinteto-local").firstChild.textContent = `${estado.tablero.local} (`;
    $("titulo-quinteto-visitante").firstChild.textContent = `${estado.tablero.visitante} (`;

    const pintarLista = (contenedorId, lista, setTitulares, countId) => {
        const cont = $(contenedorId);
        cont.innerHTML = "";
        lista.forEach((j) => {
            const label = document.createElement("label");
            label.className = "quinteto-item";
            const chk = document.createElement("input");
            chk.type = "checkbox";
            chk.checked = setTitulares.has(j.id);
            label.classList.toggle("checked", chk.checked);

            chk.addEventListener("change", () => {
                if (chk.checked) {
                    if (setTitulares.size >= 5) {
                        chk.checked = false;
                        return;
                    }
                    setTitulares.add(j.id);
                } else {
                    setTitulares.delete(j.id);
                }
                label.classList.toggle("checked", chk.checked);
                $(countId).textContent = setTitulares.size;
                $("btn-iniciar-partido").disabled = !(
                    estado.titularesLocal.size === 5 && estado.titularesVisitante.size === 5
                );
            });
            label.appendChild(chk);
            label.append(`#${j.numero} · ${j.nombre}`);
            cont.appendChild(label);
        });
        $(countId).textContent = setTitulares.size;
    };

    pintarLista("lista-q-local", locales, estado.titularesLocal, "count-q-local");
    pintarLista("lista-q-visitante", visitantes, estado.titularesVisitante, "count-q-visitante");
}

$("btn-iniciar-partido").addEventListener("click", async () => {
    const res = await fetch(`${API_URL}/partidos/${estado.partidoId}/quintetos`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            titulares_local_ids: Array.from(estado.titularesLocal),
            titulares_visitante_ids: Array.from(estado.titularesVisitante),
        }),
    });

    if (!res.ok) {
        const err = await res.json();
        alert(err.detail || "Error al fijar quintetos");
        return;
    }

    estado.tablero = await res.json();
    estado.jugadorSeleccionadoId = null;
    estado.suplenteSeleccionadoId = null;
    renderTablero();
    cambiarVista("tablero");
});

// --- RENDERIZADO DEL TABLERO ---

/** Sincroniza toda la vista del tablero con el último resumen recibido del backend. */
function renderTablero() {
    const t = estado.tablero;
    if (!t) return;

    $("lbl-nombre-local").textContent = t.local;
    $("lbl-nombre-visitante").textContent = t.visitante;
    $("score-local").textContent = t.marcador.LOCAL;
    $("score-visitante").textContent = t.marcador.VISITANTE;

    $("lbl-cuarto").textContent =
        t.estado === "finalizado"
            ? "FINAL"
            : t.cuarto > 4
                ? `TE${t.cuarto - 4}`
                : `Q${t.cuarto}`;

    $("badge-faltas-local").textContent = `Faltas Q: ${t.faltas_equipo.LOCAL.cantidad}`;
    $("badge-faltas-visitante").textContent = `Faltas Q: ${t.faltas_equipo.VISITANTE.cantidad}`;

    $("badge-bonus-local").classList.toggle("active", Boolean(t.faltas_equipo.LOCAL.bonus));
    $("badge-bonus-visitante").classList.toggle("active", Boolean(t.faltas_equipo.VISITANTE.bonus));

    const tmLocal = t.tiempos_muertos?.LOCAL ?? 0;
    const tmVisitante = t.tiempos_muertos?.VISITANTE ?? 0;
    $("tm-restantes-local").textContent = `Disp: ${tmLocal}`;
    $("tm-restantes-visitante").textContent = `Disp: ${tmVisitante}`;

    renderCanchaEquipo("LOCAL", "cancha-local", POSICIONES_LOCAL);
    renderCanchaEquipo("VISITANTE", "cancha-visitante", POSICIONES_VISITANTE);
    renderBancoEquipo("LOCAL", "banco-local");
    renderBancoEquipo("VISITANTE", "banco-visitante");
    renderEventos();
    actualizarBarraSeleccion();
    actualizarEstadoBotonesMinuto();
}

/** Dibuja las 5 camisetas en cancha para el equipo indicado. */
function renderCanchaEquipo(equipo, contenedorId, coords) {
    const cont = $(contenedorId);
    cont.innerHTML = "";

    const enCancha = estado.tablero.jugadores.filter(
        (j) => j.equipo === equipo && j.en_cancha
    );

    enCancha.forEach((j, idx) => {
        const pos = coords[idx] || { left: "50%", top: "50%" };
        const card = document.createElement("div");
        card.className = `jersey-card jersey-${equipo.toLowerCase()}`;
        if (j.descalificado) card.classList.add("fouled-out");
        if (j.id === estado.jugadorSeleccionadoId) card.classList.add("selected");

        card.style.position = "absolute";
        card.style.left = pos.left;
        card.style.top = pos.top;
        card.style.transform = "translate(-50%, -50%)";

        const apellidoCorto = j.nombre.split(" ").slice(-1)[0];

        card.innerHTML = `
      <div class="jersey-shape">${j.numero}</div>
      <div class="jersey-label">${apellidoCorto}</div>
      <div class="jersey-sub">
        <span>${j.puntos}p</span>
        ${renderPuntosFalta(j.faltas, j.descalificado)}
      </div>
    `;

        card.addEventListener("click", (e) => {
            e.stopPropagation();
            if (j.descalificado) return;
            estado.jugadorSeleccionadoId = estado.jugadorSeleccionadoId === j.id ? null : j.id;
            actualizarBarraSeleccion();
            renderTablero();
        });

        cont.appendChild(card);
    });
}

/** Dibuja los suplentes en el banco con sus puntos y faltas acumuladas. */
function renderBancoEquipo(equipo, contenedorId) {
    const cont = $(contenedorId);
    cont.innerHTML = "";

    const suplentes = estado.tablero.jugadores.filter(
        (j) => j.equipo === equipo && !j.en_cancha
    );

    suplentes.forEach((j) => {
        const chip = document.createElement("div");
        chip.className = "bench-chip";
        if (j.descalificado) chip.classList.add("fouled-out");
        if (j.id === estado.suplenteSeleccionadoId) chip.classList.add("selected");

        const apellidoCorto = j.nombre.split(" ").slice(-1)[0];

        chip.innerHTML = `
      <span class="bench-chip-main">
        <span class="bench-num">#${j.numero}</span>
        <span class="bench-name" title="${j.nombre}">${apellidoCorto}</span>
      </span>
      <span class="bench-stats">
        <span class="bench-pts">${j.puntos}p</span>
        ${renderPuntosFalta(j.faltas, j.descalificado)}
      </span>
    `;

        chip.addEventListener("click", () => {
            if (j.descalificado) return;
            estado.suplenteSeleccionadoId = estado.suplenteSeleccionadoId === j.id ? null : j.id;
            actualizarBarraSeleccion();
            renderTablero();
        });

        cont.appendChild(chip);
    });
}

/** Elimina un único evento por ID en el backend y actualiza el tablero. */
async function eliminarEventoPuntual(eventoId) {
    const res = await fetch(`${API_URL}/partidos/${estado.partidoId}/eventos/${eventoId}`, {
        method: "DELETE",
    });
    if (!res.ok) {
        const err = await res.json();
        mostrarAlerta(err.detail);
        return;
    }
    mostrarAlerta(null);
    estado.tablero = await res.json();
    renderTablero();
}

/** Renderiza el historial de eventos con columnas de acción, tiempo y detalle. */
function renderEventos() {
    const ul = $("lista-eventos");
    if (!ul) return;
    ul.innerHTML = "";

    const eventos = estado.tablero?.eventos || [];
    if (!eventos.length) {
        ul.innerHTML = `
      <li class="event-item">
        <div class="event-action-col"></div>
        <div class="event-time-col"></div>
        <div class="event-info">
          <span class="event-detail">Sin eventos registrados todavía.</span>
        </div>
      </li>
    `;
        return;
    }

    eventos.forEach((ev) => {
        const esVisita = ev.equipo === "VISITANTE";
        const li = document.createElement("li");
        li.className = `event-item ${esVisita ? "event-visitante" : "event-local"}`;

        const actionCol = document.createElement("div");
        actionCol.className = "event-action-col";

        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "btn-del-event";
        btn.textContent = "Quitar";
        btn.title = "Eliminar solo este evento";
        btn.addEventListener("click", () => eliminarEventoPuntual(ev.id));
        actionCol.appendChild(btn);

        const timeCol = document.createElement("div");
        timeCol.className = "event-time-col";
        timeCol.textContent = `Q${ev.cuarto} · ${ev.reloj}`;

        const desc = ETIQUETAS_EVENTO[ev.tipo] || ev.tipo;
        let textoJugada = "";
        if (ev.tipo === "SUSTITUCION") {
            textoJugada = `<strong>${desc}:</strong> ${ev.jugador}`;
        } else if (ev.tipo === "TIEMPO_MUERTO") {
            textoJugada = `<strong>${desc}</strong> (${ev.equipo})`;
        } else {
            textoJugada = `${ev.jugador}: <strong>${desc}</strong>`;
        }

        const info = document.createElement("div");
        info.className = "event-info";

        const detail = document.createElement("span");
        detail.className = "event-detail";
        detail.title = `${ev.jugador} — ${desc}`;
        detail.innerHTML = textoJugada;

        info.appendChild(detail);

        li.appendChild(actionCol);
        li.appendChild(timeCol);
        li.appendChild(info);
        ul.appendChild(li);
    });
}

/** Actualiza el mensaje de selección actual y muestra o esconde el botón de cambio. */
function actualizarBarraSeleccion() {
    const sel = estado.tablero?.jugadores.find((j) => j.id === estado.jugadorSeleccionadoId);
    const sup = estado.tablero?.jugadores.find((j) => j.id === estado.suplenteSeleccionadoId);
    const btnCambio = $("btn-confirmar-cambio");

    if (sel && sup && sel.equipo === sup.equipo) {
        $("jugador-seleccionado-texto").textContent =
            `Cambio (${sel.equipo}): Sale #${sel.numero} ${sel.nombre} → Entra #${sup.numero} ${sup.nombre}`;
        btnCambio.classList.remove("oculto");
    } else if (sel) {
        $("jugador-seleccionado-texto").textContent =
            `#${sel.numero} ${sel.nombre} · ${sel.puntos} PTS · ${sel.faltas} FALTAS · ${sel.rebotes} REB · ${sel.asistencias} AST`;
        btnCambio.classList.add("oculto");
    } else if (sup) {
        $("jugador-seleccionado-texto").textContent =
            `Suplente #${sup.numero} ${sup.nombre} seleccionado — elegí a quién sacar en cancha`;
        btnCambio.classList.add("oculto");
    } else {
        $("jugador-seleccionado-texto").textContent =
            "Seleccioná una camiseta en cancha para registrar jugadas";
        btnCambio.classList.add("oculto");
    }
}

// --- ACCIONES EN VIVO ---

$("btn-confirmar-cambio").addEventListener("click", async () => {
    const sel = estado.tablero.jugadores.find((j) => j.id === estado.jugadorSeleccionadoId);
    const sup = estado.tablero.jugadores.find((j) => j.id === estado.suplenteSeleccionadoId);
    if (!sel || !sup) return;

    const res = await fetch(`${API_URL}/partidos/${estado.partidoId}/sustituir`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            equipo: sel.equipo,
            sale_jugador_id: sel.id,
            entra_jugador_id: sup.id,
            reloj: formatearReloj(estado.segundosReloj),
        }),
    });

    if (!res.ok) {
        const err = await res.json();
        mostrarAlerta(err.detail);
        return;
    }

    mostrarAlerta(null);
    estado.jugadorSeleccionadoId = null;
    estado.suplenteSeleccionadoId = null;
    estado.tablero = await res.json();
    renderTablero();
});

document.querySelectorAll(".btn-act").forEach((btn) => {
    btn.addEventListener("click", async () => {
        const tipo = btn.dataset.tipo;
        const jugador = estado.tablero?.jugadores.find((j) => j.id === estado.jugadorSeleccionadoId);
        if (!jugador) {
            mostrarAlerta("Primero tocá una camiseta en cancha.");
            return;
        }

        const res = await fetch(`${API_URL}/partidos/${estado.partidoId}/eventos`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                equipo: jugador.equipo,
                tipo,
                jugador_id: jugador.id,
                reloj: formatearReloj(estado.segundosReloj),
            }),
        });

        if (!res.ok) {
            const err = await res.json();
            mostrarAlerta(err.detail);
            return;
        }

        const data = await res.json();
        mostrarAlerta(data.alerta || null);
        estado.tablero = data;
        renderTablero();
    });
});

/** Solicita un tiempo muerto, frena el reloj del partido y arranca el contador de 60s. */
async function pedirTiempoMuerto(equipo) {
    if (estado.intervaloMinuto) {
        return;
    }

    const res = await fetch(`${API_URL}/partidos/${estado.partidoId}/eventos`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            equipo,
            tipo: "TIEMPO_MUERTO",
            reloj: formatearReloj(estado.segundosReloj),
        }),
    });

    if (!res.ok) {
        const err = await res.json();
        mostrarAlerta(err.detail);
        return;
    }

    pausarRelojPartido();

    const nombreEquipo =
        equipo === "LOCAL" ? estado.tablero.local : estado.tablero.visitante;

    mostrarAlerta(
        `Tiempo muerto solicitado por ${nombreEquipo} (${equipo}).`,
        DURACION_MINUTO_SEG
    );
    estado.tablero = await res.json();
    renderTablero();
}

$("btn-tm-local").addEventListener("click", () => pedirTiempoMuerto("LOCAL"));
$("btn-tm-visitante").addEventListener("click", () => pedirTiempoMuerto("VISITANTE"));

$("btn-deshacer").addEventListener("click", async () => {
    const res = await fetch(`${API_URL}/partidos/${estado.partidoId}/deshacer`, { method: "POST" });
    if (!res.ok) {
        const err = await res.json();
        mostrarAlerta(err.detail);
        return;
    }
    mostrarAlerta(null);
    estado.tablero = await res.json();
    renderTablero();
});

$("btn-avanzar-cuarto").addEventListener("click", async () => {
    const res = await fetch(`${API_URL}/partidos/${estado.partidoId}/avanzar-cuarto`, { method: "POST" });
    estado.tablero = await res.json();
    estado.segundosReloj = estado.tablero.cuarto > 4 ? 300 : 600;
    $("reloj-display").textContent = formatearReloj(estado.segundosReloj);
    renderTablero();
});

$("btn-finalizar-partido").addEventListener("click", async () => {
    const res = await fetch(`${API_URL}/partidos/${estado.partidoId}/avanzar-cuarto?finalizar=true`, { method: "POST" });
    estado.tablero = await res.json();
    pausarRelojPartido();
    renderTablero();
});

// --- RELOJ DEL CUARTO ---

$("btn-reloj-toggle").addEventListener("click", () => {
    if (estado.intervaloReloj) {
        pausarRelojPartido();
    } else {
        $("btn-reloj-toggle").textContent = "Pausar";
        estado.intervaloReloj = setInterval(() => {
            if (estado.segundosReloj > 0) {
                estado.segundosReloj -= 1;
                $("reloj-display").textContent = formatearReloj(estado.segundosReloj);
            } else {
                pausarRelojPartido();
            }
        }, 1000);
    }
});

$("btn-reloj-reset").addEventListener("click", () => {
    pausarRelojPartido();
    estado.segundosReloj = estado.tablero?.cuarto > 4 ? 300 : 600;
    $("reloj-display").textContent = formatearReloj(estado.segundosReloj);
});

$("btn-nuevo-partido").addEventListener("click", () => {
    pausarRelojPartido();
    limpiarTimerMinuto();
    mostrarAlerta(null);
    estado.segundosReloj = 600;
    $("reloj-display").textContent = formatearReloj(estado.segundosReloj);
    cambiarVista("config");
});