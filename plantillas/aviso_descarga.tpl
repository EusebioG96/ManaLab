<template id="aviso-descarga">
<style>
.aviso-descarga { position: fixed; right: 16px; bottom: 16px; z-index: 50; box-sizing: border-box; width: min(380px, calc(100vw - 32px)); max-height: calc(100vh - 32px); max-height: calc(100dvh - 32px); overflow-y: auto; padding: 18px 56px 8px 18px; background: var(--panel, #141917); color: var(--texto, #ece6d6); border: 1px solid var(--linea2, rgba(236, 230, 214, 0.26)); border-radius: 10px; box-shadow: 0 24px 50px rgba(0, 0, 0, 0.6); font: 15px/1.5 var(--f-texto, system-ui, sans-serif); text-align: left; }
.aviso-descarga:focus-visible { outline: 2px solid var(--hueso, #ece6d6); outline-offset: 2px; }
.aviso-descarga.resalte { border-color: var(--oro, #e2b45c); box-shadow: 0 0 0 3px var(--oro-suave, rgba(226, 180, 92, 0.12)), 0 0 0 1px var(--oro, #e2b45c), 0 24px 50px rgba(0, 0, 0, 0.6); }
.aviso-descarga .ad-titulo { margin: 0 0 10px; font: 400 20px/1.25 var(--f-display, Georgia, serif); color: var(--hueso, #ece6d6); }
.aviso-descarga .ad-pasos { margin: 0; padding-left: 22px; color: var(--texto2, #b9b2a1); }
.aviso-descarga .ad-pasos li { margin: 0 0 6px; padding: 0; }
.aviso-descarga .ad-pasos b { color: var(--texto, #ece6d6); font-weight: 500; }
.aviso-descarga .ad-nueva { margin: 4px 0 0; }
.aviso-descarga .ad-nueva a { display: inline-flex; align-items: center; min-height: 44px; color: var(--texto, #ece6d6); text-decoration: underline; text-decoration-color: var(--linea2, rgba(236, 230, 214, 0.26)); text-underline-offset: 3px; }
.aviso-descarga .ad-nueva a:hover { text-decoration-color: currentColor; }
.aviso-descarga .ad-cerrar { position: absolute; top: 4px; right: 4px; width: 44px; height: 44px; margin: 0; padding: 0; display: grid; place-items: center; background: none; border: 0; border-radius: 8px; color: var(--texto2, #b9b2a1); cursor: pointer; }
.aviso-descarga .ad-cerrar:hover { color: var(--texto, #ece6d6); }
.aviso-descarga .ad-lector { position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }
@media (prefers-reduced-motion: no-preference) {
  .aviso-descarga.resalte { animation: ad-pulso 0.9s ease-out; }
  @keyframes ad-pulso { 0% { transform: scale(1.04); } 100% { transform: none; } }
}
</style>
<div aria-labelledby="aviso-descarga-titulo" class="aviso-descarga" hidden role="group" tabindex="-1">
<p aria-live="polite" class="ad-lector" role="status"></p>
<p class="ad-titulo" id="aviso-descarga-titulo">{{AVISO:titulo}}</p>
<ol class="ad-pasos">
<li>{{AVISO:paso1}}</li>
<li>{{AVISO:paso2}}</li>
<li>{{AVISO:paso3}}</li>
</ol>
<p class="ad-nueva"><a data-descarga-nueva data-titulo="{{EVENTO:descarga-repetida}}" download href="https://github.com/EusebioG96/ManaLab/releases/download/v{{VERSION}}/ManaLab-{{VERSION}}-portable.zip" rel="noopener">{{AVISO:enlace}}</a></p>
<button aria-label="{{AVISO:cerrar}}" class="ad-cerrar" type="button"><svg aria-hidden="true" fill="none" focusable="false" height="18" stroke="currentColor" stroke-linecap="round" stroke-width="2" viewbox="0 0 24 24" width="18"><path d="M6 6l12 12M18 6L6 18"></path></svg></button>
</div>
</template>
