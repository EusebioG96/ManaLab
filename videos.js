// Guías: las demos llevan sonido; al poner una en marcha se paran las demás.
document.addEventListener("play", function (e) {
  Array.prototype.forEach.call(document.querySelectorAll("video"), function (v) { if (v !== e.target) v.pause(); });
}, true);   // «play» no burbujea: se escucha en la fase de captura
