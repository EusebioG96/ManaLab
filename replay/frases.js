/* La frase de cada evento en el idioma de la página, a partir de un evento cerrado (lineas.js, validar.js). Devuelve trozos
   [{texto, fuerte}] para que el visor ponga en negrita las cartas sin escribir HTML. */
(function () {
  "use strict";
  const { FRASES, CONTADORES } = window.ManaLabRepeticion.textos;
  // Los eventos con frase propia para ti y para el rival
  const CON_SUJETO = new Set(["PlayLand", "CastSpell", "Discard"]);
  const SOLO_CARTA = new Set(["Countered", "Destroy", "SBA_Damage", "SBA_ZeroToughness", "Sacrifice", "Exile", "Mill"]);

  // «a» seguido de «el rival»: el artículo se une a la preposición
  const CONTRACCIONES = { es: [/ a $/, "el rival", " al ", "rival"], pt: [/ a $/, "o oponente", " ao ", "oponente"] };
  function contraer(trozos, idioma) {
    const regla = CONTRACCIONES[idioma];
    if (!regla) return trozos;
    const [preposicion, conArticulo, unida, sinArticulo] = regla;
    trozos.forEach((t, k) => {
      const siguiente = trozos[k + 1];
      if (!siguiente || !preposicion.test(t.texto) || !siguiente.texto.startsWith(conArticulo)) return;
      t.texto = t.texto.replace(preposicion, unida);
      siguiente.texto = sinArticulo + siguiente.texto.slice(conArticulo.length);
    });
    return trozos;
  }

  /* `idioma`: en | es | pt | ja */
  function crear(idioma) {
    const F = FRASES[idioma];
    const separador = idioma === "ja" ? "、" : ", ";
    const nombres = (lista) => lista.map((x) => (x === "yo" ? F.ti : x === "rival" ? F.elRival : x || F.desconocida)).join(separador);

    function detalleDeContadores(e) {
      return e.cuentas.map(([n, clase]) => `${n > 0 ? "+" : "−"}${Math.abs(n)}${clase ? " " + (CONTADORES[idioma][clase] || clase) : ""}`).join(separador);
    }
    /* [plantilla, valores] de un evento */
    function plantillaDe(e) {
      const lado = e.q === "yo" ? 0 : 1, c = nombres(e.cartas && e.cartas.length ? e.cartas : [""]), o = nombres(e.objetivos || []);
      if (CON_SUJETO.has(e.tipo)) return [F[e.tipo][lado], { c }];
      if (SOLO_CARTA.has(e.tipo)) return [F[e.tipo], { c }];
      switch (e.tipo) {
        case "inicio_turno": return [F.inicio_turno[lado], { n: e.turno }];
        case "Draw": return e.cartas[0] ? [F.Draw[lado], { c }] : [F.robaOculta[lado], {}];
        case "Resolve": return [e.habilidad ? F.resuelveHabilidad : F.Resolve, { c }];
        case "Return": return [F.zona[e.zona || "mano"], { c }];
        case "zona": return [F.zona[e.zona] || F.zona.otra, { c }];
        case "apunta": return [F.apunta, { c, o }];
        case "habilidad": return [F.habilidad, { c }];
        case "daño": return [e.cantidad ? F.danio : F.danioSinCifra, { c, n: e.cantidad, o: o || F.desconocida }];
        case "ataca con": return [F.ataca[lado], { c }];
        case "bloquea": return [F.bloquea, { c, o: o || F.desconocida }];
        case "crea ficha": return [F.ficha, { c }];
        case "vida": return [F.vida[lado], { a: e.vida[0], b: e.vida[1] }];
        case "contador": return [e.x < 0 ? F.pierde : F.recibe, { c, d: detalleDeContadores(e) }];
        case "fin": return [F.fin, {}];
        case "mulligan": return [F.mulligan, { n: e.n }];
        default: return [e.q ? F.otro[lado] : F.otroSinDuenio, {}];
      }
    }
    function trozosDe(plantilla, valores) {
      return plantilla.split(/(\{\w+\})/).filter(Boolean).map((t) => {
        const m = /^\{(\w+)\}$/.exec(t);
        return m ? { texto: String(valores[m[1]] ?? ""), fuerte: m[1] === "c" || m[1] === "o" } : { texto: t, fuerte: false };
      });
    }
    /* Los trozos de la frase de un evento. El objetivo de un hechizo o una habilidad de Arena va detrás: «Lanzas A · A apunta a B» */
    function trozos(e) {
      const salida = trozosDe(...plantillaDe(e));
      if ((e.tipo === "CastSpell" || e.tipo === "habilidad") && e.objetivos && e.objetivos.length) {
        salida.push({ texto: " · ", fuerte: false }, ...trozosDe(F.apunta, { c: nombres(e.cartas), o: nombres(e.objetivos) }));
      }
      return contraer(salida, idioma);
    }
    return { trozos, texto: (e) => trozos(e).map((t) => t.texto).join(""), nombres, inicio: F.inicio, desconocida: F.desconocida };
  }

  window.ManaLabRepeticion = Object.assign(window.ManaLabRepeticion || {}, { frases: { crear } });
})();
