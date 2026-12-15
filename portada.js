(function () {
  "use strict";
  // Portada V3: diálogo de vídeos e imágenes, menú, selector de idioma, botón de copiar y preguntas con ancla.
  // Sin este archivo todo sigue funcionando como enlaces: las tarjetas abren su MP4 o su imagen y los menús son <details>.
  var $ = function (q, r) { return (r || document).querySelector(q); };
  var intro = $("#intro"), dialogo = $("dialog");

  // ---- diálogo: el vídeo secundario solo se pide al abrirlo; al cerrar, el foco vuelve a quien lo abrió y el vídeo principal sigue si iba
  if (dialogo && typeof dialogo.showModal === "function") {
    var video = $("video", dialogo), imagen = $("img", dialogo), titulo = $("#dlg-titulo"), cierre = $("#close");
    var origen = null, reanudar = false;
    var abrir = function (e) {
      if (e.defaultPrevented || e.button > 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;   // abrir en pestaña nueva sigue siendo posible
      var el = e.currentTarget, tipo = el.getAttribute("data-open");
      var destino = el.getAttribute("data-src") || el.getAttribute("href");
      if (!destino) return;
      e.preventDefault();
      origen = el;
      reanudar = !!intro && !intro.paused && !intro.ended;
      if (intro) intro.pause();
      titulo.textContent = el.getAttribute("data-titulo") || "";
      if (tipo === "video") {
        imagen.hidden = true; imagen.removeAttribute("src");
        video.hidden = false; video.muted = !el.hasAttribute("data-sonido");   // solo suena la demo de 15 s, y solo porque se ha pulsado
        video.src = destino;
        var p = video.play(); if (p && p.catch) p.catch(function () {});
      } else {
        video.hidden = true; video.removeAttribute("src");
        imagen.hidden = false; imagen.alt = el.getAttribute("data-titulo") || ""; imagen.src = destino;
      }
      dialogo.showModal();
    };
    Array.prototype.forEach.call(document.querySelectorAll("[data-open]"), function (el) { el.addEventListener("click", abrir); });
    cierre.addEventListener("click", function () { dialogo.close(); });
    dialogo.addEventListener("click", function (e) { if (e.target === dialogo) dialogo.close(); });
    dialogo.addEventListener("close", function () {
      video.pause(); video.removeAttribute("src"); video.load();   // suelta la descarga y no deja sonido ni petición
      imagen.removeAttribute("src");
      if (reanudar && intro) { var p = intro.play(); if (p && p.catch) p.catch(function () {}); }
      reanudar = false;
      if (origen && document.contains(origen)) origen.focus();
      origen = null;
    });
  }

  // ---- menú de teléfono y selector de idioma (<details>): aria-expanded, Escape (el foco vuelve al botón), cierre al elegir o al pulsar fuera
  function vigilar(detalles, cerrarAlElegir) {
    var resumen = $("summary", detalles);
    detalles.addEventListener("toggle", function () { resumen.setAttribute("aria-expanded", detalles.open ? "true" : "false"); });
    resumen.setAttribute("aria-expanded", detalles.open ? "true" : "false");
    detalles.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && detalles.open) { detalles.open = false; resumen.focus(); }
    });
    if (cerrarAlElegir) detalles.addEventListener("click", function (e) {
      if (e.target.closest && e.target.closest("a")) detalles.open = false;
    });
    document.addEventListener("click", function (e) { if (detalles.open && !detalles.contains(e.target)) detalles.open = false; });
  }
  Array.prototype.forEach.call(document.querySelectorAll("details.menu"), function (d) { vigilar(d, true); });
  Array.prototype.forEach.call(document.querySelectorAll("details.idiomas"), function (d) { vigilar(d, false); });

  // ---- copiar el enlace de descarga: el mismo que usan los botones de descarga; si el portapapeles falla, se enseña para copiarlo a mano
  function enlaceDescarga() {
    var a = document.getElementById("enlace-descarga") || document.querySelector("a[data-descarga]");
    return a ? a.href : "";
  }
  Array.prototype.forEach.call(document.querySelectorAll("[data-copiar]"), function (b) {
    var original = b.textContent, espera = null;
    b.addEventListener("click", function () {
      var enlace = enlaceDescarga();
      if (!enlace) return;
      var listo = function () {
        b.textContent = b.getAttribute("data-copiado") + " ✓";
        clearTimeout(espera);
        espera = setTimeout(function () { b.textContent = original; }, 4000);
      };
      var manual = function () { window.prompt(b.getAttribute("data-texto-copia"), enlace); };
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(enlace).then(listo, manual);
        else manual();
      } catch (e) { manual(); }
    });
  });

  // ---- un <details> cerrado no se ve: al entrar por #magic-online, #pantalla-negra u otra pregunta con ancla, se abre sola
  function abrirPregunta() {
    var d = null;
    try { d = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) {}
    if (d && d.tagName === "DETAILS") { d.open = true; d.scrollIntoView({ behavior: "instant" }); }
  }
  abrirPregunta();
  window.addEventListener("load", abrirPregunta);
  window.addEventListener("hashchange", abrirPregunta);
})();
