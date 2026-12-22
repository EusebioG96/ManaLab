#!/usr/bin/env python3
"""Enlaces de afiliado de la tienda de mazos (ManaTraders) en la web: portadas y Magic Online. Solo biblioteca estándar."""
import html
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
import construir_portada  # noqa: E402
import construir_web  # noqa: E402

ENLACES = json.loads((RAIZ / "contenido.json").read_text(encoding="utf-8"))["tienda_mazos"]["enlaces"]
PAGINAS = {("index.html" if c == "en" else f"{c}/index.html"): (c, f"manatraders-portada-{c}") for c in construir_portada.ORDEN}
PAGINAS.update({"magic-online/index.html": ("en", "manatraders-magic-online-en"), "es/magic-online/index.html": ("es", "manatraders-magic-online-es")})
ENLACE = re.compile(r'<a [^>]*href="(https://(?:www\.)?manatraders\.com[^"]*)"[^>]*>')


class TiendaMazos(unittest.TestCase):
    def test_un_enlace_por_pagina_con_su_idioma_evento_y_aviso(self):
        for ruta, (idioma, evento) in PAGINAS.items():
            with self.subTest(ruta):
                pagina = (RAIZ / ruta).read_text(encoding="utf-8")
                enlaces = list(ENLACE.finditer(pagina))
                self.assertEqual(len(enlaces), 1)
                self.assertEqual(html.unescape(enlaces[0].group(1)), ENLACES[idioma])
                self.assertIn('rel="sponsored noopener"', enlaces[0].group(0))
                self.assertIn(f'data-goatcounter-click="{evento}"', enlaces[0].group(0))
                self.assertIn("tienda-boton", enlaces[0].group(0))
                self.assertIn('<img src="/img/tiendas/manatraders.png" alt=""', pagina[enlaces[0].end():enlaces[0].end() + 120])
                aviso = construir_portada.textos(RAIZ, idioma)["rentNote"]
                self.assertIn(aviso, html.unescape(pagina[enlaces[0].end():enlaces[0].end() + 700]))

    def test_en_ninguna_otra_pagina(self):
        for relativa in construir_web.listar_paginas(RAIZ):
            if relativa.as_posix() not in PAGINAS:
                self.assertIsNone(ENLACE.search((RAIZ / relativa).read_text(encoding="utf-8")), relativa)

    def test_no_se_promete_cashback_ni_descuento(self):
        for idioma in construir_portada.ORDEN:
            t = construir_portada.textos(RAIZ, idioma)
            self.assertNotRegex((t["rentQ"] + t["rentBtn"] + t["rentCode"] + t["rentNote"]).lower(), r"cashback|25 ?%|descuento|discount")

    def test_respaldo_y_sin_enlaces(self):
        fuente = 'a{{TIENDA:it}}<a href="{{URL_TIENDA}}">x</a>{{/TIENDA}}b'
        self.assertEqual(construir_web.aplicar_tienda(fuente, {"": "https://www.manatraders.com/en/?a=1&b=2"}),
                         'a<a href="https://www.manatraders.com/en/?a=1&amp;b=2">x</a>b')
        self.assertEqual(construir_web.aplicar_tienda(fuente, {}), "ab")

    def test_solo_enlaces_de_la_tienda(self):
        for malo in ("http://www.manatraders.com/", "https://manatraders.com.otro.es/", "https://otro.es/", 'https://manatraders.com/"x', 7):
            with tempfile.TemporaryDirectory() as t:
                (Path(t) / "contenido.json").write_text(json.dumps({"tienda_mazos": {"enlaces": {"es": malo}}}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    construir_web.leer_tienda(Path(t))


if __name__ == "__main__":
    unittest.main()
