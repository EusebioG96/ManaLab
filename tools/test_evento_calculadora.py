#!/usr/bin/env python3
"""El evento «calculadora-usada-en» de la calculadora de /mtg-win-rate-sample-size/.

Se cuenta una vez por visita, solo cuando alguien cambia un número, nunca lleva los números, respeta /no-contar/ y no suma en los clics de
descargar. Usa Playwright con un count.js falso (el de test_origen_eventos). Se salta si Playwright o Chromium no están.

Uso:  python3 tools/test_evento_calculadora.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metricas_semanales  # noqa: E402
from test_origen_eventos import CONTADOR_FALSO, RAIZ, Servidor, sync_playwright  # noqa: E402

RUTA = "mtg-win-rate-sample-size/index.html"
EVENTO = "calculadora-usada-en"
UN_EVENTO = [{"path": EVENTO, "title": EVENTO}]


@unittest.skipIf(sync_playwright is None, "hace falta playwright")
class TestEventoCalculadora(unittest.TestCase):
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

    def abrir(self, contador: str = CONTADOR_FALSO, previo: str = ""):
        contexto = self.nav.new_context(viewport={"width": 1040, "height": 800})
        self.addCleanup(contexto.close)
        if previo:
            contexto.add_init_script(previo)
        pagina = contexto.new_page()
        errores = []
        pagina.on("pageerror", lambda e: errores.append(str(e)))
        self.addCleanup(lambda: self.assertEqual(errores, []))

        def red(r):
            if "gc.zgo.at/count.js" in r.request.url:
                return r.fulfill(status=200, content_type="application/javascript", body=contador)
            return r.continue_() if r.request.url.startswith(self.web.url) else r.abort()

        pagina.route("**/*", red)
        pagina.goto(f"{self.web.url}/{RUTA}", wait_until="load")
        return pagina

    def eventos(self, pagina) -> list:
        return pagina.evaluate("window.__eventos || []")

    def test_abrir_la_pagina_o_pinchar_en_una_casilla_no_cuenta(self):
        pagina = self.abrir()
        pagina.click("#wc-wins")
        pagina.focus("#wc-losses")
        self.assertEqual(self.eventos(pagina), [])

    def test_cambiar_un_numero_cuenta_una_vez_y_sin_los_numeros(self):
        for casilla in ("#wc-wins", "#wc-losses"):
            with self.subTest(casilla=casilla):
                pagina = self.abrir()
                pagina.fill(casilla, "4321")
                self.assertEqual(self.eventos(pagina), UN_EVENTO)
                pagina.fill("#wc-wins", "7")
                pagina.fill("#wc-losses", "9")
                self.assertEqual(self.eventos(pagina), UN_EVENTO)

    def test_al_recargar_en_la_misma_visita_no_vuelve_a_contar(self):
        pagina = self.abrir()
        pagina.fill("#wc-wins", "15")
        self.assertEqual(self.eventos(pagina), UN_EVENTO)
        pagina.reload(wait_until="load")
        pagina.fill("#wc-wins", "16")
        self.assertEqual(self.eventos(pagina), [])

    def test_sin_almacenamiento_sigue_contando_una_sola_vez(self):
        pagina = self.abrir(previo="Object.defineProperty(window,'sessionStorage',{get(){throw new Error('no')}})")
        pagina.fill("#wc-wins", "15")
        pagina.fill("#wc-wins", "16")
        self.assertEqual(self.eventos(pagina), UN_EVENTO)

    def test_si_el_almacenamiento_no_deja_escribir_tampoco_repite(self):
        pagina = self.abrir(previo="Storage.prototype.setItem=function(){throw new Error('lleno')}")
        pagina.fill("#wc-wins", "15")
        pagina.fill("#wc-wins", "16")
        self.assertEqual(self.eventos(pagina), UN_EVENTO)

    def test_no_contar_se_respeta(self):
        # el contador falso de aquí no mira skipgc: así se prueba la comprobación de la propia calculadora
        contador = "window.__eventos=[];window.goatcounter={count:function(v){window.__eventos.push(v)}};"
        pagina = self.abrir(contador, "localStorage.setItem('skipgc','t')")
        pagina.fill("#wc-wins", "15")
        self.assertEqual(self.eventos(pagina), [])

    def test_si_count_js_aun_no_ha_llegado_cuenta_en_el_siguiente_cambio(self):
        pagina = self.abrir(contador="")
        pagina.fill("#wc-wins", "15")
        pagina.evaluate(CONTADOR_FALSO)
        self.assertEqual(self.eventos(pagina), [])
        pagina.fill("#wc-wins", "16")
        self.assertEqual(self.eventos(pagina), UN_EVENTO)


class TestNoSumaEnLasDescargas(unittest.TestCase):
    def test_no_entra_en_ningun_grupo_de_descarga(self):
        self.assertIn(f'const EVENTO = "{EVENTO}";', (RAIZ / "mtg-win-rate-sample-size" / "calculator.js").read_text(encoding="utf-8"))
        grupos = metricas_semanales.resumir_grupos({EVENTO: 5})
        self.assertEqual({nombre: g["total"] for nombre, g in grupos.items()}, {nombre: 0 for nombre in grupos})


if __name__ == "__main__":
    unittest.main()
