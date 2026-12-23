#!/usr/bin/env python3
"""Lo que la web cuenta del banquillo de Magic Online desde la 3.2.1. Sin red ni navegador.

En Construido ManaLab lee la lista de cada partida y solo pregunta si no puede; en Draft y Sellado sigue preguntando, porque el registro no
enseña las tierras básicas que se cambian entre partidas. Las novedades de la 2.3 cuentan lo que se hacía entonces: no se miran.
"""
import html
import json
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PAGINAS = {  # página -> cómo nombra Draft y Sellado
    "magic-online/index.html": "Draft and Sealed", "overlay/index.html": "Draft and Sealed", "coaches/index.html": "Draft and Sealed",
    "mtgo-match-history/index.html": "Draft and Sealed", "es/magic-online/index.html": "Draft y Sellado", "es/overlay/index.html": "Draft y Sellado",
    "es/coaches/index.html": "Draft y Sellado", "pt/coaches/index.html": "Draft e no Selado",
}
GUIAS = {  # idioma -> (Construido, Limitado, tierras básicas, «Corregir banquillo», «Preguntar por el cambio…», Ajustes › Juegos), con los nombres de la app
    "en": ("In Constructed", "in Draft and Sealed", "basic lands", "Fix sideboard", "Ask about my sideboard changes (Magic Online)", "Settings › Games"),
    "es": ("En Construido", "en Draft y Sellado", "tierras básicas", "Corregir banquillo", "Preguntar por el cambio de banquillo (Magic Online)",
           "Ajustes › Juegos"),
    "pt": ("No Constructed", "no Draft e no Selado", "terrenos básicos", "Corrigir sideboard", "Perguntar sobre as mudanças de sideboard (Magic Online)",
           "Configurações › Jogos"),
    "fr": ("En Construit", "en Draft et en Scellé", "terrains de base", "Corriger la réserve", "Demander les changements de réserve (Magic Online)",
           "Paramètres › Jeux"),
    "de": ("In Constructed", "in Draft und Sealed", "Standardländer", "Sideboard korrigieren", "Nach Änderungen am Sideboard fragen (Magic Online)",
           "Einstellungen › Spiele"),
    "it": ("In Constructed", "in Draft e Sealed", "terre base", "Correggi il sideboard", "Chiedi dei cambi di sideboard (Magic Online)",
           "Impostazioni › Giochi"),
    "ja": ("構築では", "ドラフトとシールド", "基本土地", "サイドボードを修正", "サイドボードの変更を確認する(Magic Online)", "設定 › ゲーム"),
    "ko": ("컨스트럭티드에서는", "드래프트, 실드", "기본 대지", "사이드보드 수정", "사이드보드 변경 묻기(Magic Online)", "설정 › 게임"),
    "zh": ("在构筑赛中", "在轮抽和现开中", "基本地", "修正备牌", "询问备牌更换(Magic Online)", "设置 › 游戏"),
}
# Lo que se decía hasta la 3.2.0, cuando la lista de las partidas 2 y 3 no se sabía a tiempo
SUPERADAS = re.compile(r"sideboarded list in time|a tiempo tu lista|must confirm their changes|debe confirmar sus cambios|precisa confirmar as mudanças"
                       r"|repeats your original list|repite tu lista original|repete sua lista original|répète ta liste|wiederholt das Log"
                       r"|ripete la tua lista|元のリストを繰り返します|원래 목록을 되풀이|重复你的原始牌表")


def leer(ruta: str) -> str:
    """El HTML publicado de una página, con las entidades resueltas y sin espacios duros."""
    return html.unescape((RAIZ / ruta).read_text(encoding="utf-8")).replace("\u00a0", " ")


def seccion(texto: str, ident: str) -> str:
    """El contenido de `<section id="ident">`."""
    return re.search(rf'<section id="{ident}">(.*?)</section>', texto, re.S).group(1)


class TestBanquilloDeMagicOnline(unittest.TestCase):
    def test_ninguna_pagina_dice_que_la_lista_no_llega_a_tiempo(self):
        for archivo in RAIZ.rglob("*.html"):
            ruta = archivo.relative_to(RAIZ).as_posix()
            if "novedades/" not in ruta:
                with self.subTest(ruta):
                    self.assertIsNone(SUPERADAS.search(leer(ruta)))

    def test_cada_pagina_dice_que_en_draft_y_sellado_se_pregunta(self):
        for ruta, limitado in PAGINAS.items():
            with self.subTest(ruta):
                self.assertIn(limitado, leer(ruta))

    def test_cada_guia_separa_construido_de_limitado_y_nombra_los_botones_de_la_app(self):
        for idioma, frases in GUIAS.items():
            banquillo = seccion(leer(f"guia/guia_manalab_{idioma}.html"), "banquillo-mtgo")
            for frase in frases:
                with self.subTest(idioma=idioma, frase=frase):
                    self.assertIn(frase, banquillo)

    def test_las_respuestas_del_json_ld_son_las_que_se_ven(self):
        for ruta in ("magic-online/index.html", "es/magic-online/index.html", "mtgo-match-history/index.html"):
            crudo = (RAIZ / ruta).read_text(encoding="utf-8")
            datos = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', crudo, re.S).group(1))
            faq = next(n for n in datos["@graph"] if n["@type"] == "FAQPage")
            respuestas = [q["acceptedAnswer"]["text"] for q in faq["mainEntity"] if PAGINAS[ruta] in q["acceptedAnswer"]["text"]]
            with self.subTest(ruta):
                self.assertEqual(1, len(respuestas))
                self.assertIn(f"<p>{respuestas[0]}</p>", leer(ruta))


if __name__ == "__main__":
    unittest.main()
