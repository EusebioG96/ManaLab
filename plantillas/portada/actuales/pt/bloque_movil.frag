<template id="bloque-movil"><div class="movil-caja">
<h4 class="movil-tit">O ManaLab funciona no computador</h4>
{{CORREO_MOVIL txt="Envie o link para você e baixe por lá."}}
<p><button class="boton prim" data-compartir data-copiado="Link copiado" data-titulo="{{EVENTO:compartir-movil}}" data-url="https://manalab.es/pt/" type="button"><span>Enviar o link para mim</span></button></p>
<p aria-live="polite" class="movil-estado" role="status"></p>
<p class="movil-zip"><a href="https://github.com/EusebioG96/ManaLab/releases/download/v{{VERSION}}/ManaLab-{{VERSION}}-portable.zip" download data-descarga data-titulo="{{EVENTO:descarga-movil}}" rel="noopener">Baixar o ZIP mesmo assim</a></p>
</div></template>
