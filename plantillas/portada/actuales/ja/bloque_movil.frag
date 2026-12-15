<template id="bloque-movil"><div class="movil-caja">
<h4 class="movil-tit">ManaLabはパソコンで使います</h4>
{{CORREO_MOVIL txt="自分にリンクを送って、パソコンでダウンロードしてください。"}}
<p><button class="boton prim" data-compartir data-copiado="リンクをコピーしました" data-titulo="{{EVENTO:compartir-movil}}" data-url="https://manalab.es/ja/" type="button"><span>リンクを自分に送る</span></button></p>
<p aria-live="polite" class="movil-estado" role="status"></p>
<p class="movil-zip"><a href="https://github.com/EusebioG96/ManaLab/releases/download/v{{VERSION}}/ManaLab-{{VERSION}}-portable.zip" download data-descarga data-titulo="{{EVENTO:descarga-movil}}" rel="noopener">それでもZIPをダウンロード</a></p>
</div></template>
