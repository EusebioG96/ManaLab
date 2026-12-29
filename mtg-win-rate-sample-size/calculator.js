// El cálculo se hace en esta página: los números no se guardan ni se envían. Solo se cuenta que alguien la ha usado.
(() => {
  "use strict";
  const box = document.getElementById("calculator");
  if (!box) return;
  const wins = box.querySelector("#wc-wins");
  const losses = box.querySelector("#wc-losses");
  const output = box.querySelector("output");
  const plot = box.querySelector(".wc-plot");
  const band = box.querySelector(".wc-range span");
  const marker = box.querySelector(".wc-range i");
  const percent = rate => (rate * 100).toFixed(1) + "%";
  const EVENTO = "calculadora-usada-en";   // no empieza por «descarga-»: no suma en los clics de descargar
  let contado = false;

  // Una vez por visita (sessionStorage) y nunca con los números escritos.
  function countUse() {
    if (contado) return;
    try {
      if (window.localStorage.getItem("skipgc") === "t") return;   // navegador excluido en /no-contar/
      contado = window.sessionStorage.getItem(EVENTO) === "1";
    } catch (e) { /* silencio: sin almacenamiento, basta con la marca en memoria */ }
    const counter = window.goatcounter;
    // count.js llega aparte: si aún no está, se vuelve a intentar con el siguiente cambio
    if (contado || !counter || typeof counter.count !== "function") return;
    contado = true;
    try {
      window.sessionStorage.setItem(EVENTO, "1");
    } catch (e) { /* silencio: queda la marca en memoria */ }
    try {
      counter.count({ event: true, path: EVENTO, title: EVENTO });
    } catch (e) { /* silencio: contar nunca debe romper la calculadora */ }
  }

  function onUserChange() {
    refresh();
    countUse();
  }

  function refresh() {
    const w = wins.valueAsNumber, l = losses.valueAsNumber;
    const n = w + l;
    if (!wins.validity.valid || !losses.validity.valid || n === 0) {
      output.value = n === 0 && w === 0 ? "Enter at least one match." :
        "Enter two whole numbers from 0 to 999,999.";
      plot.hidden = true;
      return;
    }
    const p = w / n, z2 = 1.959963984540054 ** 2;
    const center = (w + z2 / 2) / (n + z2);
    const half = Math.sqrt(z2 * (w * (1 - p) + z2 / 4)) / (n + z2);
    const low = Math.max(0, center - half), high = Math.min(1, center + half);
    output.value = percent(p) + " wins · 95% interval " + percent(low) + " to " + percent(high);
    band.style.left = (100 * low) + "%";
    band.style.width = (100 * (high - low)) + "%";
    marker.style.left = (100 * p) + "%";
    plot.hidden = false;
  }
  wins.addEventListener("input", onUserChange);
  losses.addEventListener("input", onUserChange);
  refresh();
  box.hidden = false;
})();
