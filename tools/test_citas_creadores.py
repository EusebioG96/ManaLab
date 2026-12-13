#!/usr/bin/env python3
"""MON-16 (opción 7): bloque «Lo que dicen los creadores» en las cuatro portadas. Las citas de prueba viven solo aquí; datos/citas.json real va vacío.

- Vacío o sin citas de su idioma: las portadas salen idénticas a las de main (ni un byte del bloque).
- Validación al construir: sin permiso, foto externa, enlace no https, texto vetado o idioma desconocido hacen fallar con un mensaje claro.
- Con 1 y con 3 citas, en los cuatro idiomas: blockquote + cite, foto con alt, rel="noopener", sin JSON-LD de reseñas.
- En un navegador real (se salta sin Playwright): sin desborde horizontal a 390 y 1280 px.

Uso:  python3 -m pytest tools/test_citas_creadores.py
"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
import construir_citas  # noqa: E402
import construir_web  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # silencio: sin Playwright las pruebas de navegador se saltan
    sync_playwright = None

PORTADAS = {"en": "index.html", "es": "es/index.html", "ja": "ja/index.html", "pt": "pt/index.html"}
FOTO = "img/creadores/prueba.webp"
PERMISO = {"fecha": "2026-12-01", "medio": "DM en X"}


def cita(n: int, **cambios) -> dict:
    """Una cita de prueba completa (cuatro idiomas, foto y permiso); ``cambios`` pisa campos."""
    datos = {
        "texto": {"en": f"Quote {n} in English & more", "es": f"Cita {n} en español", "ja": f"日本語の引用{n}", "pt": f"Citação {n} em português"},
        "autor": f"Autor {n} <b>", "rol": f"Canal {n}", "enlace": f"https://example.com/autor{n}", "foto": FOTO, "permiso": dict(PERMISO),
    }
    datos.update(cambios)
    return datos


class Base(unittest.TestCase):
    """Copia de la web en un temporal; cada prueba escribe su ``datos/citas.json`` y construye en una carpeta nueva."""

    n = 0  # contador de carpetas de salida

    @classmethod
    def setUpClass(cls):
        cls.base = Path(tempfile.mkdtemp(prefix="mon16-"))
        cls.copia = cls.base / "web"
        shutil.copytree(RAIZ, cls.copia, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
        (cls.copia / "img" / "creadores").mkdir(parents=True, exist_ok=True)
        (cls.copia / FOTO).write_bytes(b"RIFF")  # solo importa que exista

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base, ignore_errors=True)

    def construir(self, citas) -> Path:
        """Escribe ``citas`` (lista, o un texto crudo) en la copia y construye; devuelve la carpeta de salida."""
        crudo = citas if isinstance(citas, str) else json.dumps({"citas": citas}, ensure_ascii=False)
        (self.copia / "datos").mkdir(exist_ok=True)
        (self.copia / "datos" / "citas.json").write_text(crudo, encoding="utf-8")
        Base.n += 1
        salida = self.base / f"salida{Base.n}"
        construir_web.construir(self.copia, salida)
        return salida


class TestVacio(Base):
    def test_el_archivo_real_va_vacio(self):
        self.assertEqual(json.loads((RAIZ / "datos" / "citas.json").read_text(encoding="utf-8")), {"citas": []})

    def test_vacio_deja_las_portadas_identicas_a_las_de_main(self):
        salida = self.construir([])
        for ruta in PORTADAS.values():
            self.assertEqual((salida / ruta).read_bytes(), (RAIZ / ruta).read_bytes(), f"{ruta} difiere de main")

    def test_sin_archivo_tambien_es_identico(self):
        (self.copia / "datos" / "citas.json").unlink(missing_ok=True)
        salida = self.base / "sin_archivo"
        construir_web.construir(self.copia, salida)
        for ruta in PORTADAS.values():
            self.assertEqual((salida / ruta).read_bytes(), (RAIZ / ruta).read_bytes())

    def test_ninguna_portada_deja_la_marca_ni_rastro(self):
        for ruta in PORTADAS.values():
            html = (RAIZ / ruta).read_text(encoding="utf-8")
            for rastro in ("CITAS_CREADORES", "id=\"creadores\"", "cita-creador", "citas-creadores"):
                self.assertNotIn(rastro, html)


class TestValidacion(Base):
    def falla(self, citas, fragmento: str):
        with self.assertRaises(ValueError) as contexto:
            self.construir(citas)
        self.assertIn(fragmento, str(contexto.exception))

    def test_cita_sin_permiso_hace_fallar(self):
        datos = cita(1)
        del datos["permiso"]
        self.falla([datos], "permiso")

    def test_permiso_con_fecha_falsa_o_sin_medio_hace_fallar(self):
        self.falla([cita(1, permiso={"fecha": "2026-13-45", "medio": "DM"})], "fecha")
        self.falla([cita(1, permiso={"fecha": "2026-12-01"})], "medio")

    def test_foto_externa_hace_fallar(self):
        for foto in ("https://example.com/f.jpg", "//example.com/f.jpg", "data:image/png;base64,AA", "/etc/passwd", "img/../../x.png"):
            self.falla([cita(1, foto=foto)], "foto")

    def test_foto_inexistente_o_fuera_de_img_hace_fallar(self):
        self.falla([cita(1, foto="img/creadores/no_existe.webp")], "no existe")
        self.falla([cita(1, foto="video/x.webp")], "img/")

    def test_enlace_no_https_hace_fallar(self):
        self.falla([cita(1, enlace="http://example.com")], "enlace")
        self.falla([cita(1, enlace="javascript:alert(1)")], "enlace")

    def test_idioma_desconocido_o_texto_vacio_o_vetado_hace_fallar(self):
        self.falla([cita(1, texto={"fr": "bonjour"})], "idioma desconocido")
        self.falla([cita(1, texto={"en": "  "})], "texto.en")
        self.falla([cita(1, texto={"en": "Great, no ads at all"})], "vetada")
        self.falla([cita(1, autor="Canal supported by Metafy")], "vetada")

    def test_json_roto_hace_fallar(self):
        self.falla("{no es json", "no se puede leer")


class TestConCitas(Base):
    def test_con_una_y_con_tres_citas_se_pinta_en_los_cuatro_idiomas(self):
        for cuantas in (1, 3):
            salida = self.construir([cita(n) for n in range(1, cuantas + 1)])
            for idioma, ruta in PORTADAS.items():
                html = (salida / ruta).read_text(encoding="utf-8")
                self.assertEqual(html.count("<blockquote>"), cuantas, f"{idioma} con {cuantas}")
                self.assertEqual(html.count("<cite>"), cuantas)
                self.assertIn(construir_citas.TITULOS[idioma], html)
                self.assertLess(html.index('id="creadores"'), html.index('id="final"'))
                self.assertNotIn("CITAS_CREADORES", html)

    def test_el_texto_sale_en_su_idioma_y_se_escapa(self):
        salida = self.construir([cita(1)])
        self.assertIn("Quote 1 in English &amp; more", (salida / "index.html").read_text(encoding="utf-8"))
        self.assertIn("Cita 1 en español", (salida / "es/index.html").read_text(encoding="utf-8"))
        self.assertIn("日本語の引用1", (salida / "ja/index.html").read_text(encoding="utf-8"))
        self.assertIn("Citação 1 em português", (salida / "pt/index.html").read_text(encoding="utf-8"))
        self.assertIn("Autor 1 &lt;b&gt;", (salida / "index.html").read_text(encoding="utf-8"))
        self.assertNotIn("Autor 1 <b>", (salida / "index.html").read_text(encoding="utf-8"))

    def test_texto_que_falta_en_un_idioma_esa_portada_no_muestra_la_cita(self):
        sin_ja = cita(2)
        del sin_ja["texto"]["ja"]
        salida = self.construir([cita(1), sin_ja, cita(3)])
        self.assertEqual((salida / "ja/index.html").read_text(encoding="utf-8").count("<blockquote>"), 2)
        self.assertNotIn("Canal 2", (salida / "ja/index.html").read_text(encoding="utf-8"))
        self.assertEqual((salida / "es/index.html").read_text(encoding="utf-8").count("<blockquote>"), 3)

    def test_si_una_portada_se_queda_sin_citas_es_identica_a_main(self):
        solo_en = cita(1, texto={"en": "Only English"})
        salida = self.construir([solo_en])
        self.assertIn("Only English", (salida / "index.html").read_text(encoding="utf-8"))
        for ruta in ("es/index.html", "ja/index.html", "pt/index.html"):
            self.assertEqual((salida / ruta).read_bytes(), (RAIZ / ruta).read_bytes())

    def test_foto_con_alt_con_el_nombre_y_enlace_con_noopener(self):
        html = (self.construir([cita(1), cita(2, foto="")]) / "es/index.html").read_text(encoding="utf-8")
        bloque = html[html.index('id="creadores"'):html.index('id="final"')]
        self.assertEqual(len(re.findall(r"<img ", bloque)), 1)
        self.assertIn(f'<img src="/{FOTO}" alt="Autor 1 &lt;b&gt;"', bloque)
        enlaces = re.findall(r"<a [^>]*>", bloque)
        self.assertEqual(len(enlaces), 2)
        for enlace in enlaces:
            self.assertIn('rel="noopener"', enlace)
            self.assertIn('href="https://example.com/', enlace)
            self.assertNotIn("nofollow", enlace)

    def test_sin_estrellas_ni_json_ld_de_resenas(self):
        antes = {r: (RAIZ / r).read_text(encoding="utf-8") for r in PORTADAS.values()}
        salida = self.construir([cita(1), cita(2), cita(3)])
        for ruta, original in antes.items():
            html = (salida / ruta).read_text(encoding="utf-8")
            self.assertEqual(html.count("application/ld+json"), original.count("application/ld+json"))
            for rastro in ('"Review"', "AggregateRating", "reviewRating", "itemReviewed", "★", "⭐"):
                self.assertNotIn(rastro, html)
                self.assertNotIn(rastro, original)


@unittest.skipIf(sync_playwright is None, "hace falta playwright")
class TestNavegador(Base):
    def test_sin_desborde_a_390_y_1280_con_tres_citas_largas(self):
        from test_huecos_mdn_navegador import Servidor
        largo = {i: "Una cita bastante larga que ocupa varias líneas en la tarjeta, con una_palabra_muy_larga_sin_espacios_" * 2 for i in ("en", "es", "pt")}
        largo["ja"] = "とても長い日本語の引用文がカードの中で何行にもわたって続きます。" * 3
        salida = self.construir([cita(n, texto=dict(largo), autor="Nombre Apellido Muy Largo " * 2) for n in (1, 2, 3)])
        shutil.copytree(self.copia / "fuentes", salida / "fuentes", dirs_exist_ok=True)
        shutil.copytree(self.copia / "img", salida / "img", dirs_exist_ok=True)
        servidor = Servidor(salida)
        try:
            with sync_playwright() as p:
                navegador = p.chromium.launch()
                for ancho in (390, 1280):
                    pagina = navegador.new_page(viewport={"width": ancho, "height": 900})
                    for ruta in PORTADAS.values():
                        pagina.goto(f"{servidor.url}/{ruta}")
                        medidas = pagina.evaluate("""() => ({ pagina: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                            tarjetas: [...document.querySelectorAll('.cita-creador')].filter(t => t.scrollWidth > t.clientWidth + 1).length,
                            n: document.querySelectorAll('.cita-creador').length })""")
                        self.assertEqual(medidas["n"], 3, f"{ruta} {ancho}")
                        self.assertLessEqual(medidas["pagina"], 0, f"{ruta} desborda a {ancho}")
                        self.assertEqual(medidas["tarjetas"], 0, f"{ruta}: tarjeta desbordada a {ancho}")
                navegador.close()
        finally:
            servidor.cerrar()


if __name__ == "__main__":
    unittest.main()
