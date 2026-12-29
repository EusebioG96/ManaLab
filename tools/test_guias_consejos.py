#!/usr/bin/env python3
"""ML-556: las guías de consejos /mtg-arena-play-draw-win-rate/ y /mtg-win-rate-sample-size/, en inglés y japonés.

Textos aprobados tal cual (el cuerpo entero, por su huella), metadatos, una sola h1, tabla de datos real y con las cuentas bien hechas, JSON-LD que
dice lo mismo que la página, hreflang recíproco (también en el sitemap), fecha única, enlaces entre guías y desde el pie, y eventos de
descarga. Sin red ni navegador.

Uso:  python3 -m pytest -q tools/test_guias_consejos.py
"""
import hashlib
import html as _html
import math
import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
from construir_web import FECHA_GUIAS_CONSEJOS, fecha_blog_legible  # noqa: E402
from test_enlaces_internos import entrantes  # noqa: E402
from test_guias_seo_t3 import PALABRAS_VETADAS, SITIO, alternates, canonica, compacto, json_ld, leer, sitemap  # noqa: E402
from test_pagina_player_log import Lector, normal  # noqa: E402
import textos_vetados  # noqa: E402

G4, G5 = "mtg-arena-play-draw-win-rate", "mtg-win-rate-sample-size"
G4_JA, G5_JA = f"ja/{G4}", f"ja/{G5}"
G1, G1_JA, G2 = "mtg-arena-match-history", "ja/mtg-arena-match-history", "mtgo-match-history"

# `huella`: SHA-256 (16 primeros) del texto visible desde el primer apartado hasta «Updated», sin espacios. Si cambia un texto aprobado, falla
DATOS = {
    G4: dict(
        titulo="MTG Arena Play vs Draw Win Rate: How to Find Yours",
        desc="MTG Arena never shows how often you win going first or second. How play and draw are decided, how to track your own split, and what a big gap means.",
        eti="MTG ARENA · PLAY / DRAW", h1="How to see your win rate on the play and on the draw in MTG Arena",
        sub=("MTG Arena doesn't show your win rate on the play or on the draw. It tells you who goes first at the start of each game and never adds it up. "
             "To know your own split, something has to record it game by game: a tracker that reads Arena's log, or a spreadsheet. With about 50 games on "
             "each side, the gap starts to tell you something about your deck and your keeps."),
        h2=["Who goes first in Arena", "Three ways to get your split", "What your numbers mean", "Questions", "See your play and draw split in ManaLab"],
        preguntas=["Can I choose to go first in Arena?", "Does Arena show play or draw after the game?", "Does this work for Magic Online?",
                   "Is the split the same for every deck?"],
        siguiente=("ManaLab saves who went first in every game you play in MTG Arena and Magic Online and shows your win rate going first and going second, "
                   "by deck and by matchup, next to the record behind each number. The app is free. Only the AI analysis is paid."),
        enlaces=["/player-log/", f"/{G5}/", "/mtgo-match-history/"], huella="a11af5f5b3ca5f00"),
    G4_JA: dict(
        titulo="MTGアリーナの先攻・後攻別勝率｜確認と記録の方法",
        desc="MTGアリーナには先攻・後攻別の勝率が表示されません。先攻・後攻の決まり方、自分の勝率を記録する方法、差が大きいときに見直すポイントをまとめました。",
        eti="MTGアリーナ · 先攻・後攻", h1="MTGアリーナで先攻・後攻別の勝率を確認する方法",
        sub=("MTGアリーナには、先攻・後攻別の勝率は表示されません。各ゲームの開始時にどちらが先攻かは表示されますが、集計はされません。"
             "自分の先攻・後攻別の勝率を知るには、1ゲームごとに記録する必要があります。アリーナのログを読むトラッカーを使うか、表計算ソフトに記録するかです。"
             "先攻・後攻それぞれ50ゲームほどたまると、その差からデッキやキープ判断の傾向が見えてきます。"),
        h2=["アリーナで先攻・後攻が決まる仕組み", "先攻・後攻別の勝率を出す3つの方法", "数字が示すこと", "よくある質問", "ManaLabで先攻・後攻別の勝率を見る"],
        preguntas=["アリーナで先攻を選べますか？", "ゲームが終わったあと、先攻・後攻を確認できますか？", "Magic Onlineでも使えますか？", "どのデッキでも差は同じですか？"],
        siguiente=("ManaLabはMTGアリーナとMagic Onlineの全ゲームで先攻・後攻を保存し、先攻時と後攻時の勝率を、デッキ別・マッチアップ別に、その勝敗数と一緒に表示します。"
                   "アプリは無料。有料はAI分析のみです。"),
        enlaces=[f"/{G5_JA}/"], huella="78717bba988aaebe"),
    G5: dict(
        titulo="MTG Win Rate: How Many Matches Before It Means Anything",
        desc="A 6-9 record against a deck proves almost nothing. A simple table of how many matches you need before a win rate in Magic is worth acting on.",
        eti="WIN RATE · SAMPLE SIZE", h1="How many matches before a win rate means something?",
        sub=("More than you think. After 20 matches, a win rate can be off by about 22 points in either direction. After 50, by about 14. After 100, by about 10. "
             "A 6-9 record against a deck isn't a bad matchup yet: with 15 matches, it could still be an even one."),
        h2=["How far off a win rate can be", "What to do with each number", "Why the numbers fool people", "Questions", "Let ManaLab keep the count"],
        preguntas=["Is this only for MTG Arena?", "Should I count games or matches?", "Where do these numbers come from?",
                   "How do I reach 50 matches against one deck?"],
        siguiente=("ManaLab saves every match you play in MTG Arena and Magic Online and shows each win rate next to the record behind it, by deck and by matchup, "
                   "so you can see at a glance which numbers to trust. The app is free. Only the AI analysis is paid."),
        enlaces=[f"/{G4}/", "/mtg-arena-match-history/", "/mtgo-match-history/"], huella="a5d4a6269253b9c1"),
    G5_JA: dict(
        titulo="MTGの勝率は何マッチで信頼できる？｜試合数と誤差の目安",
        desc="6勝9敗では、そのマッチアップが不利とはまだ言えません。MTGの勝率を判断材料にするには何マッチ必要か、試合数ごとの誤差を表にまとめました。",
        eti="勝率 · 試合数", h1="勝率は何マッチから信頼できる？",
        sub=("思っているより多く必要です。20マッチ時点の勝率には、上下に約22ポイントの誤差があります。50マッチで約14ポイント、100マッチで約10ポイントです。"
             "あるデッキに6勝9敗でも、まだ不利なマッチアップとは言えません。15マッチでは、五分の可能性も十分にあります。"),
        h2=["勝率の誤差の目安", "数字ごとの判断", "数字にだまされる理由", "よくある質問", "ManaLabに数えてもらう"],
        preguntas=["MTGアリーナだけの話ですか？", "ゲームとマッチ、どちらで数えますか？", "この数字の根拠は？", "同じデッキ相手に50マッチ集めるには？"],
        siguiente=("ManaLabはMTGアリーナとMagic Onlineの全マッチを保存し、デッキ別・マッチアップ別の勝率を、その勝敗数と一緒に表示します。"
                   "どの数字を信頼できるかが一目でわかります。アプリは無料。有料はAI分析のみです。"),
        enlaces=[f"/{G4_JA}/"], huella="32ad427c491831d8"),
}
TABLA = {10: 31, 20: 22, 30: 18, 50: 14, 100: 10, 200: 7, 400: 5}   # partidas -> puntos de margen
PARES = ((G4, G4_JA), (G5, G5_JA))
PIE = {"en": [(G4, "Play and draw win rate"), (G5, "How many matches you need")], "ja": [(G4_JA, "先攻・後攻別の勝率"), (G5_JA, "必要な試合数の目安")]}


def idioma(ruta: str) -> str:
    return "ja" if ruta.startswith("ja/") else "en"


def principal(ruta: str) -> str:
    """El <main> de la página."""
    pagina = leer(ruta)
    return pagina[pagina.index("<main"):pagina.index("</main>")]


def cuerpo_aprobado(ruta: str) -> str:
    """Texto visible, sin espacios, desde el primer apartado hasta la línea «Updated» (sin ella)."""
    trozo = principal(ruta).split("</section>", 1)[1].split('<p class="actualizado">', 1)[0]
    return compacto(re.sub(r"<[^>]+>", "", trozo))


class TestTextos(unittest.TestCase):
    def test_metadatos_y_estructura(self):
        for ruta, d in DATOS.items():
            pagina, p, url = leer(ruta), Lector(leer(ruta)), f"{SITIO}/{ruta}/"
            with self.subTest(ruta=ruta):
                self.assertIn(f'<html lang="{idioma(ruta)}">', pagina)
                self.assertEqual(canonica(pagina), url)
                self.assertNotRegex(pagina, r"(?i)noindex")
                self.assertEqual(len(re.findall(r"<h1[ >]", pagina)), 1)
                self.assertEqual((p.titulo, normal(p.h1), normal(p.sub)), (d["titulo"], d["h1"], d["sub"]))
                self.assertIn(f'<div class="eti">{d["eti"]}</div>', pagina)
                for clave, valor in (("description", d["desc"]), ("og:title", d["titulo"]), ("og:description", d["desc"]), ("og:url", url),
                                     ("og:locale", "ja_JP" if idioma(ruta) == "ja" else "en_US"), ("twitter:title", d["titulo"]), ("twitter:description", d["desc"])):
                    self.assertEqual(p.meta[clave], valor, clave)

    def test_cuerpo_tal_cual(self):
        for ruta, d in DATOS.items():
            with self.subTest(ruta=ruta):
                self.assertEqual([_html.unescape(t) for t in re.findall(r"<h2[^>]*>(.*?)</h2>", principal(ruta))], d["h2"])
                self.assertEqual(list(Lector(leer(ruta)).respuestas), d["preguntas"])
                self.assertIn(compacto(d["siguiente"]), compacto(re.sub(r"<[^>]+>", "", principal(ruta))))
                self.assertEqual(hashlib.sha256(cuerpo_aprobado(ruta).encode()).hexdigest()[:16], d["huella"], "ha cambiado un texto aprobado por Eusebio")

    def test_la_fecha_visible_y_la_del_json_ld_salen_de_la_constante(self):
        for ruta in DATOS:
            legible = fecha_blog_legible(FECHA_GUIAS_CONSEJOS, idioma(ruta))
            articulo = next(n for n in json_ld(leer(ruta)) if n["@type"] == "Article")
            with self.subTest(ruta=ruta):
                self.assertIn(f'<p class="actualizado">{"更新日" if idioma(ruta) == "ja" else "Updated"} {legible} · ManaLab</p>', leer(ruta))
                self.assertEqual((articulo["datePublished"], articulo["dateModified"]), (FECHA_GUIAS_CONSEJOS,) * 2)

    def test_sin_textos_vetados(self):
        for ruta in DATOS:
            texto = leer(ruta).lower()
            for frase in (*textos_vetados.FRASES_VETADAS, *PALABRAS_VETADAS):
                with self.subTest(ruta=ruta, frase=frase):
                    self.assertNotRegex(texto, r"(?<!\w)%s(?!\w)" % re.escape(frase.lower()))


class TestTabla(unittest.TestCase):
    def test_tabla_html_con_cabeceras_y_las_cuentas_bien(self):
        for ruta in (G5, G5_JA):
            tabla = re.search(r"<table[^>]*>(.*?)</table>", principal(ruta), re.S).group(1)
            filas = re.findall(r'<tr><th scope="row">(\d+)</th><td>\D*(\d+)\D*</td></tr>', tabla)
            with self.subTest(ruta=ruta):
                self.assertEqual(tabla.count('<th scope="col">'), 2)
                self.assertEqual({int(n): int(puntos) for n, puntos in filas}, TABLA)
        for n, puntos in TABLA.items():
            self.assertEqual(round(196 * math.sqrt(0.25 / n)), puntos)


class TestDatosEstructuradosYHreflang(unittest.TestCase):
    def test_json_ld_dice_lo_que_la_pagina_ensena(self):
        for ruta, d in DATOS.items():
            nodos = {n["@type"]: n for n in json_ld(leer(ruta))}
            with self.subTest(ruta=ruta):
                self.assertEqual(sorted(nodos), ["Article", "BreadcrumbList", "FAQPage", "Organization"])
                self.assertEqual({p["name"]: p["acceptedAnswer"]["text"] for p in nodos["FAQPage"]["mainEntity"]},
                                 {q: normal(a) for q, a in Lector(leer(ruta)).respuestas.items()})
                self.assertEqual((nodos["Article"]["headline"], nodos["Article"]["description"], nodos["Article"]["inLanguage"]), (d["h1"], d["desc"], idioma(ruta)))
                self.assertEqual(nodos["BreadcrumbList"]["itemListElement"][-1]["item"], f"{SITIO}/{ruta}/")

    def test_hreflang_reciproco_en_la_pagina_en_el_sitemap_y_en_el_selector(self):
        mapa = sitemap()
        for en, ja in PARES:
            grupo = {"en": f"{SITIO}/{en}/", "ja": f"{SITIO}/{ja}/", "x-default": f"{SITIO}/{en}/"}
            for ruta, otra in ((en, ja), (ja, en)):
                with self.subTest(ruta=ruta):
                    self.assertEqual(alternates(leer(ruta)), grupo)
                    self.assertEqual(mapa[f"{SITIO}/{ruta}/"]["alternates"], grupo)
                    self.assertRegex(mapa[f"{SITIO}/{ruta}/"]["lastmod"], r"^\d{4}-\d{2}-\d{2}$")
                    self.assertEqual(len(re.findall(rf'<a class="idioma" href="/{otra}/"', leer(ruta))), 2, "cabecera y menú del móvil")


class TestEnlacesYEventos(unittest.TestCase):
    def test_enlaces_del_texto(self):
        for ruta, d in DATOS.items():
            hrefs = re.findall(r'<a href="(/[^"]+)"', principal(ruta).split('id="siguiente"')[0])
            with self.subTest(ruta=ruta):
                self.assertEqual(sorted(hrefs), sorted(d["enlaces"]))

    def test_las_guias_de_historial_enlazan_a_las_nuevas(self):
        for origen, destinos in ((G1, (G4, G5)), (G1_JA, (G4_JA, G5_JA)), (G2, (G4,))):
            for destino in destinos:
                with self.subTest(origen=origen, destino=destino):
                    self.assertIn(f'href="/{destino}/"', principal(origen))

    def test_pie_y_dos_paginas_indexadas_como_minimo(self):
        indexadas = {u[len(SITIO):] for u in sitemap()}
        for codigo, enlaces in PIE.items():
            pagina = (RAIZ / ("ja/index.html" if codigo == "ja" else "index.html")).read_text(encoding="utf-8")
            for ruta, texto in enlaces:
                with self.subTest(ruta=ruta):
                    self.assertIn(f'<a href="/{ruta}/">{texto}</a>', pagina[pagina.index("<footer>"):])
                    self.assertGreaterEqual(len(entrantes().get(f"/{ruta}/", set()) & indexadas - {f"/{ruta}/"}), 2)

    def test_eventos_de_descarga(self):
        for ruta in DATOS:
            nombre = f"{ruta.removeprefix('ja/')}-{idioma(ruta)}"
            with self.subTest(ruta=ruta):
                self.assertIn(f'data-goatcounter-click="descarga-{nombre}" data-goatcounter-title="descarga-{nombre}"', leer(ruta))
                for tipo in ("compartir-movil", "descarga-movil"):
                    self.assertIn(f'data-titulo="{tipo}-{nombre}"', leer(ruta))


if __name__ == "__main__":
    unittest.main()
