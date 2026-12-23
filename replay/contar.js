/* Cuenta visitas y eventos de esta página sin cargar el script de GoatCounter: una imagen pedida a su contador, con un nombre fijo.
   Nunca se manda la dirección completa, su fragmento, el nombre del archivo ni nada de él. Quien puso la marca de «no contar» no cuenta. */
(function () {
  "use strict";
  const CONTADOR = "https://manalab.goatcounter.com/count";
  const SITIO = "manalab.es";                          // en una vista previa o en local no se cuenta
  const NOMBRE = /^\/?[a-z0-9_-]+(?:\/[a-z0-9_-]+)*\/?$/;   // «/es/repeticion/» o «repeticion-abierta-es»
  const MAX_NOMBRE = 120;

  function excluido() {
    try { return window.localStorage.getItem("skipgc") === "t"; } catch (e) { return false; /* silencio: sin almacenamiento no hay marca */ }
  }
  /* `nombre`: la ruta de la página o el nombre del evento */
  function contar(nombre, esEvento) {
    if (location.hostname !== SITIO || excluido() || typeof nombre !== "string" || nombre.length > MAX_NOMBRE || !NOMBRE.test(nombre)) return;
    const imagen = new Image();
    imagen.referrerPolicy = "no-referrer";
    imagen.src = `${CONTADOR}?p=${encodeURIComponent(nombre)}${esEvento ? "&e=true" : ""}&rnd=${Math.random().toString(36).slice(2, 7)}`;
  }

  // Lo que descarga.js espera de GoatCounter: así sus eventos (correo, compartir) salen por aquí
  window.goatcounter = { count: (v) => contar(v.path, true) };
  /* Los botones con data-goatcounter-click. Se escuchan en el propio botón, como hace GoatCounter: origen.js ya les ha puesto el origen */
  document.addEventListener("DOMContentLoaded", () => {
    for (const el of document.querySelectorAll("[data-goatcounter-click]")) {
      const alPulsar = (e) => { if (e.type === "click" || e.button === 1) contar(el.getAttribute("data-goatcounter-click"), true); };
      el.addEventListener("click", alPulsar);
      el.addEventListener("auxclick", alPulsar);
    }
  });

  window.ManaLabRepeticion = Object.assign(window.ManaLabRepeticion || {}, { contar });
})();
