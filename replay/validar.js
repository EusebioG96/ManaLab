/* Construye, a partir de una partida de un archivo que puede venir de cualquiera, el objeto que recibe el visor. Todo se rehace campo a
   campo: solo salen números, palabras de listas cerradas y nombres de carta comprobados (lineas.js). Una clave desconocida se pierde.

   La partida: {juego, numero, turnoInicial, resultado, motivo, mulligans, manoInicial, manoFinal, alFondo, manos, coloresRival, eventos,
   lineas, fotos, finesDeTurno, cortada, estimada}. `eventos` es null si la partida no trae el tablero de cada uno: entonces se ve por
   turnos, con `lineas` y `fotos`. Un estado del tablero: {vidas, zonas, mano, pila, campo_yo, campo_rival, cementerio, exilio}. */
(function () {
  "use strict";
  const LADOS = ["yo", "rival"];
  const LIMITES = { eventos: 2000, lineas: 5000, fotos: 400, cartas: 400, objetivos: 40, manos: 8, mano: 12 };
  const EVENTOS_V = 1;          // la versión de `eventos` que se sabe leer
  const PILA_V = 2;             // Magic Online: desde esta versión la pila se guarda bien resuelta; antes, no se enseña
  const DESPLAZA_MTGO = 5000000;   // la app guarda una carta de Magic Online como este número más su CatalogID
  const MAX_ID = 1e9;
  const FASES = new Set(["up", "dr", "m1", "bc", "da", "db", "fs", "cd", "ec", "m2", "fin"]);
  const ZONAS = ["mano", "biblioteca", "cementerio", "exilio", "campo", "pila"];
  const TIPOS_REGISTRO = { Draw: "Draw", Resolve: "Resolve", zona: "zona", contador: "contador", fin: "fin", ficha: "crea ficha" };
  const LISTAS = ["mano", "pila", "cy", "cr", "gy", "gr", "ey", "er"];
  const MARCAS = ["girada", "tierra", "criatura", "planeswalker", "ficha", "ataca", "bloqueada", "hab"];
  const CLASES_CONTADOR = new Set(["stun", "poison", "loyalty", "charge", "shield", "+1/+1", "-1/-1"]);
  const RESULTADOS = new Set(["victoria", "derrota"]);
  const MOTIVOS = new Set(["Game", "Concede", "Timeout", "Draw"]);

  const esObjeto = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
  const listaDe = (v, tope) => (Array.isArray(v) ? v.slice(0, tope) : []);
  /* `v` si es un entero entre los dos límites; si no, null */
  const entero = (v, minimo = -99999, maximo = 99999) => (Number.isInteger(v) && v >= minimo && v <= maximo ? v : null);
  const identificador = (v) => entero(v, -MAX_ID, MAX_ID);
  const resultado = (v) => (RESULTADOS.has(v) ? v : "");
  const colores = (v) => [..."WUBRG"].filter((c) => typeof v === "string" && v.includes(c)).join("");

  /* ¿Trae la partida algún turno que enseñar? (sin validarla entera) */
  function tieneTurnos(detalle) {
    const { RE_TURNO } = window.ManaLabRepeticion.lineas;
    return esObjeto(detalle) && listaDe(detalle.linea, LIMITES.lineas).some((l) => typeof l === "string" && RE_TURNO.test(l));
  }

  /* ---------------- cartas y tablero */
  function contadoresDeCarta(v) {
    if (!esObjeto(v)) return undefined;
    // el número de clase de Arena: el 1 es +1/+1; los demás se cuentan sin nombre
    return Object.entries(v).slice(0, 12).filter(([k, n]) => /^\d{1,5}$/.test(k) && entero(n) !== null).map(([k, n]) => [k === "1" ? "+1/+1" : "", n]);
  }
  /* El valor ya comprobado de un campo de carta, o undefined si el campo no se conoce o no vale */
  function campoDeCarta(clave, v, mtgo, lector) {
    if (MARCAS.includes(clave)) return v ? 1 : 0;
    switch (clave) {
      case "n": return lector.aprender(lector.carta(v));
      case "g": { const g = entero(v, 1, MAX_ID); return g === null ? 0 : mtgo && g > DESPLAZA_MTGO ? g - DESPLAZA_MTGO : g; }
      case "col": return colores(v);
      case "q": return LADOS.includes(v) ? v : "";
      case "pt": return typeof v === "string" && /^[-+*\d]{1,5}\/[-+*\d]{1,5}$/.test(v) ? v : "";
      case "lealtad": case "danio": { const n = entero(v); return n === null ? undefined : n; }
      case "bloquea": return listaDe(v, LIMITES.objetivos).map(identificador).filter((x) => x !== null);
      case "ctr": return contadoresDeCarta(v);
      default: return undefined;
    }
  }
  const CAMPOS = ["n", "g", "col", "q", "pt", "lealtad", "danio", "bloquea", "ctr", ...MARCAS];

  function carta(c, mtgo, lector) {
    if (!esObjeto(c)) return null;
    const salida = { i: identificador(c.i), n: "", g: 0 };
    for (const clave of CAMPOS) {
      if (c[clave] === undefined || c[clave] === null) continue;
      const v = campoDeCarta(clave, c[clave], mtgo, lector);
      if (v !== undefined) salida[clave] = v;
    }
    return salida;
  }
  const cartas = (v, mtgo, lector) => listaDe(v, LIMITES.cartas).map((c) => carta(c, mtgo, lector)).filter(Boolean);

  /* Un parche de carta: {campo: valor comprobado, o null si el campo desaparece} */
  function parche(p, mtgo, lector) {
    const salida = {};
    for (const clave of CAMPOS) {
      if (p[clave] === undefined) continue;
      const v = p[clave] === null ? null : campoDeCarta(clave, p[clave], mtgo, lector);
      if (v !== undefined) salida[clave] = v;
    }
    return salida;
  }
  function cambioDeLista(v, mtgo, lector) {
    if (!esObjeto(v)) return null;
    if (v["="]) return { entera: cartas(v["="], mtgo, lector) };
    const parches = new Map();
    if (esObjeto(v["~"])) {
      for (const [id, p] of Object.entries(v["~"]).slice(0, LIMITES.cartas)) {
        if (/^-?\d{1,10}$/.test(id) && esObjeto(p)) parches.set(+id, parche(p, mtgo, lector));
      }
    }
    return { entran: cartas(v["+"], mtgo, lector).filter((c) => c.i !== null), salen: new Set(listaDe(v["-"], LIMITES.cartas)), parches };
  }
  function vidas(v) {
    const salida = {};
    if (esObjeto(v)) for (const q of LADOS) if (entero(v[q]) !== null) salida[q] = v[q];
    return salida;
  }
  /* Contadores de zona por jugador; con `parcial`, un null se conserva (la zona deja de contarse) */
  function zonas(v, parcial) {
    const salida = { yo: {}, rival: {} };
    for (const q of LADOS) {
      if (!esObjeto(v) || !esObjeto(v[q])) continue;
      for (const z of ZONAS) {
        if (entero(v[q][z], 0) !== null) salida[q][z] = v[q][z];
        else if (parcial && v[q][z] === null) salida[q][z] = null;
      }
    }
    return salida;
  }
  /* Lo que cambia en el tablero con un evento: {vidas, zonas, listas: {cy: {...}, ...}} */
  function cambio(d, sinPila, mtgo, lector) {
    const salida = { vidas: {}, zonas: null, listas: {} };
    if (!esObjeto(d)) return salida;
    salida.vidas = vidas(d.v);
    if (d.z) salida.zonas = zonas(d.z, true);
    for (const clave of LISTAS) {
      const l = d[clave] && !(sinPila && clave === "pila") ? cambioDeLista(d[clave], mtgo, lector) : null;
      if (l) salida.listas[clave] = l;
    }
    return salida;
  }
  function foto(f, sinPila, mtgo, lector) {
    const porLado = (v) => ({ yo: cartas(esObjeto(v) ? v.yo : null, mtgo, lector), rival: cartas(esObjeto(v) ? v.rival : null, mtgo, lector) });
    return { turno: entero(f.turno, 0, 9999), final: !!f.final, tablero: { vidas: vidas(f.vidas), zonas: zonas(f.zonas, false),
      mano: cartas(f.mano, mtgo, lector), pila: sinPila ? [] : cartas(f.pila, mtgo, lector), campo_yo: cartas(f.campo_yo, mtgo, lector),
      campo_rival: cartas(f.campo_rival, mtgo, lector), cementerio: porLado(f.cementerio), exilio: porLado(f.exilio) } };
  }

  /* ---------------- eventos */
  /* Los objetivos de Arena, [[grupo, x, ...], ...] -> [id | "yo" | "rival"], por grupo y sin repetir */
  function apuntados(ob) {
    const grupos = listaDe(ob, LIMITES.objetivos).filter((g) => Array.isArray(g) && g.length);
    grupos.sort((a, b) => (Number.isInteger(a[0]) ? a[0] : MAX_ID) - (Number.isInteger(b[0]) ? b[0] : MAX_ID));
    const todos = grupos.flatMap((g) => g.slice(1, LIMITES.objetivos)).filter((x) => LADOS.includes(x) || identificador(x) !== null);
    return [...new Set(todos)].slice(0, LIMITES.objetivos);
  }
  function eventoSinLinea(r, lector) {
    const tipo = Object.prototype.hasOwnProperty.call(TIPOS_REGISTRO, r.k) ? TIPOS_REGISTRO[r.k] : "otro";
    const e = { q: LADOS.includes(r.q) ? r.q : "", tipo, cartas: r.c ? [lector.carta(r.c)] : [] };
    if (tipo === "zona") e.zona = ZONAS.includes(r.a) ? r.a : "";
    if (tipo === "contador") {
      e.x = entero(r.x) || 0;
      const clase = typeof r.z === "string" ? r.z.toLowerCase() : "";
      e.cuentas = [[e.x, r.ct === 1 ? "+1/+1" : CLASES_CONTADOR.has(clase) ? clase : ""]];
    }
    return e;
  }
  /* Un evento guardado; null si apunta fuera de la cronología (entonces no se puede confiar en la serie) */
  function evento(r, lineas, caso) {
    const { lector, mtgo, sinPila } = caso;
    if (!esObjeto(r)) return null;
    let e;
    if (r.l !== undefined && r.l !== null) {
      if (entero(r.l, 0, lineas.length - 1) === null) return null;
      e = lector.evento(lineas[r.l], lineas[r.l - 1]);
      if (e.tipo === "Return" && ZONAS.includes(r.a) && r.a !== "mano") e.zona = r.a;   // Arena también llama «Return» a reanimar
    } else e = eventoSinLinea(r, lector);
    e.fase = FASES.has(r.f) ? r.f : "";
    e.ids = listaDe(r.i, 24).map(identificador).filter((x) => x !== null);
    e.habilidad = !!r.h;
    e.estimado = r.fi === 1 || r.gi === 1;
    e.parte = /^[a-z]$/.test(r.pa) ? r.pa : "";
    if (r.ob) e.apuntados = apuntados(r.ob);
    e.cambio = cambio(r.d, sinPila, mtgo, lector);
    return e;
  }
  /* Todos los eventos con su cambio, o null si la partida no los trae o alguno no sirve (cada uno se apoya en el anterior) */
  function eventos(detalle, lineas, caso) {
    const crudos = detalle.eventos;
    if (detalle.eventos_v !== EVENTOS_V || !Array.isArray(crudos) || !crudos.length || crudos.length > LIMITES.eventos) return null;
    for (const r of crudos) if (esObjeto(r)) aprenderDe(r.d, caso);
    const salida = crudos.map((r) => evento(r, lineas, caso));
    return salida.includes(null) ? null : salida;
  }
  /* Los nombres con coma de la mesa se aprenden antes de leer las líneas: sin ellos no se sabe dónde se parte una lista */
  function aprenderDe(d, caso) {
    if (!esObjeto(d)) return;
    for (const clave of LISTAS) {
      if (!esObjeto(d[clave])) continue;
      for (const c of [...listaDe(d[clave]["+"], LIMITES.cartas), ...listaDe(d[clave]["="], LIMITES.cartas)]) {
        if (esObjeto(c) && typeof c.n === "string" && c.n.includes(", ")) caso.lector.aprender(caso.lector.carta(c.n));
      }
    }
  }

  /* ---------------- manos */
  /* «3x Forest» -> tres «Forest» */
  function manoDeNombres(v, lector) {
    return listaDe(v, 60).filter((s) => typeof s === "string").flatMap((s) => {
      const m = /^(\d{1,2})x\s+(.+)$/.exec(s.trim());
      return m ? Array(Math.min(+m[1], 20)).fill(lector.carta(m[2])) : [lector.carta(s)];
    }).slice(0, 20);
  }
  const esPar = (c) => Array.isArray(c) && c.length === 2 && typeof c[1] === "string";
  function manos(v, mtgo, lector) {
    return listaDe(v, LIMITES.manos).map((mano) => listaDe(mano, LIMITES.mano).filter(esPar).map(([g, n]) => carta({ g, n }, mtgo, lector)));
  }

  /* La partida que recibe el visor. `fila` y `detalle` son los del archivo; `jugadores`: {yo: [nombres], rival: [nombres]} */
  function partida(fila, detalle, jugadores) {
    const det = esObjeto(detalle) ? detalle : {}, mtgo = det.plataforma === "mtgo" || fila.plataforma === "mtgo";
    const lector = window.ManaLabRepeticion.lineas.crear(jugadores);
    const sinPila = mtgo && !(entero(det.pila_v) >= PILA_V);
    const caso = { lector, mtgo, sinPila };
    const lineas = listaDe(det.linea, LIMITES.lineas).map((l) => (typeof l === "string" ? l : ""));
    const mulligans = entero(fila.mulligans, 0, 7) || 0;
    const fotos = listaDe(det.fotos, LIMITES.fotos).filter(esObjeto).map((f) => foto(f, sinPila, mtgo, lector));
    const conTablero = eventos(det, lineas, caso);
    const fines = listaDe(det.momentos, LIMITES.fotos).filter((m) => esObjeto(m) && m.k === "fin" && esObjeto(m.foto));
    return {
      juego: mtgo ? "mtgo" : "arena", numero: entero(fila.partida, 1, 99) || 1,
      turnoInicial: fila.turno === "play" || fila.turno === "draw" ? fila.turno : "", resultado: resultado(fila.resultado),
      motivo: MOTIVOS.has(fila.motivo) ? fila.motivo : "", mulligans, coloresRival: colores(fila.colores_oponente),
      manoInicial: manoDeNombres(fila.mano_inicial, lector), manoFinal: manoDeNombres(fila.mano_final, lector),
      alFondo: mulligans ? listaDe(det.al_fondo, LIMITES.manos).filter(esPar).map((c) => lector.carta(c[1])) : [],
      manos: manos(det.manos, mtgo, lector), eventos: conTablero, fotos,
      lineas: conTablero ? [] : lineas.map((l, k) => lector.evento(l, lineas[k - 1])),
      finesDeTurno: conTablero ? [] : fines.map((m) => ({ turno: entero(m.turno, 0, 9999), tablero: foto(m.foto, sinPila, mtgo, lector).tablero })),
      cortada: det.truncada === true, estimada: mtgo && esObjeto(det.inferido)
    };
  }

  window.ManaLabRepeticion = Object.assign(window.ManaLabRepeticion || {}, { validar: { partida, tieneTurnos, resultado, entero } });
})();
