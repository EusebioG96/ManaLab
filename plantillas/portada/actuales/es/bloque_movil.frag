<template id="bloque-movil"><div class="movil-caja">
<h4 class="movil-tit">ManaLab se usa en el ordenador</h4>
{{CORREO_MOVIL txt="Envíate el enlace y descárgalo allí."}}
<p><button class="boton prim" data-compartir data-copiado="Enlace copiado" data-titulo="{{EVENTO:compartir-movil}}" data-url="https://manalab.es/es/" type="button"><span>Enviarme el enlace</span></button></p>
<p aria-live="polite" class="movil-estado" role="status"></p>
<p class="movil-zip"><a href="https://github.com/EusebioG96/ManaLab/releases/download/v{{VERSION}}/ManaLab-{{VERSION}}-portable.zip" download data-descarga data-titulo="{{EVENTO:descarga-movil}}" rel="noopener">Descargar el ZIP igualmente</a></p>
</div></template>
