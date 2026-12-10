(function () {
  "use strict";
  // 1) Mantiene al día el enlace directo al ZIP, el del manual (a[data-manual]) y la versión leyendo /version.json. Si algo falla, queda el href estático del HTML.
  // 2) En teléfono (pantalla estrecha Y táctil, sin mirar el agente de usuario) cambia el bloque de descarga por «Envíate el enlace».
  var BASE = "https://github.com/EusebioG96/ManaLab/releases/download/";
  var MANUAL = "ManaLab-manual-en.pdf";   // el manual en PDF cuelga de la misma release que el ZIP
  var ultima = null;   // {u, v} ya validados, para aplicarlos también a lo que se inserte después

  function aplicar(raiz) {
    if (!ultima) return;
    var a = raiz.querySelectorAll("a[data-descarga]");
    for (var i = 0; i < a.length; i++) a[i].setAttribute("href", ultima.u);
    var m = raiz.querySelectorAll("a[data-manual]");
    for (var k = 0; k < m.length; k++) m[k].setAttribute("href", BASE + "v" + ultima.v + "/" + MANUAL);
    var t = raiz.querySelectorAll("[data-version]");
    for (var j = 0; j < t.length; j++) t[j].textContent = ultima.v;
  }

  try {
    fetch("/version.json", { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error("http");
      return r.json();
    }).then(function (d) {
      var v = d && typeof d.version === "string" ? d.version : "";
      var u = d && typeof d.descarga === "string" ? d.descarga : "";
      var ok = /^\d{1,4}\.\d{1,5}\.\d{1,6}$/.test(v) && d.tag === "v" + v &&
        u === BASE + "v" + v + "/ManaLab-" + v + "-portable.zip";
      if (!ok) return;
      ultima = { u: u, v: v };
      aplicar(document);
    }).catch(function () {});
  } catch (e) {}

  /* ---------------- teléfono */
  function contar(ruta, titulo) {
    try {
      // quien excluyó su navegador (/no-contar/, ML-379) no cuenta: count.js ya lo respeta; aquí se comprueba antes de armar el nombre
      if (window.localStorage.getItem("skipgc") === "t") return;
    } catch (e) {}
    try {
      var g = window.goatcounter, o = window.manalabOrigen;   // origen.js añade la campaña o el referente al nombre
      if (o) { ruta = o.de(ruta); titulo = o.de(titulo); }
      if (g && typeof g.count === "function") g.count({ event: true, path: ruta, title: titulo });
    } catch (e) {}
  }

  function copiar(texto) {
    return new Promise(function (ok, mal) {
      function viejo() {
        try {
          var t = document.createElement("textarea");
          t.value = texto; t.setAttribute("readonly", ""); t.style.cssText = "position:fixed;top:0;left:0;opacity:0";
          document.body.appendChild(t); t.select(); t.setSelectionRange(0, texto.length);
          var r = document.execCommand("copy");
          document.body.removeChild(t);
          if (r) ok(); else mal(new Error("copy"));
        } catch (e) { mal(e); }
      }
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(texto).then(ok, viejo);
        else viejo();
      } catch (e) { viejo(); }
    });
  }

  function montar(caja) {
    var boton = caja.querySelector("[data-compartir]"), estado = caja.querySelector(".movil-estado");
    var zip = caja.querySelector(".movil-zip a"), temporizador = null;
    function decir(texto) {
      estado.textContent = texto;
      clearTimeout(temporizador);
      temporizador = setTimeout(function () { estado.textContent = ""; }, 5000);
    }
    function copiado() {
      var url = boton.getAttribute("data-url");
      copiar(url).then(function () { decir(boton.getAttribute("data-copiado")); }, function () { decir(url); });
    }
    // el bloque puede traer el botón de compartir, el campo de correo o los dos; las páginas que no son portada solo llevan el campo
    if (boton) boton.addEventListener("click", function () {
      contar(boton.getAttribute("data-titulo"), boton.getAttribute("data-titulo"));
      var url = boton.getAttribute("data-url"), p;
      try { p = navigator.share ? navigator.share({ title: "ManaLab", url: url }) : null; } catch (e) { p = Promise.reject(e); }
      if (!p) { copiado(); return; }
      // cancelar el menú de compartir (AbortError) no es un error: ni se copia ni se avisa
      p.then(function () {}, function (e) { if (!e || e.name !== "AbortError") copiado(); });
    });
    zip.addEventListener("click", function () { contar(zip.getAttribute("data-titulo"), zip.getAttribute("data-titulo")); });
    var formulario = caja.querySelector("form[data-correo-url]");
    if (formulario) montarCorreo(formulario);
  }

  // «Envíate el enlace por correo»: el servidor manda un único correo y no guarda la dirección. Aquí la dirección solo viaja en el
  // cuerpo de esa petición: nunca va a GoatCounter, a la URL ni a ningún registro.
  var CORREO_VALIDO = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  function montarCorreo(f) {
    var campo = f.querySelector("input"), boton = f.querySelector("button"), estado = f.querySelector(".movil-correo-estado");
    var enviando = false;
    function decir(clave, error) {
      estado.textContent = f.getAttribute(clave);
      estado.className = "movil-correo-estado" + (error ? " error" : "");
    }
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      if (enviando) return;
      var correo = campo.value.trim();
      if (correo.length > 120 || !CORREO_VALIDO.test(correo)) { decir("data-e-correo", true); return; }
      enviando = true; boton.disabled = true; estado.textContent = ""; estado.className = "movil-correo-estado";
      var cuerpo = JSON.stringify({ correo: correo, idioma: f.getAttribute("data-idioma") });
      fetch(f.getAttribute("data-correo-url"), { method: "POST", headers: { "Content-Type": "application/json" }, body: cuerpo,
        credentials: "omit", referrerPolicy: "no-referrer" }).then(function (r) {
        if (r.ok) { campo.value = ""; decir("data-ok", false); contar(f.getAttribute("data-evento"), f.getAttribute("data-evento")); }
        else decir(r.status === 400 ? "data-e-correo" : r.status === 429 ? "data-e-limite" : "data-e-red", true);
      }, function () { decir("data-e-red", true); }).then(function () { enviando = false; boton.disabled = false; });
    });
  }

  var enlace = document.getElementById("enlace-descarga"), plantilla = document.getElementById("bloque-movil");
  var ancla = document.getElementById("descargar");
  var avisos = document.querySelectorAll("a[data-a-bloque]");
  var caja = null;
  // notas que solo valen en ordenador (desbloquear el ZIP, actualizar a mano): en teléfono se ocultan bajo la caja
  var soloPc = document.querySelectorAll("[data-solo-pc]");
  function ocultarSoloPc(v) { for (var k = 0; k < soloPc.length; k++) soloPc[k].hidden = v; }

  // en ordenador, al pulsar un enlace de descarga la página baja a los pasos de «Cómo empezar» (en teléfono el enlace ya es #descargar)
  function bajarALosPasos() {
    if (caja) return;
    setTimeout(function () {
      try {
        var destino = document.getElementById("descargar");
        if (!destino) return;
        var quieta = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        destino.scrollIntoView({ behavior: quieta ? "auto" : "smooth", block: "start" });
      } catch (e) {}
    }, 400);
  }
  for (var q = 0; q < avisos.length; q++) avisos[q].addEventListener("click", bajarALosPasos);

  function modo(movil) {
    if (!enlace || !plantilla) return;
    var p = enlace.parentNode;
    if (movil && !caja) {
      caja = plantilla.content.firstElementChild.cloneNode(true);
      // en las portadas hay un hueco en la primera pantalla; en el resto de páginas, junto al enlace de descarga
      var hueco = document.querySelector("[data-movil-aqui]");
      if (hueco) hueco.appendChild(caja);
      else p.parentNode.insertBefore(caja, p.nextSibling);
      p.hidden = true;
      document.documentElement.classList.add("movil");
      // el ancla #descargar pasa al bloque para que el botón «Descargar» deje a la vista justo lo que importa
      if (ancla && ancla.id === "descargar") { ancla.removeAttribute("id"); caja.id = "descargar"; }
      aplicar(caja);
      montar(caja);
      ocultarSoloPc(true);
      // el aviso superior lleva al bloque en lugar de bajar el ZIP
      for (var i = 0; i < avisos.length; i++) {
        var a = avisos[i];
        a.setAttribute("data-original", a.getAttribute("href"));
        a.setAttribute("href", "#descargar");
        // el nombre del evento de cada botón (descarga-<página>-<idioma>-<posición>) se guarda para devolverlo al volver a ordenador
        a.setAttribute("data-evento-original", a.getAttribute("data-goatcounter-click") || "");
        a.removeAttribute("download"); a.removeAttribute("data-descarga"); a.removeAttribute("data-goatcounter-click");
      }
    } else if (!movil && caja) {
      if (caja.id === "descargar" && ancla) { caja.removeAttribute("id"); ancla.id = "descargar"; }
      caja.parentNode.removeChild(caja); caja = null;
      document.documentElement.classList.remove("movil");
      p.hidden = false;
      ocultarSoloPc(false);
      for (var j = 0; j < avisos.length; j++) {
        var b = avisos[j];
        b.setAttribute("href", b.getAttribute("data-original")); b.removeAttribute("data-original");
        b.setAttribute("download", ""); b.setAttribute("data-descarga", ""); b.setAttribute("data-goatcounter-click", b.getAttribute("data-evento-original") || b.getAttribute("data-goatcounter-title") || "");
        b.removeAttribute("data-evento-original");
      }
      aplicar(document);
    }
  }

  try {
    if (window.matchMedia) {
      var mq = window.matchMedia("(max-width: 767px) and (pointer: coarse)");
      modo(mq.matches);
      if (mq.addEventListener) mq.addEventListener("change", function (e) { modo(e.matches); });
      else if (mq.addListener) mq.addListener(function (e) { modo(e.matches); });
    }
  } catch (e) {}
})();
