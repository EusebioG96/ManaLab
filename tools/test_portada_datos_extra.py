#!/usr/bin/env python3
"""Las frases sobre envíos de datos de ``plantillas/portada/actuales/<idioma>/datos_*.txt`` salen en su portada (a la vista y en el JSON-LD).

Uso:  python3 tools/test_portada_datos_extra.py
"""
import html
import json
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ACTUALES = RAIZ / "plantillas" / "portada" / "actuales"
CON_TEXTO_APROBADO = {"en", "es", "pt", "ja"}


def _portada(codigo: str) -> str:
    return (RAIZ / ("" if codigo == "en" else codigo) / "index.html").read_text(encoding="utf-8")


class TestDatosExtra(unittest.TestCase):
    def test_cada_frase_sale_una_vez_a_la_vista_y_en_el_json_ld(self):
        rutas = sorted(ACTUALES.glob("*/datos_*.txt"))
        self.assertTrue(rutas)
        for ruta in rutas:
            frase, pagina = ruta.read_text(encoding="utf-8").strip(), _portada(ruta.parent.name)
            grafo = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', pagina, re.S).group(1))["@graph"]
            respuestas = [p["acceptedAnswer"]["text"] for n in grafo if n["@type"] == "FAQPage" for p in n["mainEntity"]]
            visible = html.unescape(re.sub(r"<script.*?</script>", "", pagina, flags=re.S))
            with self.subTest(archivo=ruta.relative_to(RAIZ).as_posix()):
                self.assertEqual(visible.count(frase), 1)
                self.assertEqual(sum(frase in r for r in respuestas), 1)

    def test_cada_frase_esta_en_los_cuatro_idiomas_aprobados(self):
        for nombre in {r.name for r in ACTUALES.glob("*/datos_*.txt")}:
            self.assertEqual({r.parent.name for r in ACTUALES.glob(f"*/{nombre}")}, CON_TEXTO_APROBADO, nombre)


if __name__ == "__main__":
    unittest.main()
