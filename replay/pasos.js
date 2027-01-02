/* Los pasos de la repetición de una partida ya validada (validar.js): la mano inicial, uno por mulligan, uno por evento y el final. Si la
   partida no trae el tablero de cada evento, uno por turno. Sigue a manalab_eventos.py y manalab_repeticion.py de la app. Solo cálculo.
   Un paso: {tipo, turno, activo, eventos, tablero, marcas, cambios, salidas}. Las cartas se comparten entre pasos y no se modifican: lo
   que cambia de un paso a otro va en `marcas` ({nuevas, foco: Set de cartas; danio: Map carta -> daño}). */
(function () {
  "use strict";
  const LADOS = ["yo", "rival"];
  // clave del cambio -> su sitio en el tablero
  const SITIOS = { mano: ["mano"], pila: ["pila"], cy: ["campo_yo"], cr: ["campo_rival"], gy: ["cementerio", "yo"], gr: ["cementerio", "rival"],
    ey: ["exilio", "yo"], er: ["exilio", "rival"] };
  const BAJAS = new Set(["SBA_Damage", "SBA_ZeroToughness", "Destroy", "Sacrifice"]);
  const VAIVEN = 5;          // cambio de vida en un turno que merece ser un momento clave
  const MAX_VAIVENES = 3, MAX_CAMBIOS = 24;

  /* ---------------- tablero */
  const vacio = () => ({ vidas: {}, zonas: { yo: {}, rival: {} }, mano: [], pila: [], campo_yo: [], campo_rival: [],
    cementerio: { yo: [], rival: [] }, exilio: { yo: [], rival: [] } });
  const listaEn = (tablero, [a, b]) => (b ? tablero[a][b] : tablero[a]);

  // el orden del campo en la app: criaturas, lo demás y tierras; por nombre
  function ordenDeCampo(a, b) {
    return (a.tierra ? 1 : 0) - (b.tierra ? 1 : 0) || (a.criatura ? 0 : 1) - (b.criatura ? 0 : 1) || (a.n < b.n ? -1 : a.n > b.n ? 1 : 0);
  }
  function conParche(c, parche) {
    const nueva = Object.assign({}, c);
    for (const [clave, v] of Object.entries(parche)) { if (v === null) delete nueva[clave]; else nueva[clave] = v; }
    return nueva;
  }
  function listaTras(lista, cambio) {
    if (cambio.entera) return cambio.entera;
    const quedan = lista.filter((c) => !cambio.salen.has(c.i)).map((c) => (cambio.parches.has(c.i) ? conParche(c, cambio.parches.get(c.i)) : c));
    return quedan.concat(cambio.entran);
  }
  function tableroTras(antes, cambio) {
    const nuevo = { vidas: Object.assign({}, antes.vidas, cambio.vidas), zonas: { yo: Object.assign({}, antes.zonas.yo), rival: Object.assign({}, antes.zonas.rival) },
      mano: antes.mano, pila: antes.pila, campo_yo: antes.campo_yo, campo_rival: antes.campo_rival,
      cementerio: Object.assign({}, antes.cementerio), exilio: Object.assign({}, antes.exilio) };
    if (cambio.zonas) {
      for (const q of LADOS) for (const [z, n] of Object.entries(cambio.zonas[q])) { if (n === null) delete nuevo.zonas[q][z]; else nuevo.zonas[q][z] = n; }
    }
    for (const [clave, c] of Object.entries(cambio.listas)) {
      const [a, b] = SITIOS[clave], lista = listaTras(listaEn(nuevo, SITIOS[clave]), c);
      if (a.startsWith("campo")) lista.sort(ordenDeCampo);
      if (b) nuevo[a][b] = lista; else nuevo[a] = lista;
    }
    // la mano tras un mulligan llega sin contador: son las cartas que se ven
    if (!Number.isInteger(nuevo.zonas.yo.mano)) nuevo.zonas.yo.mano = nuevo.mano.length;
    return nuevo;
  }
  function tableroDeMano(mano) {
    const t = vacio();
    t.mano = mano; t.zonas.yo.mano = mano.length;
    return t;
  }
  const todasLasCartas = (t) => [...t.mano, ...t.pila, ...t.campo_yo, ...t.campo_rival, ...LADOS.flatMap((q) => [...t.cementerio[q], ...t.exilio[q]])];

  /* ---------------- pasos */
  function pasoInicial(p) {
    return { tipo: "inicio", eventos: [], tablero: p.manos.length ? tableroDeMano(p.manos[0]) : null };
  }
  const pasoFinal = (tablero) => ({ tipo: "final", eventos: [], tablero });
  const fotoFinal = (p) => { const f = p.fotos.filter((x) => x.final).pop(); return f ? f.tablero : null; };

  /* Pone nombre a los objetivos de Arena, que llegan como números de objeto. Si uno no se ve en toda la partida, el evento se queda sin ellos. */
  function resolverObjetivos(eventos, tableros) {
    if (!eventos.some((e) => e.apuntados && e.apuntados.length)) return;
    const vistos = new Map();
    for (const t of tableros) for (const c of todasLasCartas(t)) if (c.i !== null && c.n && !vistos.has(c.i)) vistos.set(c.i, c.n);
    eventos.forEach((e, k) => {
      if (!e.apuntados || !e.apuntados.length) return;
      const ahora = new Map(todasLasCartas(tableros[k]).map((c) => [c.i, c.n]));
      const nombres = e.apuntados.map((x) => (LADOS.includes(x) ? x : ahora.get(x) || vistos.get(x)));
      if (!nombres.every(Boolean)) return;
      e.objetivos = nombres;
      e.ids = [...new Set([...e.ids, ...e.apuntados.filter((x) => !LADOS.includes(x))])];
    });
  }
  function pasosPorEvento(p) {
    const pasos = [pasoInicial(p)], tableros = [];
    let tablero = vacio(), turno = 0, activo = "";
    for (let k = 1; k <= Math.min(p.mulligans, p.manos.length - 1); k++) {
      pasos.push({ tipo: "mulligan", turno: 0, activo: "yo", numero: k, eventos: [{ q: "yo", tipo: "mulligan", n: k }], tablero: tableroDeMano(p.manos[k]) });
    }
    for (const e of p.eventos) { tablero = tableroTras(tablero, e.cambio); tableros.push(tablero); }
    resolverObjetivos(p.eventos, tableros);
    p.eventos.forEach((e, k) => {
      if (e.tipo === "inicio_turno") { turno = e.turno; activo = e.q; }
      pasos.push({ tipo: "turno", turno, activo, eventos: [e], tablero: tableros[k] });
    });
    pasos.push(pasoFinal(fotoFinal(p) || tablero));
    return pasos;
  }
  /* Cada turno enseña el tablero al terminar: su foto de fin de turno, la del principio del siguiente o la final */
  function pasosPorTurno(p) {
    const pasos = [pasoInicial(p)], fines = new Map(p.finesDeTurno.map((f) => [f.turno, f.tablero])), inicios = new Map();
    for (const f of p.fotos) if (!f.final && f.turno !== null && !inicios.has(f.turno)) inicios.set(f.turno, f.tablero);
    for (const e of p.lineas) {
      if (e.tipo === "inicio_turno") pasos.push({ tipo: "turno", turno: e.turno, activo: e.q, eventos: [], tablero: null });
      else if (pasos.length > 1) pasos[pasos.length - 1].eventos.push(e);
    }
    const turnos = pasos.slice(1), final = fotoFinal(p);
    turnos.forEach((x, i) => { x.tablero = fines.get(x.turno) || (i + 1 < turnos.length ? inicios.get(turnos[i + 1].turno) : final) || null; });
    pasos.push(pasoFinal(final));
    return pasos;
  }

  /* ---------------- qué cambia en cada paso */
  /* {id de objeto: [zona, de quién, carta]} */
  function inventario(t) {
    const inv = new Map();
    const poner = (zona, q, cartas) => { for (const c of cartas) if (c.i !== null) inv.set(c.i, [zona, zona === "pila" ? c.q || "" : q, c]); };
    poner("mano", "yo", t.mano); poner("pila", "", t.pila); poner("campo", "yo", t.campo_yo); poner("campo", "rival", t.campo_rival);
    for (const zona of ["cementerio", "exilio"]) for (const q of LADOS) poner(zona, q, t[zona][q]);
    return inv;
  }
  function claseDeCambio(zona, de, q) {
    if (zona === "campo") return "entra";
    if (zona === "pila") return "pila";
    if (zona === "mano") return !de && q === "yo" ? "roba" : "mano";
    return de === "campo" ? "sale" : zona === "cementerio" ? "cem" : "exi";
  }
  /* Las cartas que han llegado a otra zona y las que han salido del campo entre dos tableros */
  function cambiosEntre(antes, ahora, evento, marcas) {
    const a = inventario(antes), b = inventario(ahora), cambios = [], salidas = [];
    let libres = [...a].filter(([i, [zona]]) => !b.has(i) || b.get(i)[0] !== zona);
    // Arena cambia el número de objeto al mover una carta de zona: se empareja por carta
    const origenDe = (i, zona, q, c) => {
      if (a.has(i)) { libres = libres.filter((x) => x[0] !== i); return a.get(i)[0]; }
      const k = libres.findIndex(([j, [z0, q0, c0]]) => c.g && c0.g === c.g && (q0 === q || zona === "pila" || z0 === "pila") && (!b.has(j) || b.get(j)[0] !== z0));
      return k < 0 ? "" : libres.splice(k, 1)[0][1][0];
    };
    for (const [i, [zona, q, c]] of b) {
      if (a.has(i) && a.get(i)[0] === zona) continue;
      const t = claseDeCambio(zona, origenDe(i, zona, q, c), q);
      marcas.nuevas.add(c);
      if (t === "mano" && q === "rival") continue;
      cambios.push({ t, carta: c, q, muere: t === "sale" && /^SBA_/.test(evento.tipo) && (evento.cartas || []).includes(c.n) });
      if (t === "sale") salidas.push({ carta: c, q });
    }
    for (const [i, [zona, q, c]] of libres) if (zona === "campo" && !b.has(i)) { cambios.push({ t: "sale", carta: c, q }); salidas.push({ carta: c, q }); }
    return [cambios.slice(0, MAX_CAMBIOS), salidas.slice(0, MAX_CAMBIOS)];
  }
  function marcarFoco(tablero, evento, marcas) {
    const cartas = todasLasCartas(tablero), ids = new Set(evento.ids || []);
    let elegidas = ids.size ? cartas.filter((c) => ids.has(c.i)) : [];
    if (!elegidas.length && !["daño", "apunta"].includes(evento.tipo)) {
      const nombres = new Set((evento.cartas || []).filter(Boolean));
      elegidas = cartas.filter((c) => nombres.has(c.n));
    }
    for (const c of elegidas) marcas.foco.add(c);
  }
  function marcarPasos(pasos) {
    let antes = null;
    for (const p of pasos) {
      p.marcas = { nuevas: new Set(), foco: new Set(), danio: new Map() }; p.cambios = []; p.salidas = [];
      if (p.tipo !== "turno" || !p.tablero) continue;
      const e = p.eventos.length === 1 ? p.eventos[0] : {};
      if (antes) [p.cambios, p.salidas] = cambiosEntre(antes, p.tablero, e, p.marcas);
      marcarFoco(p.tablero, e, p.marcas);
      if (e.tipo === "daño" && e.cantidad) {
        for (const c of [...p.tablero.campo_yo, ...p.tablero.campo_rival]) if (c.criatura && c.n && e.objetivos.includes(c.n)) p.marcas.danio.set(c, e.cantidad);
      }
      antes = p.tablero;
    }
  }

  /* ---------------- resumen por turnos y momentos clave */
  function resumenDeTurnos(pasos) {
    const turnos = new Map();
    pasos.forEach((p, i) => {
      if (p.tipo !== "turno") return;
      if (!turnos.has(p.turno)) {
        turnos.set(p.turno, { turno: p.turno, activo: p.activo, i, tierras: { yo: 0, rival: 0 }, lanza: { yo: [], rival: [] }, ataca: [],
          vida: { yo: 0, rival: 0 }, bajas: { yo: [], rival: [] } });
      }
      const t = turnos.get(p.turno);
      t.fin = i;
      for (const e of p.eventos) {
        if (!LADOS.includes(e.q)) continue;
        if (e.tipo === "PlayLand") t.tierras[e.q]++;
        else if (e.tipo === "CastSpell") t.lanza[e.q].push(...e.cartas);
        else if (e.tipo === "ataca con") t.ataca.push(...e.cartas);
        else if (e.tipo === "vida") t.vida[e.q] += e.vida[1] - e.vida[0];
        else if (BAJAS.has(e.tipo)) t.bajas[e.q].push(...e.cartas);
      }
    });
    return [...turnos.values()];
  }
  function vaivenes(pasos) {
    const porTurno = new Map();
    pasos.forEach((p, i) => {
      if (p.tipo !== "turno") return;
      if (!porTurno.has(p.turno)) porTurno.set(p.turno, { yo: { delta: 0, i }, rival: { delta: 0, i } });
      for (const e of p.eventos) if (e.tipo === "vida") { const x = porTurno.get(p.turno)[e.q]; x.delta += e.vida[1] - e.vida[0]; x.i = i; }
    });
    return [...porTurno.values()].flatMap((t) => LADOS.map((q) => ({ clase: "vida", q, delta: t[q].delta, i: t[q].i })))
      .filter((h) => Math.abs(h.delta) >= VAIVEN).sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta)).slice(0, MAX_VAIVENES);
  }
  /* Los momentos a los que merece saltar: [{i: índice del paso, clase: mano | ataque | baja | vida | fin}] */
  function momentosClave(pasos) {
    const primero = (cumple) => pasos.findIndex((p) => p.eventos.some(cumple));
    const ataque = primero((e) => e.tipo === "ataca con");
    const muere = primero((e) => BAJAS.has(e.tipo));
    // Magic Online no siempre escribe que algo muere: se ve como una carta que va del campo al cementerio
    const alCementerio = pasos.findIndex((p) => p.eventos.some((e) => e.tipo === "zona" && e.zona === "cementerio") && p.salidas.length > 0);
    const baja = [muere, alCementerio].filter((i) => i >= 0).sort((a, b) => a - b)[0];
    const hitos = [{ i: 0, clase: "mano" }, ...vaivenes(pasos), { i: pasos.length - 1, clase: "fin" }];
    if (ataque >= 0) hitos.push({ i: ataque, clase: "ataque" });
    if (baja !== undefined) hitos.push({ i: baja, clase: "baja" });
    return hitos.sort((a, b) => a.i - b.i);
  }

  /* Todo lo que pinta el visor: {pasos, turnos, hitos, porEventos} */
  function construir(partida) {
    const porEventos = !!partida.eventos, pasos = porEventos ? pasosPorEvento(partida) : pasosPorTurno(partida);
    marcarPasos(pasos);
    return { pasos, turnos: resumenDeTurnos(pasos), hitos: momentosClave(pasos), porEventos };
  }

  window.ManaLabRepeticion = Object.assign(window.ManaLabRepeticion || {}, { pasos: { construir } });
})();
