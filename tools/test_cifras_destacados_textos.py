#!/usr/bin/env python3
"""ML-333 (portada V3: las portadas ya no llevan esa respuesta larga; la frase vive en /magic-online/ y en la política de privacidad): la respuesta «¿Qué datos envía?» de las portadas y de las páginas de Magic Online dice que se envían las cifras de los
creadores destacados, en el HTML y en el JSON-LD, y ya no repite que el banner «se apaga en Ajustes».

Uso:  python3 -m pytest tools/test_cifras_destacados_textos.py
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FRASES = {
    "magic-online/index.html": "It also sends, at most once an hour, how many times each featured creator in Learn was seen and clicked, as totals only.",
    "es/magic-online/index.html": "También envía, como mucho una vez por hora, cuántas veces se vio cada creador destacado de Aprender y cuántos clics recibió, solo en totales.",
}
FINALES_REPETIDOS = ("y se apaga en Ajustes", "and turns off in Settings", "e se desliga em Configurações", "広告スクリプトを読み込み、設定でオフにできます")


class TestCifrasDestacadosTextos(unittest.TestCase):
    def test_la_frase_sale_en_el_html_y_en_el_json_ld_de_cada_pagina(self):
        for ruta, frase in FRASES.items():
            html = (RAIZ / ruta).read_text(encoding="utf-8")
            with self.subTest(ruta=ruta):
                self.assertGreaterEqual(html.count(frase), 2, "debe salir en el desplegable y en el JSON-LD")

    def test_el_final_repetido_del_banner_ya_no_esta(self):
        for ruta in FRASES:
            html = (RAIZ / ruta).read_text(encoding="utf-8")
            for final in FINALES_REPETIDOS:
                with self.subTest(ruta=ruta, final=final):
                    self.assertNotIn(final, html)


if __name__ == "__main__":
    unittest.main()
