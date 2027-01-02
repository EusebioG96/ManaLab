/* El visor de una partida, paso a paso: la mesa, los controles con la línea de tiempo, la gráfica de vida, los momentos clave, lo que pasó
   en cada turno y el resumen. Recibe una partida ya validada (validar.js) y no sabe de dónde viene.
   ManaLabRepeticion.visor.montar(hueco, {partida, idioma}) -> {ir(i), destruir()} */
(function () {
  "use strict";
  const { textos: { ROTULOS, rellenar }, frases: { crear: crearFrases }, pasos: { construir }, mesa: { Mesa },
    cartas: { crear, crearSvg, icono, Imagenes, Cartas, Ampliada } } = window.ManaLabRepeticion;
  const PASO_MS = 1400;                    // reproducción: tiempo entre pasos a 1×
  const VELOCIDADES = [0.5, 1, 2, 4];
  const GRUPO_DE_FASE = { up: "ini", dr: "ini", m1: "m1", bc: "cmb", da: "cmb", db: "cmb", fs: "cmb", cd: "cmb", ec: "cmb", m2: "m2", fin: "fin" };
  const ICONO_DE_HITO = { mano: "mano", ataque: "ataca", baja: "cruz", vida: "vida", fin: "bandera" };
  const LADOS = ["yo", "rival"];
  const conSigno = (n) => (n > 0 ? "+" : "−") + Math.abs(n);

  /* Los colores de lo que se ha visto de tu mazo, en el orden WUBRG */
  function coloresPropios(pasos) {
    const vistos = new Set();
    for (const p of pasos) if (p.tablero) for (const c of [...p.tablero.mano, ...p.tablero.campo_yo]) for (const x of c.col || "") vistos.add(x);
    return [..."WUBRG"].filter((x) => vistos.has(x)).join("");
  }

  class Visor {
    constructor(hueco, partida, idioma) {
      this.hueco = hueco; this.partida = partida; this.r = ROTULOS[idioma];
      Object.assign(this, construir(partida));
      this.frases = crearFrases(idioma);
      this.imagenes = new Imagenes(partida.juego);
      this.cartas = new Cartas({ rotulos: this.r, desconocida: this.frases.desconocida, imagenes: this.imagenes });
      this.ampliada = new Ampliada(this.cartas);
      this.mesa = new Mesa({ cartas: this.cartas, frases: this.frases, rotulos: this.r, porEventos: this.porEventos,
        colores: { yo: coloresPropios(this.pasos), rival: partida.coloresRival } });
      this.i = 0; this.vista = "mesa"; this.zona = ""; this.velocidad = 1; this.reloj = 0; this.reproduciendo = false;
      this.montarMarco();
      this.escuchar();
      this.pintar();
      this.despejarNumeros();
    }

    /* ---------------- textos de un paso */
    titulo(p) {
      if (p.tipo === "turno" && p.turno) return rellenar(this.r.turnoDe, { n: p.turno, w: this.mesa.nombreDe(p.activo) });
      if (p.tipo === "mulligan") return rellenar(this.r.mulligan, { n: p.numero });
      return p.tipo === "final" ? `${this.r.final} · ${this.nombreDelResultado()}` : this.r.manoInicial;
    }
    nombreDelResultado() { return this.r[this.partida.resultado || "desconocido"]; }
    /* La frase del evento de un paso, o "" si se ve por turnos */
    texto(p) { return this.porEventos && p.eventos.length ? this.frases.texto(p.eventos[0]) : ""; }
    grupoDeFase(p) { return this.porEventos && p.eventos.length ? GRUPO_DE_FASE[p.eventos[0].fase] || "" : ""; }
    nota(p) {
      if (p.tipo === "turno") return this.porEventos ? this.r.notaEvento : this.r.notaTurno;
      return { mulligan: this.r.notaMulligan, inicio: this.r.notaInicio, final: this.r.notaFinal }[p.tipo];
    }

    /* ---------------- lo que no cambia de un paso a otro */
    montarMarco() {
      const r = this.r, n = this.pasos.length;
      const flecha = (texto, clase, ...dentro) => crear("button", { type: "button", clase: ["boton", clase, "rep-flecha"], "aria-label": texto, title: texto }, dentro);
      const signo = (texto) => crear("span", { clase: "rep-signo", "aria-hidden": "true", texto }), rotulo = (texto) => crear("span", { clase: "rep-flecha-txt", texto });
      this.anterior = flecha(r.anterior, "secundario", signo("‹"), rotulo(r.anterior));
      this.siguiente = flecha(r.siguiente, "primario", rotulo(r.siguiente), signo("›"));
      this.tituloPaso = crear("b", { clase: "rep-tit-turno" });
      this.posicion = crear("span", {});
      this.anuncio = crear("span", { clase: "solo-lectores", role: "status", "aria-live": "polite", "aria-atomic": "true" });
      this.botonPlay = crear("button", { type: "button", clase: "boton secundario rep-reproducir" });
      this.selectorVelocidad = crear("select", { clase: "selector rep-vel", "aria-label": r.velocidad }, VELOCIDADES.map((v) => crear("option", { value: v, selected: v === 1, texto: `${v}×` })));
      this.vistas = crear("div", { clase: "segmentado", role: "group", "aria-label": r.vista }, ["mesa", "resumen"].map((v) => crear("button", { type: "button", datos: { vista: v }, texto: r[v] })));
      this.linea = this.crearLinea();
      this.hitosCaja = crear("div", { clase: "rep-hitos" }, crear("span", { clase: "rep-hitos-tit", texto: r.claves }), this.hitos.map((h) =>
        crear("button", { type: "button", clase: "rh k-" + h.clase, datos: { i: h.i } }, icono(ICONO_DE_HITO[h.clase]), crear("span", { texto: this.textoDeHito(h) }))));
      this.cuerpo = crear("div", { clase: "rep-donde" });
      const controles = crear("div", { clase: "rep-sup" }, crear("div", { clase: "rep-cab" }, this.anterior,
        crear("div", { clase: "rep-tit" }, this.tituloPaso, this.posicion, this.anuncio), this.siguiente,
        crear("div", { clase: "rep-play" }, this.botonPlay, this.selectorVelocidad), this.vistas), this.linea);
      const avisos = [!this.porEventos && r.antigua, this.porEventos && this.partida.estimada && r.mtgo, this.partida.cortada && r.cortada].filter(Boolean);
      this.rejilla = crear("div", { clase: "rep-rejilla", estilo: { "--pasos": n } }, controles, crear("div", { clase: "rep-vida" }, this.graficaDeVida()), this.hitosCaja,
        avisos.map((a) => crear("p", { clase: "ayuda nota-rep", texto: a })), this.cuerpo,
        crear("p", { clase: "ayuda rep-teclas", texto: this.porEventos ? r.teclas : r.teclasTurno }));
      this.hueco.replaceChildren(crear("div", { clase: "mlrep" }, crear("div", { clase: "rep" }, this.rejilla), this.ampliada.fondo, this.ampliada.caja));
      this.ponerPlay(false);
    }
    crearLinea() {
      const turnos = [];
      this.pasos.forEach((p, i) => {
        if (p.tipo !== "turno") return;
        const ultimo = turnos[turnos.length - 1];
        if (ultimo && ultimo.turno === p.turno) ultimo.n++; else turnos.push({ turno: p.turno, i, n: 1 });
      });
      const empiezan = new Set(turnos.map((t) => t.i));
      this.tramos = this.pasos.map((p, i) => {
        const texto = [this.titulo(p), this.texto(p)].filter(Boolean).join(" · ");
        return crear("button", { type: "button", datos: { i }, "aria-label": texto, title: texto, tabindex: "-1",
          clase: ["rl-seg", p.tipo === "turno" ? p.activo : "extremo", this.grupoDeFase(p) === "cmb" && "cmb", this.porEventos && empiezan.has(i) && "ini-turno"] });
      });
      return crear("div", { clase: "rep-linea", role: "group", "aria-label": this.r.linea, estilo: { "--n": this.pasos.length } },
        crear("div", { clase: "rl-nums", "aria-hidden": "true" }, turnos.map((t) => crear("span", { clase: "rl-num", estilo: { "grid-column": `${t.i + 1} / span ${t.n}` }, texto: t.turno || "" }))),
        crear("div", { clase: "rl-segs" }, this.tramos));
    }
    graficaDeVida() {
      const vidas = this.pasos.map((p) => (p.tablero ? p.tablero.vidas : {})), todas = vidas.flatMap((v) => [v.yo, v.rival]).filter(Number.isInteger);
      if (todas.length < 2) return null;
      const maximo = Math.max(20, ...todas), minimo = Math.min(0, ...todas), alto = (v) => (36 - ((v - minimo) / (maximo - minimo)) * 34).toFixed(1);
      const puntos = (q) => { let v = null; return vidas.map((x, i) => { if (Number.isInteger(x[q])) v = x[q]; return v === null ? "" : `${(i + 0.5) * 10},${alto(v)}`; }).filter(Boolean).join(" "); };
      this.ahora = crearSvg("line", { class: "ahora", x1: 0, x2: 0, y1: 0, y2: 38 });
      return crearSvg("svg", { class: "rl-vida", viewBox: `0 0 ${vidas.length * 10} 38`, preserveAspectRatio: "none", role: "img", "aria-label": this.r.grafica },
        crearSvg("polyline", { class: "rival", points: puntos("rival") }), crearSvg("polyline", { class: "yo", points: puntos("yo") }), this.ahora);
    }
    textoDeHito(h) {
      const p = this.pasos[h.i], turno = p.turno ? " · " + rellenar(this.r.turnoCorto, { n: p.turno }) : "";
      switch (h.clase) {
        case "mano": return this.r.manoInicial + (this.partida.mulligans ? ` · ${this.r.mulligans}: ${this.partida.mulligans}` : "");
        case "ataque": return this.r.primerAtaque + turno;
        case "baja": return this.r.primeraBaja + turno;
        case "vida": return `${this.r.vida} · ${this.mesa.nombreDe(h.q)} ${conSigno(h.delta)}${turno}`;
        default: return `${this.r.final} · ${this.nombreDelResultado()}`;
      }
    }

    /* ---------------- pintar el paso actual */
    pintar() {
      const p = this.pasos[this.i], texto = this.texto(p);
      this.tituloPaso.textContent = this.titulo(p);
      this.posicion.textContent = rellenar(this.r.paso, { i: this.i + 1, n: this.pasos.length }) + (p.turno ? ` · ${this.r.turno} ${p.turno}` : "");
      this.anuncio.textContent = `${this.posicion.textContent}. ${texto || this.titulo(p)}`;
      this.anterior.disabled = this.i === 0;
      this.siguiente.disabled = this.i === this.pasos.length - 1;
      for (const b of this.vistas.children) { b.classList.toggle("activo", b.dataset.vista === this.vista); b.setAttribute("aria-pressed", String(b.dataset.vista === this.vista)); }
      this.tramos.forEach((t, i) => { t.classList.toggle("actual", i === this.i); t.tabIndex = i === this.i ? 0 : -1; if (i === this.i) t.setAttribute("aria-current", "step"); else t.removeAttribute("aria-current"); });
      for (const b of this.hitosCaja.querySelectorAll(".rh")) b.classList.toggle("actual", +b.dataset.i === this.i);
      if (this.ahora) for (const x of ["x1", "x2"]) this.ahora.setAttribute(x, (this.i + 0.5) * 10);
      const conservar = this.dondeEstaElFoco(), bajada = (this.cuerpo.querySelector(".rep-lista") || {}).scrollTop || 0;
      this.rejilla.classList.toggle("en-resumen", this.vista === "resumen");
      this.cuerpo.replaceChildren(...(this.vista === "resumen" ? this.resumen() : this.cuerpoDelPaso(p)));
      this.medirFilas();
      this.mostrarActual(bajada);
      const mismo = conservar && this.cuerpo.querySelector(conservar);
      if (mismo) mismo.focus({ preventScroll: true });
    }
    /* Al repintar se pierde el botón que tenía el foco: esto dice cómo encontrar su sustituto */
    dondeEstaElFoco() {
      const el = document.activeElement;
      if (!el || !this.cuerpo.contains(el)) return "";
      if (el.dataset.zona) return `[data-zona="${el.dataset.zona}"]`;
      return el.dataset.i ? ".re-item.actual button" : "";
    }
    cuerpoDelPaso(p) {
      let antes = null;
      for (let j = this.i - 1; j >= 0 && !antes; j--) antes = this.pasos[j].tablero;
      const fase = p.tipo === "turno" && p.eventos.length && p.eventos[0].tipo !== "inicio_turno" ? this.r.fases[this.grupoDeFase(p)] || "" : "";
      const centro = p.tablero ? this.mesa.pintar(p, { titulo: this.titulo(p), fase, antes, abierta: this.zona, nota: this.nota(p) })
        : [crear("div", { clase: "rep-paso" }, this.mesa.turno(p, this.titulo(p), fase))];
      const extra = this.extra(p);
      return [...centro, extra.length ? crear("div", { clase: "rep-extra" }, extra) : null, crear("div", { clase: "rep-lateral" }, this.cambios(p), this.quePaso(p))].filter(Boolean);
    }
    /* Oculta los números de turno que se montarían sobre el anterior */
    despejarNumeros() {
      let fin = -Infinity;
      for (const n of this.linea.querySelectorAll(".rl-num")) {
        const caja = n.getBoundingClientRect(), cabe = caja.left >= fin + 2;
        n.classList.toggle("oculto", !cabe);
        if (cabe) fin = caja.right;
      }
    }
    /* El ancho de las filas, para que el estilo sepa qué insignias caben en una carta solapada */
    medirFilas() {
      const fila = this.cuerpo.querySelector(".mesa-tapete .rf");
      if (fila) this.rejilla.style.setProperty("--ancho-fila", fila.clientWidth + "px");
    }
    mostrarActual(bajada) {
      const lista = this.cuerpo.querySelector(".rep-lista"), actual = lista && lista.querySelector(".re-item.actual");
      if (!lista) return;
      lista.scrollTop = bajada;
      if (!actual) return;
      const c = lista.getBoundingClientRect(), f = actual.getBoundingClientRect();
      if (f.top < c.top || f.bottom > c.bottom) lista.scrollTop += f.top - c.top - c.height / 3;
    }

    /* ---------------- alrededor de la mesa */
    campo(titulo, contenido) { return crear("div", { clase: "campo" }, crear("span", { clase: "campo-tit", texto: titulo }), contenido); }
    dato(titulo, valor, clase) { return crear("div", { clase: "dato" }, crear("div", { clase: "e-tit", texto: titulo }), crear("div", { clase: ["v", clase], texto: valor || "—" })); }
    listaDeCartas(nombres) {
      if (!nombres.length) return crear("span", { clase: "guion", texto: "—" });
      const cuentas = new Map();
      for (const n of nombres) cuentas.set(n, (cuentas.get(n) || 0) + 1);
      return crear("div", { clase: "cartas" }, [...cuentas].map(([n, k]) => crear("span", { clase: "carta" }, k > 1 ? crear("b", { texto: k }) : null, n || this.frases.desconocida)));
    }
    /* Lo propio de la mano inicial, de un mulligan y del final */
    extra(p) {
      const { partida: x, r } = this, fondo = x.alFondo.length ? this.campo(r.alFondo, this.listaDeCartas(x.alFondo)) : null;
      if (p.tipo === "inicio") {
        const empieza = { play: r.empiezaTu, draw: r.empiezaRival }[x.turnoInicial];
        return [crear("div", { clase: "datos" }, this.dato(r.empieza, empieza), this.dato(r.mulligans, String(x.mulligans))), this.campo(r.manoInicial, this.listaDeCartas(x.manoInicial)),
          x.mulligans ? this.campo(r.manoJugada, this.listaDeCartas(x.manoFinal)) : null, fondo].filter(Boolean);
      }
      if (p.tipo === "mulligan") return p.numero === x.mulligans && fondo ? [fondo] : [];
      if (p.tipo !== "final") return [];
      return [crear("div", { clase: "datos" }, this.dato(r.resultado, this.nombreDelResultado(), { victoria: "bien", derrota: "mal" }[x.resultado]), x.motivo ? this.dato(r.motivo, r.motivos[x.motivo]) : null)];
    }
    cambios(p) {
      if (!p.cambios.length) return null;
      return crear("div", { clase: "rep-cambios" }, crear("span", { clase: "rep-cambios-tit", texto: this.r.cambios }), p.cambios.map((x) => {
        const boton = crear("button", { type: "button", clase: "rcb " + x.t, title: this.mesa.nombreDe(x.q) }, icono(x.t === "sale" ? "menos" : "mas"),
          crear("span", { texto: x.muere ? this.r.muere : this.r.cambio[x.t] }), crear("b", { texto: this.cartas.nombre(x.carta) }));
        this.cartas.porElemento.set(boton, x.carta);
        return boton;
      }));
    }
    quien(q) { return q ? crear("span", { clase: "quien " + q, texto: this.mesa.nombreDe(q) }) : null; }
    /* Los eventos del turno del paso actual, por fases. Por turnos, los del propio paso */
    quePaso(p) {
      if (p.tipo !== "turno") return null;
      const items = this.porEventos ? this.pasos.map((x, i) => ({ e: x.eventos[0], i, turno: x.turno, tipo: x.tipo })).filter((x) => x.tipo === "turno" && x.turno === p.turno)
        : p.eventos.map((e) => ({ e, i: -1 }));
      const grupos = [];
      for (const x of items) {
        const fase = GRUPO_DE_FASE[x.e.fase] || (grupos.length ? grupos[grupos.length - 1].fase : this.porEventos ? "ini" : "");
        if (!grupos.length || grupos[grupos.length - 1].fase !== fase) grupos.push({ fase, items: [] });
        grupos[grupos.length - 1].items.push(x);
      }
      return this.campo(this.r.quePaso, crear("div", { clase: "rep-lista", tabindex: "0" }, grupos.map((g) => crear("div", { clase: "rep-fase" },
        g.fase ? crear("span", { clase: "rep-fase-tit", texto: this.r.fases[g.fase] }) : null, crear("ol", { clase: "rep-eventos" }, g.items.map((x) => this.itemDeEvento(x)))))));
    }
    itemDeEvento({ e, i }) {
      const frase = crear("span", { clase: "que" }, [...this.mesa.frase(e).childNodes]), actual = i === this.i;
      return crear("li", { clase: ["re-item", actual && "actual"] }, i < 0 ? [this.quien(e.q), frase]
        : crear("button", { type: "button", datos: { i }, "aria-current": actual ? "step" : null }, this.quien(e.q), frase));
    }
    resumen() {
      const r = this.r;
      if (!this.turnos.length) return [crear("p", { clase: "ayuda", texto: r.sinJugadas })];
      const porLado = (fn) => LADOS.map((q) => { const s = fn(q); return s ? crear("div", {}, this.quien(q), " ", s) : null; });
      const cambio = (n) => (n ? crear("span", { clase: n > 0 ? "bien" : "mal", texto: conSigno(n) }) : crear("span", { clase: "guion", texto: "0" }));
      const jugadas = (t, q) => [t.tierras[q] ? rellenar(r.tierras, { n: t.tierras[q] }) : "", t.lanza[q].length ? this.frases.nombres(t.lanza[q]) : ""].filter(Boolean).join(this.frases.separador);
      const filas = this.turnos.map((t) => crear("tr", { clase: t.i <= this.i && this.i <= t.fin ? "actual" : "", datos: { i: t.i } },
        crear("td", {}, crear("button", { type: "button", clase: "rep-ir", datos: { i: t.i }, "aria-label": rellenar(r.turnoDe, { n: t.turno, w: this.mesa.nombreDe(t.activo) }) }, String(t.turno)), " ", this.quien(t.activo)),
        crear("td", {}, porLado((q) => jugadas(t, q))), crear("td", {}, t.ataca.length ? this.frases.nombres(t.ataca) : crear("span", { clase: "guion", texto: "—" })),
        crear("td", { clase: "num" }, cambio(t.vida.yo), " / ", cambio(t.vida.rival)), crear("td", {}, porLado((q) => this.frases.nombres(t.bajas[q])))));
      const cabeza = [r.turno, r.jugadas, r.ataque, `${r.vida} (${r.tu} / ${r.rival})`, r.bajas].map((t) => crear("th", { scope: "col", texto: t }));
      return [crear("div", { clase: "tabla-scroll", tabindex: "0", role: "region", "aria-label": r.resumen }, crear("table", { clase: "tabla rep-resumen" }, crear("thead", {}, crear("tr", {}, cabeza)), crear("tbody", {}, filas))),
        crear("p", { clase: "ayuda", texto: r.ayudaResumen })];
    }

    /* ---------------- moverse */
    ir(i) {
      this.i = Math.max(0, Math.min(this.pasos.length - 1, i));
      this.zona = "";
      this.ampliada.cerrar(true);
      this.pintar();
    }
    irAMano(i) { this.parar(); this.ir(i); }
    grupo(i) { const p = this.pasos[i]; return p.tipo === "turno" ? p.turno : p.tipo === "final" ? "final" : "inicio"; }
    primeroDelGrupo(i) { while (i > 0 && this.grupo(i - 1) === this.grupo(i)) i--; return i; }
    irATurno(sentido) {
      let j = this.i;
      if (sentido > 0) { while (j < this.pasos.length - 1 && this.grupo(j) === this.grupo(this.i)) j++; } else {
        j = this.primeroDelGrupo(this.i);
        if (j === this.i && j > 0) j = this.primeroDelGrupo(j - 1);
      }
      this.irAMano(j);
    }
    ponerPlay(encendido) {
      this.reproduciendo = encendido;
      const texto = encendido ? this.r.pausa : this.r.reproducir;
      this.botonPlay.replaceChildren(icono(encendido ? "pausa" : "reproducir"));
      this.botonPlay.setAttribute("aria-label", texto); this.botonPlay.title = texto;
      this.botonPlay.classList.toggle("encendido", encendido);
    }
    parar() { clearTimeout(this.reloj); if (this.reproduciendo) this.ponerPlay(false); }
    programar() { clearTimeout(this.reloj); this.reloj = setTimeout(() => this.avanzar(), PASO_MS / this.velocidad); }
    avanzar() {
      if (!this.reproduciendo || !this.hueco.isConnected || this.i >= this.pasos.length - 1) { this.parar(); return; }
      this.ir(this.i + 1);
      if (this.i >= this.pasos.length - 1) this.parar(); else this.programar();
    }
    alternarPlay() {
      if (this.reproduciendo) { this.parar(); return; }
      if (this.i >= this.pasos.length - 1) this.ir(0);
      this.ponerPlay(true);
      this.programar();
    }

    /* ---------------- ratón y teclado */
    escuchar() {
      this.salida = new AbortController();
      const donde = this.hueco.firstChild, signal = this.salida.signal;
      this.anterior.addEventListener("click", () => this.irAMano(this.i - 1));
      this.siguiente.addEventListener("click", () => this.irAMano(this.i + 1));
      this.botonPlay.addEventListener("click", () => this.alternarPlay());
      this.selectorVelocidad.addEventListener("change", () => { this.velocidad = +this.selectorVelocidad.value || 1; if (this.reproduciendo) this.programar(); });
      donde.addEventListener("click", (e) => this.alPulsar(e.target));
      const cartaDe = (e) => { const el = e.target.closest(".cp, .rcb"); return el && this.cartas.porElemento.has(el) ? el : null; };
      donde.addEventListener("pointerover", (e) => { const el = e.pointerType === "mouse" && cartaDe(e); if (el) this.ampliada.abrirPronto(this.cartas.porElemento.get(el), el); });
      donde.addEventListener("pointerout", (e) => { if (e.pointerType === "mouse" && cartaDe(e)) this.ampliada.cerrar(false); });
      document.addEventListener("keydown", (e) => this.alTeclear(e), { signal });
      window.addEventListener("resize", () => { this.medirFilas(); this.despejarNumeros(); }, { signal });
    }
    alPulsar(donde) {
      const vista = donde.closest("[data-vista]"), zona = donde.closest("[data-zona]"), paso = donde.closest("[data-i]"), carta = donde.closest(".cp, .rcb");
      if (vista) { this.vista = vista.dataset.vista; this.pintar(); } else if (zona) { this.zona = this.zona === zona.dataset.zona ? "" : zona.dataset.zona; this.pintar(); } else if (paso) {
        if (this.vista === "resumen" && this.cuerpo.contains(paso)) this.vista = "mesa";
        this.irAMano(+paso.dataset.i);
      } else if (carta && this.cartas.porElemento.has(carta)) { this.parar(); this.ampliada.abrir(this.cartas.porElemento.get(carta), carta, true); }
    }
    alTeclear(e) {
      if (e.key === "Escape" && this.ampliada.fija) { e.preventDefault(); this.ampliada.cerrar(true); return; }
      if (this.ampliada.fija) { if (e.key === "Tab") { e.preventDefault(); this.ampliada.cerrarBoton.focus(); } return; }
      if ((e.key !== "ArrowLeft" && e.key !== "ArrowRight") || e.altKey || e.ctrlKey || e.metaKey) return;
      if (document.activeElement && document.activeElement.matches("input, select, textarea, video")) return;
      const caja = this.hueco.getBoundingClientRect();
      if (caja.bottom < 80 || caja.top > innerHeight - 80) return;   // solo con el visor a la vista
      e.preventDefault();
      const sentido = e.key === "ArrowLeft" ? -1 : 1;
      if (e.shiftKey) this.irATurno(sentido); else this.irAMano(this.i + sentido);
    }
    destruir() { this.parar(); this.imagenes.parar(); this.ampliada.cerrar(true); this.salida.abort(); this.hueco.replaceChildren(); }
  }

  function montar(hueco, { partida, idioma }) {
    const visor = new Visor(hueco, partida, idioma);
    return { ir: (i) => visor.irAMano(i), destruir: () => visor.destruir() };
  }

  window.ManaLabRepeticion = Object.assign(window.ManaLabRepeticion || {}, { visor: { montar } });
})();
