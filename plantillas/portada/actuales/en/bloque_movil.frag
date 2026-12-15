<template id="bloque-movil"><div class="movil-caja">
<h4 class="movil-tit">ManaLab runs on your computer</h4>
{{CORREO_MOVIL txt="Send yourself the link and download it there."}}
<p><button class="boton prim" data-compartir data-copiado="Link copied" data-titulo="{{EVENTO:compartir-movil}}" data-url="https://manalab.es/" type="button"><span>Send me the link</span></button></p>
<p aria-live="polite" class="movil-estado" role="status"></p>
<p class="movil-zip"><a href="https://github.com/EusebioG96/ManaLab/releases/download/v{{VERSION}}/ManaLab-{{VERSION}}-portable.zip" download data-descarga data-titulo="{{EVENTO:descarga-movil}}" rel="noopener">Download the ZIP anyway</a></p>
</div></template>
