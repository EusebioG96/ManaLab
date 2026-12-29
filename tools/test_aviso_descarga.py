#!/usr/bin/env python3
"""ML-503: aviso tras pulsar «Descargar» en ordenador y repetición contada aparte.

Primer clic en un botón de descarga de ordenador (``a[data-descarga][data-goatcounter-click]``, sin la caja de teléfono): la descarga y el evento
``descarga-*`` salen como siempre y aparece una tarjeta fija (no modal, sin mover el foco, ``role="status"``). Los clics siguientes en cualquier
botón de descarga no descargan ni cuentan: devuelven el aviso y llevan el foco a él. «Descargar de nuevo» baja el ZIP y envía
``descarga-repetida-<página>-<idioma>`` con el origen. Nada se guarda en el navegador. En teléfono no cambia nada.

Estático: las 41 páginas (y las de los coaches) con ``id="enlace-descarga"`` llevan la plantilla una vez (y las demás ninguna); los tres pasos son los de la portada de cada
idioma, letra por letra. Con navegador (Playwright, se salta si falta): un GoatCounter falso, GitHub interceptado (no se toca) y esperas por condición.

Uso:  python3 tools/test_aviso_descarga.py
"""
import re
import sys
import unittest
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_web  # noqa: E402
import construir_repeticion  # noqa: E402
from navegador_comun import esperar_hasta  # noqa: E402
from test_origen_eventos import CONTADOR_FALSO  # noqa: E402
from test_pagina_learn_navegador import Servidor  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # silencio: sin Playwright las pruebas de navegador se saltan
    sync_playwright = None

RAIZ = construir_web.RAIZ
NO_PUBLICADO = {".git", "plantillas", "docs", "tools"}
PORTADAS = {"en": "index.html", "es": "es/index.html", "pt": "pt/index.html", "ja": "ja/index.html",
            "fr": "fr/index.html", "de": "de/index.html", "it": "it/index.html", "ko": "ko/index.html", "zh": "zh/index.html"}
# el paso 3 sale de la nota de estas páginas interiores (en la portada va detrás de otra frase y «el aviso» se confundiría con la tarjeta)
INTERIORES = {"en": "coaches/index.html", "es": "es/coaches/index.html", "pt": "pt/coaches/index.html", "ja": "ja/learn/index.html"}
# (ruta, página, idioma) de las cinco páginas del encargo
PAGINAS = (("", "portada", "en"), ("es/", "portada", "es"), ("pt/", "portada", "pt"), ("ja/", "portada", "ja"), ("magic-online/", "magic-online", "en"),
           ("fr/", "portada", "fr"), ("de/", "portada", "de"), ("it/", "portada", "it"), ("ko/", "portada", "ko"), ("zh/", "portada", "zh"))
BOTON = "a[data-descarga][data-goatcounter-click]"
VERSION_FALSA = "9.9.9"
ZIP_FALSO = f"https://github.com/EusebioG96/ManaLab/releases/download/v{VERSION_FALSA}/ManaLab-{VERSION_FALSA}-portable.zip"
# Títulos retirados: afirmaban que la descarga había empezado, y la página no puede saberlo. No pueden volver en ningún idioma.
TITULOS_RETIRADOS = {"en": "Your download has started", "es": "La descarga ha empezado", "pt": "O download começou", "ja": "ダウンロードを開始しました",
                     "fr": "Le téléchargement a commencé", "de": "Der Download hat begonnen", "it": "Il download è iniziato",
                     "ko": "다운로드가 시작되었습니다", "zh": "下载已开始"}
# Antes de que cualquier oyente propio vea cada clic, en captura sobre window: guarda el evento para mirar luego si se canceló y se paró.
ESPIA_CLICS = """(function(){window.__clics=[];window.__scroll=0;
var f=function(e){window.__clics.push(e)},g=function(e){e.__llego=true};   // g (burbuja en window): si alguien paró el evento antes, no llega
window.addEventListener('click',f,true);window.addEventListener('auxclick',f,true);window.addEventListener('click',g,false);window.addEventListener('auxclick',g,false);
var s=Element.prototype.scrollIntoView;Element.prototype.scrollIntoView=function(){window.__scroll++;return s.apply(this,arguments)}})();"""


def _leer(relativa: str) -> str:
    return (RAIZ / relativa).read_text(encoding="utf-8")


def _paginas_publicadas():
    return sorted(p for p in RAIZ.rglob("*.html") if not NO_PUBLICADO & set(p.relative_to(RAIZ).parts))


class TestEstatico(unittest.TestCase):
    def test_las_39_paginas_con_boton_de_ordenador_llevan_la_plantilla_una_vez_y_las_demas_ninguna(self):
        con_boton = 0
        for ruta in _paginas_publicadas():
            html = ruta.read_text(encoding="utf-8")
            rel = ruta.relative_to(RAIZ).as_posix()
            with self.subTest(pagina=rel):
                if 'id="enlace-descarga"' in html:
                    con_boton += 1
                    self.assertEqual(html.count('<template id="aviso-descarga">'), 1)
                    self.assertEqual(len(re.findall(r'<script[^>]*src="/descarga\.js"', html)), 1)
                    self.assertLess(html.index('<template id="aviso-descarga">'), html.index('src="/descarga.js"'))
                    # justo antes de la etiqueta de descarga.js
                    self.assertRegex(html, r'</template>\n<script[^>]*src="/descarga\.js"')
                else:
                    self.assertNotIn("aviso-descarga", html)
        self.assertEqual(con_boton, 43 + 4 * len(construir_repeticion.leer_ejemplos(RAIZ)) + len(construir_web.construir_coaches.COACHES))   # 2 guías de historial ES y PT + con 4 por cada partida de ejemplo (ML-553) y las de los coaches (ML-555)

    def test_ninguna_pagina_fuente_lleva_el_aviso_escrito(self):
        for ruta in (RAIZ / "plantillas" / "paginas").rglob("*.pagina"):
            self.assertNotIn("aviso-descarga", ruta.read_text(encoding="utf-8"), ruta.as_posix())

    def test_los_textos_de_cada_idioma_son_los_del_encargo(self):
        esperado = {
            "en": ("Check your downloads", "Didn't start? Download again", "Close"),
            "es": ("Mira en tus descargas", "¿No ha empezado? Descargar de nuevo", "Cerrar"),
            "pt": ("Confira seus downloads", "Não começou? Baixar de novo", "Fechar"),
            "ja": ("ダウンロードフォルダをご確認ください", "開始されない場合は、こちらから再ダウンロード", "閉じる"),
            "fr": ("Vérifiez vos téléchargements", "Il n'a pas commencé ? Télécharger à nouveau", "Fermer"),
            "de": ("Schau in deinen Downloads nach", "Nicht gestartet? Erneut herunterladen", "Schließen"),
            "it": ("Controlla i tuoi download", "Non è partito? Scarica di nuovo", "Chiudi"),
            "ko": ("다운로드 폴더를 확인하세요", "시작되지 않았나요? 다시 다운로드", "닫기"),
            "zh": ("请查看下载内容", "没有开始？重新下载", "关闭"),
        }
        for idioma, (titulo, enlace, cerrar) in esperado.items():
            t = construir_web.TEXTOS_AVISO[idioma]
            self.assertEqual((t["titulo"], t["enlace"], t["cerrar"]), (titulo, enlace, cerrar), idioma)

    def test_ningun_archivo_de_la_web_vuelve_a_decir_que_la_descarga_ha_empezado(self):
        archivos = [p for p in RAIZ.rglob("*") if p.suffix in (".html", ".js", ".json", ".tpl", ".pagina", ".txt", ".py")
                    and ".git" not in p.parts and p != Path(__file__).resolve()]
        self.assertIn(RAIZ / "tools" / "construir_web.py", archivos)
        for ruta in archivos:
            texto = unescape(ruta.read_text(encoding="utf-8")).casefold()
            for idioma, frase in TITULOS_RETIRADOS.items():
                with self.subTest(archivo=ruta.relative_to(RAIZ).as_posix(), idioma=idioma):
                    self.assertFalse(frase.casefold() in texto, f"vuelve el título retirado: {frase}")

    def test_cada_paso_esta_tal_cual_en_la_portada_de_su_idioma(self):
        for idioma, portada in PORTADAS.items():
            html = _leer(portada)
            t = construir_web.TEXTOS_AVISO[idioma]
            with self.subTest(idioma=idioma):
                self.assertIn(t["paso1"].rstrip(".。"), html)   # en la portada el paso 1 sigue con dos puntos
                self.assertTrue(t["paso1"].endswith(("。" if idioma in ("ja", "zh") else ".")))
                self.assertIn("ManaLab.exe", t["paso2"])   # la portada V3 dice lo mismo con otras palabras (step1Text)
                if idioma in INTERIORES:
                    self.assertIn(t["paso3"], _leer(INTERIORES[idioma]), "el paso 3 es la frase final de la nota de la página interior")
                else:   # sin páginas interiores: los mismos botones de Windows que la nota de su portada
                    self.assertIn(re.search(r"<b>.*?</b>", t["paso3"]).group(0), html)

    def test_los_pasos_salen_en_el_orden_del_encargo_en_el_html_generado(self):
        for idioma, portada in PORTADAS.items():
            html = _leer(portada)
            t = construir_web.TEXTOS_AVISO[idioma]
            inicio = html.index('<template id="aviso-descarga">')
            fin = html.index("</template>", inicio)
            plantilla = html[inicio:fin]
            with self.subTest(idioma=idioma):
                self.assertLess(plantilla.index(t["paso1"]), plantilla.index(t["paso2"]))
                self.assertLess(plantilla.index(t["paso2"]), plantilla.index(t["paso3"]))

    def test_el_evento_repetido_lo_pone_el_generador(self):
        self.assertIn("descarga-repetida", construir_web.TIPOS_EVENTO)
        self.assertIn("{{EVENTO:descarga-repetida}}", _leer("plantillas/aviso_descarga.tpl"))
        for idioma, portada in PORTADAS.items():
            self.assertIn(f'data-titulo="descarga-repetida-portada-{idioma}"', _leer(portada))
        self.assertIn('data-titulo="descarga-repetida-magic-online-en"', _leer("magic-online/index.html"))
        self.assertEqual(construir_web.aplicar_eventos("{{EVENTO:descarga-repetida}}", Path("es/index.html")), "descarga-repetida-portada-es")

    def test_un_idioma_sin_textos_hace_fallar_la_generacion_con_un_mensaje_claro(self):
        original = construir_web.TEXTOS_AVISO["pt"]
        try:
            del construir_web.TEXTOS_AVISO["pt"]
            with self.assertRaisesRegex(ValueError, r"pt/index\.html: faltan los textos del aviso de descarga en el idioma 'pt'"):
                construir_web.aplicar_aviso_descarga('<a id="enlace-descarga"></a><script defer="" src="/descarga.js"></script>', Path("pt/index.html"), RAIZ)
        finally:
            construir_web.TEXTOS_AVISO["pt"] = original
        for clave in construir_web.CLAVES_AVISO:
            falta = dict(original, **{clave: ""})
            construir_web.TEXTOS_AVISO["pt"] = falta
            try:
                with self.assertRaisesRegex(ValueError, "faltan los textos"):
                    construir_web.aplicar_aviso_descarga('<a id="enlace-descarga"></a><script defer="" src="/descarga.js"></script>', Path("pt/index.html"), RAIZ)
            finally:
                construir_web.TEXTOS_AVISO["pt"] = original

    def test_una_pagina_con_boton_pero_sin_descarga_js_falla(self):
        with self.assertRaisesRegex(ValueError, "descarga.js 0 veces"):
            construir_web.aplicar_aviso_descarga('<a id="enlace-descarga"></a>', Path("index.html"), RAIZ)

    def test_una_pagina_sin_el_boton_queda_igual(self):
        pagina = '<p>nada</p><script defer="" src="/descarga.js"></script>'
        self.assertEqual(construir_web.aplicar_aviso_descarga(pagina, Path("index.html"), RAIZ), pagina)

    def test_el_aviso_no_guarda_nada_en_el_navegador(self):
        js = _leer("descarga.js")
        fin = js.index("function modo(")
        bloque = re.sub(r"//[^\n]*", "", js[js.index("aviso tras pulsar"):fin])   # los comentarios pueden nombrar lo prohibido
        for prohibido in ("localStorage", "sessionStorage", "document.cookie", "indexedDB", "caches."):
            self.assertNotIn(prohibido, bloque, f"el aviso no puede usar {prohibido}")

    def test_la_plantilla_usa_las_variables_del_sitio_y_ningun_emoji(self):
        tpl = _leer("plantillas/aviso_descarga.tpl")
        for variable in ("--panel", "--linea2", "--texto", "--oro", "--hueso", "--f-display"):
            self.assertRegex(tpl, r"var\(%s," % re.escape(variable), f"{variable} con valor de reserva")
        self.assertNotRegex(tpl, "[\U0001F300-\U0001FAFF☀-➿]")
        self.assertIn("width: 44px; height: 44px", tpl)
        self.assertIn("prefers-reduced-motion: no-preference", tpl)
        self.assertIn('role="status"', tpl)

    def test_metricas_no_suman_las_repetidas_como_descargas(self):
        import metricas_semanales as M
        g = M.agrupar_eventos({"descarga-portada-es-hero": 3, "descarga-repetida-portada-es": 2, "descarga-repetida-portada-en": 1})
        self.assertEqual(g["descarga-portada"], {"total": 3, "idiomas": {"es": 3}})
        self.assertEqual(g["descarga-repetida-portada"], {"total": 3, "idiomas": {"es": 2, "en": 1}})
        self.assertIn("descarga-repetida-portada-es", M.eventos_candidatos())


@unittest.skipIf(sync_playwright is None, "hace falta playwright")
class TestConNavegador(unittest.TestCase):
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

    def abrir(self, ruta: str, ancho: int = 1366, alto: int = 768, version: bool = True, init: str = "", sin_plantilla: bool = False, **contexto_args):
        """Página con GoatCounter falso y GitHub interceptado. ``self.zips`` son las URL del ZIP pedidas; ``self.bajadas`` las descargas del navegador."""
        contexto = self.nav.new_context(viewport={"width": ancho, "height": alto}, **contexto_args)
        pagina = contexto.new_page()
        self.zips, self.bajadas = [], []
        self.version = version
        self.sin_plantilla = sin_plantilla
        pagina.add_init_script(ESPIA_CLICS)
        if init:
            pagina.add_init_script(init)
        pagina.on("download", lambda d: self.bajadas.append(d.url))
        pagina.route("**/*", self.ruta_red)
        pagina.goto(f"{self.web.url}/{ruta}", wait_until="load")
        if version:   # version.json lo lee descarga.js al cargar: se espera a que los enlaces estén al día
            esperar_hasta(pagina, lambda: pagina.evaluate("document.querySelector('a[data-descarga]').href") == ZIP_FALSO, "href al día con version.json")
        return contexto, pagina

    def ruta_red(self, r):
        url = r.request.url
        if "gc.zgo.at/count.js" in url:
            return r.fulfill(status=200, content_type="application/javascript", body=CONTADOR_FALSO)
        if url.endswith("-portable.zip"):
            self.zips.append(url)
            return r.fulfill(status=200, headers={"Content-Disposition": "attachment; filename=manalab.zip"}, body="zip")
        if url.endswith("/version.json") and self.version:
            cuerpo = f'{{"version":"{VERSION_FALSA}","tag":"v{VERSION_FALSA}","descarga":"{ZIP_FALSO}"}}'
            return r.fulfill(status=200, content_type="application/json", body=cuerpo)
        if self.sin_plantilla and r.request.resource_type == "document":   # la página tal como era antes de ML-503
            respuesta = r.fetch()
            cuerpo = re.sub(r'<template id="aviso-descarga">.*?</template>\n', "", respuesta.text(), flags=re.S)
            return r.fulfill(response=respuesta, body=cuerpo)
        return r.continue_() if url.startswith(self.web.url) else r.abort()

    # ---- ayudas
    def eventos(self, pagina):
        return [e["path"] for e in pagina.evaluate("window.__eventos")]

    def aviso_visible(self, pagina) -> bool:
        return pagina.evaluate("(() => { const a = document.querySelector('.aviso-descarga'); return !!a && !a.hidden && a.getClientRects().length > 0; })()")

    def esperar_aviso(self, pagina):
        esperar_hasta(pagina, lambda: self.aviso_visible(pagina), "el aviso visible")

    def foco_en_aviso(self, pagina) -> bool:
        return pagina.evaluate("(() => { const a = document.querySelector('.aviso-descarga'); return !!a && a.contains(document.activeElement); })()")

    def primer_clic(self, pagina, indice: int = 0, **opciones):
        """Pulsa el botón visible número ``indice`` y espera a que haya descargado, contado y mostrado el aviso."""
        boton = pagina.locator(BOTON + ":visible").nth(indice)
        nombre = boton.get_attribute("data-goatcounter-click")
        boton.click(**opciones)
        esperar_hasta(pagina, lambda: len(self.zips) >= 1, "la primera petición del ZIP")
        esperar_hasta(pagina, lambda: len(self.eventos(pagina)) >= 1, "el primer evento")
        self.esperar_aviso(pagina)
        return nombre

    def clic_cancelado(self, pagina, indice: int = -1) -> dict:
        """Estado de un clic ya hecho: si se canceló (no descarga) y si se paró (no llega al botón: ni cuenta ni baja a los pasos)."""
        return pagina.evaluate("(i) => { const e = window.__clics[i < 0 ? window.__clics.length + i : i]; return { cancelado: e.defaultPrevented, parado: !e.__llego }; }", indice)

    # ---- primer clic
    def test_primer_clic_descarga_cuenta_y_muestra_el_aviso_en_su_idioma(self):
        for ruta, nombre_pagina, idioma in PAGINAS:
            with self.subTest(ruta=ruta or "/"):
                contexto, pagina = self.abrir(ruta)
                nombre = self.primer_clic(pagina)
                self.assertEqual(self.zips, [ZIP_FALSO])
                self.assertEqual(self.eventos(pagina), [f"{nombre}-ref-directo"])
                self.assertRegex(nombre, rf"^descarga-{nombre_pagina}-{idioma}(-\w+)?$")
                t = construir_web.TEXTOS_AVISO[idioma]
                self.assertEqual(pagina.inner_text(".aviso-descarga .ad-titulo"), t["titulo"])
                self.assertEqual(pagina.inner_text(".aviso-descarga .ad-nueva a"), t["enlace"])
                self.assertEqual(pagina.get_attribute(".aviso-descarga .ad-cerrar", "aria-label"), t["cerrar"])
                self.assertEqual(pagina.locator(".aviso-descarga .ad-pasos li").count(), 3)
                # no modal ni bloquea: la página sigue recibiendo clics y el foco no se mueve al aviso
                self.assertFalse(self.foco_en_aviso(pagina))
                self.assertEqual(pagina.evaluate("document.querySelectorAll('dialog[open], [aria-modal=true]').length"), 0)
                self.assertFalse(self.clic_cancelado(pagina, 0)["cancelado"])
                contexto.close()

    def test_el_aviso_se_anuncia_con_una_region_viva_que_se_rellena_despues(self):
        contexto, pagina = self.abrir("es/")
        # al insertarse la tarjeta, su región viva debe estar vacía (si llega ya con texto, muchos lectores de pantalla no la anuncian)
        pagina.evaluate("""window.__alInsertar = null; new MutationObserver((lista) => lista.forEach((m) => m.addedNodes.forEach((n) => {
          if (n.classList && n.classList.contains('aviso-descarga')) window.__alInsertar = n.querySelector('.ad-lector').textContent; }))).observe(document.body, {childList: true})""")
        self.primer_clic(pagina)
        lector = ".aviso-descarga [role=status][aria-live=polite]"
        esperar_hasta(pagina, lambda: pagina.inner_text(lector).strip() == construir_web.TEXTOS_AVISO["es"]["titulo"], "el texto anunciado en la región viva")
        self.assertEqual(pagina.evaluate("window.__alInsertar"), "", "la región viva se inserta vacía y se rellena después")
        self.assertEqual(pagina.evaluate("document.querySelector('.aviso-descarga .ad-lector').childNodes.length"), 1)
        contexto.close()

    def test_primer_clic_con_ctrl_o_boton_central_tambien_es_el_primero(self):
        for opciones in ({"modifiers": ["Control"]}, {"button": "middle"}):
            with self.subTest(opciones=str(opciones)):
                contexto, pagina = self.abrir("")
                nombre = pagina.locator(BOTON + ":visible").first.get_attribute("data-goatcounter-click")
                pagina.locator(BOTON + ":visible").first.click(**opciones)
                esperar_hasta(pagina, lambda: len(self.eventos(pagina)) >= 1, "el evento del primer clic")
                self.esperar_aviso(pagina)
                self.assertEqual(self.eventos(pagina), [f"{nombre}-ref-directo"])
                self.assertFalse(self.clic_cancelado(pagina)["cancelado"])
                contexto.close()

    def test_primer_clic_con_teclado(self):
        contexto, pagina = self.abrir("")
        nombre = pagina.locator(BOTON + ":visible").first.get_attribute("data-goatcounter-click")
        pagina.locator(BOTON + ":visible").first.focus()
        pagina.keyboard.press("Enter")
        esperar_hasta(pagina, lambda: len(self.zips) >= 1, "la descarga con Enter")
        self.esperar_aviso(pagina)
        self.assertEqual(self.eventos(pagina), [f"{nombre}-ref-directo"])
        self.assertFalse(self.foco_en_aviso(pagina), "el primer clic no mueve el foco")
        contexto.close()

    def test_clic_derecho_no_abre_el_aviso_ni_es_el_primer_clic(self):
        contexto, pagina = self.abrir("")
        pagina.locator(BOTON + ":visible").first.click(button="right")
        pagina.keyboard.press("Escape")   # cierra el menú contextual si lo hubiera
        self.assertFalse(self.aviso_visible(pagina))
        self.assertEqual(pagina.locator(".aviso-descarga").count(), 0)
        self.assertEqual(self.zips, [])
        self.assertFalse(self.clic_cancelado(pagina)["cancelado"], "el clic derecho sigue como hoy")
        # el primer clic de verdad sigue siendo el primero
        self.primer_clic(pagina)
        self.assertEqual(len(self.zips), 1)
        contexto.close()

    # ---- siguientes clics
    def test_segundo_clic_en_otro_boton_y_en_el_mismo_no_descarga_ni_cuenta_y_lleva_el_foco_al_aviso(self):
        for ruta, _, _ in PAGINAS:
            with self.subTest(ruta=ruta or "/"):
                contexto, pagina = self.abrir(ruta)
                self.primer_clic(pagina)
                esperar_hasta(pagina, lambda: pagina.evaluate("window.__scroll") >= (1 if ruta != "magic-online/" else 0), "la bajada a los pasos del primer clic")
                visibles = pagina.locator(BOTON + ":visible")
                # otro botón (si la página solo tiene uno, el mismo)
                for indice in (visibles.count() - 1, 0):
                    visibles.nth(indice).scroll_into_view_if_needed()
                    pagina.evaluate("document.activeElement && document.activeElement.blur()")
                    desplazamientos = pagina.evaluate("window.__scroll")
                    visibles.nth(indice).click()
                    esperar_hasta(pagina, lambda: self.foco_en_aviso(pagina), "el foco en el aviso")
                    self.assertEqual(self.clic_cancelado(pagina), {"cancelado": True, "parado": True})
                    self.assertEqual((len(self.zips), len(self.bajadas), len(self.eventos(pagina))), (1, 1, 1))
                    self.assertEqual(pagina.evaluate("window.__scroll"), desplazamientos, "el segundo clic no baja a los pasos")
                self.assertTrue(self.aviso_visible(pagina))
                contexto.close()

    def test_segundo_clic_con_el_aviso_cerrado_lo_vuelve_a_mostrar_y_tampoco_descarga(self):
        contexto, pagina = self.abrir("")
        self.primer_clic(pagina)
        pagina.click(".aviso-descarga .ad-cerrar")
        self.assertFalse(self.aviso_visible(pagina))
        pagina.locator(BOTON + ":visible").nth(1).click()
        self.esperar_aviso(pagina)
        esperar_hasta(pagina, lambda: self.foco_en_aviso(pagina), "el foco en el aviso reabierto")
        self.assertEqual(self.clic_cancelado(pagina), {"cancelado": True, "parado": True})
        self.assertEqual((len(self.zips), len(self.eventos(pagina))), (1, 1))
        contexto.close()

    def test_segundo_clic_con_boton_central_ni_descarga_ni_cuenta(self):
        contexto, pagina = self.abrir("")
        self.primer_clic(pagina)
        paginas_antes = len(contexto.pages)
        pagina.locator(BOTON + ":visible").nth(1).click(button="middle")
        esperar_hasta(pagina, lambda: self.foco_en_aviso(pagina), "el foco en el aviso tras el botón central")
        self.assertEqual(self.clic_cancelado(pagina), {"cancelado": True, "parado": True})
        self.assertEqual((len(self.zips), len(self.bajadas), len(self.eventos(pagina)), len(contexto.pages)), (1, 1, 1, paginas_antes))
        contexto.close()

    def test_segundo_clic_con_ctrl_ni_descarga_ni_cuenta(self):
        contexto, pagina = self.abrir("")
        self.primer_clic(pagina)
        pagina.locator(BOTON + ":visible").nth(1).click(modifiers=["Control"])
        esperar_hasta(pagina, lambda: self.foco_en_aviso(pagina), "el foco en el aviso tras ctrl+clic")
        self.assertEqual(self.clic_cancelado(pagina), {"cancelado": True, "parado": True})
        self.assertEqual((len(self.zips), len(self.eventos(pagina))), (1, 1))
        contexto.close()

    def test_el_segundo_clic_resalta_el_aviso_tambien_con_movimiento_reducido(self):
        for reducido in ("no-preference", "reduce"):
            with self.subTest(movimiento=reducido):
                contexto, pagina = self.abrir("", reduced_motion=reducido)
                self.primer_clic(pagina)
                pagina.locator(BOTON + ":visible").nth(1).click()
                esperar_hasta(pagina, lambda: pagina.evaluate("document.querySelector('.aviso-descarga').classList.contains('resalte')"), "el resalte")
                estilo = pagina.evaluate("(() => { const s = getComputedStyle(document.querySelector('.aviso-descarga')); return { borde: s.borderTopColor, animacion: s.animationName }; })()")
                self.assertEqual(estilo["borde"], "rgb(226, 180, 92)", "resalte visible (borde dorado) con o sin animación")
                if reducido == "reduce":
                    self.assertEqual(estilo["animacion"], "none")
                else:
                    self.assertEqual(estilo["animacion"], "ad-pulso")
                contexto.close()

    # ---- «Descargar de nuevo»
    def test_descargar_de_nuevo_baja_el_zip_y_cuenta_la_repeticion_con_el_origen(self):
        for ruta, nombre_pagina, idioma in PAGINAS:
            with self.subTest(ruta=ruta or "/"):
                contexto, pagina = self.abrir(ruta + "?utm_campaign=Prueba")
                self.primer_clic(pagina)
                self.assertEqual(pagina.get_attribute(".aviso-descarga .ad-nueva a", "href"), ZIP_FALSO, "al día con version.json")
                pagina.click(".aviso-descarga .ad-nueva a")
                esperar_hasta(pagina, lambda: len(self.zips) >= 2 and len(self.eventos(pagina)) >= 2, "la segunda descarga y su evento")
                pagina.click(".aviso-descarga .ad-nueva a")
                esperar_hasta(pagina, lambda: len(self.zips) >= 3 and len(self.eventos(pagina)) >= 3, "cada clic cuenta")
                eventos = self.eventos(pagina)
                repetida = f"descarga-repetida-{nombre_pagina}-{idioma}-utm-prueba"
                self.assertEqual(eventos[1:], [repetida, repetida])
                self.assertRegex(eventos[0], rf"^descarga-{nombre_pagina}-{idioma}(-\w+)?-utm-prueba$")
                self.assertEqual([e for e in eventos if e.startswith("descarga-") and not e.startswith("descarga-repetida-")], eventos[:1], "ningún descarga-* normal más")
                self.assertTrue(self.aviso_visible(pagina), "el aviso sigue ahí")
                contexto.close()

    def test_descargar_de_nuevo_sin_version_json_usa_el_zip_de_la_plantilla(self):
        contexto, pagina = self.abrir("", version=False)
        self.primer_clic(pagina)
        href = pagina.get_attribute(".aviso-descarga .ad-nueva a", "href")
        self.assertRegex(href, r"^https://github\.com/EusebioG96/ManaLab/releases/download/v(\d+\.\d+\.\d+)/ManaLab-\1-portable\.zip$")
        self.assertEqual(href, pagina.get_attribute(BOTON + ":visible", "href"))
        contexto.close()

    def test_con_skipgc_descarga_y_avisa_pero_no_cuenta_nada(self):
        contexto, pagina = self.abrir("es/", init="try{localStorage.setItem('skipgc','t')}catch(e){}")
        self.primer_clic_sin_eventos(pagina)
        self.assertEqual(self.eventos(pagina), [])
        pagina.click(".aviso-descarga .ad-nueva a")
        esperar_hasta(pagina, lambda: len(self.zips) >= 2, "la descarga de nuevo con skipgc")
        self.assertEqual(self.eventos(pagina), [])
        contexto.close()

    def primer_clic_sin_eventos(self, pagina):
        pagina.locator(BOTON + ":visible").first.click()
        esperar_hasta(pagina, lambda: len(self.zips) >= 1, "la descarga")
        self.esperar_aviso(pagina)

    # ---- nada guardado
    def test_localstorage_sessionstorage_y_cookies_no_cambian_con_el_aviso(self):
        contexto, pagina = self.abrir("")
        volcado = "JSON.stringify({l: {...localStorage}, s: {...sessionStorage}, c: document.cookie})"
        antes = pagina.evaluate(volcado)
        self.assertIn("manalab_origen", antes)   # la única clave que ya pone origen.js
        self.primer_clic(pagina)
        pagina.locator(BOTON + ":visible").nth(1).click()
        esperar_hasta(pagina, lambda: self.foco_en_aviso(pagina), "el segundo clic")
        pagina.click(".aviso-descarga .ad-nueva a")
        esperar_hasta(pagina, lambda: len(self.eventos(pagina)) >= 2, "la repetición")
        pagina.click(".aviso-descarga .ad-cerrar")
        self.assertEqual(pagina.evaluate(volcado), antes)
        contexto.close()

    def test_no_se_cierra_sola_aunque_pase_el_tiempo(self):
        contexto = self.nav.new_context(viewport={"width": 1366, "height": 768})
        pagina = contexto.new_page()
        self.zips, self.bajadas, self.version, self.sin_plantilla = [], [], False, False
        pagina.clock.install()
        pagina.route("**/*", self.ruta_red)
        pagina.goto(f"{self.web.url}/", wait_until="load")
        pagina.locator(BOTON + ":visible").first.click()
        pagina.clock.run_for(120000)   # dos minutos de reloj falso: ningún temporizador de la página debe cerrar el aviso
        self.assertTrue(self.aviso_visible(pagina))
        contexto.close()

    def test_el_estado_no_sobrevive_a_recargar(self):
        contexto, pagina = self.abrir("")
        self.primer_clic(pagina)
        pagina.reload(wait_until="load")
        self.assertFalse(self.aviso_visible(pagina))
        self.primer_clic(pagina)   # tras recargar vuelve a ser un primer clic: descarga y cuenta
        self.assertEqual(len(self.zips), 2)
        contexto.close()

    # ---- cerrar
    def test_el_boton_y_escape_cierran_y_no_se_cierra_sola(self):
        contexto, pagina = self.abrir("es/")
        self.primer_clic(pagina)
        self.assertEqual(pagina.evaluate("document.querySelector('.ad-cerrar').getBoundingClientRect().width"), 44)
        self.assertEqual(pagina.evaluate("document.querySelector('.ad-cerrar').getBoundingClientRect().height"), 44)
        esperar_hasta(pagina, lambda: pagina.evaluate("window.scrollY") > 0, "la página baja sola a «Cómo empezar»")
        self.assertTrue(self.aviso_visible(pagina), "no se cierra sola ni al bajar")
        pagina.click(".aviso-descarga .ad-cerrar")
        self.assertFalse(self.aviso_visible(pagina))
        pagina.locator(BOTON + ":visible").nth(1).click()
        self.esperar_aviso(pagina)
        pagina.keyboard.press("Escape")
        self.assertFalse(self.aviso_visible(pagina))
        # con el foco dentro, al cerrar vuelve al botón (no se queda en un elemento oculto)
        pagina.locator(BOTON + ":visible").nth(1).click()
        esperar_hasta(pagina, lambda: self.foco_en_aviso(pagina), "el foco en el aviso")
        pagina.keyboard.press("Escape")
        self.assertFalse(self.aviso_visible(pagina))
        self.assertEqual(pagina.evaluate("document.activeElement.matches('a[data-descarga]')"), True)
        contexto.close()

    def test_escape_sin_aviso_no_hace_nada(self):
        contexto, pagina = self.abrir("")
        pagina.keyboard.press("Escape")
        self.assertEqual(pagina.locator(".aviso-descarga").count(), 0)
        contexto.close()

    # ---- maqueta
    def test_sin_desborde_horizontal_y_la_tarjeta_cabe_a_768_y_a_1366(self):
        for ancho, alto in ((768, 600), (1366, 768)):
            for ruta, _, idioma in PAGINAS:
                with self.subTest(tamano=f"{ancho}x{alto}", ruta=ruta or "/"):
                    contexto, pagina = self.abrir(ruta, ancho, alto)
                    self.primer_clic(pagina)
                    m = pagina.evaluate("""() => { const r = document.querySelector('.aviso-descarga').getBoundingClientRect(), d = document.documentElement;
                      return { top: r.top, left: r.left, right: r.right, bottom: r.bottom, ancho: r.width, scrollW: d.scrollWidth, innerW: window.innerWidth,
                               sobra: document.querySelector('.aviso-descarga').scrollHeight - document.querySelector('.aviso-descarga').clientHeight }; }""")
                    self.assertLessEqual(m["scrollW"], m["innerW"], "sin desborde horizontal")
                    self.assertLessEqual(m["ancho"], 380.5)
                    self.assertGreaterEqual(m["top"], 0)
                    self.assertGreaterEqual(m["left"], 0)
                    self.assertLessEqual(m["right"], ancho)
                    self.assertLessEqual(m["bottom"], alto)
                    self.assertLessEqual(m["sobra"], 0, f"{idioma}: la tarjeta cabe sin scroll interno a {ancho}x{alto}")
                    contexto.close()

    def test_si_no_cabe_en_alto_hace_scroll_dentro(self):
        contexto, pagina = self.abrir("ja/", 768, 220)
        self.primer_clic(pagina)
        m = pagina.evaluate("(() => { const a = document.querySelector('.aviso-descarga'); const r = a.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, sobra: a.scrollHeight - a.clientHeight, y: getComputedStyle(a).overflowY }; })()")
        self.assertGreaterEqual(m["top"], 0)
        self.assertLessEqual(m["bottom"], 220)
        self.assertGreater(m["sobra"], 0)
        self.assertEqual(m["y"], "auto")
        contexto.close()

    # ---- teléfono
    def test_telefono_no_cambia_nada(self):
        iphone = self.pw.devices["iPhone 13"]
        for ruta, idioma in (("es/", "es"), ("", "en"), ("de/", "de")):
            with self.subTest(ruta=ruta or "/"):
                contexto = self.nav.new_context(**iphone)
                pagina = contexto.new_page()
                self.zips, self.bajadas, self.version, self.sin_plantilla = [], [], True, False
                pagina.add_init_script(ESPIA_CLICS)
                pagina.route("**/*", self.ruta_red)
                pagina.goto(f"{self.web.url}/{ruta}", wait_until="load")
                esperar_hasta(pagina, lambda: pagina.evaluate("document.documentElement.classList.contains('movil')"), "el modo teléfono")
                self.assertEqual(pagina.locator(BOTON + ":visible").count(), 0, "en teléfono los botones ya no son de descarga de ordenador")
                pagina.click(".movil-zip a")
                esperar_hasta(pagina, lambda: len(self.eventos(pagina)) >= 1, "el evento del teléfono")
                self.assertEqual(self.eventos(pagina), [f"descarga-movil-portada-{idioma}-ref-directo"])
                self.assertEqual(pagina.locator(".aviso-descarga").count(), 0)
                self.assertFalse(self.clic_cancelado(pagina)["cancelado"])
                contexto.close()

    def test_si_la_pagina_pasa_a_modo_telefono_con_el_aviso_abierto_se_oculta(self):
        contexto, pagina = self.abrir("", 1040, 800, is_mobile=True, has_touch=True)
        self.primer_clic(pagina)
        pagina.set_viewport_size({"width": 390, "height": 844})
        esperar_hasta(pagina, lambda: pagina.evaluate("document.documentElement.classList.contains('movil')"), "el modo teléfono")
        self.assertFalse(self.aviso_visible(pagina))
        contexto.close()

    # ---- si el aviso falla, la descarga sigue
    def test_si_el_js_del_aviso_falla_la_descarga_sigue_como_hoy(self):
        # la plantilla pierde el botón de cerrar antes de que descarga.js la use: montar el aviso lanza un error
        roto = "document.addEventListener('DOMContentLoaded',function(){var t=document.getElementById('aviso-descarga');t.content.querySelector('.ad-cerrar').remove()})"
        contexto, pagina = self.abrir("", init=roto)
        nombre = pagina.locator(BOTON + ":visible").first.get_attribute("data-goatcounter-click")
        pagina.locator(BOTON + ":visible").first.click()
        esperar_hasta(pagina, lambda: len(self.zips) >= 1 and len(self.eventos(pagina)) >= 1, "la descarga y el evento sin aviso")
        self.assertEqual(self.eventos(pagina), [f"{nombre}-ref-directo"])
        self.assertEqual(pagina.locator(".aviso-descarga").count(), 0, "el aviso a medias se retiró")
        pagina.locator(BOTON + ":visible").nth(1).click()   # sin aviso no se bloquea nada: sigue como hoy
        esperar_hasta(pagina, lambda: len(self.zips) >= 2, "la segunda descarga sigue funcionando")
        self.assertFalse(self.clic_cancelado(pagina)["cancelado"])
        contexto.close()

    def test_una_pagina_sin_la_plantilla_sigue_descargando(self):
        contexto, pagina = self.abrir("", sin_plantilla=True)
        self.assertEqual(pagina.locator("template#aviso-descarga").count(), 0)
        pagina.locator(BOTON + ":visible").first.click()
        esperar_hasta(pagina, lambda: len(self.zips) >= 1, "la descarga")
        pagina.locator(BOTON + ":visible").first.click()
        esperar_hasta(pagina, lambda: len(self.zips) >= 2, "la segunda descarga")
        contexto.close()


if __name__ == "__main__":
    unittest.main()
