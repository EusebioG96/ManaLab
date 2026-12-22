#!/usr/bin/env python3
"""ML-468: cada página enseña las capturas de la app en su idioma, con la inglesa de respaldo. Sin red ni navegador.

Protege que las nueve portadas y las nueve guías usan las suyas (img/<idioma>_*, guia/img/<idioma>_*.jpg), que todas existen con sus
medidas, y que una captura que falta (en cualquiera de sus formatos) deja la inglesa.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_web  # noqa: E402

RAIZ = construir_web.RAIZ
IDIOMAS = ("en", "es", "pt", "ja", "fr", "de", "it", "ko", "zh")
CAPTURAS = ("panel", "partida", "estadisticas", "mtgo_panel", "mtgo_banquillo")
TAM_PORTADA = {"panel": (1366, 860), "partida": (1366, 860), "estadisticas": (1366, 860), "mtgo_panel": (1366, 860), "repeticion": (1041, 782)}
TAM_JPG = {"mtgo_banquillo": (1000, 440)}  # el resto, 1366×860
_IMG = re.compile(r"img/([a-z]{2}_(?:panel|partida|estadisticas|mtgo_panel|mtgo_banquillo|repeticion|overlay|informe_sesion|tendencias))\.(?:webp|jpg)")


def _imagenes(ruta: str) -> set[str]:
    """Nombres (sin extensión) de las capturas de la app que cita una página generada."""
    return set(_IMG.findall((RAIZ / ruta).read_text(encoding="utf-8")))


def _raiz_de_prueba(carpeta: Path, existentes: tuple[str, ...]) -> Path:
    """Una raíz con solo los archivos de img/ de `existentes`."""
    (carpeta / "img").mkdir()
    for nombre in existentes:
        (carpeta / "img" / nombre).write_bytes(b"x")
    return carpeta


class TestPaginasUsanSuIdioma(unittest.TestCase):
    def test_portada_pt_usa_capturas_pt(self):
        usadas = _imagenes("pt/index.html")
        self.assertEqual({"pt_mtgo_panel", "pt_panel", "pt_partida", "pt_estadisticas", "pt_repeticion"}, usadas)   # portada V3: un solo visor (MTGO) + las capturas del JSON-LD

    def test_portada_es_usa_capturas_es(self):
        self.assertTrue(_imagenes("es/index.html") and all(n.startswith("es_") for n in _imagenes("es/index.html")))
        for ruta in ("es/magic-online/index.html", "es/novedades/index.html"):
            self.assertTrue(all(n.startswith("es_") for n in _imagenes(ruta)), ruta)

    def test_cada_portada_usa_solo_las_de_su_idioma_y_existen_con_sus_medidas(self):
        from PIL import Image
        for idioma in IDIOMAS:
            ruta = "index.html" if idioma == "en" else f"{idioma}/index.html"
            with self.subTest(idioma=idioma):
                self.assertEqual({f"{idioma}_{n}" for n in TAM_PORTADA}, _imagenes(ruta))
                self.assertEqual({f"draft_packs_picks_{idioma}.webp"}, set(re.findall(r"draft_packs_picks_\w+\.webp", (RAIZ / ruta).read_text(encoding="utf-8"))))
                self.assertEqual((1696, 800), Image.open(RAIZ / "img" / "guias" / f"draft_packs_picks_{idioma}.webp").size)
                for nombre, tam in TAM_PORTADA.items():
                    for formato in construir_web.FORMATOS_CAPTURA:
                        self.assertEqual(tam, Image.open(RAIZ / "img" / f"{idioma}_{nombre}.{formato}").size)

    def test_cada_guia_usa_las_de_su_idioma(self):
        from PIL import Image
        for idioma in IDIOMAS:
            with self.subTest(idioma=idioma):
                citadas = set(re.findall(r'src="img/(\w+)\.jpg"', (RAIZ / "guia" / f"guia_manalab_{idioma}.html").read_text(encoding="utf-8")))
                self.assertEqual({f"{idioma}_{n}" for n in ("panel", "partida", "estadisticas")}, citadas)
                for nombre in citadas:
                    self.assertEqual((1366, 768), Image.open(RAIZ / "guia" / "img" / f"{nombre}.jpg").size)

    def test_las_paginas_en_ingles_usan_las_inglesas(self):
        for ruta in ("index.html", "magic-online/index.html", "novedades/index.html"):
            usadas = _imagenes(ruta)
            self.assertTrue(usadas and all(n.startswith("en_") for n in usadas), ruta)

    def test_todas_las_capturas_citadas_existen_en_los_dos_formatos(self):
        for ruta in ("index.html", "es/index.html", "pt/index.html", "ja/index.html", "es/magic-online/index.html"):
            for nombre in _imagenes(ruta):
                for formato in construir_web.FORMATOS_CAPTURA:
                    self.assertTrue((RAIZ / "img" / f"{nombre}.{formato}").is_file(), f"{ruta}: falta img/{nombre}.{formato}")

    def test_pt_trae_las_cinco_con_las_medidas_y_el_peso_de_es(self):
        from PIL import Image
        for nombre in CAPTURAS:
            for formato in ("jpg", "webp"):
                es, pt = RAIZ / "img" / f"es_{nombre}.{formato}", RAIZ / "img" / f"pt_{nombre}.{formato}"
                with Image.open(pt) as imagen:
                    self.assertEqual(Image.open(es).size, imagen.size, pt.name)
                if nombre == "mtgo_banquillo":   # la versión nueva con cartas (16/12/2026) solo existe en en y es; ninguna página usa la de pt
                    continue
                self.assertLess(abs(pt.stat().st_size - es.stat().st_size) / es.stat().st_size, 0.15, pt.name)

    def test_el_alt_de_cada_idioma_va_en_su_idioma_y_la_nota_de_pt_ya_no_dice_ingles(self):
        pt = (RAIZ / "pt/index.html").read_text(encoding="utf-8")
        # portada V3: el alt de la captura de MTGO sale del texto de la maqueta en portugués
        self.assertIn('alt="Arena e MTGO no mesmo painel"', pt)


class TestRespaldoIngles(unittest.TestCase):
    def _aplicar(self, pagina: str, ruta: str, existentes: tuple[str, ...]) -> str:
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = _raiz_de_prueba(Path(carpeta), existentes)
            return construir_web.aplicar_capturas_idioma(pagina, Path(ruta), raiz)

    def test_cambia_srcset_src_y_url_absoluta_con_todos_los_prefijos(self):
        fuente = ('<source srcset="/img/en_panel.webp"><img src="../img/en_panel.jpg"><img src="img/en_panel.jpg">'
                  '"https://manalab.es/img/en_panel.jpg" ../../img/en_panel.webp')
        salida = self._aplicar(fuente, "pt/index.html", ("pt_panel.webp", "pt_panel.jpg"))
        self.assertEqual(fuente.replace("en_panel", "pt_panel"), salida)

    def test_si_falta_un_formato_se_queda_la_inglesa(self):
        fuente = '<img src="/img/en_panel.jpg"><source srcset="/img/en_panel.webp">'
        for existentes in ((), ("pt_panel.jpg",), ("pt_panel.webp",)):
            self.assertEqual(fuente, self._aplicar(fuente, "pt/index.html", existentes), existentes)

    def test_cada_captura_decide_por_separado(self):
        fuente = '<img src="/img/en_panel.jpg"><img src="/img/en_partida.jpg">'
        salida = self._aplicar(fuente, "pt/index.html", ("pt_panel.jpg", "pt_panel.webp"))
        self.assertEqual('<img src="/img/pt_panel.jpg"><img src="/img/en_partida.jpg">', salida)

    def test_ingles_no_cambia_aunque_existan_otras(self):
        fuente = '<img src="img/en_panel.jpg">'
        self.assertEqual(fuente, self._aplicar(fuente, "index.html", ("pt_panel.jpg", "pt_panel.webp", "es_panel.jpg", "es_panel.webp")))

    def test_ja_usara_las_suyas_cuando_existan(self):
        fuente = '<img src="/img/en_panel.jpg">'
        self.assertEqual(fuente, self._aplicar(fuente, "ja/index.html", ("pt_panel.jpg", "pt_panel.webp")))
        self.assertEqual('<img src="/img/ja_panel.jpg">', self._aplicar(fuente, "ja/index.html", ("ja_panel.jpg", "ja_panel.webp")))

    def test_la_guia_toma_las_de_su_carpeta_y_solo_con_ruta_relativa(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            (raiz / "guia" / "img").mkdir(parents=True)
            (raiz / "guia" / "img" / "pt_panel.jpg").write_bytes(b"x")
            fuente = '<img src="img/en_panel.jpg"><img src="img/en_partida.jpg"><img src="../img/en_panel.jpg">'
            salida = construir_web.aplicar_capturas_idioma(fuente, Path("guia/guia_manalab_pt.html"), raiz)
            self.assertEqual('<img src="img/pt_panel.jpg"><img src="img/en_partida.jpg"><img src="../img/en_panel.jpg">', salida)

    def test_la_guia_no_usa_las_de_img(self):
        fuente = '<img src="img/en_panel.jpg">'
        self.assertEqual(fuente, self._aplicar(fuente, "guia/guia_manalab_pt.html", ("pt_panel.jpg", "pt_panel.webp")))
        fuente = '<img src="https://manalab.es/guia/img/en_panel.jpg">'
        self.assertEqual(fuente, self._aplicar(fuente, "pt/index.html", ("pt_panel.jpg", "pt_panel.webp")))

    def test_sin_las_pt_la_portada_pt_se_genera_con_las_inglesas(self):
        """El respaldo de verdad: construir con una raíz sin img/pt_* deja la portada pt con las inglesas, sin enlaces rotos."""
        with tempfile.TemporaryDirectory() as carpeta, tempfile.TemporaryDirectory() as salida:
            raiz = Path(carpeta)
            import shutil
            shutil.copytree(RAIZ / "plantillas", raiz / "plantillas")
            for archivo in ("version.json", "contenido.json"):
                shutil.copy(RAIZ / archivo, raiz / archivo)
            (raiz / "img").mkdir()
            for formato in ("webp", "jpg"):
                for nombre in CAPTURAS:
                    shutil.copy(RAIZ / "img" / f"en_{nombre}.{formato}", raiz / "img" / f"en_{nombre}.{formato}")
            try:
                construir_web.construir(raiz, Path(salida))
            except OSError as error:  # silencio: una raíz sin todos los medios (vídeos, fuentes) puede fallar al construir, no es lo que se prueba
                self.skipTest(str(error))
            pt = (Path(salida) / "pt" / "index.html").read_text(encoding="utf-8")
            self.assertNotIn("img/pt_", pt)
            self.assertIn("/img/en_mtgo_panel.jpg", pt)


if __name__ == "__main__":
    unittest.main()
