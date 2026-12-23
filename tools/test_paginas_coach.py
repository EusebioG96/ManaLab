#!/usr/bin/env python3
"""Páginas para los alumnos de cada coach, /c/<id>/ (ML-555).

Estáticas: están las tres con su idioma y sus textos, no se indexan, no salen en el sitemap, no las enlaza nadie y miden la visita. Con navegador
(Playwright; se saltan sin él): sin desborde a 390, 1366 y 1920 px, el botón manda ``descarga-coach-<id>`` con el origen que añade origen.js y en
el teléfono sale el bloque «Enviarme el enlace» con sus eventos. El ZIP se intercepta: no se pide a GitHub.

Uso:  python3 tools/test_paginas_coach.py
"""
import html as html_lib
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_coaches  # noqa: E402
import construir_web  # noqa: E402
from navegador_comun import esperar_pagina_estable  # noqa: E402
from test_enlaces_internos import entrantes  # noqa: E402
from test_origen_eventos import CONTADOR_FALSO  # noqa: E402
from test_pagina_learn_navegador import Servidor  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # silencio: sin Playwright las pruebas de navegador se saltan
    sync_playwright = None

RAIZ = construir_web.RAIZ
ANCHOS = ((390, 844, True), (1366, 768, False), (1920, 1080, False))  # ancho, alto, teléfono
# Elementos que se salen por la derecha. Se miden uno a uno porque la hoja de estilos recorta el desborde y scrollWidth no lo ve.
FUERA_DE_PANTALLA = """(ancho) => [...document.querySelectorAll('body *')]
  .filter((e) => e.getBoundingClientRect().right > ancho + 1).map((e) => e.tagName + '.' + e.className)"""
ESPERADO = {  # id: (lang, título, frase, los tres pasos), los textos del encargo
    "tcgacademy": ("es", "Antes de tu primera clase en TCG Academy", "Manda a tu coach cinco partidas y la primera clase tratará de cómo juegas tú.", (
        "Instala ManaLab en tu PC. Es gratis y no pide cuenta.",
        "Juega cinco partidas en MTG Arena o Magic Online. ManaLab las guarda solo. En Arena, activa antes el registro detallado.",
        "Abre cada partida, pulsa ⋯ y «Exportar partida». Manda a tu coach los archivos .manalab.")),
    "aggroacademy": ("en", "Before your first session with Aggro Academy", "Send your coach five games, and your first session will be about how you play.", (
        "Install ManaLab on your PC. It's free and needs no account.",
        "Play five games on MTG Arena or Magic Online. ManaLab saves them on its own. In Arena, turn on Detailed Logs first.",
        'Open each game, press ⋯ and "Export game". Send the .manalab files to your coach.')),
    "palhares": ("pt-BR", "Antes da sua primeira aula na Palhares Academy", "Mande cinco partidas para o seu coach, e a primeira aula vai ser sobre como você joga.", (
        "Instale o ManaLab no seu PC. É grátis e não pede conta.",
        "Jogue cinco partidas no MTG Arena ou no Magic Online. O ManaLab salva tudo sozinho. No Arena, ative antes os registros detalhados.",
        'Abra cada partida, clique em ⋯ e em "Exportar partida". Envie os arquivos .manalab para o seu coach.')),
}


def leer(ident: str) -> str:
    """El .html publicado de un coach."""
    return (RAIZ / construir_coaches.ruta_de(ident)).read_text(encoding="utf-8")


def texto_plano(fragmento: str) -> str:
    """El texto que se lee, sin etiquetas."""
    return html_lib.unescape(re.sub(r"<[^>]+>", "", fragmento)).strip()


class PaginasEstaticas(unittest.TestCase):
    def test_cada_pagina_lleva_sus_textos_en_su_idioma(self):
        for ident, (lang, titulo, frase, pasos) in ESPERADO.items():
            with self.subTest(coach=ident):
                pagina = leer(ident)
                self.assertIn(f'<html lang="{lang}">', pagina)
                self.assertEqual([titulo], [texto_plano(t) for t in re.findall(r"<h1>(.*?)</h1>", pagina)])
                self.assertIn(f'<p class="sub">{frase}</p>', pagina)
                lista = pagina[pagina.index('<ol class="pasos-reg"'):pagina.index("</ol>")]
                self.assertEqual(list(pasos), [texto_plano(p) for p in re.findall(r"<li><div>\s*<p>(.*?)</p>", lista)])
                self.assertNotIn("{{", pagina)

    def test_no_se_indexan_ni_estan_en_el_sitemap_ni_las_enlaza_nadie(self):
        sitemap, enlazadas = (RAIZ / "sitemap.xml").read_text(encoding="utf-8"), entrantes(RAIZ)
        for ident in construir_coaches.COACHES:
            with self.subTest(coach=ident):
                self.assertIn('<meta name="robots" content="noindex"/>', leer(ident))
                self.assertNotIn(f"/c/{ident}/", sitemap)
                self.assertNotIn(f"/c/{ident}/", enlazadas)

    def test_miden_la_visita(self):
        for ident in construir_coaches.COACHES:
            with self.subTest(coach=ident):
                self.assertEqual(leer(ident).count('data-goatcounter="https://manalab.goatcounter.com/count"'), 1)

    def test_un_id_que_romperia_el_evento_no_se_genera(self):
        construir_coaches.COACHES["mal-id"] = {"nombre": "X", "idioma": "es"}
        self.addCleanup(construir_coaches.COACHES.pop, "mal-id")
        with self.assertRaises(ValueError):
            construir_coaches.generar(RAIZ)


@unittest.skipIf(sync_playwright is None, "hace falta playwright")
class EnElNavegador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        try:
            cls.nav = cls.pw.chromium.launch()
        except Exception as error:  # noqa: BLE001  silencio: sin Chromium instalado la prueba se salta
            cls.pw.stop()
            raise unittest.SkipTest(f"sin Chromium: {error}")
        cls.web = Servidor(RAIZ)

    @classmethod
    def tearDownClass(cls):
        cls.web.cerrar()
        cls.nav.close()
        cls.pw.stop()

    def abrir(self, ruta: str, ancho: int = 1366, alto: int = 768, movil: bool = False):
        for anterior in self.nav.contexts:   # una página abierta a la vez
            anterior.close()
        pagina = self.nav.new_context(viewport={"width": ancho, "height": alto}, is_mobile=movil, has_touch=movil).new_page()
        pagina.route("**/*", self.ruta_red)
        pagina.goto(f"{self.web.url}/{ruta}", wait_until="load")
        esperar_pagina_estable(pagina)
        return pagina

    def ruta_red(self, r):
        """GoatCounter es el contador falso y el ZIP una descarga de mentira; todo lo demás de fuera se aborta."""
        url = r.request.url
        if "gc.zgo.at/count.js" in url:
            return r.fulfill(status=200, content_type="application/javascript", body=CONTADOR_FALSO)
        if url.endswith("-portable.zip"):
            return r.fulfill(status=200, headers={"Content-Disposition": "attachment; filename=manalab.zip"}, body="zip")
        return r.continue_() if url.startswith(self.web.url) else r.abort()

    def test_sin_desborde_y_con_su_descarga_en_los_tres_anchos(self):
        for ident in construir_coaches.COACHES:
            for ancho, alto, movil in ANCHOS:
                with self.subTest(coach=ident, ancho=ancho):
                    pagina = self.abrir(f"c/{ident}/", ancho, alto, movil)
                    self.assertEqual(pagina.evaluate(FUERA_DE_PANTALLA, ancho), [])
                    self.assertEqual(pagina.locator("#enlace-descarga").is_visible(), not movil)
                    self.assertEqual(pagina.locator(".movil-caja [data-compartir]").count(), 1 if movil else 0)

    def test_el_boton_manda_su_evento_con_el_origen(self):
        for ident in construir_coaches.COACHES:
            for consulta, origen in (("", "ref-directo"), ("?utm_campaign=clase", "utm-clase")):
                with self.subTest(coach=ident, origen=origen):
                    pagina = self.abrir(f"c/{ident}/{consulta}")
                    pagina.click("#enlace-descarga")
                    nombre = f"descarga-coach-{ident}-{origen}"
                    self.assertEqual(pagina.evaluate("window.__eventos"), [{"path": nombre, "title": nombre}])
                    self.assertTrue(pagina.locator(".aviso-descarga").is_visible())   # ML-503: el aviso con los pasos, como en el resto de la web

    def test_en_el_telefono_compartir_y_zip_mandan_los_suyos(self):
        for ident in construir_coaches.COACHES:
            with self.subTest(coach=ident):
                pagina = self.abrir(f"c/{ident}/", 390, 844, True)
                self.assertEqual(pagina.locator("[data-compartir]").get_attribute("data-url"), f"https://manalab.es/c/{ident}/")
                pagina.click("[data-compartir]")
                pagina.click(".movil-zip a")
                self.assertEqual([e["path"] for e in pagina.evaluate("window.__eventos")],
                                 [f"compartir-movil-coach-{ident}-ref-directo", f"descarga-movil-coach-{ident}-ref-directo"])


if __name__ == "__main__":
    unittest.main()
