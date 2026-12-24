/* Piezas comunes del visor: crear elementos sin escribir HTML, los iconos y las cartas con su imagen de Scryfall (pequeña en la mesa y
   ampliada). Ningún texto pasa por innerHTML: los elementos se crean uno a uno y los textos van con textContent. */
(function () {
  "use strict";
  const { rellenar } = window.ManaLabRepeticion.textos;
  const SVG = "http://www.w3.org/2000/svg";
  const SCRYFALL = "https://api.scryfall.com/cards/";
  const ESPERA_ENTRE_IMAGENES_MS = 100;   // Scryfall pide no pasar de 10 peticiones por segundo
  const MAX_IMAGENES = 400;               // imágenes distintas de una partida: un archivo raro no puede pedir miles
  const ESPERA_AMPLIAR_MS = 200;          // con el ratón encima, antes de ampliar la carta
  const ANCHO_AMPLIADA = 300, ALTO_AMPLIADA = 460;
  const COLORES = { W: "w", U: "u", B: "b", R: "r", G: "g" };
  const ICONOS = {
    ataca: [["polyline", { points: "14.5 17.5 3 6 3 3 6 3 17.5 14.5" }], ["path", { d: "M13 19l6-6M16 16l4 4M19 21l2-2" }]],
    bloquea: [["path", { d: "M20 13c0 5-3.5 7.5-7.7 8.9a1 1 0 0 1-.6 0C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.2-2.7a1.2 1.2 0 0 1 1.6 0C14.5 3.8 17 5 19 5a1 1 0 0 1 1 1z" }]],
    mas: [["path", { d: "M12 5v14M5 12h14" }]],
    menos: [["path", { d: "M5 12h14" }]],
    cruz: [["path", { d: "M6 6l12 12M18 6 6 18" }]],
    bandera: [["path", { d: "M5 21V4M5 4h11l-2 4 2 4H5" }]],
    mano: [["rect", { x: "5", y: "4", width: "10", height: "15", rx: "2" }], ["path", { d: "M17 7l2 .8-3 11" }]],
    vida: [["path", { d: "M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" }]],
    reproducir: [["path", { d: "M7 4.5v15l12-7.5z" }]],
    pausa: [["path", { d: "M8 5v14M16 5v14" }]]
  };

  /* Un elemento. `props`: {clase, texto, estilo: {"--n": 3}, datos: {i: 3}, y cualquier atributo}; un atributo false o null no se pone.
     `hijos`: elementos, textos o listas de ellos; null y "" se saltan. */
  function crear(etiqueta, props, ...hijos) {
    const el = document.createElement(etiqueta);
    for (const [clave, v] of Object.entries(props || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (clave === "clase") el.className = Array.isArray(v) ? v.filter(Boolean).join(" ") : v;
      else if (clave === "texto") el.textContent = v;
      else if (clave === "estilo") for (const [k, x] of Object.entries(v)) el.style.setProperty(k, x);
      else if (clave === "datos") Object.assign(el.dataset, v);
      else el.setAttribute(clave, v === true ? "" : v);
    }
    el.append(...hijos.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== "" && x !== false));
    return el;
  }
  function crearSvg(etiqueta, atributos, ...hijos) {
    const el = document.createElementNS(SVG, etiqueta);
    for (const [k, v] of Object.entries(atributos)) el.setAttribute(k, v);
    el.append(...hijos);
    return el;
  }
  const icono = (nombre) => crearSvg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" }, ...ICONOS[nombre].map(([t, a]) => crearSvg(t, a)));

  /* Las gemas de color de un mazo o de una carta («WU») */
  function gemas(colores, grandes) {
    return colores ? crear("span", { clase: "gemas", "aria-hidden": "true" }, [...colores].map((c) => crear("span", { clase: ["gema", "gema-" + c, grandes && "grande"] }))) : null;
  }

  /* Pide las imágenes de una partida a Scryfall, de una en una y sin repetir. `juego`: arena | mtgo */
  class Imagenes {
    constructor(juego) {
      this.juego = juego;
      this.estado = new Map();     // dirección -> "pedida" | "bien" | "mal"
      this.esperan = new Map();    // dirección -> [funciones a las que avisar cuando se sepa]
      this.pedidas = 0;
      this.cola = [];
      this.reloj = 0;
    }
    /* Las direcciones de una carta por orden: por su número y, si falla, por su nombre */
    direcciones(carta, tamano) {
      const final = `format=image&version=${tamano}`, salida = [];
      if (carta.g) salida.push(`${SCRYFALL}${this.juego}/${carta.g}?${final}`);
      if (carta.n) salida.push(`${SCRYFALL}named?exact=${encodeURIComponent(carta.n)}&${final}`);
      return salida;
    }
    /* Pone en `img` la imagen de la carta en cuanto se pueda; `alFallar()` si no hay ninguna */
    poner(img, carta, tamano, alFallar) {
      const pendientes = this.direcciones(carta, tamano);
      const probar = () => {
        while (pendientes.length && this.estado.get(pendientes[0]) === "mal") pendientes.shift();
        const url = pendientes[0];
        if (!url) alFallar();
        else if (this.estado.get(url) === "bien") { img.decoding = "sync"; img.src = url; img.classList.add("lista"); } else if (this.estado.get(url) === "pedida") this.esperan.get(url).push(probar);
        else this.encolar({ img, url, probar });
      };
      probar();
    }
    encolar(peticion) {
      this.cola.push(peticion);
      if (!this.reloj) this.reloj = setTimeout(() => this.siguiente(), 0);
    }
    /* Pide la primera de la cola que siga haciendo falta y programa la siguiente */
    siguiente() {
      this.reloj = 0;
      let p = this.cola.shift();
      while (p && (!p.img.isConnected || this.estado.has(p.url))) {   // su paso ya no está a la vista, o la ha pedido otra carta igual
        if (p.img.isConnected) p.probar();
        p = this.cola.shift();
      }
      if (!p) return;
      if (this.pedidas >= MAX_IMAGENES) this.resolver(p, "mal"); else this.pedir(p);
      this.reloj = setTimeout(() => this.siguiente(), ESPERA_ENTRE_IMAGENES_MS);
    }
    pedir(p) {
      this.pedidas++;
      this.estado.set(p.url, "pedida");
      this.esperan.set(p.url, []);
      p.img.onload = () => { p.img.classList.add("lista"); this.resolver(p, "bien"); };
      p.img.onerror = () => { this.resolver(p, "mal"); };
      p.img.src = p.url;
    }
    resolver(p, estado) {
      this.estado.set(p.url, estado);
      const esperan = this.esperan.get(p.url) || [];
      this.esperan.delete(p.url);
      if (estado === "mal") p.probar();
      for (const avisar of esperan) avisar();
    }
    parar() { clearTimeout(this.reloj); this.reloj = 0; this.cola = []; }
  }

  /* Dibuja cartas. `caso`: {rotulos, desconocida, imagenes} */
  class Cartas {
    constructor(caso) { Object.assign(this, caso); this.porElemento = new WeakMap(); }

    nombre(carta) { return carta.n || this.desconocida; }

    colorDe(carta) {
      const c = carta.col || "";
      return "col-" + (c.length > 1 ? "m" : COLORES[c] || "t");
    }
    /* La carta de relleno (nombre sobre su color) con la imagen encima cuando llega */
    imagen(carta) {
      const img = crear("img", { alt: "", decoding: "async", draggable: "false" });
      const marco = crear("span", { clase: ["cp-img", "cp-relleno", this.colorDe(carta)] }, crear("b", { clase: "cp-rn", texto: this.nombre(carta) }),
        carta.col ? crear("span", { clase: "cp-gema" }, gemas(carta.col)) : null, img);
      this.imagenes.poner(img, carta, "small", () => img.remove());
      return marco;
    }
    insignia(clase, texto, extra) {
      const letras = String(texto).length + (extra ? extra.textContent.length + 1 : 0);
      return crear("b", { clase, estilo: { "--letras": letras } }, String(texto), extra ? [" ", extra] : null);
    }
    contadores(carta) {
      return (carta.ctr || []).map(([clase, n]) => `${clase || this.rotulos.contador} ×${n}`).join(" · ");
    }
    /* Los contadores sobre la carta: «contador ×2» o, donde no cabe (el estilo elige), «×2» y «+2» si son de +1/+1 */
    insigniaDeContadores(carta, largo) {
      const signos = { "+1/+1": "+", "-1/-1": "−" }, corto = carta.ctr.map(([clase, n]) => (signos[clase] || "×") + n).join(" ");
      return crear("b", { clase: "cp-ctr", estilo: { "--larga": largo.length, "--corta": corto.length } }, crear("span", { clase: "larga", texto: largo }), crear("span", { clase: "corta", texto: corto }));
    }
    icono(clase, dibujo, rotulo) { return crear("i", { clase: "cp-ico " + clase, title: rotulo }, icono(dibujo)); }

    /* El botón de una carta. `o`: {n: cuántas iguales, giradas, enMano, fantasma, nueva, foco, danio, bloqueaA: [nombres]} */
    boton(carta, o = {}) {
      const r = this.rotulos, n = o.n || 1, girada = this.estaGirada(carta, o), ctr = this.contadores(carta), bloquea = (carta.bloquea || []).length > 0;
      const clase = ["cp", girada && "girada", carta.ficha && "ficha", carta.tierra && !carta.criatura && "tierra", o.enMano && "en-mano", o.nueva && "nuevo",
        o.foco && "foco", carta.ataca && "ataca", bloquea && "bloquea", o.danio && "herida", o.fantasma && "fantasma"];
      const titulo = [this.nombre(carta), carta.hab && r.habilidad, girada && r.girada, carta.ficha && r.ficha,
        o.bloqueaA && o.bloqueaA.length && rellenar(r.bloqueaA, { x: o.bloqueaA.join(", ") }), carta.bloqueada && r.bloqueada, ctr].filter(Boolean).join(" · ");
      const el = crear("button", { type: "button", clase, title: titulo, "aria-label": titulo }, this.imagen(carta),
        carta.pt ? this.insignia("cp-pt" + (carta.danio ? " mal" : ""), carta.pt) : null,
        Number.isInteger(carta.lealtad) ? this.insignia("cp-ley", carta.lealtad) : null,
        n > 1 ? this.insignia("cp-n", `×${n}`, o.giradas && o.giradas < n ? crear("small", { texto: `(${o.giradas} ${r.giradas})` }) : null) : null,
        ctr ? this.insigniaDeContadores(carta, ctr) : null,
        carta.ataca ? this.icono("ataca", "ataca", r.ataca) : null, bloquea ? this.icono("bloquea", "bloquea", r.bloquea) : null,
        o.nueva ? this.icono("nuevo", "mas", r.nueva) : null, o.fantasma ? this.icono("sale", "menos", r.saleDelCampo) : null,
        o.danio ? crear("b", { clase: "cp-dano", texto: `−${o.danio}` }) : null);
      this.porElemento.set(el, carta);
      return el;
    }
    /* Una pila de tierras iguales solo se pinta girada si lo están todas */
    estaGirada(carta, o) { return (o.n || 1) > 1 ? o.giradas === o.n : !!carta.girada; }
  }

  /* La carta ampliada: al pasar el ratón sigue a la carta; con un clic se queda fija, con fondo, hasta cerrarla */
  class Ampliada {
    constructor(cartas) {
      const r = cartas.rotulos;
      this.cartas = cartas; this.fija = false; this.origen = null; this.reloj = 0;
      this.hueco = crear("div", { clase: "rep-zoom-carta" });
      this.titulo = crear("span", {});
      this.estado = crear("p", { clase: "ayuda", role: "status" });
      this.cerrarBoton = crear("button", { type: "button", clase: "boton secundario", texto: r.cerrar });
      this.fondo = crear("div", { clase: "rep-zoom-fondo", hidden: true });
      this.caja = crear("div", { clase: "rep-zoom", hidden: true, role: "dialog", "aria-label": r.carta }, this.hueco,
        crear("div", { clase: "rep-zoom-pie" }, this.titulo, this.cerrarBoton), this.estado);
      this.cerrarBoton.addEventListener("click", () => this.cerrar(true));
      this.fondo.addEventListener("click", () => this.cerrar(true));
    }
    abrir(carta, elemento, fija) {
      clearTimeout(this.reloj);
      this.fija = fija; this.origen = elemento;
      const img = crear("img", { alt: this.cartas.nombre(carta), width: "488", height: "680" });
      this.hueco.replaceChildren(img);
      this.titulo.textContent = this.cartas.nombre(carta);
      this.estado.textContent = "";
      this.cerrarBoton.hidden = !fija; this.fondo.hidden = !fija; this.caja.hidden = false;
      this.caja.classList.toggle("fijo", fija);
      this.cartas.imagenes.poner(img, carta, "normal", () => { this.estado.textContent = this.cartas.rotulos.sinImagen; img.remove(); });
      if (fija) this.cerrarBoton.focus(); else this.colocarJuntoA(elemento);
    }
    colocarJuntoA(elemento) {
      const r = elemento.getBoundingClientRect();
      const aLaDerecha = r.right + 12 + ANCHO_AMPLIADA <= innerWidth - 8;
      this.caja.style.left = (aLaDerecha ? r.right + 12 : Math.max(8, r.left - ANCHO_AMPLIADA - 12)) + "px";
      this.caja.style.top = Math.max(8, Math.min(innerHeight - ALTO_AMPLIADA - 8, r.top - ALTO_AMPLIADA / 3)) + "px";
    }
    abrirPronto(carta, elemento) {
      if (this.fija) return;
      clearTimeout(this.reloj);
      this.reloj = setTimeout(() => { if (elemento.isConnected) this.abrir(carta, elemento, false); }, ESPERA_AMPLIAR_MS);
    }
    /* Sin `aunqueFija`, una carta fijada con un clic se queda */
    cerrar(aunqueFija) {
      clearTimeout(this.reloj);
      if (this.fija && !aunqueFija) return;
      const volver = this.fija ? this.origen : null;
      this.fija = false; this.caja.hidden = true; this.fondo.hidden = true;
      if (volver && volver.isConnected) volver.focus({ preventScroll: true });
    }
  }

  window.ManaLabRepeticion = Object.assign(window.ManaLabRepeticion || {}, { cartas: { crear, crearSvg, icono, gemas, Imagenes, Cartas, Ampliada } });
})();
