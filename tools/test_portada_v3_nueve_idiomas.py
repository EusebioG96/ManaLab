#!/usr/bin/env python3
"""Portada V3 en nueve idiomas: comprobaciones sobre la salida generada (estáticas) y en el navegador (Playwright; se salta si no está)."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_portada  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
ORDEN = construir_portada.ORDEN
IDIOMAS = json.loads((RAIZ / "plantillas/portada/idiomas.json").read_text(encoding="utf-8"))
HTML = {c: (RAIZ / construir_portada.ruta_html(c)).read_text(encoding="utf-8") for c in ORDEN}
VERSION = json.loads((RAIZ / "version.json").read_text(encoding="utf-8"))
ZIP = VERSION["descarga"]
ANCLAS = ("descargar", "preguntas", "contacto", "ia", "empezar", "mtgo", "funciones")
PROHIBIDO = ("maqueta", "mockup", "ficticio", "Cifra de ejemplo", "Sample figure", "assets/", "<select id=\"language\"",
             "180 jugadores", "monthly players", "Notes from players")
CON_FORMULARIO = ("en", "es", "pt", "ja")
SIN_APOYO = ()   # 15/12/2026: Eusebio pidió el bloque también en pt y ja
VETADOS = ("sin anuncios", "no ads", "ko-fi", "patreon", "no tracking", "supported by metafy")


def ids(html: str) -> set:
    return set(re.findall(r'\bid="([^"]+)"', html))


class TestPortadasEstaticas(unittest.TestCase):
    def test_nueve_portadas_con_lang_y_canonical_propios(self):
        self.assertEqual(len(ORDEN), 9)
        for c in ORDEN:
            h = HTML[c]
            with self.subTest(c=c):
                self.assertIn(f'<html lang="{IDIOMAS[c]["html"]}">', h)
                self.assertEqual(re.findall(r'<link href="([^"]*)" rel="canonical"/>', h), [f"https://manalab.es{IDIOMAS[c]['ruta']}"])
                self.assertNotIn("noindex", h)

    def test_textos_con_las_mismas_claves_y_sin_claves_ficticias(self):
        claves = [set(json.loads((RAIZ / f"plantillas/portada/textos/{c}.json").read_text(encoding="utf-8"))) for c in ORDEN]
        for c, k in zip(ORDEN, claves):
            with self.subTest(c=c):
                self.assertEqual(k, claves[0])
                self.assertFalse(k & set(construir_portada.CLAVES_FICTICIAS))

    def test_sin_marcas_pendientes_ni_un_h1_de_mas(self):
        for c in ORDEN:
            with self.subTest(c=c):
                self.assertNotIn("{{", HTML[c])
                self.assertEqual(len(re.findall(r"<h1[ >]", HTML[c])), 1)

    def test_hreflang_reciprocos_y_x_default(self):
        esperado = {IDIOMAS[c]["html"]: f"https://manalab.es{IDIOMAS[c]['ruta']}" for c in ORDEN}
        esperado["x-default"] = "https://manalab.es/"
        for c in ORDEN:
            with self.subTest(c=c):
                alt = dict((h, u) for u, h in re.findall(r'<link href="([^"]*)" hreflang="([^"]*)" rel="alternate"/>', HTML[c]))
                self.assertEqual(alt, esperado)

    def test_sitemap_con_las_nueve_portadas_y_sus_alternates(self):
        sitemap = (RAIZ / "sitemap.xml").read_text(encoding="utf-8")
        for c in ORDEN:
            with self.subTest(c=c):
                bloque = re.search(r"<url>\s*<loc>https://manalab\.es" + re.escape(IDIOMAS[c]["ruta"]) + r"</loc>.*?</url>", sitemap, re.S)
                self.assertIsNotNone(bloque)
                self.assertEqual(len(re.findall(r"<xhtml:link", bloque.group(0))), 10)

    def test_sin_cifras_ni_citas_ficticias_ni_etiquetas_de_maqueta(self):
        for c in ORDEN:
            for texto in PROHIBIDO:
                with self.subTest(c=c, texto=texto):
                    self.assertNotIn(texto.lower(), HTML[c].lower())
            self.assertIsNone(re.search(r"(?<!manalab_)(?<!/)\bes\.html|\"index\.html\"|href=\"index\.html", HTML[c]), "enlace local del prototipo")
            for texto in VETADOS:
                with self.subTest(c=c, vetado=texto):
                    self.assertIsNone(re.search(r"(?<![\w])" + re.escape(texto) + r"(?![\w])", HTML[c].lower()))
            self.assertNotIn("<blockquote", HTML[c])
            self.assertNotIn('id="players"', HTML[c])

    def test_todos_los_enlaces_de_descarga_apuntan_al_zip_de_version_json(self):
        for c in ORDEN:
            h = HTML[c]
            with self.subTest(c=c):
                enlaces = re.findall(r'<a [^>]*href="([^"]*)"[^>]*\bdata-descarga\b[^>]*>', h)
                self.assertGreaterEqual(len(enlaces), 6)
                self.assertEqual(set(enlaces), {ZIP})
                self.assertTrue(re.search(r'<template id="bloque-movil">.*?href="' + re.escape(ZIP) + '"', h, re.S))
                self.assertIn(f'<span data-version>{VERSION["version"]}</span>', h)

    def test_anclas_presentes(self):
        for c in ORDEN:
            esperadas = [a for a in ANCLAS if not (a == "contacto" and c not in CON_FORMULARIO)]
            with self.subTest(c=c):
                self.assertFalse(set(esperadas) - ids(HTML[c]))

    def test_formulario_en_en_es_pt_ja_y_no_en_fr_de_it_ko_zh(self):
        for c in ORDEN:
            with self.subTest(c=c):
                self.assertEqual('id="form-contacto"' in HTML[c], c in CON_FORMULARIO)
                self.assertEqual('src="/contacto.js"' in HTML[c], c in CON_FORMULARIO)
                self.assertEqual('id="contacto"' in HTML[c], c in CON_FORMULARIO)

    @staticmethod
    def campos(h):
        f = re.search(r'<form class="contacto" id="form-contacto">.*?</form>', h, re.S).group(0)
        return {
            "controles": re.findall(r"<(?:input|select|textarea|button)\b[^>]*>", f),
            "valores": re.findall(r'<option value="([^"]*)"', f),
            "ids": re.findall(r'\bid="([^"]+)"', f),
            "privacidad": re.findall(r'href="(/privacy/)"', f),
        }

    def test_campos_del_formulario_de_pt_y_ja_identicos_a_los_de_es(self):
        base = self.campos(HTML["es"])
        self.assertIn('name="web"', "".join(base["controles"]))
        for c in ("pt", "ja", "en"):
            with self.subTest(c=c):
                self.assertEqual(self.campos(HTML[c]), base)

    def test_ningun_enlace_a_la_portada_inglesa_para_contacto_en_pt_y_ja(self):
        for c in ("pt", "ja"):
            with self.subTest(c=c):
                self.assertNotIn("/#contacto", HTML[c])
                self.assertIn('href="#contacto"', HTML[c])
                self.assertNotIn("お問い合わせフォーム（英語）", HTML[c])
                self.assertNotIn("fale com a gente (em inglês)", HTML[c])

    def test_aviso_nota_smartscreen_y_apoyo_de_metafy_en_las_nueve(self):
        for c in ORDEN:
            h = HTML[c]
            with self.subTest(c=c):
                self.assertIn('class="aviso-version"', h)
                self.assertIn('href="https://github.com/EusebioG96/ManaLab/releases/latest"', h)
                self.assertIn('<p class="nota-smartscreen destacado" data-solo-pc>', h)
                self.assertRegex(h, r'<details data-solo-pc><summary>.*?</summary>')
                self.assertGreater(h.index('class="nota-smartscreen'), h.index('id="enlace-descarga"'))
                if c not in ("en", "es", "pt", "ja"):
                    detalles = re.search(r'<details data-solo-pc>.*?</details>', h, re.S).group(0)
                    self.assertIn('<a href="/safety/" hreflang="en">', detalles)
                    self.assertTrue(detalles.endswith("(EN) →</a></p></details>"), detalles[-60:])
                if c in SIN_APOYO:   # pt y ja nunca tuvieron este bloque en producción y el encargo no da su texto: pendiente de Eusebio
                    continue
                # el bloque de apoyo se monta (hay enlace en contenido.json) con su medición propia y el utm
                self.assertIn(f"metafy-apoyo-{c}", h)
                bloque = re.search(r'<a class="b-metafy"[^>]*data-goatcounter-title="metafy-apoyo-' + c + r'"[^>]*href="([^"]*)"', h)
                self.assertIsNotNone(bloque)
                self.assertIn("utm_source=Manalab", bloque.group(1))

    def test_correccion_pt_caderno(self):
        self.assertIn("Pode deixar o caderno de lado.", HTML["pt"])
        self.assertNotIn("Pode guardar o caderno", HTML["pt"])

    def test_ningun_nombre_de_evento_repetido(self):
        for c in ORDEN:
            nombres = re.findall(r'data-goatcounter-title="([^"]+)"', HTML[c])
            nombres += re.findall(r'data-titulo="((?:descarga|compartir|correo)-movil-[^"]+)"', HTML[c])
            with self.subTest(c=c):
                self.assertEqual(len(nombres), len(set(nombres)), nombres)

    def test_recursos_locales_existentes(self):
        for c in ORDEN:
            h = HTML[c]
            rutas = set(re.findall(r'(?:src|href|srcset|poster)="(/[^"#?]*)"', h))
            for r in rutas:
                if r.endswith("/") or r.startswith("//"):
                    continue
                with self.subTest(c=c, ruta=r):
                    self.assertTrue((RAIZ / r.lstrip("/")).is_file(), r)

    def test_enlaces_internos_a_paginas_existentes(self):
        for c in ORDEN:
            for r in set(re.findall(r'href="(/[^"#?]*/)(?:#[^"]*)?"', HTML[c])):
                with self.subTest(c=c, ruta=r):
                    self.assertTrue((RAIZ / r.lstrip("/") / "index.html").is_file(), r)

    def test_selector_de_idioma_con_enlaces_rastreables(self):
        for c in ORDEN:
            h = HTML[c]
            lista = re.search(r'<details class="idiomas">.*?</details>', h, re.S).group(0)
            with self.subTest(c=c):
                self.assertNotIn("<select", lista)
                self.assertEqual(len(re.findall(r"<a href=", lista)), 9)
                self.assertEqual(len(re.findall(r'aria-current="true"', lista)), 1)
                self.assertIn(f'href="{IDIOMAS[c]["ruta"]}" hreflang="{IDIOMAS[c]["html"]}" lang="{IDIOMAS[c]["html"]}" aria-current="true"', lista)

    def test_json_ld_conserva_los_nodos_y_el_faq_coincide_con_lo_visible(self):
        for c in ORDEN:
            h = HTML[c]
            grafo = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S).group(1))["@graph"]
            tipos = {g["@type"]: g for g in grafo}
            with self.subTest(c=c):
                self.assertTrue({"WebSite", "Organization", "SoftwareApplication", "FAQPage"} <= set(tipos))
                self.assertEqual(tipos["Organization"]["name"], "ManaLab")
                self.assertEqual(tipos["Organization"]["alternateName"], "Mana Lab")
                self.assertEqual(tipos["SoftwareApplication"]["softwareVersion"], VERSION["version"])
                self.assertEqual(tipos["SoftwareApplication"]["offers"]["price"], "0")
                self.assertEqual(len(tipos["SoftwareApplication"]["inLanguage"]), 9)
                self.assertEqual(tipos["FAQPage"]["inLanguage"], IDIOMAS[c]["html"])
                visibles = re.findall(r"<details[^>]*><summary>(.*?)</summary>", h.split('id="preguntas"', 1)[1].split('id="final"', 1)[0])
                import html as _h
                self.assertEqual([_h.unescape(v) for v in visibles], [q["name"] for q in tipos["FAQPage"]["mainEntity"]])

    def test_pie_conserva_los_enlaces_del_pie_actual(self):
        for c in construir_portada.CON_ACTUALES:
            actual = (RAIZ / construir_portada.CARPETA / "actuales" / c / "pie.frag").read_text(encoding="utf-8")
            hrefs = set(re.findall(r'href="([^"]+)"', actual))
            pie = re.search(r"<footer>.*?</footer>", HTML[c], re.S).group(0)
            with self.subTest(c=c):
                for href in hrefs:
                    self.assertIn(f'href="{href.replace("{{VERSION}}", VERSION["version"])}"', pie, href)
                self.assertIn("Not approved/endorsed by Wizards", pie)

    def test_franja_de_cifras_con_dato_real_y_sin_jugadores(self):
        d = construir_portada.leer_descargas(RAIZ)
        for c in ORDEN:
            with self.subTest(c=c):
                if d:
                    self.assertIn('class="band numbers"', HTML[c])
                    self.assertIn(construir_portada.numero_legible(d["total"], c), HTML[c])
                    self.assertIn(construir_portada.fecha_legible(d["corte"], c), HTML[c])
                franja = re.search(r'<div class="band numbers">.*?</div></div>', HTML[c], re.S)
                self.assertEqual(franja.group(0).count("<strong>") if franja else 0, 2 if d else 0)

    def test_sin_franja_el_numero_de_idiomas_va_en_la_linea_de_requisitos(self):
        import tempfile
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            shutil.copytree(RAIZ / "plantillas", raiz / "plantillas")
            pagina = construir_portada.construir_pagina(raiz, "en")
            self.assertNotIn("band numbers", pagina)
            self.assertIn("· 9 languages", pagina)


@unittest.skipUnless(__import__("importlib").util.find_spec("playwright"), "sin Playwright")
class TestPortadasNavegador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.pw = sync_playwright().start()
        try:
            cls.nav = cls.pw.chromium.launch()
        except Exception as e:  # sin Chromium
            cls.pw.stop()
            raise unittest.SkipTest(str(e))
        import functools
        import http.server
        import threading
        manejador = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(RAIZ))
        manejador.log_message = lambda *a, **k: None
        cls.servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), manejador)
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.servidor.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.nav.close()
        cls.pw.stop()
        cls.servidor.shutdown()

    def abrir(self, c, ancho=1220, js=True):
        ctx = self.nav.new_context(viewport={"width": ancho, "height": 900}, java_script_enabled=js)
        for patron in ("**/gc.zgo.at/**", "**/goatcounter.com/**", "**/mdn.metafy.gg/**"):
            ctx.route(patron, lambda r: r.abort())
        pagina = ctx.new_page()
        pedidas = []
        pagina.on("request", lambda r: pedidas.append(r.url))
        pagina.goto(self.base + IDIOMAS[c]["ruta"], wait_until="load")
        pagina.wait_for_timeout(300)
        return ctx, pagina, pedidas

    def test_dialogo_abre_cierra_con_escape_y_devuelve_el_foco(self):
        ctx, pg, _ = self.abrir("en")
        pg.focus("#funciones a.frame")
        pg.keyboard.press("Enter")
        self.assertTrue(pg.evaluate("document.querySelector('dialog').open"))
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(100)
        self.assertFalse(pg.evaluate("document.querySelector('dialog').open"))
        self.assertTrue(pg.evaluate("document.activeElement === document.querySelector('#funciones a.frame')"))
        ctx.close()

    def test_el_video_principal_se_pausa_al_abrir_y_los_secundarios_no_piden_nada_antes(self):
        ctx, pg, pedidas = self.abrir("en")
        self.assertFalse([u for u in pedidas if "/video/funciones/" in u and u.endswith(".mp4")])
        pg.evaluate("document.getElementById('intro').play()")
        pg.wait_for_timeout(300)
        pg.click("a.btn.alt[data-open]")
        self.assertTrue(pg.evaluate("document.getElementById('intro').paused"))
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        self.assertFalse(pg.evaluate("document.getElementById('intro').paused"))
        ctx.close()

    def test_la_demo_se_abre_con_sonido_y_solo_se_pide_al_pulsar(self):
        """El bucle del héroe va en silencio; «Ver demo» y «ampliar» abren el máster con audio; los vídeos de funciones siguen en silencio."""
        for c in ORDEN:
            with self.subTest(c):
                ctx, pg, pedidas = self.abrir(c)
                self.assertFalse([u for u in pedidas if u.endswith("manalab-15s-audio.mp4")], "el máster con audio se pide sin pulsar")
                self.assertTrue(pg.evaluate("document.getElementById('intro').muted"))
                for selector, mudo in (("a.btn.alt[data-open]", False), ("#funciones a.frame", True), (".screen button[data-open]", False)):
                    pg.click(selector)
                    self.assertEqual(pg.evaluate("document.querySelector('dialog video').muted"), mudo, selector)
                    self.assertEqual(pg.evaluate("document.querySelector('dialog video').src").endswith("manalab-15s-audio.mp4"), not mudo, selector)
                    pg.keyboard.press("Escape")
                    pg.wait_for_function("!document.querySelector('dialog video').hasAttribute('src')", timeout=2000)   # al cerrar no queda sonando
                ctx.close()

    def test_video_del_heroe_en_ordenador_se_reproduce_y_tiene_boton_de_pausa(self):
        # el script del héroe va detrás de su botón: si fuera antes, no lo encuentra y no hace nada (fallo de QA, 14/12/2026)
        for c in ("en", "ja"):
            with self.subTest(c):
                ctx, pg, pedidas = self.abrir(c, ancho=1440)
                pg.wait_for_timeout(700)
                self.assertTrue(pg.is_visible("#toggle"), "falta el botón de pausa")
                self.assertFalse(pg.evaluate("document.getElementById('intro').paused"), "el vídeo no arranca solo en ordenador")
                pg.click("#toggle")
                self.assertTrue(pg.evaluate("document.getElementById('intro').paused"))
                ctx.close()

    def test_en_telefono_tactil_el_video_del_heroe_no_se_descarga_hasta_tocarlo(self):
        ctx = self.nav.new_context(**self.pw.devices["Pixel 7"])
        for patron in ("**/gc.zgo.at/**", "**/goatcounter.com/**", "**/mdn.metafy.gg/**"):
            ctx.route(patron, lambda r: r.abort())
        pg = ctx.new_page()
        pedidas = []
        pg.on("request", lambda r: pedidas.append(r.url))
        pg.goto(self.base + IDIOMAS["es"]["ruta"], wait_until="load")
        pg.wait_for_timeout(800)
        self.assertFalse([u for u in pedidas if u.endswith(".mp4")], "el teléfono no debe bajar el vídeo al entrar (ML-154)")
        self.assertTrue(pg.evaluate("!!document.querySelector('[data-movil-aqui] .movil-caja')"), "falta la caja de móvil")
        pg.tap("#toggle")
        pg.wait_for_timeout(800)
        self.assertTrue([u for u in pedidas if u.endswith("manalab-3.0.mp4")])
        ctx.close()

    def test_menu_de_telefono_funciona_y_se_cierra_con_escape(self):
        ctx, pg, _ = self.abrir("de", ancho=390)
        pg.click("details.menu > summary")
        self.assertTrue(pg.evaluate("document.querySelector('details.menu').open"))
        # aria-expanded se pone en el evento «toggle», que llega después del clic: se espera a él
        pg.wait_for_selector("details.menu > summary[aria-expanded='true']", timeout=2000)
        pg.keyboard.press("Escape")
        pg.wait_for_function("!document.querySelector('details.menu').open", timeout=2000)
        pg.wait_for_selector("details.menu > summary[aria-expanded='false']", timeout=2000)   # el atributo se actualiza en el evento «toggle», un instante después
        ctx.close()

    def test_formulario_de_pt_y_ja_envia_con_el_worker_interceptado_y_responde_en_su_idioma(self):
        textos = {
            "pt": ("Obrigado! Vamos responder por e-mail.", "Não foi possível enviar. Tente mais tarde ou escreva para manalab.app@gmail.com."),
            "ja": ("ありがとうございます。メールでお返事します。", "送信できませんでした。時間をおいて再度お試しいただくか、manalab.app@gmail.com までご連絡ください。"),
        }
        for c, (ok, error) in textos.items():
            for estado_http, esperado in ((200, ok), (500, error)):
                with self.subTest(c=c, http=estado_http):
                    ctx, pg, _ = self.abrir(c, ancho=1220)
                    cuerpos, reales = [], []

                    def worker(ruta):
                        cuerpos.append(json.loads(ruta.request.post_data))
                        ruta.fulfill(status=estado_http, content_type="application/json", body='{"ok":true}' if estado_http == 200 else '{"ok":false}',
                                     headers={"access-control-allow-origin": "*"})
                    ctx.route("**/registro-ia.eusebiog76.workers.dev/**", worker)
                    pg.on("request", lambda r: reales.append(r.url) if "workers.dev" in r.url else None)
                    pg.fill("#form-contacto input[name=nombre]", "Prueba")
                    pg.fill("#form-contacto input[name=correo]", "prueba@example.com")
                    pg.select_option("#form-contacto select[name=tipo]", "error")
                    pg.fill("#form-contacto textarea[name=mensaje]", "Mensaje de prueba de diez letras")
                    pg.check("#form-contacto input[name=privacidad]")
                    pg.click("#contacto-enviar")
                    pg.wait_for_function("document.getElementById('contacto-estado').textContent.length > 0 && document.getElementById('contacto-estado').textContent.indexOf('…') < 0", timeout=4000)
                    self.assertEqual(pg.inner_text("#contacto-estado"), esperado)
                    self.assertEqual(len(cuerpos), 1)
                    self.assertEqual(set(cuerpos[0]), {"nombre", "correo", "tipo", "mensaje", "web"})
                    self.assertEqual(cuerpos[0]["tipo"], "error")
                    ctx.close()

    def test_sin_desbordamiento_horizontal_en_las_nueve(self):
        for c in ORDEN:
            for ancho in (320, 390, 768, 1024, 1220, 1440):
                ctx, pg, _ = self.abrir(c, ancho)
                with self.subTest(c=c, ancho=ancho):
                    self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), ancho)
                ctx.close()

    def test_sin_javascript_se_ven_h1_descarga_y_preguntas(self):
        for c in ORDEN:
            ctx, pg, _ = self.abrir(c, js=False)
            with self.subTest(c=c):
                self.assertTrue(pg.is_visible("h1"))
                self.assertTrue(pg.is_visible(".hero a[data-descarga]"))
                self.assertTrue(pg.is_visible("#preguntas summary >> nth=0"))
            ctx.close()


if __name__ == "__main__":
    unittest.main()
