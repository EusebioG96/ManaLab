#!/usr/bin/env python3
"""ML-156, tanda 3A de la auditoría web: portadas en japonés y portugués de Brasil. Comprueba sobre los archivos (sin red).

Uso:  python3 tools/test_portadas_ja_pt.py
"""
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_web  # noqa: E402
import construir_repeticion  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
NUEVAS = {"ja": RAIZ / "ja" / "index.html", "pt": RAIZ / "pt" / "index.html"}
CUATRO = {"en": RAIZ / "index.html", "es": RAIZ / "es" / "index.html", **NUEVAS}
ORDEN = ["funciones", "mtgo", "draft", "empezar", "ia", "preguntas", "final", "contacto"]   # portada V3 (el formulario va al final desde la ronda 2)
HREFLANG = {"en": "https://manalab.es/", "es": "https://manalab.es/es/", "pt-br": "https://manalab.es/pt/",
            "ja": "https://manalab.es/ja/", "fr": "https://manalab.es/fr/", "de": "https://manalab.es/de/", "it": "https://manalab.es/it/",
            "ko": "https://manalab.es/ko/", "zh-hans": "https://manalab.es/zh/", "x-default": "https://manalab.es/"}
FIJOS = {
    "ja": dict(title="MTGアリーナ戦績トラッカー｜勝率・マリガンを自動記録 ManaLab", h1="一戦ごとに、プレイに磨きを。",
               boton="無料ダウンロード", req="Windows 10 または 11", nota="翻訳に誤りがあれば、X（@ManaLabApp）までお知らせください。"),
    "pt": dict(title="ManaLab: tracker grátis para MTG Arena e Magic Online", h1="Jogue melhor. Aprenda a cada partida.",
               boton="Baixar grátis", req="Windows 10 ou 11", nota="Encontrou um erro de tradução? Avise a gente no X (@ManaLabApp)."),
}


def leer(ruta):
    return Path(ruta).read_text(encoding="utf-8")


def texto(fragmento):
    return " ".join(re.sub(r"<[^>]+>", "", fragmento).replace("&amp;", "&").split())


def ids_de_secciones(html):
    main = html[html.index("<main"):html.index("</main>")]
    return re.findall(r'<section class="[^"]*"(?: id="([^"]*)")?', main)


class TestPortadasNuevas(unittest.TestCase):
    def test_orden_de_secciones(self):
        for c, ruta in NUEVAS.items():
            with self.subTest(c=c):
                self.assertEqual(ids_de_secciones(leer(ruta)), [""] + ORDEN)

    def test_no_llevan_lo_que_no_toca(self):
        for c, ruta in NUEVAS.items():
            html = leer(ruta)
            with self.subTest(c=c):
                for id_ in ("capturas", "como-funciona", "coaches"):   # «apoyo» sí desde el 15/12/2026 (Eusebio)
                    self.assertNotIn(f'id="{id_}"', html)
                self.assertEqual(html.split("</head>")[1].count('class="aviso-version"'), 1)   # el aviso de la 3.0 (RED-06)

    def test_lang_y_textos_fijados(self):
        for c, ruta in NUEVAS.items():
            html = leer(ruta)
            f = FIJOS[c]
            with self.subTest(c=c):
                self.assertRegex(html, r'<html lang="%s">' % ("ja" if c == "ja" else "pt-BR"))
                self.assertEqual(texto(re.search(r"<title>(.*?)</title>", html).group(1)), f["title"])
                self.assertEqual(texto(re.search(r"<h1>(.*?)</h1>", html, re.S).group(1)).replace(" ", ""), f["h1"].replace(" ", ""))
                self.assertIn("<em>", re.search(r"<h1>(.*?)</h1>", html, re.S).group(1))
                botones = re.findall(r'<a class="btn"[^>]*data-a-bloque[^>]*>(.*?)</a>', html)
                self.assertEqual(len(botones), 5)   # cabecera, hero, funciones, bloque de la IA y final
                self.assertIn(f["nota"], texto(html[html.index('class="nota-trad"'):]))

    def test_botones_de_descarga_con_titulo_del_idioma(self):
        for c, ruta in NUEVAS.items():
            html = leer(ruta)
            with self.subTest(c=c):
                titulos = re.findall(r'data-a-bloque[^>]*data-goatcounter-title="([^"]*)"', html)
                self.assertEqual(len(titulos), 5)
                for t in titulos + re.findall(r'data-goatcounter-title="(descarga-portada-[^"]*)"', html):
                    self.assertTrue(t.startswith(f"descarga-portada-{c}-"), t)
                if not construir_web.URL_ENLACE_CORREO:   # ML-296: con el campo de correo activo el bloque no trae el botón de compartir
                    self.assertIn(f'data-titulo="compartir-movil-portada-{c}"', html)
                self.assertIn('data-movil-aqui', html)
                self.assertIn('id="bloque-movil"', html)

    def test_hreflang_reciproco_entre_las_cuatro(self):
        for c, ruta in CUATRO.items():
            html = leer(ruta)
            with self.subTest(c=c):
                alts = {m[1].lower(): m[0] for m in re.findall(r'<link href="([^"]*)" hreflang="([^"]*)" rel="alternate"/>', html)}
                self.assertEqual(alts, HREFLANG)

    def test_faq_igual_en_html_y_json_ld(self):
        for c, ruta in NUEVAS.items():
            html = leer(ruta)
            with self.subTest(c=c):
                ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
                faq = [x for x in ld["@graph"] if x["@type"] == "FAQPage"][0]
                self.assertEqual(faq["inLanguage"], "ja" if c == "ja" else "pt-BR")
                det = re.findall(r"<details[^>]*><summary>(.*?)</summary>\s*<p>(.*?)</p>", html[html.index('id="preguntas"'):], re.S)
                self.assertEqual(len(det), 7)   # seis de la maqueta + pantalla negra
                self.assertEqual(len(faq["mainEntity"]), 7)
                for (q, a), e in zip(det, faq["mainEntity"]):
                    self.assertEqual(texto(q), e["name"])
                    self.assertEqual(texto(a), e["acceptedAnswer"]["text"])
                app = [x for x in ld["@graph"] if x["@type"] == "SoftwareApplication"][0]
                self.assertIn("ja" if c == "ja" else "pt-BR", app["inLanguage"])   # portada V3: la app lista los nueve idiomas

    def test_sin_patreon_ni_equipa_ni_cosas_prohibidas(self):
        for c, ruta in NUEVAS.items():
            low = leer(ruta).lower()
            with self.subTest(c=c):
                for mala in ("patreon", "equipa", "ecrã", "partilhar", "sin anuncios"):  # utm_ ya se permite: ML-374 la pone en los enlaces a Metafy
                    self.assertNotIn(mala, low)

    def test_requisito_windows_en_el_paso_1(self):
        for c, ruta in NUEVAS.items():
            html = leer(ruta)
            with self.subTest(c=c):
                self.assertIn(FIJOS[c]["req"], texto(html[html.index('id="empezar"'):html.index('id="preguntas"')]) + texto(html[html.index('<main'):html.index('id="funciones"')]))
        w = leer(RAIZ / "tools" / "windows_check.py")
        self.assertIn('"ja": "Windows 10 / 11"', w)
        self.assertIn('"pt-br": "Windows 10 ou 11"', w)

    def test_portada_ja_usa_los_videos_de_funciones_en_japones(self):
        """ML-500: los vídeos 02, 03 y 05 de /ja/ (con su póster) son los japoneses y existen; la portada inglesa sigue con los suyos."""
        html, ingles = leer(NUEVAS["ja"]), leer(RAIZ / "index.html")
        for n in ("02-replay", "03-opening-hand-mulligans", "05-statistics"):
            for ext in ("mp4", "jpg"):
                self.assertIn(f"/video/funciones/{n}-ja.{ext}", html)
                self.assertTrue((RAIZ / "video" / "funciones" / f"{n}-ja.{ext}").is_file())
            self.assertNotIn(f"/video/funciones/{n}.", html)
            self.assertIn(f"/video/funciones/{n}.mp4", ingles)
            self.assertNotIn(f"{n}-ja", ingles)

    def test_enlaces_a_paginas_solo_en_ingles_van_marcados(self):
        marca = {"ja": "(EN)", "pt": "(EN)"}   # portada V3: los destinos solo en inglés llevan hreflang="en" y «(EN)"
        for c, ruta in NUEVAS.items():
            html = leer(ruta)
            html = html[html.index("<header"):]   # el aviso de la 3.0 (arriba del todo) lleva el texto aprobado del plan de redes, sin la marca
            with self.subTest(c=c):
                for m in re.finditer(r'<a ([^>]*hreflang="en"[^>]*)>(.*?)</a>', html, re.S):
                    if re.search(r'href="(/|/guia/[^"]*)"', m.group(1)):
                        continue   # el selector de idioma y la guía en inglés llevan su propio rótulo
                    self.assertIn(marca[c], texto(m.group(2)), m.group(0)[:120])
        self.assertIn('href="/pt/coaches/"', leer(NUEVAS["pt"]))
        self.assertNotIn('href="/coaches/"', leer(NUEVAS["pt"]))


class TestGuiasEnlazanASuPortada(unittest.TestCase):
    def test_inicio_y_botones(self):
        for c in ("ja", "pt"):
            html = leer(RAIZ / "guia" / f"guia_manalab_{c}.html")
            with self.subTest(c=c):
                navs = re.findall(r'<nav class="inicio".*?</nav>', html)
                self.assertEqual(len(navs), 2)
                for n in navs:
                    self.assertIn(f'href="/{c}/#descargar"', n)
                    self.assertNotIn('href="/#descargar"', n)
                self.assertIn(f'<nav class="inicio" aria-label="ManaLab"><a href="/{c}/">', navs[0])


class TestPunto5SeparacionBajoLaCaja(unittest.TestCase):
    def test_regla_en_las_cuatro(self):
        for c, ruta in CUATRO.items():
            with self.subTest(c=c):
                self.assertIn("html.movil .hero .actions{margin-top:16px}", leer(ruta))

    def test_logo_de_coaches_pt(self):
        self.assertRegex(leer(RAIZ / "pt" / "coaches" / "index.html"), r'<a class="marca"[^>]* href="/pt/">')  # puede llevar data-compacta (ML-326b)


class TestSitemap(unittest.TestCase):
    def test_dos_urls_nuevas_con_alternates(self):
        sm = leer(RAIZ / "sitemap.xml")
        self.assertEqual(sm.count("<url>"), 62 + 4 * len(construir_repeticion.leer_ejemplos(RAIZ)))   # 2 guías de historial ES y PT + 4 de repetición y 4 por cada partida de ejemplo (ML-553) + 4 guías de consejos (ML-556) + 4 de /obs/ (MON-43) + + 4 páginas Learn (ML-324) + /player-log/ y /es/player-log/ (ML-343, ML-344) + 4 del blog Learn (ML-345) + 2 de la guía de drafts (/mtg-arena-draft-tracker/ y su /ja/) + 4 de SEO T3 (/mtg-arena-match-history/, /ja/mtg-arena-match-history/, /mtgo-match-history/, /ja/safety/)
        for c in ("ja", "pt"):
            bloque = re.search(r"<url>\s*<loc>https://manalab.es/%s/</loc>.*?</url>" % c, sm, re.S).group(0)
            self.assertEqual(sorted(re.findall(r'hreflang="([^"]*)"', bloque)), sorted(["en", "es", "pt-BR", "ja", "fr", "de", "it", "ko", "zh-Hans", "x-default"]))


if __name__ == "__main__":
    unittest.main()
