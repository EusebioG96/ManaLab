<!doctype html>
<html lang="{{COACH:html}}">
<head><meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1, viewport-fit=cover" name="viewport"/>
<title>{{COACH:titulo}} · ManaLab</title>
<meta content="{{COACH:frase}}" name="description"/>
<meta name="robots" content="noindex"/>
<meta content="#0d100f" name="theme-color"/>
<link href="/img/favicon-32.png" rel="icon" sizes="32x32" type="image/png"/>
<link href="/img/icono-192.png" rel="icon" sizes="192x192" type="image/png"/>
<link href="/img/apple-touch-icon.png" rel="apple-touch-icon"/>
<meta content="website" property="og:type"/>
<meta content="ManaLab" property="og:site_name"/>
<meta content="{{COACH:locale}}" property="og:locale"/>
<meta content="{{COACH:titulo}} · ManaLab" property="og:title"/>
<meta content="{{COACH:frase}}" property="og:description"/>
<meta content="{{COACH:url}}" property="og:url"/>
<meta content="https://manalab.es/img/og-3.0.jpg" property="og:image"/>
<meta content="1200" property="og:image:width"/>
<meta content="630" property="og:image:height"/>
<meta content="{{COACH:imagen_alt}}" property="og:image:alt"/>
<meta content="summary_large_image" name="twitter:card"/>
<link rel="preload" href="/fuentes/marcellus-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/fuentes/geist-sans-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>{{> css_sitio 16=c}}
/* página para los alumnos de un coach (ML-555): los tres pasos, uno debajo de otro */
.portada.solo.alumnos { padding-block: 56px 72px; }
.alumnos .pasos-reg { margin-top: 32px; gap: 14px; }
.alumnos .pasos-reg li { align-items: start; padding: 20px 22px; line-height: 1.5; }
.alumnos .pasos-reg li > div { min-width: 0; }
.alumnos .pasos-reg li > div > p { margin: 0; padding-top: 4px; }
.alumnos .desc-bloque > p { margin: 0; }
.alumnos .pasos-reg a:not(.boton) { color: var(--texto); }
.alumnos .desc-bloque { margin-top: 12px; max-width: none; }
.alumnos .pasos-reg .nota-descarga, .alumnos .pasos-reg .nota-smartscreen { margin-top: 10px; font-size: 14px; color: var(--texto2); }
@media (max-width: 900px) { .portada.solo.alumnos { padding-block: 32px 48px; } .alumnos .pasos-reg li { padding: 16px; } }
</style></head>
<body>
<header class="cab">
<div class="envoltura">
<a class="marca" href="{{COACH:inicio}}"><img alt="{{COACH:logo_alt}}" height="36" src="/img/logo-claro.png" width="36"/><span><b>ManaLab</b></span></a>
</div>
</header>
<main id="inicio">
<section class="portada solo alumnos">
<div class="envoltura">
<div>
<div class="eti">MTG Arena · Magic Online</div>
<h1>{{COACH:titulo}}</h1>
<p class="sub">{{COACH:frase}}</p>
<ol class="pasos-reg" id="pasos">
<li><div>
<p>{{COACH:paso1}}</p>
<div class="desc-bloque" id="descargar">
<p><a class="boton prim" href="https://github.com/EusebioG96/ManaLab/releases/download/v{{VERSION}}/ManaLab-{{VERSION}}-portable.zip" download data-descarga data-goatcounter-click="{{EVENTO:descarga}}" data-goatcounter-title="{{EVENTO:descarga}}" id="enlace-descarga" rel="noopener"><svg viewbox="0 0 24 24"><path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 20h14"></path></svg><span>{{COACH:descargar}}</span></a></p>
<template id="bloque-movil"><div class="movil-caja">
<h4 class="movil-tit">{{COACH:movil_titulo}}</h4>
<p class="movil-txt">{{COACH:movil_texto}}</p>
<p><button class="boton prim" data-compartir data-copiado="{{COACH:movil_copiado}}" data-titulo="{{EVENTO:compartir-movil}}" data-url="{{COACH:url}}" type="button"><span>{{COACH:movil_boton}}</span></button></p>
<p class="movil-zip"><a href="https://github.com/EusebioG96/ManaLab/releases/download/v{{VERSION}}/ManaLab-{{VERSION}}-portable.zip" download data-descarga data-titulo="{{EVENTO:descarga-movil}}" rel="noopener">{{COACH:movil_zip}}</a></p>
<p aria-live="polite" class="movil-estado" role="status"></p>
</div></template>
<p class="nota-descarga">{{COACH:requisitos}}</p>
<p class="nota-smartscreen"><a href="{{COACH:seguridad}}">{{COACH:seguridad_texto}}</a></p>
</div>
</div></li>
<li><div><p>{{COACH:paso2}}</p></div></li>
<li><div><p>{{COACH:paso3}}</p></div></li>
</ol>
</div>
</div>
</section>
</main>
{{COACH:pie}}
<script defer="" src="/descarga.js"></script>
<script defer src="/origen.js"></script><script data-goatcounter="https://manalab.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script></body>
</html>
