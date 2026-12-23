/* Pinta el tablero de un paso: la vida y las zonas de cada jugador, el tapete con las cuatro filas de cartas, la pila y tu mano.
   Recibe el paso ya calculado (pasos.js) y devuelve elementos. */
(function () {
  "use strict";
  const { textos: { rellenar }, cartas: { crear, icono, gemas } } = window.ManaLabRepeticion;
  const SOLAPA_DESDE = 9;      // con nueve cartas o más en una fila, se montan unas sobre otras
  const ANCHO_GIRADA = 1.4;    // una carta girada ocupa de ancho su alto
  const MAX_DORSOS = 12;

  class Mesa {
    /* `caso`: {cartas, frases, rotulos, colores: {yo, rival}, porEventos} */
    constructor(caso) { Object.assign(this, caso); }

    nombreDe(q) { return q === "yo" ? this.rotulos.tu : q === "rival" ? this.rotulos.rival : ""; }

    /* Las opciones de dibujo de una carta en este paso */
    opciones(carta, paso, mas) {
      const { nuevas, foco, danio } = paso.marcas, campo = [...paso.tablero.campo_yo, ...paso.tablero.campo_rival];
      const bloqueaA = (carta.bloquea || []).map((i) => campo.find((c) => c.i === i)).filter(Boolean).map((c) => this.cartas.nombre(c));
      return Object.assign({ nueva: nuevas.has(carta), foco: foco.has(carta), danio: danio.get(carta), bloqueaA }, mas);
    }
    /* Las tierras iguales van en una pila con su número: [{carta, n, giradas}] */
    pilasDeTierras(tierras, paso) {
      const pilas = new Map();
      for (const carta of tierras) {
        const clave = [carta.n, carta.n ? "" : carta.g, paso.marcas.nuevas.has(carta), paso.marcas.foco.has(carta), !!carta.ficha].join("|");
        const pila = pilas.get(clave) || { carta, n: 0, giradas: 0 };
        pila.n++; if (carta.girada) pila.giradas++;
        pilas.set(clave, pila);
      }
      return [...pilas.values()];
    }
    /* `lista`: [{carta, o}] con las opciones de cada una */
    fila(clase, lista) {
      const anchos = lista.reduce((s, x) => s + (this.cartas.estaGirada(x.carta, x.o) ? ANCHO_GIRADA : 1), 0);
      return crear("div", { clase: ["rf", clase, lista.length >= SOLAPA_DESDE && "solapa"], estilo: { "--n": lista.length, "--u": anchos.toFixed(1) } },
        lista.map((x) => this.cartas.boton(x.carta, x.o)));
    }
    filasDe(q, paso) {
      const campo = paso.tablero["campo_" + q], sinCriatura = (c) => !c.criatura;
      const tierras = this.pilasDeTierras(campo.filter((c) => c.tierra && !c.criatura), paso).map((p) => ({ carta: p.carta, o: this.opciones(p.carta, paso, p) }));
      const resto = [...campo.filter((c) => c.criatura), ...campo.filter((c) => sinCriatura(c) && !c.tierra)].map((carta) => ({ carta, o: this.opciones(carta, paso) }));
      const salen = paso.salidas.filter((s) => s.q === q).map((s) => ({ carta: s.carta, o: { fantasma: true } }));
      return { tierras: this.fila("tierras", tierras), permanentes: this.fila("permanentes", [...resto, ...salen]) };
    }

    /* ---- cabecera */
    vida(q, tablero, antes) {
      const ahora = tablero.vidas[q], cambio = Number.isInteger(ahora) && antes && Number.isInteger(antes.vidas[q]) ? ahora - antes.vidas[q] : 0;
      return crear("div", { clase: "rj-linea" }, gemas(this.colores[q], true), crear("span", { clase: "rj-nom", texto: this.nombreDe(q) }),
        crear("span", { clase: "rj-vida", role: "group", "aria-label": this.rotulos.vida }, crear("b", { texto: Number.isInteger(ahora) ? ahora : "—" }),
          cambio ? crear("span", { clase: ["rj-delta", cambio > 0 ? "bien" : "mal"], texto: (cambio > 0 ? "+" : "−") + Math.abs(cambio) }) : null));
    }
    manoRival(n) {
      const dorsos = Math.min(n, MAX_DORSOS);
      const abanico = Array.from({ length: dorsos }, (_, k) => crear("i", { clase: "dorso", estilo: { "--k": dorsos > 1 ? (k / (dorsos - 1) - 0.5).toFixed(3) : 0 } }));
      return crear("span", { clase: "rz mano-rival", title: rellenar(this.rotulos.mano, { n }) }, crear("span", { clase: "abanico", "aria-hidden": "true" }, abanico),
        crear("b", {}, crear("span", { clase: "solo-lectores", texto: rellenar(this.rotulos.mano, { n }) }), crear("span", { "aria-hidden": "true", texto: n })));
    }
    /* Un contador de zona; si se conocen sus cartas, un botón que las abre */
    chip(zona, q, paso, abierta) {
      const n = paso.tablero.zonas[q][zona], lista = zona === "biblioteca" ? [] : paso.tablero[zona][q], texto = rellenar(this.rotulos[zona], { n: n === undefined ? lista.length : n });
      if (n === undefined && !lista.length) return null;
      if (zona === "exilio" && !n && !lista.length) return null;
      if (!lista.length) return crear("span", { clase: "rz", texto });
      const llega = paso.cambios.some((x) => x.q === q && (zona === "cementerio" ? x.t === "cem" : x.t === "exi"));
      return crear("button", { type: "button", clase: ["rz", llega && "nuevo"], datos: { zona: `${zona}_${q}` }, "aria-expanded": String(abierta === `${zona}_${q}`), texto });
    }
    zonasDe(q, paso, abierta) {
      const n = paso.tablero.zonas[q].mano;
      const mano = n === undefined ? null : q === "rival" && n > 0 ? this.manoRival(n) : crear("span", { clase: "rz", texto: rellenar(this.rotulos.mano, { n }) });
      return crear("div", { clase: "rj-zonas" }, mano, ["biblioteca", "cementerio", "exilio"].map((z) => this.chip(z, q, paso, abierta)));
    }
    panelDeZona(paso, abierta) {
      if (!abierta) return null;
      const [zona, q] = abierta.split("_"), lista = paso.tablero[zona][q];
      if (!lista.length) return null;
      return crear("div", { clase: "rz-panel" }, crear("span", { clase: "rz-tit", texto: `${this.nombreDe(q)} · ${rellenar(this.rotulos[zona], { n: lista.length })}` }),
        crear("div", { clase: "cartas" }, lista.map((c) => this.cartas.boton(c, { enMano: true }))));
    }
    jugador(q, paso, antes, abierta) {
      return crear("div", { clase: "rj " + q }, this.vida(q, paso.tablero, antes), this.zonasDe(q, paso, abierta));
    }

    /* La frase de un paso con sus cartas en negrita */
    frase(evento) {
      return crear("span", { clase: "re-txt" }, this.frases.trozos(evento).map((t) => (t.fuerte ? crear("b", { texto: t.texto }) : t.texto)));
    }
    /* `titulo`: «Turno 4 · Rival»; `fase`: su rótulo o "" */
    turno(paso, titulo, fase) {
      const e = this.porEventos && paso.eventos[0];
      return crear("div", { clase: "mesa-turno" }, crear("b", { texto: titulo }), e ? crear("div", { clase: ["rep-evento", e.q] }, this.frase(e),
        fase ? crear("span", { clase: "re-fase", texto: fase }) : null, e.estimado ? crear("span", { clase: "re-inc", texto: "≈" }) : null) : crear("span", {}));
    }

    /* ---- la mesa entera. `o`: {titulo, fase, antes: tablero anterior, abierta: zona abierta, nota} */
    pintar(paso, o) {
      const rival = this.filasDe("rival", paso), yo = this.filasDe("yo", paso), { pila, mano } = paso.tablero;
      const enPila = pila.length ? [crear("span", { clase: "rt-pila-tit", texto: this.rotulos.pila }), pila.map((c) => this.cartas.boton(c, this.opciones(c, paso, { enMano: true })))] : null;
      const mesa = crear("div", { clase: "rep-mesa" }, crear("div", { clase: "rep-tablero" },
        crear("div", { clase: "mesa-cab" }, this.jugador("rival", paso, o.antes, o.abierta), this.turno(paso, o.titulo, o.fase), this.jugador("yo", paso, o.antes, o.abierta)),
        crear("div", { clase: "mesa-escena" }, crear("div", { clase: "mesa-tapete" },
          crear("div", { clase: "rt rival" }, rival.tierras, rival.permanentes),
          crear("div", { clase: ["rt-centro", this.porEventos && "con-pila"] }, enPila ? crear("div", { clase: "rt-pila" }, enPila) : null),
          crear("div", { clase: "rt yo" }, yo.permanentes, yo.tierras)))));
      const bajo = crear("div", { clase: "rep-bajo" }, this.panelDeZona(paso, o.abierta),
        crear("div", { clase: "rt-mano" }, crear("span", { clase: "rt-mano-tit", texto: this.rotulos.tuMano }),
          crear("div", { clase: "rf en-mano" }, mano.length ? mano.map((c) => this.cartas.boton(c, this.opciones(c, paso, { enMano: true }))) : crear("span", { clase: "guion", texto: "—" }))),
        crear("div", { clase: "mesa-pie" }, this.leyenda(paso), crear("p", { clase: "ayuda", texto: o.nota })));
      return [mesa, bajo];
    }
    leyenda(paso) {
      const r = this.rotulos, t = paso.tablero, todas = [...t.campo_yo, ...t.campo_rival, ...t.mano, ...t.pila], m = paso.marcas;
      const usa = [[m.foco.size, "foco", "mas", r.evento], [todas.some((c) => m.nuevas.has(c)), "nuevo", "mas", r.nueva], [todas.some((c) => c.ataca), "ataca", "ataca", r.ataca],
        [todas.some((c) => (c.bloquea || []).length), "bloquea", "bloquea", r.bloquea], [m.danio.size, "herida", "menos", r.danio]].filter((x) => x[0]);
      return usa.length ? crear("div", { clase: "rep-leyenda" }, usa.map(([, clase, dibujo, texto]) => crear("span", { clase: "lg " + clase }, icono(dibujo), texto))) : null;
    }
  }

  window.ManaLabRepeticion = Object.assign(window.ManaLabRepeticion || {}, { mesa: { Mesa } });
})();
