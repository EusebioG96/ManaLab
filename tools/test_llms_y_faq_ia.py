#!/usr/bin/env python3
"""/llms.txt y las preguntas en inglés pensadas para asistentes de IA (textos de Marketing, 15/12/2026).

Uso:  python3 tools/test_llms_y_faq_ia.py
"""
import html
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_portada  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
SITIO = "https://manalab.es"
NUEVAS = ("Is there a free MTG Arena tracker?", "Is there a tracker for Magic Online (MTGO)?", "How can I see my mulligan and play/draw stats in MTG Arena?",
          "Can I see my MTG Arena match history and win rate?", "Is there an MTG Arena overlay that shows draw odds?")


def _faq(relativa: str) -> dict[str, str]:
    texto = (RAIZ / relativa).read_text(encoding="utf-8")
    grafo = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', texto, re.S).group(1))["@graph"]
    nodo = next(n for n in grafo if n["@type"] == "FAQPage")
    return {p["name"]: p["acceptedAnswer"]["text"] for p in nodo["mainEntity"]}


class TestLlms(unittest.TestCase):
    def setUp(self):
        self.texto = (RAIZ / "llms.txt").read_text(encoding="utf-8")

    def test_formato(self):
        lineas = self.texto.split("\n")
        self.assertEqual(lineas[0], "# ManaLab")
        self.assertTrue(lineas[2].startswith("> ManaLab is a free match tracker"))

    def test_todas_las_direcciones_existen_y_van_sin_utm(self):
        urls = re.findall(r"\]\((.*?)\)", self.texto)
        self.assertGreaterEqual(len(urls), 18)
        self.assertNotIn("utm_", self.texto)
        for url in urls:
            with self.subTest(url=url):
                self.assertTrue(url.startswith(SITIO + "/"))
                ruta = url[len(SITIO) + 1:]
                self.assertTrue((RAIZ / (ruta + "index.html" if not ruta or ruta.endswith("/") else ruta)).is_file())

    def test_enlaza_todas_las_portadas(self):
        for codigo in construir_portada.ORDEN:
            self.assertIn(f"({SITIO}/{'' if codigo == 'en' else codigo + '/'})", self.texto)


class TestPreguntas(unittest.TestCase):
    def test_las_cinco_preguntas_se_ven_y_estan_en_el_json_ld_de_la_portada_inglesa(self):
        texto, faq = (RAIZ / "index.html").read_text(encoding="utf-8"), _faq("index.html")
        visibles = [html.unescape(p) for p in re.findall(r"<summary>(.*?)</summary>", texto)]
        for pregunta in NUEVAS:
            with self.subTest(pregunta=pregunta):
                self.assertEqual(visibles.count(pregunta), 1)
                self.assertIn(pregunta, faq)
        self.assertNotIn("Is ManaLab really free?", faq)

    def test_las_respuestas_no_prometen_lo_que_la_app_no_hace(self):
        """Comprobado en la 3.1.2: por mulligans solo se filtra por mazo, y las victorias no se separan en Bo1 y Bo3."""
        faq = _faq("index.html")
        self.assertIn("number of mulligans for each deck, and on the play vs. on the draw for each deck and each matchup", faq[NUEVAS[2]])
        self.assertIn("Bo1 and Bo3 are both recorded.", faq[NUEVAS[3]])

    def test_solo_en_ingles(self):
        for codigo in construir_portada.ORDEN[1:]:
            self.assertFalse(set(NUEVAS) & set(_faq(f"{codigo}/index.html")), codigo)


if __name__ == "__main__":
    unittest.main()
