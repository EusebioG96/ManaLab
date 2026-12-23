/* La página: recibe el archivo (elegido, arrastrado o de ejemplo), lo lee con leer.js y pasa al visor la partida elegida.
   Los textos están en los atributos data-* de #repeticion; los pone tools/construir_repeticion.py. */
(function () {
  "use strict";
  const M = window.ManaLabRepeticion;
  const raiz = document.getElementById("repeticion");
  if (!raiz) return;
  const { idioma, ruta } = raiz.dataset;
  const buscar = (nombre) => raiz.querySelector(`[data-rep="${nombre}"]`);
  const zona = buscar("zona"), entrada = buscar("entrada"), aviso = buscar("aviso"), caja = buscar("eleccion"), selector = buscar("selector"), hueco = buscar("visor");
  const LOCALES = { en: "en-US", es: "es-ES", pt: "pt-BR", ja: "ja-JP" };
  const estado = { visor: null, partidas: [], intento: 0 };

  function cerrarVisor() { if (estado.visor) estado.visor.destruir(); estado.visor = null; }
  /* Enseña un aviso (o lo quita, sin clave). `clave`: la de ErrorDeArchivo o «turnos» */
  function avisar(clave) {
    aviso.textContent = clave ? raiz.dataset["e" + clave[0].toUpperCase() + clave.slice(1)] : "";
    aviso.hidden = !clave;
  }

  /* ---------------- qué partida se ve */
  function tituloDelEncuentro(e, k) {
    const r = M.textos.ROTULOS[idioma], juego = e.juego === "mtgo" ? "Magic Online" : "MTG Arena";
    const fecha = e.fecha ? new Intl.DateTimeFormat(LOCALES[idioma], { dateStyle: "medium", timeZone: "UTC" }).format(Date.UTC(e.fecha[0], e.fecha[1] - 1, e.fecha[2])) : "";
    return [M.textos.rellenar(r.encuentro, { n: k + 1 }), juego, e.formato, fecha].filter(Boolean).join(" · ");
  }
  function llenarSelector(encuentros) {
    const r = M.textos.ROTULOS[idioma], { crear } = M.cartas;
    estado.partidas = encuentros.flatMap((e) => e.partidas);
    let k = 0;
    selector.replaceChildren(...encuentros.map((e, n) => crear("optgroup", { label: tituloDelEncuentro(e, n) }, e.partidas.map((p) =>
      crear("option", { value: String(k++) }, [M.textos.rellenar(r.partida, { n: p.numero }), p.resultado ? r[p.resultado] : ""].filter(Boolean).join(" · "))))));
    caja.hidden = estado.partidas.length < 2;
  }
  function verPartida(k) {
    cerrarVisor();
    const p = estado.partidas[k];
    avisar(p.conTurnos ? "" : "turnos");
    if (p.conTurnos) estado.visor = M.visor.montar(hueco, { partida: p.abrir(), idioma });
  }

  /* ---------------- abrir */
  /* Lee `archivo` (File o Blob) y enseña su primera partida con turnos. `evento`: el que se cuenta si se abre */
  async function abrir(archivo, evento) {
    const intento = ++estado.intento;
    cerrarVisor(); avisar(""); caja.hidden = true; zona.classList.add("leyendo");
    try {
      const encuentros = await M.leer.abrirArchivo(archivo);
      if (intento !== estado.intento) return;   // mientras se leía se ha elegido otro
      llenarSelector(encuentros);
      const primera = Math.max(0, estado.partidas.findIndex((p) => p.conTurnos));
      selector.value = String(primera);
      verPartida(primera);
      zona.classList.add("con-partida");
      if (estado.visor) { M.contar(evento, true); if (raiz.dataset.ejemplo === undefined || archivo instanceof File) hueco.scrollIntoView({ block: "start" }); }
    } catch (error) {
      if (intento !== estado.intento) return;
      cerrarVisor(); caja.hidden = true; zona.classList.remove("con-partida");
      avisar(error instanceof M.leer.ErrorDeArchivo ? error.clave : "otro");
    } finally {
      if (intento === estado.intento) zona.classList.remove("leyendo");
    }
  }
  const abrirElegido = (archivo) => abrir(archivo, `repeticion-abierta-${idioma}`);
  async function abrirEjemplo(direccion, n) {
    try {
      const respuesta = await fetch(direccion, { credentials: "omit" });
      if (!respuesta.ok) throw new Error("http");
      await abrir(await respuesta.blob(), `repeticion-ejemplo-${n}`);
    } catch (error) { avisar("otro"); }
  }

  /* ---------------- la zona del archivo */
  entrada.addEventListener("change", () => {
    const archivo = entrada.files[0];
    entrada.value = "";   // para poder elegir el mismo otra vez
    if (archivo) abrirElegido(archivo);
  });
  selector.addEventListener("change", () => verPartida(+selector.value));
  const llevaArchivos = (e) => !!e.dataTransfer && [...e.dataTransfer.types].includes("Files");
  // Se admite soltarlo en cualquier sitio de la página: fuera de la zona, el navegador lo abriría y se iría de aquí
  document.addEventListener("dragover", (e) => { if (!llevaArchivos(e)) return; e.preventDefault(); e.dataTransfer.dropEffect = "copy"; zona.classList.add("encima"); });
  document.addEventListener("dragleave", (e) => { if (!e.relatedTarget) zona.classList.remove("encima"); });
  document.addEventListener("drop", (e) => {
    if (!llevaArchivos(e)) return;
    e.preventDefault();
    zona.classList.remove("encima");
    if (e.dataTransfer.files[0]) abrirElegido(e.dataTransfer.files[0]);
  });

  M.contar(ruta, false);
  if (raiz.dataset.ejemplo) abrirEjemplo(raiz.dataset.ejemplo, raiz.dataset.ejemploN);
})();
