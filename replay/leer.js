/* Lee un archivo .manalab en el navegador: lo descomprime con tope, comprueba que es una exportación de partidas de ManaLab y devuelve
   la lista de sus encuentros. No sabe nada de pintar. Cada partida se valida entera (validar.js) solo cuando se pide.
   Formato: gzip (o JSON sin comprimir) de {formato, version, partidas: [{fila, detalle, ...}]}. Las notas y los coaches no se leen. */
(function () {
  "use strict";
  const MB = 1024 * 1024;
  // Los mismos topes que la importación de la app
  const LIMITES = { archivo: 16 * MB, abierto: 32 * MB, partidas: 200, contenedores: 1500000 };
  const FORMATO = "manalab-partidas";
  const VERSION = 1;                    // la versión del formato que sabe leer esta página
  const LLAVE = 0x7b, CORCHETE = 0x5b;  // «{» y «[»: cada uno es un objeto que crearía el analizador JSON
  const FORMATOS = new Set(["Standard", "Pioneer", "Modern", "Legacy", "Vintage", "Pauper", "Commander", "Historic", "Explorer", "Timeless",
    "Alchemy", "Brawl", "HistoricBrawl", "Draft", "Sealed", "Cube", "JumpIn", "Midweek", "Limited"]);

  /* `clave`: otro | nueva | grande | abierto | muchas | navegador (la página tiene un texto para cada una) */
  class ErrorDeArchivo extends Error {
    constructor(clave) { super(clave); this.name = "ErrorDeArchivo"; this.clave = clave; }
  }
  const esObjeto = (v) => v !== null && typeof v === "object" && !Array.isArray(v);

  /* Todos los bytes de un flujo; en cuanto pasa de `tope` deja de leer y falla con `clave` */
  async function leerConTope(flujo, tope, clave) {
    const lector = flujo.getReader(), trozos = [];
    let total = 0;
    for (;;) {
      const { done, value } = await lector.read();
      if (done) break;
      total += value.length;
      if (total > tope) {
        lector.cancel().catch(() => { /* silencio: ya se ha decidido no leer más */ });
        throw new ErrorDeArchivo(clave);
      }
      trozos.push(value);
    }
    const todo = new Uint8Array(total);
    let sitio = 0;
    for (const trozo of trozos) { todo.set(trozo, sitio); sitio += trozo.length; }
    return todo;
  }

  async function descomprimir(archivo) {
    if (archivo.size > LIMITES.archivo) throw new ErrorDeArchivo("grande");
    const cabecera = new Uint8Array(await archivo.slice(0, 2).arrayBuffer());
    if (cabecera[0] !== 0x1f || cabecera[1] !== 0x8b) return leerConTope(archivo.stream(), LIMITES.archivo, "grande");
    if (typeof DecompressionStream === "undefined") throw new ErrorDeArchivo("navegador");
    return leerConTope(archivo.stream().pipeThrough(new DecompressionStream("gzip")), LIMITES.abierto, "abierto");
  }

  function analizar(bytes) {
    let contenedores = 0;
    for (let i = 0; i < bytes.length; i++) if (bytes[i] === LLAVE || bytes[i] === CORCHETE) contenedores++;
    if (contenedores > LIMITES.contenedores) throw new ErrorDeArchivo("otro");
    return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
  }

  function comprobarDocumento(doc) {
    if (!esObjeto(doc) || doc.formato !== FORMATO || !Number.isInteger(doc.version) || doc.version < 1) throw new ErrorDeArchivo("otro");
    if (doc.version > VERSION) throw new ErrorDeArchivo("nueva");
    if (!Array.isArray(doc.partidas)) throw new ErrorDeArchivo("otro");
    if (doc.partidas.length > LIMITES.partidas) throw new ErrorDeArchivo("muchas");
    const partidas = doc.partidas.filter((p) => esObjeto(p) && esObjeto(p.fila));
    if (!partidas.length) throw new ErrorDeArchivo("otro");
    return partidas;
  }

  /* «2026-10-26T18:04:11» -> [2026, 10, 26]; null si no es una fecha */
  function fechaDe(valor) {
    const m = typeof valor === "string" ? /^(20\d\d)-(\d\d)-(\d\d)(?:T|$)/.exec(valor) : null;
    return m && +m[2] >= 1 && +m[2] <= 12 && +m[3] >= 1 && +m[3] <= 31 ? [+m[1], +m[2], +m[3]] : null;
  }

  /* Los nombres de los jugadores de todo el archivo, para que ninguno llegue a la página: {yo: [...], rival: [...]} */
  function nombresDeJugadores(doc, partidas) {
    const yo = new Set(), rival = new Set();
    const apuntar = (conjunto, valor) => {
      if (typeof valor !== "string" || !valor.trim()) return;
      conjunto.add(valor.trim());
      const sinNumero = valor.split("#")[0].trim();   // Arena: «Nombre#12345»
      if (sinNumero) conjunto.add(sinNumero);
    };
    apuntar(yo, doc.jugador);
    for (const p of partidas) { apuntar(yo, p.fila.jugador); apuntar(rival, p.fila.oponente); }
    return { yo: [...yo], rival: [...rival] };
  }

  /* Los encuentros del archivo, en su orden: [{juego, formato, fecha, partidas: [{numero, resultado, conTurnos, abrir()}]}].
     `abrir()` devuelve la partida validada que recibe el visor (ver validar.js). */
  function encuentrosDe(doc) {
    const { validar } = window.ManaLabRepeticion;
    const partidas = comprobarDocumento(doc), jugadores = nombresDeJugadores(doc, partidas);
    const porId = new Map(), vistas = new Set();
    for (const p of partidas) {
      const id = String(p.fila.match_id_arena || p.fila.match || ""), numero = validar.entero(p.fila.partida, 1, 99) || 1;
      const clave = JSON.stringify([id, numero]);
      if (vistas.has(clave)) continue;   // la misma partida dos veces cuenta una
      vistas.add(clave);
      if (!porId.has(id)) {
        porId.set(id, { juego: p.fila.plataforma === "mtgo" ? "mtgo" : "arena", formato: FORMATOS.has(p.fila.formato) ? p.fila.formato : "",
          fecha: fechaDe(p.fila.fecha), partidas: [] });
      }
      porId.get(id).partidas.push({ numero, resultado: validar.resultado(p.fila.resultado), conTurnos: validar.tieneTurnos(p.detalle),
        abrir: () => validar.partida(p.fila, p.detalle, jugadores) });
    }
    const encuentros = [...porId.values()];
    for (const e of encuentros) e.partidas.sort((a, b) => a.numero - b.numero);
    return encuentros;
  }

  /* Los encuentros de un .manalab. `archivo`: un File o un Blob. Lanza siempre ErrorDeArchivo si no se puede leer. */
  async function abrirArchivo(archivo) {
    try {
      return encuentrosDe(analizar(await descomprimir(archivo)));
    } catch (error) {
      if (error instanceof ErrorDeArchivo) throw error;
      throw new ErrorDeArchivo("otro");   // gzip roto, texto que no es UTF-8, JSON a medias…
    }
  }

  window.ManaLabRepeticion = Object.assign(window.ManaLabRepeticion || {}, { leer: { abrirArchivo, encuentrosDe, ErrorDeArchivo, LIMITES } });
})();
