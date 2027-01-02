#!/usr/bin/env python3
"""ML-148, tanda 1 de la auditoría web: comprueba sobre los archivos (sin red) los puntos 1 a 9.

El punto 10 (quitar Patreon y Ko-fi) se comprueba en tools/test_enlaces_metafy.py.

Uso:  python3 tools/test_portada_descargas_y_faq.py
"""
import json
import re
import statistics
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_repeticion  # noqa: E402
PORTADAS = {"en": RAIZ / "index.html", "es": RAIZ / "es" / "index.html"}
IDIOMAS_GUIA = ["en", "es", "fr", "de", "it", "pt", "ja", "ko", "zh"]
TEXTO_GUIA = {"en": "Download free", "es": "Descargar gratis", "fr": "Télécharger gratuitement", "de": "Kostenlos herunterladen",
              "it": "Scarica gratis", "pt": "Baixar grátis", "ja": "無料ダウンロード", "ko": "무료 다운로드", "zh": "免费下载"}


def leer(ruta):
    return Path(ruta).read_text(encoding="utf-8")


class Enlaces(HTMLParser):
    """Todos los <a> con sus atributos, su texto y el contenedor (header / hero / nav.inicio / otro) donde están."""

    def __init__(self):
        super().__init__()
        self.enlaces = []
        self._pila = []
        self._a = None

    def handle_starttag(self, tag, attrs):
        a = {k: (v if v is not None else "") for k, v in attrs}
        self._pila.append((tag, a))
        if tag == "a":
            ctx = []
            for t, at in self._pila:
                if t == "header":
                    ctx.append("header")
                if t == "section" and "portada" in at.get("class", "").split():
                    ctx.append("hero")
                if t == "nav" and "inicio" in at.get("class", "").split():
                    ctx.append("nav.inicio")
                if t == "main":
                    ctx.append("main")
            self._a = {"attrs": a, "texto": "", "ctx": ctx}

    def handle_endtag(self, tag):
        if tag == "a" and self._a is not None:
            self._a["texto"] = " ".join(self._a["texto"].split())
            self.enlaces.append(self._a)
            self._a = None
        for i in range(len(self._pila) - 1, -1, -1):
            if self._pila[i][0] == tag:
                del self._pila[i:]
                break

    def handle_data(self, d):
        if self._a is not None:
            self._a["texto"] += d


def enlaces(ruta):
    p = Enlaces()
    p.feed(leer(ruta))
    return p.enlaces


def href_zip(ruta):
    for e in enlaces(ruta):
        if e["attrs"].get("id") == "enlace-descarga":
            return e["attrs"]["href"]
    raise AssertionError("falta #enlace-descarga")


class TestPuntos1y9Descarga(unittest.TestCase):
    def test_botones_de_cabecera_y_hero_descargan_el_zip(self):
        for idioma, ruta in PORTADAS.items():
            zip_ = href_zip(ruta)
            self.assertTrue(zip_.endswith("-portable.zip"))
            botones = [e for e in enlaces(ruta) if "data-descarga" in e["attrs"] and "btn" in e["attrs"].get("class", "").split()]
            self.assertEqual(len(botones), 6, "portada V3: cabecera, hero, funciones, paso de descarga, IA y franja final")
            for lugar, e in zip(("cabecera", "hero", "funciones", "descargar", "ia", "final"), botones):
                with self.subTest(idioma=idioma, lugar=lugar):
                    a = e["attrs"]
                    self.assertEqual(a["href"], zip_)
                    for atributo in ("download", "data-descarga") + (() if lugar in ("descargar", "ia") else ("data-a-bloque",)):
                        self.assertIn(atributo, a)
                    self.assertEqual(a.get("data-goatcounter-click"), f"descarga-portada-{idioma}-{lugar}")
                    self.assertEqual(a.get("data-goatcounter-title"), f"descarga-portada-{idioma}-{lugar}")
                    self.assertIn("noopener", a.get("rel", "").split())

    def test_el_hero_sigue_teniendo_un_solo_boton(self):
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                hero = [e for e in enlaces(ruta) if "hero" in e["ctx"] and "data-descarga" in e["attrs"]]
                self.assertEqual(len(hero), 1)

    def test_descarga_js_baja_a_los_pasos_en_ordenador(self):
        js = leer(RAIZ / "descarga.js")
        self.assertIn("bajarALosPasos", js)
        self.assertIn("400", js)
        self.assertIn('addEventListener("click", bajarALosPasos)', js)


class TestPunto2CajaMovil(unittest.TestCase):
    def test_hueco_entre_sub_y_boton_del_hero(self):
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                html = leer(ruta)
                self.assertEqual(html.count("<div data-movil-aqui></div>"), 1)
                self.assertRegex(html, r'<h1>.*?</h1>\s*<div data-movil-aqui></div>\s*<p class="lead">.*?</p>')

    def test_css_y_js(self):
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                html = leer(ruta)
                self.assertIn("html.movil .hero .actions", html)   # en el teléfono el botón de descarga del hero cede su sitio a la caja del correo
        js = leer(RAIZ / "descarga.js")
        self.assertIn('querySelector("[data-movil-aqui]")', js)
        self.assertIn('classList.add("movil")', js)
        self.assertIn('classList.remove("movil")', js)


class TestPunto3Guias(unittest.TestCase):
    def test_dos_botones_con_el_href_de_su_idioma(self):
        for idioma in IDIOMAS_GUIA:
            with self.subTest(idioma=idioma):
                lista = enlaces(RAIZ / "guia" / f"guia_manalab_{idioma}.html")
                botones = [e for e in lista if "descargar" in e["attrs"].get("class", "").split()]
                self.assertEqual(len(botones), 2)
                for sitio, e in zip(("arriba", "abajo"), botones):
                    self.assertEqual(e["attrs"]["href"], {"es": "/es/#descargar", "ja": "/ja/#descargar", "pt": "/pt/#descargar"}.get(idioma, "/#descargar"))
                    self.assertEqual(e["attrs"].get("data-goatcounter-click"), f"descarga-guia-{idioma}-{sitio}")
                    self.assertEqual(e["attrs"].get("data-goatcounter-title"), f"descarga-guia-{idioma}-{sitio}")
                    self.assertEqual(e["texto"], TEXTO_GUIA[idioma])
                    self.assertIn("nav.inicio", e["ctx"])

    def test_uno_arriba_y_otro_antes_del_footer(self):
        for idioma in IDIOMAS_GUIA:
            with self.subTest(idioma=idioma):
                html = leer(RAIZ / "guia" / f"guia_manalab_{idioma}.html")
                navs = [m.start() for m in re.finditer(r'<nav class="inicio"', html)]
                self.assertEqual(len(navs), 2)
                self.assertLess(navs[0], html.index("<header>"))
                self.assertLess(navs[1], html.index("<footer>"))
                self.assertGreater(navs[1], html.index("</section>", html.rindex('<section id="privacidad"')))
                self.assertRegex(html, r'<nav class="inicio" aria-label="ManaLab"><a class="descargar"[^>]*>[^<]*</a></nav>\s*<footer>')

    def test_inicio_en_espanol_va_a_es(self):
        html = leer(RAIZ / "guia" / "guia_manalab_es.html")
        self.assertIn('<a href="/es/">← Inicio de ManaLab</a>', html)
        for idioma, texto in (("ja", "← ManaLab ホーム"), ("pt", "← Início do ManaLab")):
            self.assertIn(f'<a href="/{idioma}/">{texto}</a>', leer(RAIZ / "guia" / f"guia_manalab_{idioma}.html"))

    def test_el_boton_no_sale_al_imprimir(self):
        for idioma in IDIOMAS_GUIA:
            with self.subTest(idioma=idioma):
                html = leer(RAIZ / "guia" / f"guia_manalab_{idioma}.html")
                imprimir = html.index("@media print")
                self.assertIn("nav.inicio,footer nav{display:none}", html[imprimir:])
                # el estilo del botón (display:flex) va antes que la regla de impresión, que es la que manda
                self.assertLess(html.index("nav.inicio a.descargar"), imprimir)
                self.assertLess(html.index("nav.inicio{margin:0 0 14px;font-size:.9rem;display:flex"), imprimir)


class TestPunto4Logo(unittest.TestCase):
    def test_logo_claro_se_ve_sobre_la_cabecera_oscura(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("falta Pillow")
        im = Image.open(RAIZ / "img" / "logo-claro.png").convert("RGBA")
        self.assertEqual(im.size, (120, 120))
        lum = [0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b, a in im.get_flattened_data() if a > 60] \
            if hasattr(im, "get_flattened_data") else \
            [0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b, a in im.getdata() if a > 60]
        self.assertGreater(len(lum), 500)
        self.assertTrue(150 <= statistics.median(lum) <= 210, statistics.median(lum))

    def test_la_cabecera_usa_el_logo_claro_y_el_original_sigue_intacto(self):
        usadas = 0
        for ruta in RAIZ.rglob("*.html"):
            html = leer(ruta)
            for m in re.finditer(r'<a class="marca"[^>]*><img[^>]*src="([^"]*)"', html):
                usadas += 1
                self.assertTrue(m.group(1).endswith("img/logo-claro.png"), f"{ruta}: {m.group(1)}")
        self.assertEqual(usadas, 45 + 4 * len(construir_repeticion.leer_ejemplos(RAIZ)) + len(list(RAIZ.glob("c/*/index.html"))))   # 2 guías de historial ES y PT + 4 de repetición y 4 por cada partida de ejemplo (ML-553) + las de los coaches (ML-555) + 4 guías de consejos (ML-556) + 4 de /obs/ (MON-43) + /logs/ (envío de logs) + 4 de SEO T3 (3 guías y /ja/safety/) + 4 del blog Learn (ML-345) + /player-log/ y /es/player-log/ (ML-343, ML-344) + 4 páginas Learn (ML-324) + 9 páginas + las dos de novedades (ML-153) + la 404 (ML-154) + las portadas ja y pt (ML-156) + 4 páginas de búsquedas (ML-157)
        self.assertTrue((RAIZ / "img" / "logo.png").exists())


class TestPunto5Titulos(unittest.TestCase):
    def test_titulos(self):
        esperado = {"en": "Free MTG Arena Tracker &amp; Magic Online Stats · ManaLab",
                    "es": "ManaLab: tracker gratis para MTG Arena y Magic Online"}
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                html = leer(ruta)
                t = esperado[idioma]
                self.assertIn(f"<title>{t}</title>", html)
                self.assertIn(f'<meta content="{t}" property="og:title"/>', html)
                self.assertIn(f'<meta content="{t}" name="twitter:title"/>', html)


class TestPunto6Faq(unittest.TestCase):
    NUEVAS = {"en": ["Can I use ManaLab on Mac or Linux?"],
              "es": ["¿Puedo usarlo en Mac o Linux?"]}
    VIEJAS = ["Mac or for Limited", "Does it work on Linux?", "¿Funciona en Mac o en Limitado?", "¿Funciona en Linux?"]

    @staticmethod
    def faq_html(html):
        # cada <details> tiene su pregunta y uno o más <p>; se toma la respuesta completa
        return [(re.sub(r"<[^>]+>", "", q).strip(), " ".join(re.sub(r"<[^>]+>", " ", a).split()).replace(" .", "."))
                for q, a in re.findall(r"<details[^>]*><summary>(.*?)</summary>(.*?)</details>", html, re.S)]

    @staticmethod
    def faq_json(html):
        ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
        return [(q["name"], q["acceptedAnswer"]["text"]) for n in ld["@graph"] if n["@type"] == "FAQPage" for q in n["mainEntity"]]

    def test_preguntas_nuevas_en_html_y_json_ld(self):
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                html = leer(ruta)
                en_html, en_json = self.faq_html(html), self.faq_json(html)
                self.assertEqual(len(en_json), 10 if idioma == "en" else 7)   # seis de la maqueta + pantalla negra; en inglés, tres más (test_llms_y_faq_ia.py)
                for q in self.NUEVAS[idioma]:
                    r_html = [a for n, a in en_html if n == q]
                    r_json = [a for n, a in en_json if n == q]
                    self.assertEqual(len(r_html), 1, q)
                    self.assertEqual(len(r_json), 1, q)
                    self.assertEqual(r_html[0].replace("&#x27;", "'"), r_json[0])
                for v in self.VIEJAS:
                    self.assertNotIn(v, html)

    def test_todas_las_preguntas_del_json_ld_estan_en_el_html_con_el_mismo_texto(self):
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                html = leer(ruta)
                en_html = dict(self.faq_html(html))
                for q, a in self.faq_json(html):
                    self.assertIn(q, en_html)
                    # algunas respuestas del HTML añaden al final un enlace («Más detalles: …») que el JSON-LD no lleva
                    self.assertTrue(en_html[q].replace("&#x27;", "'").startswith(a), q)


class TestPunto7Sitemap(unittest.TestCase):
    def test_sitemap_sin_rutas_de_sorteo(self):
        sitemap = leer(RAIZ / "sitemap.xml")
        self.assertNotIn("/sorteo", sitemap)
        self.assertEqual(sitemap.count("<loc>"), 62 + 4 * len(construir_repeticion.leer_ejemplos(RAIZ)))   # 2 guías de historial ES y PT + 4 de repetición y 4 por cada partida de ejemplo (ML-553) + 4 guías de consejos (ML-556) + 4 de /obs/ (MON-43) + 4 del blog Learn (ML-345) + /player-log/ y /es/player-log/ (ML-343, ML-344) + 4 páginas Learn (ML-324) + 19 + novedades (ML-153) + las portadas ja y pt (ML-156) + 4 páginas de búsquedas (ML-157) + 4 de SEO T3 (/mtg-arena-match-history/, /ja/mtg-arena-match-history/, /mtgo-match-history/, /ja/safety/)

    def test_cada_url_del_sitemap_tiene_su_archivo(self):
        import actualizar_sitemap as u
        for loc in re.findall(r"<loc>([^<]+)</loc>", leer(RAIZ / "sitemap.xml")):
            with self.subTest(loc=loc):
                self.assertTrue((RAIZ / u.archivo_de(loc)).is_file(), u.archivo_de(loc))

    def test_actualizar_sitemap_solo_cambia_los_lastmod(self):
        import actualizar_sitemap as u
        texto = ('<urlset><url>\n    <loc>https://manalab.es/</loc>\n    <lastmod>2000-01-01</lastmod>\n'
                 '    <xhtml:link rel="alternate" hreflang="en" href="https://manalab.es/"/>\n  </url>\n'
                 '  <url>\n    <loc>https://manalab.es/no-existe/</loc>\n    <lastmod>2000-01-01</lastmod>\n  </url></urlset>')
        nuevo, cambios = u.actualizar(texto, RAIZ)
        self.assertEqual(len(cambios), 1)                                   # el archivo que no existe se deja como estaba
        self.assertEqual(cambios[0][0], "https://manalab.es/")
        self.assertRegex(cambios[0][2], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(re.sub(r"<lastmod>[^<]*</lastmod>", "", nuevo), re.sub(r"<lastmod>[^<]*</lastmod>", "", texto))
        self.assertEqual(u.actualizar(nuevo, RAIZ)[1], [])                   # idempotente
        self.assertEqual(u.archivo_de("https://manalab.es/"), "index.html")
        self.assertEqual(u.archivo_de("https://manalab.es/es/magic-online/"), "es/magic-online/index.html")
        self.assertEqual(u.archivo_de("https://manalab.es/guia/guia_manalab_en.html"), "guia/guia_manalab_en.html")


class TestPunto8PrimeroSegundo(unittest.TestCase):
    ARCHIVOS = [RAIZ / "es" / "index.html", RAIZ / "es" / "magic-online" / "index.html"]

    def test_ni_rastro_de_play_draw(self):
        for ruta in self.ARCHIVOS:
            with self.subTest(pagina=str(ruta.relative_to(RAIZ))):
                self.assertEqual(len(re.findall(r"play/draw|play o draw|play y draw", leer(ruta), re.I)), 0)
                self.assertNotIn('<span class="g">Play</span>', leer(ruta))
                self.assertNotIn('<span class="g">Draw</span>', leer(ruta))

    def test_textos_nuevos(self):
        # la portada V3 ya no lleva la tabla de estadísticas de Primero/Segundo (vive en Magic Online y en las guías)
        mo = leer(self.ARCHIVOS[1])
        self.assertIn("<h3>Primero o segundo</h3>", mo)
        self.assertIn("entre ir primero e ir segundo", mo)

    def test_metadescripciones_de_50_a_170_caracteres(self):
        for ruta in self.ARCHIVOS:
            with self.subTest(pagina=str(ruta.relative_to(RAIZ))):
                for d in re.findall(r'<meta content="([^"]*)" (?:name="description"|property="og:description")/>', leer(ruta)):
                    self.assertTrue(50 <= len(d) <= 170, f"{len(d)}: {d}")


if __name__ == "__main__":
    unittest.main()
