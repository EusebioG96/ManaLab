#!/usr/bin/env python3
"""La web dice que algunos creadores cobran comisión por las suscripciones que llegan con su enlace (ML-552). Sin red.

Comprueba sobre los .html generados que la frase cierra la respuesta a «¿ManaLab es gratis de verdad?» en las nueve portadas, que el JSON-LD
dice lo mismo que la página y que la política de privacidad la lleva en sus dos idiomas, junto a la suscripción de Metafy.

Uso:  python3 tools/test_aviso_afiliados.py
"""
import html as html_lib
import json
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FRASES = {
    "en": "Some creators earn a commission if you subscribe to a ManaLab plan through their link.",
    "es": "Algunos creadores reciben una comisión si te suscribes a un plan de ManaLab con su enlace.",
    "ja": "クリエイターのリンクからManaLabのプランに登録すると、そのクリエイターに報酬が支払われる場合があります。",
    "pt": "Alguns criadores recebem uma comissão se você assinar um plano do ManaLab pelo link deles.",
    "fr": "Certains créateurs touchent une commission si vous vous abonnez à une formule ManaLab avec leur lien.",   # la portada francesa trata de «vous»
    "de": "Einige Creator erhalten eine Provision, wenn du über ihren Link einen ManaLab-Plan abschließt.",
    "it": "Alcuni creator ricevono una commissione se ti abboni a un piano di ManaLab dal loro link.",
    "ko": "크리에이터의 링크를 통해 ManaLab 플랜을 구독하면 해당 크리에이터가 수수료를 받을 수 있습니다.",
    "zh": "如果你通过创作者的链接订阅 ManaLab 方案，该创作者可能会获得佣金。",
}
_JSON_LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
_RESPUESTA = r"<details><summary>{}</summary><p>(.*?)</p></details>"


def leer_portada(idioma: str) -> str:
    """El HTML publicado de la portada de ``idioma``."""
    return (RAIZ / ("" if idioma == "en" else idioma) / "index.html").read_text(encoding="utf-8")


def pregunta_gratis(idioma: str) -> str:
    """La pregunta sobre si ManaLab es gratis, tal como está en los textos de la portada."""
    return json.loads((RAIZ / "plantillas" / "portada" / "textos" / f"{idioma}.json").read_text(encoding="utf-8"))["freeQ"]


class AvisoAfiliados(unittest.TestCase):
    def test_la_frase_cierra_la_respuesta_en_la_pagina_y_en_el_json_ld(self):
        for idioma, frase in FRASES.items():
            with self.subTest(idioma=idioma):
                html, pregunta = leer_portada(idioma), pregunta_gratis(idioma)
                visibles = re.findall(_RESPUESTA.format(re.escape(html_lib.escape(pregunta, quote=False))), html, re.S)
                self.assertEqual(len(visibles), 1)
                visible = html_lib.unescape(visibles[0])
                self.assertTrue(visible.endswith(frase), visible)
                nodos = json.loads(_JSON_LD.search(html).group(1))["@graph"]
                respuestas = [q["acceptedAnswer"]["text"] for n in nodos if n["@type"] == "FAQPage" for q in n["mainEntity"] if q["name"] == pregunta]
                self.assertEqual(respuestas, [visible])

    def test_la_politica_lo_dice_junto_a_la_suscripcion_en_sus_dos_idiomas(self):
        html = (RAIZ / "privacy" / "index.html").read_text(encoding="utf-8")
        for idioma, apartado in (("es", "Metafy (suscripción):"), ("en", "Metafy (subscription):")):
            with self.subTest(idioma=idioma):
                seccion = html[html.index(f'<section lang="{idioma}"'):]
                seccion = seccion[:seccion.index("</section>")]
                punto = seccion[seccion.index(apartado):]
                self.assertIn(FRASES[idioma], punto[:punto.index("</li>")])


if __name__ == "__main__":
    unittest.main()
