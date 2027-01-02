#!/usr/bin/env python3
"""ML-153, tanda 2A de la auditoría web: portada reordenada y página de novedades. Comprueba sobre los archivos (sin red).

Uso:  python3 tools/test_portada_novedades.py
"""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_repeticion  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PORTADAS = {"en": RAIZ / "index.html", "es": RAIZ / "es" / "index.html"}
NOVEDADES = {"en": RAIZ / "novedades" / "index.html", "es": RAIZ / "es" / "novedades" / "index.html"}
URL = {"en": "https://manalab.es/novedades/", "es": "https://manalab.es/es/novedades/"}
ORDEN = ["confianza", "motivos", "mtgo", "funciones", "capturas", "como-funciona", "coaches", "empezar", "preguntas", "ia", "final", "contacto"]
FRANJAS = {"confianza", "mtgo", "capturas", "coaches", "preguntas", "final"}   # las demás van sin fondo: nunca dos iguales seguidas
CLIPS = ["03-opening-hand-mulligans", "05-statistics", "02-replay"]


def leer(ruta):
    return Path(ruta).read_text(encoding="utf-8")


def secciones(html):
    """[(clases, id, html de la sección)] de las <section> de <main>."""
    main = html[html.index("<main"):html.index("</main>")]
    main = re.sub(r'<aside class="hueco-mdn.*?</aside>\n', "", main, flags=re.S)   # los huecos de anuncio (ML-325) no son parte de ninguna sección
    cortes = [m.start() for m in re.finditer(r"<section ", main)] + [len(main)]
    salida = []
    for a, b in zip(cortes, cortes[1:]):
        trozo = main[a:b]
        cab = re.match(r'<section class="([^"]*)"(?: id="([^"]*)")?', trozo)
        salida.append((cab.group(1).split(), cab.group(2), trozo))
    return salida


def seccion(html, id_):
    return [t for _, i, t in secciones(html) if i == id_][0]


class TestOrdenDeLaPortada(unittest.TestCase):
    def test_novedades_y_anteriores_ya_no_estan_en_la_portada(self):
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                html = leer(ruta)
                for id_ in ("novedades", "anteriores"):
                    self.assertNotIn(f'id="{id_}"', html)
                    self.assertNotIn(f'href="#{id_}"', html)

class TestCabecera(unittest.TestCase):
    def test_aviso_lleva_a_novedades_sin_descargar(self):
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                aviso = leer(ruta)
                aviso = aviso[aviso.index('class="aviso-version"'):aviso.index("<header")]
                a = re.search(r"<a ([^>]*)>", aviso).group(1)
                self.assertIn('href="https://github.com/EusebioG96/ManaLab/releases/latest"', a)  # desde la 3.1, a las notas de la release
                for prohibido in ("data-a-bloque", "data-descarga", "download", "goatcounter"):
                    self.assertNotIn(prohibido, a)

class TestBotonesDeDescarga(unittest.TestCase):
    def test_descarga_js_convierte_los_botones_en_telefono(self):
        js = leer(RAIZ / "descarga.js")
        self.assertIn('querySelectorAll("a[data-a-bloque]")', js)
        self.assertIn('setAttribute("href", "#descargar")', js)


class TestPaginaDeNovedades(unittest.TestCase):
    def test_hreflang_reciproco_canonical_y_sitemap(self):
        sitemap = leer(RAIZ / "sitemap.xml")
        for idioma, ruta in NOVEDADES.items():
            with self.subTest(idioma=idioma):
                html = leer(ruta)
                self.assertIn(f'<link href="{URL[idioma]}" rel="canonical"/>', html)
                self.assertIn('<link href="https://manalab.es/novedades/" hreflang="en" rel="alternate"/>', html)
                self.assertIn('<link href="https://manalab.es/es/novedades/" hreflang="es" rel="alternate"/>', html)
                self.assertIn('<link href="https://manalab.es/novedades/" hreflang="x-default" rel="alternate"/>', html)
                self.assertNotIn("noindex", html)
                self.assertIn("goatcounter", html)
                self.assertIn("https://manalab.es/img/og-3.0.jpg", html)
                self.assertEqual(html.count("<h1>"), 1)
                self.assertIn(f"<loc>{URL[idioma]}</loc>", sitemap)
        self.assertEqual(sitemap.count("<loc>"), 62 + 4 * len(construir_repeticion.leer_ejemplos(RAIZ)))   # 2 guías de historial ES y PT + 4 de repetición y 4 por cada partida de ejemplo (ML-553) + 4 guías de consejos (ML-556) + 4 de /obs/ (MON-43) + + 4 páginas Learn (ML-324) + /player-log/ y /es/player-log/ (ML-343, ML-344) + 4 del blog Learn (ML-345) + 4 de SEO T3 (/mtg-arena-match-history/, /ja/mtg-arena-match-history/, /mtgo-match-history/, /ja/safety/)

    def test_titulos_descripciones_y_h1(self):
        esperado = {"en": ("What&#x27;s new in ManaLab 3.0 · Release notes", "What&#x27;s new in ManaLab"),
                    "es": ("Novedades de ManaLab 3.0 · Historial de versiones", "Novedades de ManaLab")}
        for idioma, ruta in NOVEDADES.items():
            with self.subTest(idioma=idioma):
                html = leer(ruta)
                self.assertIn(f"<title>{esperado[idioma][0]}</title>", html)
                self.assertIn(f"<h1>{esperado[idioma][1]}</h1>", html)
                self.assertRegex(html, r'<meta content="(What changed in ManaLab 3\.0|Qué cambió en ManaLab 3\.0):[^"]*" name="description"/>')

    def test_contenido_identico_al_de_main_y_boton_arriba(self):
        for idioma, ruta in NOVEDADES.items():
            with self.subTest(idioma=idioma):
                html = leer(ruta)
                self.assertEqual(html.count('class="novedad"'), 6)   # las 2 de Arena y Magic Online + las 4 de la 2.2, también las que siguen en la portada
                self.assertEqual(html.count('class="funcion"'), 13)   # 7 de la 3.0 (test_portada_v3) + 6 de la 2.3
                self.assertIn('class="mtgo-caja"', html)
                self.assertIn('id="novedades"', html)
                self.assertIn('id="anteriores"', html)
                self.assertIn('href="%s"' % ("/#descargar" if idioma == "en" else "/es/#descargar"), html)
                self.assertLess(html.index("#descargar", html.index("<h1>")), html.index('id="novedades"'))
                # ninguna ruta relativa de imagen apunta fuera
                for src in re.findall(r'src="([^"/][^"]*)"', html):
                    if not src.startswith("https://"):   # el script de MDN (ML-325) es de fuera
                        self.assertTrue((ruta.parent / src).resolve().is_file(), src)

    def test_pie_de_las_portadas_enlaza_a_novedades(self):
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                html = leer(ruta)
                pie = html[html.index("<footer>"):]
                self.assertIn('<a href="%s">%s</a>' % ("/novedades/" if idioma == "en" else "/es/novedades/", "What's new" if idioma == "en" else "Novedades"), pie)

    def test_enlaces_internos_de_las_paginas_de_novedades_no_estan_rotos(self):
        for idioma, ruta in NOVEDADES.items():
            html = leer(ruta)
            ids = set(re.findall(r'id="([^"]*)"', html))
            for ancla in re.findall(r'href="#([^"]+)"', html):
                with self.subTest(idioma=idioma, ancla=ancla):
                    self.assertIn(ancla, ids)


if __name__ == "__main__":
    unittest.main()
