(function () {
  "use strict";
  var f = document.getElementById("form-contacto");
  if (!f) return;
  var estado = document.getElementById("contacto-estado");
  var boton = document.getElementById("contacto-enviar");
  var WORKER = "https://registro-ia.eusebiog76.workers.dev/contacto";
  var TEXTOS = {
    en: { enviando: "Sending…", ok: "Thanks! We'll reply by email.", error: "It could not be sent. Try again later or write to manalab.app@gmail.com." },
    es: { enviando: "Enviando…", ok: "¡Gracias! Te responderemos por correo.", error: "No se pudo enviar. Inténtalo más tarde o escribe a manalab.app@gmail.com." },
    pt: { enviando: "Enviando…", ok: "Obrigado! Vamos responder por e-mail.", error: "Não foi possível enviar. Tente mais tarde ou escreva para manalab.app@gmail.com." },
    ja: { enviando: "送信中…", ok: "ありがとうございます。メールでお返事します。", error: "送信できませんでした。時間をおいて再度お試しいただくか、manalab.app@gmail.com までご連絡ください。" }
  };
  function textos() {
    var l = (document.documentElement.lang || "en").toLowerCase().split("-")[0];
    return TEXTOS[l] || TEXTOS.en;
  }
  f.addEventListener("submit", async function (e) {
    e.preventDefault();
    var tx = textos();
    var d = new FormData(f);
    var datos = { nombre: d.get("nombre"), correo: d.get("correo"), tipo: d.get("tipo"), mensaje: d.get("mensaje"), web: d.get("web") };
    boton.disabled = true;
    estado.style.color = "";
    estado.textContent = tx.enviando;
    try {
      var r = await fetch(WORKER, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(datos) });
      var j = await r.json().catch(function () { return {}; });
      if (r.ok && j.ok) {
        f.reset();
        estado.textContent = tx.ok;
      } else {
        throw new Error("rechazado");
      }
    } catch (err) {
      estado.style.color = "#ff9b9b";
      estado.textContent = tx.error;
    } finally {
      boton.disabled = false;
    }
  });
})();
