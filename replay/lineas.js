/* Convierte una línea de la cronología («yo lanza: Opt», «vida rival: 20 → 18», «rival puts Opt into their graveyard.») en un evento
   cerrado: un tipo conocido, números, nombres de carta comprobados y «yo» o «rival». El texto de la línea no sale nunca: lo que no se
   entiende es un evento «otro». Así un nombre de jugador metido en una línea de Magic Online no puede llegar a la página. */
(function () {
  "use strict";
  const LADOS = ["yo", "rival"];
  // La acción tal como la escribe la app -> su tipo
  const VERBOS = { "juega tierra": "PlayLand", "lanza": "CastSpell", "es anulada": "Countered", "es destruida": "Destroy",
    "muere por daño": "SBA_Damage", "muere (resistencia 0)": "SBA_ZeroToughness", "es sacrificada": "Sacrifice", "es exiliada": "Exile",
    "se descarta": "Discard", "va al cementerio desde la biblioteca": "Mill", "vuelve a la mano": "Return", "roba": "Draw" };
  const RE_TURNO = /^— Turno (\d{1,4}) \((yo|rival)\) —$/;
  const RE_VIDA = /^vida (yo|rival): (-?\d{1,6}) → (-?\d{1,6})$/;
  const RE_CON_OBJETIVO = /^(yo|rival) (apunta|daño|habilidad|ataca con|bloquea|crea ficha): (.+)$/;
  const RE_ACCION = /^(yo|rival) (.+?): (.+)$/;
  const RE_CONTADORES = /(an?|\d+|one|two|three|four|five|six|seven|eight|nine|ten) ([^ ]+(?: [^ ]+)??) counters? (on|from) (.+?)(?= and (?:an?|\d+|\w+) [^ ]+(?: [^ ]+)?? counters? (?:on|from) |$)/g;
  const CIFRAS = { a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10 };
  const CLASES = new Set(["stun", "poison", "loyalty", "charge", "shield", "+1/+1", "-1/-1"]);
  const MAX_NOMBRE = 150, MAX_LINEA = 1000, MAX_LISTA = 40;
  // Lo que puede llevar un nombre de carta. Ni «<», ni «#», ni «@», ni direcciones web.
  const RE_NOMBRE = /^[\p{L}\p{M}\p{N} '’‘",.\-–—/:!?&()+®_*]+$/u;
  const RE_DIRECCION = /:\/\/|www\.|\p{Ll}\.\p{Ll}/u;
  const MIN_NOMBRE_JUGADOR = 3;   // uno más corto («Al») solo se busca como texto entero: aparece dentro de demasiadas cartas

  const escaparRegex = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  /* La búsqueda de un nombre de jugador suelto en un texto (sin distinguir mayúsculas); null si no hay ninguno que buscar */
  function buscadorDe(nombres) {
    const largos = nombres.filter((n) => n.length >= MIN_NOMBRE_JUGADOR).sort((a, b) => b.length - a.length).slice(0, 800);
    return largos.length ? new RegExp("(^|[^\\p{L}\\p{N}])(?:" + largos.map(escaparRegex).join("|") + ")(?=$|[^\\p{L}\\p{N}])", "giu") : null;
  }

  /* El traductor de las líneas de una partida. `jugadores`: {yo: [nombres], rival: [nombres]} */
  function crear(jugadores) {
    const lados = new Map();
    for (const q of ["rival", "yo"]) for (const n of jugadores[q]) lados.set(n.toLowerCase(), q);
    const buscadores = { yo: buscadorDe(jugadores.yo), rival: buscadorDe(jugadores.rival) };
    const conocidos = new Set();
    let porLargo = null;

    const nombraA = (q, texto) => { const b = buscadores[q]; if (!b) return false; b.lastIndex = 0; return b.test(texto); };

    /* El nombre de una carta si puede serlo, o "" (la página dirá «Carta desconocida») */
    function carta(valor) {
      const n = typeof valor === "string" ? valor.trim() : "";
      if (!n || n.length > MAX_NOMBRE || !RE_NOMBRE.test(n) || !/\p{L}/u.test(n) || RE_DIRECCION.test(n)) return "";
      if (LADOS.includes(n) || lados.has(n.toLowerCase()) || nombraA("yo", n) || nombraA("rival", n)) return "";
      return n;
    }
    /* Apunta un nombre visto en la mesa: sirve para partir bien «Omnath, Locus of Creation, Opt» */
    function aprender(nombre) { if (nombre && nombre.includes(", ")) { conocidos.add(nombre); porLargo = null; } return nombre; }

    const ladoDe = (texto) => (LADOS.includes(texto) ? texto : lados.get(texto.toLowerCase()) || "");

    /* «A, B» -> ["A", "B"]; un jugador sale como «yo» o «rival» y un nombre que no vale, como "" */
    function lista(texto) {
      if (!porLargo) porLargo = [...conocidos].sort((a, b) => b.length - a.length);
      const salida = [];
      let resto = texto.trim();
      while (resto && salida.length < MAX_LISTA) {
        const entero = ladoDe(resto);
        if (entero) { salida.push(entero); break; }
        const actual = resto, corte = actual.indexOf(", ");
        const trozo = porLargo.find((n) => actual === n || actual.startsWith(n + ", ")) || (corte < 0 ? actual : actual.slice(0, corte));
        salida.push(ladoDe(trozo) || carta(trozo));
        resto = actual.slice(trozo.length + 2).trim();
      }
      return salida;
    }
    const listaInglesa = (texto) => texto.replace(/[ .]+$/, "").split(/, and |, | and /).filter(Boolean).slice(0, MAX_LISTA)
      .map((x) => ladoDe(x.trim()) || carta(x));

    function conObjetivo(m) {
      const [, q, tipo, resto] = m, flecha = resto.indexOf(" → ");
      const quien = flecha < 0 ? resto : resto.slice(0, flecha);
      let destino = flecha < 0 ? "" : resto.slice(flecha + 3);
      const cifra = / \((\d{1,6})\)$/.exec(destino);
      if (cifra) destino = destino.slice(0, cifra.index);
      const cartas = tipo === "ataca con" ? lista(quien) : [carta(quien)];
      return { q, tipo, cartas, objetivos: destino ? lista(destino) : [], cantidad: cifra ? +cifra[1] : null };
    }

    /* Las frases inglesas que Magic Online escribe y la app guarda tal cual */
    function deMagicOnline(texto, previa) {
      const t = LADOS.reduce((s, q) => (buscadores[q] ? s.replace(buscadores[q], (_, antes) => antes + q) : s), texto.replace(/\s+/g, " ").trim());
      let m = /^(.+?) blocks (.+?)\.?$/.exec(t);
      if (m && !/^(yo|rival) /.test(t)) return { q: "", tipo: "bloquea", cartas: [carta(m[1])], objetivos: listaInglesa(m[2]), cantidad: null };
      m = /^(yo|rival)'s (.+?) creates (?:an? |one )?(.+?)(?: attached to .+?)?\.?$/.exec(t);
      if (m) return { q: m[1], tipo: "crea ficha", cartas: [carta(m[3].replace(/ [Tt]oken$/, ""))], objetivos: [], cantidad: null };
      m = /^(yo|rival)(?:'s)? (.*)$/.exec(t);
      if (!m) return { q: "", tipo: "otro" };
      const q = m[1], resto = m[2].replace(/\.$/, "");
      m = /^puts (.+?) into their graveyard$/.exec(resto);
      if (m) {
        // la tierra que busca: la línea anterior es su habilidad, así que se ha sacrificado
        const sacrificada = previa && LADOS.some((x) => previa === `${x} habilidad: ${m[1]}`);
        return sacrificada ? { q, tipo: "Sacrifice", cartas: [carta(m[1])] } : { q, tipo: "zona", zona: "cementerio", cartas: [carta(m[1])] };
      }
      m = /^puts (.+?) on (?:the )?(?:top|bottom) of their library$/.exec(resto);
      if (m) return { q, tipo: "zona", zona: "biblioteca", cartas: [carta(m[1])] };
      return /^(puts|removes) /.test(resto) ? contadores(q, resto) : { q, tipo: "otro" };
    }
    function contadores(q, resto) {
      const quita = resto.startsWith("removes"), cuentas = [], cartas = [];
      for (const m of resto.replace(/^(puts|removes) /, "").matchAll(RE_CONTADORES)) {
        const n = (CIFRAS[m[1].toLowerCase()] || +m[1]) * (quita || m[3] === "from" ? -1 : 1);
        cuentas.push([n, CLASES.has(m[2].toLowerCase()) ? m[2].toLowerCase() : ""]);
        cartas.push(...listaInglesa(m[4]));
      }
      if (!cuentas.length) return { q, tipo: "otro" };
      return { q, tipo: "contador", cartas: cartas.filter((c, i) => cartas.indexOf(c) === i), cuentas, x: cuentas.reduce((s, c) => s + c[0], 0) };
    }

    /* El evento de una línea. `previa`: la línea anterior de la cronología */
    function evento(linea, previa) {
      if (linea.length > MAX_LINEA) return { q: "", tipo: "otro" };
      let m = RE_TURNO.exec(linea);
      if (m) return { q: m[2], tipo: "inicio_turno", turno: +m[1] };
      m = RE_VIDA.exec(linea);
      if (m) return { q: m[1], tipo: "vida", vida: [+m[2], +m[3]] };
      m = RE_CON_OBJETIVO.exec(linea);
      if (m) return conObjetivo(m);
      m = RE_ACCION.exec(linea);
      if (m && Object.prototype.hasOwnProperty.call(VERBOS, m[2])) return { q: m[1], tipo: VERBOS[m[2]], cartas: [carta(m[3])] };
      return deMagicOnline(linea, previa);
    }
    return { carta, aprender, evento };
  }

  window.ManaLabRepeticion = Object.assign(window.ManaLabRepeticion || {}, { lineas: { crear, RE_TURNO } });
})();
