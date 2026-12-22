<body>
{{v:aviso}}<header><div class="wrap bar"><a class="brand" href="{{v:inicio}}"><img src="/img/logo-claro.png" width="37" height="37" alt="">ManaLab</a>
<nav id="nav" aria-label="{{a:menu}}">{{v:nav}}</nav>
<details class="idiomas"><summary aria-label="{{a:language}}: {{v:codigo}}">{{v:codigo}}</summary><ul>
{{v:idiomas}}</ul></details>
<a class="btn" href="{{v:zip}}" download data-a-bloque data-descarga data-goatcounter-click="{{EVENTO:descarga:cabecera}}" data-goatcounter-title="{{EVENTO:descarga:cabecera}}" rel="noopener">{{v:ico_descarga}}{{t:download}}</a>
<details class="menu"><summary aria-label="{{a:menu}}" aria-expanded="false"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 6h18M3 12h18M3 18h18"/></svg></summary><div class="menu-caja"><nav aria-label="{{a:menu}}">{{v:nav}}</nav></div></details></div></header>

<main id="inicio"><div class="sky">
<section class="wrap hero portada"><div><small>{{t:category}}</small>
<h1>{{t:headline1}}<br><em>{{t:headline2}}<br>{{t:headline3}}</em></h1>
<div data-movil-aqui></div>
<p class="lead">{{t:lead}}</p>
<div class="actions"><a class="btn" href="{{v:zip}}" download data-a-bloque data-descarga data-goatcounter-click="{{EVENTO:descarga:hero}}" data-goatcounter-title="{{EVENTO:descarga:hero}}" rel="noopener">{{v:ico_descarga}}{{t:downloadFull}}</a><a class="btn alt" href="/video/manalab-15s-audio.mp4" data-open="video" data-titulo="{{a:overview}}">{{v:ico_play}}{{t:demo}}</a></div>
{{CITA_SALVATTO}}
<div class="meta"><span>{{t:requirements}}{{v:idiomas_meta}}</span> · <span>{{t:version}} <span data-version>{{VERSION}}</span></span> · <a href="{{v:seguridad}}"{{v:seguridad_attr}}>{{t:verify}}{{v:marca_seguridad}}</a></div><button class="copy" type="button" data-copiar data-copiado="{{a:copied}}" data-texto-copia="{{a:copy}}">{{t:copyPC}}</button></div>
<div class="show"><div class="screen"><div class="cap"><span>ManaLab</span><span>{{t:inside}}</span><button type="button" data-open="video" data-src="/video/manalab-15s-audio.mp4" data-titulo="{{a:overview}}" aria-label="{{a:expand}}"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 9V4h5m6 0h5v5M4 15v5h5m6 0h5v-5"/></svg></button></div>
<video id="intro" width="1280" height="720" poster="/video/manalab-3.0-poster.jpg" preload="none" muted playsinline loop aria-label="{{a:overview}}"><source src="/video/manalab-3.0.mp4" type="video/mp4"></video>
</div>
<div class="caption"><button type="button" id="toggle" hidden data-play="▷ {{a:play}}" data-pause="Ⅱ {{a:pause}}">Ⅱ {{t:pause}}</button><span>{{t:duration}}</span></div><script>
(function () {
  /* con «reducir movimiento» o ahorro de datos: solo el póster (no se descarga el vídeo); en teléfono (pantalla táctil estrecha), también: el vídeo se descarga al tocar (ML-154) */
  var v = document.getElementById("intro"), t = document.getElementById("toggle");
  if (!v || !t) return;
  var c = navigator.connection || {}, fuentes = null;
  function etiqueta() { t.textContent = v.paused ? t.getAttribute("data-play") : t.getAttribute("data-pause"); }
  function sinReproducir() {
    v.removeAttribute("autoplay"); v.autoplay = false; v.preload = "none";
    fuentes = Array.prototype.map.call(v.querySelectorAll("source"), function (s) { s.remove(); return s; });
    v.load();
  }
  function arrancar() {
    if (fuentes) { fuentes.forEach(function (s) { v.appendChild(s); }); fuentes = null; v.preload = "auto"; v.load(); }
    if (v.paused) { var p = v.play(); if (p && p.catch) p.catch(function () {}); } else v.pause();
  }
  var quieto = (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) || c.saveData === true;
  var telefono = window.matchMedia && window.matchMedia("(max-width: 767px) and (pointer: coarse)").matches;
  if (quieto) { sinReproducir(); fuentes = null; v.classList.add("solo-poster"); return; }
  if (telefono) sinReproducir();
  else { v.preload = "auto"; var arranque = v.play(); if (arranque && arranque.catch) arranque.catch(function () {}); }
  t.hidden = false; etiqueta();
  v.addEventListener("play", etiqueta); v.addEventListener("pause", etiqueta);
  t.addEventListener("click", arrancar);
  v.addEventListener("click", arrancar);
})();
</script></div></section></div>
{{#franja}}<div class="band numbers"><div class="wrap totals">
<div><strong>{{v:descargas}}</strong> <span>{{t:downloads}}</span> <span class="corte">({{v:corte}})</span> <a href="https://github.com/EusebioG96/ManaLab/releases" rel="noopener">GitHub ↗</a></div>
<div><strong>9</strong> <span>{{t:languages}}</span></div>
</div></div>
{{/franja}}<section class="wrap center" id="funciones"><h2>{{t:review}}</h2><p>{{t:reviewLead}}</p><div class="grid">
<article><a class="frame" href="/video/funciones/03-opening-hand-mulligans.mp4" data-open="video" data-titulo="{{a:handsAlt}}"><img src="/video/funciones/03-opening-hand-mulligans.jpg" width="1280" height="720" loading="lazy" alt="{{a:handsAlt}}"><i>{{v:ico_play}}</i></a><small>01 &nbsp; / &nbsp; {{t:mulligans}}</small><h3>{{t:handQ}}</h3><p>{{t:handA}}</p></article>
<article><a class="frame" href="/video/funciones/05-statistics.mp4" data-open="video" data-titulo="{{a:statsAlt}}"><img src="/video/funciones/05-statistics.jpg" width="1280" height="720" loading="lazy" alt="{{a:statsAlt}}"><i>{{v:ico_play}}</i></a><small>02 &nbsp; / &nbsp; {{t:stats}}</small><h3>{{t:statsQ}}</h3><p>{{t:statsA}}</p></article>
<article><a class="frame" href="/video/funciones/02-replay.mp4" data-open="video" data-titulo="{{a:replayAlt}}"><img src="/video/funciones/02-replay.jpg" width="1280" height="720" loading="lazy" alt="{{a:replayAlt}}"><i>{{v:ico_play}}</i></a><small>03 &nbsp; / &nbsp; {{t:replay}}</small><h3>{{t:replayQ}}</h3><p>{{t:replayA}}</p></article></div><a class="btn" href="{{v:zip}}" download data-a-bloque data-descarga data-goatcounter-click="{{EVENTO:descarga:funciones}}" data-goatcounter-title="{{EVENTO:descarga:funciones}}" rel="noopener">{{v:ico_descarga}}{{t:track}}</a></section>
<div class="band">
<section class="wrap split" id="mtgo"><a class="frame" href="/img/en_mtgo_panel.webp" data-open="imagen" data-titulo="{{a:mtgoAlt}}"><picture><source srcset="/img/en_mtgo_panel.webp" type="image/webp"><img src="/img/en_mtgo_panel.jpg" width="1366" height="860" loading="lazy" alt="{{a:mtgoAlt}}"></picture><i>{{v:ico_expandir}}</i></a><div><small>MTG Arena &amp; Magic Online</small><h2>{{t:both}}</h2><p>{{t:bothText}}</p><p><b>Arena</b> {{t:arenaSetup}}<br><b>MTGO</b> {{t:mtgoSetup}}</p>{{v:enlace_mtgo}}{{v:tienda}}
<div class="tienda"><p>{{t:rentQ}}</p>
<div class="tienda-accion"><a class="btn tienda-boton" href="{{URL_TIENDA}}" target="_blank" rel="sponsored noopener" data-goatcounter-click="{{EVENTO:manatraders}}" data-goatcounter-title="{{EVENTO:manatraders}}"><span class="tienda-icono"><img src="/img/tiendas/manatraders.png" alt="" width="64" height="64" loading="lazy" decoding="async"></span>{{t:rentBtn}} ↗</a><span>{{t:rentCode}} <b>Manalab</b></span></div>
<p class="tienda-aviso">{{t:rentNote}}</p></div>{{/TIENDA}}</div></section></div>

<section class="wrap split reverse" id="draft"><div><small>{{t:draft}}</small><h2>{{t:draftQ}}</h2><p>{{t:draftText}}</p>{{v:enlace_draft}}</div><a class="frame" href="/img/guias/draft_packs_picks_{{v:img_draft}}.webp" data-open="imagen" data-titulo="{{a:draftAlt}}"><img src="/img/guias/draft_packs_picks_{{v:img_draft}}.webp" width="1696" height="800" loading="lazy" alt="{{a:draftAlt}}"><i>{{v:ico_expandir}}</i></a></section>
<div class="band">
<section class="wrap center" id="empezar"><div id="descargar"><small>{{t:setup}}</small><h2>{{t:before}}</h2></div><div class="grid steps">

<article><em>01</em><h3>{{t:step1}}</h3><p>{{t:step1Text}}</p></article>

<article><em>02</em><h3>{{t:step2}}</h3><p>{{t:arenaPrefix}}{{v:sep}}{{v:enlace_logs}}{{v:sep}}{{t:arenaSuffix}}</p></article>

<article><em>03</em><h3>{{t:step3}}</h3><p>{{t:step3Text}}</p></article></div>
<p class="paso-descarga"><a class="btn" href="{{v:zip}}" download data-descarga data-goatcounter-click="{{EVENTO:descarga:descargar}}" data-goatcounter-title="{{EVENTO:descarga:descargar}}" id="enlace-descarga" rel="noopener">{{v:ico_descarga}}{{t:downloadFull}}</a></p>
{{v:nota_descarga}}{{v:bloque_movil}}{{v:smartscreen}}<p class="meta"><a href="/guia/guia_manalab_{{v:codigo_guia}}.html" hreflang="{{v:html_lang}}">{{t:guide}}</a> &nbsp; · &nbsp; <a href="{{v:seguridad}}"{{v:seguridad_attr}}>{{t:verify}}{{v:marca_seguridad}}</a></p>
{{v:enlaces_empezar}}</section></div>

<section class="wrap split price" id="ia"><div><small>{{t:optional}}</small><h2>{{t:aiHeading}}</h2><p>{{t:aiText}}</p></div><div class="plans">
<article><h3>ManaLab</h3><em>$0</em> {{t:forever}}<p>{{t:freeFeatures}}</p><a class="btn" href="{{v:zip}}" download data-a-bloque data-descarga data-goatcounter-click="{{EVENTO:descarga:ia}}" data-goatcounter-title="{{EVENTO:descarga:ia}}" rel="noopener">{{v:ico_descarga}}{{t:download}}</a></article>
<article><h3>ManaLab + {{t:ai}}</h3><em>$6</em> {{t:month}}<p>{{t:paidFeatures}}</p>{{v:suscripcion_ia}}</article></div></section>
{{#apoyo}}<div class="wrap">{{v:apoyo}}</div>
{{/apoyo}}{{HUECO_MDN}}
<section class="wrap" id="preguntas"><small>{{t:faq}}</small><h2>{{t:questions}}</h2>
{{v:preguntas}}{{v:enlaces_extra}}</section>

{{CITAS_CREADORES}}
<section class="center end" id="final"><div class="wrap"><img src="/img/logo-claro.png" width="62" height="62" alt=""><h2>{{t:final}}</h2><p>{{t:finalText}}</p><a class="btn" href="{{v:zip}}" download data-a-bloque data-descarga data-goatcounter-click="{{EVENTO:descarga:final}}" data-goatcounter-title="{{EVENTO:descarga:final}}" rel="noopener">{{v:ico_descarga}}{{t:downloadFull}}</a><div class="meta">{{t:finalMeta}}</div><button class="copy" type="button" data-copiar data-copiado="{{a:copied}}" data-texto-copia="{{a:copy}}">{{t:copyPC}}</button></div></section>
{{v:contacto}}</main>

{{v:pie}}
<dialog aria-labelledby="dlg-titulo"><div class="cap"><span id="dlg-titulo"></span><button type="button" aria-label="{{a:close}}" id="close">×</button></div><video controls playsinline muted preload="none" hidden></video><img alt="" hidden></dialog>
{{#formulario}}<script defer src="/contacto.js"></script>
{{/formulario}}
<script defer src="/descarga.js"></script>
<script defer src="/portada.js"></script>
<script defer src="/origen.js"></script>
<script data-goatcounter="https://manalab.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script></body>
</html>
