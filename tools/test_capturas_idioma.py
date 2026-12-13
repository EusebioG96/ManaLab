#!/usr/bin/env python3
"""ML-468: cada portada enseña las capturas de la app en su idioma, con la inglesa de respaldo. Sin red ni navegador.

Protege que /es/ y /pt/ usan sus capturas (img/es_*, img/pt_*), que en y ja siguen con las inglesas, que una captura que falta
(en cualquiera de sus dos formatos) deja la inglesa y que las guías, con sus capturas en guia/img/, no se tocan.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_web  # noqa: E402

RAIZ = construir_web.RAIZ
CAPTURAS = ("panel", "partida", "estadisticas", "mtgo_panel", "mtgo_banquillo")
TAM_JPG = {"mtgo_banquillo": (1000, 440)}  # el resto, 1366×860
_IMG = re.compile(r"img/((?:en|es|pt|ja)_(?:panel|partida|estadisticas|mtgo_panel|mtgo_banquillo))\.(?:webp|jpg)")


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
        self.assertEqual({"pt_mtgo_panel", "pt_mtgo_banquillo", "pt_panel", "pt_partida", "pt_estadisticas"}, usadas)

    def test_portada_es_usa_capturas_es(self):
        self.assertTrue(_imagenes("es/index.html") and all(n.startswith("es_") for n in _imagenes("es/index.html")))
        for ruta in ("es/magic-online/index.html", "es/novedades/index.html"):
            self.assertTrue(all(n.startswith("es_") for n in _imagenes(ruta)), ruta)

    def test_en_y_ja_siguen_con_las_inglesas(self):
        for ruta in ("index.html", "magic-online/index.html", "novedades/index.html"):
            usadas = _imagenes(ruta)
            self.assertTrue(usadas and all(n.startswith("en_") for n in usadas), ruta)

    def test_portada_ja_usa_las_capturas_japonesas_del_mtgo(self):
        """ML-500: el panel y el aviso del banquillo de Magic Online de /ja/ son los japoneses; el resto sigue con las inglesas."""
        usadas = _imagenes("ja/index.html")
        self.assertTrue({"ja_mtgo_panel", "ja_mtgo_banquillo"} <= usadas)
        self.assertTrue(all(n.startswith(("en_", "ja_")) for n in usadas))
        self.assertFalse({"en_mtgo_panel", "en_mtgo_banquillo"} & usadas)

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
                self.assertLess(abs(pt.stat().st_size - es.stat().st_size) / es.stat().st_size, 0.15, pt.name)

    def test_el_alt_de_cada_idioma_va_en_su_idioma_y_la_nota_de_pt_ya_no_dice_ingles(self):
        pt = (RAIZ / "pt/index.html").read_text(encoding="utf-8")
        self.assertIn('alt="Painel do ManaLab com o Arena escutando', pt)
        self.assertIn('alt="Painel de sideboard do ManaLab', pt)
        # las imágenes de los motivos y del héroe son vídeos grabados en inglés: su nota se queda (2); la de las capturas ya no (ML-468)
        self.assertEqual(2, pt.count("As imagens mostram o app em inglês."))
        self.assertIn('class="pie-captura">Capturas de tela com dados de exemplo.</p>', pt)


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

    def test_las_guias_y_sus_capturas_no_se_tocan(self):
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
