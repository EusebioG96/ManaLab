#!/usr/bin/env python3
"""ML-379 (E1, E2, E4) y ML-551 (clases nuevas): origen en el nombre de los eventos de descarga, enlace por correo en la primera pantalla del móvil y /no-contar/.

E1: ``origen.js`` añade ``-utm-<campaña>`` (utm_campaign, o utm_source si no hay) o ``-ref-<clase>`` (x, google, metafy, instagram, chatgpt, ia, bing,
buscador, youtube, twitch, reddit, note, mtgwiki, fandom, directo, otro, según document.referrer) a los eventos ``descarga-*``, ``correo-movil-*`` y ``compartir-movil-*``; el origen se fija con la primera página
vista de la visita (sessionStorage) y se normaliza a [a-z0-9_]. E2: a 375x812 y 390x844 el campo de correo y su botón se ven enteros en
la primera pantalla de las cuatro portadas, justo tras el título y antes de la frase y del botón de descarga. E4: ``/no-contar/`` pone o quita
``skipgc`` en localStorage, no se enlaza ni está en el sitemap, no carga GoatCounter, y el código propio no cuenta con la marca puesta.

Las pruebas con navegador usan Playwright y un count.js falso (copia de lo que hace el de GoatCounter: lee ``data-goatcounter-click`` al
hacer clic y se calla con ``skipgc``). Se saltan si Playwright o Chromium no están.

Uso:  python3 tools/test_origen_eventos.py
"""
import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_web  # noqa: E402
from test_pagina_learn_navegador import Servidor  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # silencio: sin Playwright las pruebas de navegador se saltan
    sync_playwright = None

RAIZ = construir_web.RAIZ
PORTADAS = {"en": "index.html", "es": "es/index.html", "pt": "pt/index.html", "ja": "ja/index.html"}
TAMANOS = ((375, 812), (390, 844))
CORREO_URL = construir_web.URL_ENLACE_CORREO
# ML-551: un caso por dominio de origen.js. El primero de cada clase es el que además se prueba con un clic de verdad.
CLASES = {
    "x": ["https://t.co/abc", "https://x.com/", "https://twitter.com/manalab", "android-app://com.twitter.android/"],
    "google": ["https://www.google.com/", "https://www.google.es/search?q=a", "https://www.google.co.jp/", "https://news.google.com/",
               "android-app://com.google.android.googlequicksearchbox/"],
    "metafy": ["https://metafy.gg/@manalab"],
    "instagram": ["https://l.instagram.com/?u=1", "https://www.instagram.com/", "android-app://com.instagram.android/"],
    "chatgpt": ["https://chatgpt.com/", "https://chat.openai.com/", "android-app://com.openai.chatgpt/"],
    "ia": ["https://gemini.google.com/", "https://www.perplexity.ai/", "https://perplexity.ai/", "https://copilot.microsoft.com/",
           "https://m365.copilot.cloud.microsoft/", "https://copilot.cloud.microsoft/", "https://edgeservices.bing.com/", "https://claude.ai/",
           "android-app://ai.perplexity.app.android/", "android-app://com.google.android.apps.bard/", "android-app://com.microsoft.copilot/",
           "android-app://com.anthropic.claude/"],
    "bing": ["https://www.bing.com/", "https://cn.bing.com/", "https://bing.com/", "android-app://com.microsoft.bing/"],
    "buscador": ["https://duckduckgo.com/", "https://search.yahoo.com/", "https://es.search.yahoo.com/", "https://r.search.yahoo.com/",
                 "https://search.yahoo.co.jp/", "https://search.brave.com/", "https://www.ecosia.org/", "https://www.startpage.com/",
                 "https://www.qwant.com/", "https://kagi.com/", "https://www.baidu.com/", "https://ya.ru/", "https://yandex.ru/", "https://yandex.com/",
                 "https://yandex.com.tr/", "https://yandex.kz/", "https://yandex.by/", "https://search.naver.com/", "https://m.search.naver.com/",
                 "https://search.daum.net/", "https://search.goo.ne.jp/", "https://search.biglobe.ne.jp/", "https://search.nifty.com/",
                 "https://search.auone.jp/", "https://websearch.rakuten.co.jp/", "https://search.seznam.cz/", "https://search.aol.com/",
                 "android-app://com.duckduckgo.mobile.android/", "android-app://jp.co.yahoo.android.yjtop/"],
    "youtube": ["https://www.youtube.com/", "https://m.youtube.com/", "https://youtu.be/", "android-app://com.google.android.youtube/"],
    "twitch": ["https://www.twitch.tv/", "android-app://tv.twitch.android.app/"],
    "reddit": ["https://www.reddit.com/", "https://out.reddit.com/", "https://old.reddit.com/", "https://redd.it/", "android-app://com.reddit.frontpage/"],
    "note": ["https://note.com/"],
    "mtgwiki": ["http://mtgwiki.com/", "http://www.mtgwiki.com/"],
    "fandom": ["https://mtg.fandom.com/", "https://www.fandom.com/"],
    # parecidos que no son: otro dominio con el mismo final o principio, las demás páginas de un portal, y apps que no son el buscador
    "otro": ["https://example.org/blog", "https://evilgoogle.com/", "https://chatgpt.com.example.org/", "https://notchatgpt.com/", "https://evernote.com/",
             "https://openai.com/", "https://www.microsoft.com/", "https://mail.yahoo.co.jp/", "https://news.yahoo.co.jp/", "https://blog.naver.com/",
             "https://notbing.com/", "https://research.yahoo.com/", "android-app://com.google.android.gm/", "android-app://com.example/",
             "android-app://constructor/"],
    "directo": ["", None, "https://manalab.es/es/", "no es una dirección"],
}
# Lo que hace count.js de GoatCounter con los eventos: filtra con skipgc, lee el nombre al hacer clic y manda path y título.
CONTADOR_FALSO = """(function(){window.__eventos=[];var g=window.goatcounter=window.goatcounter||{};
g.filter=function(){try{if(localStorage.getItem('skipgc')==='t')return 'skipgc'}catch(e){}return false};
g.count=function(v){if(g.filter())return;window.__eventos.push({path:v.path,title:v.title})};
function enlazar(){document.querySelectorAll('*[data-goatcounter-click]').forEach(function(el){if(el.dataset.goatcounterBound)return;
var f=function(){g.count({event:true,path:el.dataset.goatcounterClick,title:el.dataset.goatcounterTitle||''})};
el.addEventListener('click',f,false);el.addEventListener('auxclick',f,false);el.dataset.goatcounterBound='true'})}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',enlazar);else enlazar()})();"""


def _paginas_con_goatcounter():
    return sorted(p for p in RAIZ.rglob("*.html") if not {".git", "plantillas", "docs", "tools"} & set(p.relative_to(RAIZ).parts)
                  and "gc.zgo.at/count.js" in p.read_text(encoding="utf-8"))


def _host(referente: str | None) -> str:
    return urlsplit(referente or "").hostname or ""


def _alternativas(patron: str) -> list[str]:
    """Los dominios sueltos de una regla de origen.js: abre los paréntesis de «a\\.(b|c)» hasta que no queda ninguno."""
    pendientes, listos = [patron.removeprefix(r"(^|\.)").removesuffix("$")], []
    while pendientes:
        texto = pendientes.pop()
        grupo = re.search(r"\(([^()]*)\)", texto)
        if grupo is None:
            listos.append(texto)
            continue
        pendientes += [texto[:grupo.start()] + opcion + texto[grupo.end():] for opcion in grupo[1].split("|")]
    return listos


class TestPaginasEstaticas(unittest.TestCase):
    def test_origen_js_va_antes_de_goatcounter_en_todas_las_paginas_que_cuentan(self):
        paginas = _paginas_con_goatcounter()
        self.assertGreaterEqual(len(paginas), 30)
        for ruta in paginas:
            html = ruta.read_text(encoding="utf-8")
            with self.subTest(pagina=ruta.relative_to(RAIZ).as_posix()):
                self.assertEqual(html.count('src="/origen.js"'), 1)
                self.assertLess(html.index('src="/origen.js"'), html.index("gc.zgo.at/count.js"))

    def test_descarga_js_pide_el_nombre_a_origen_js_y_respeta_skipgc(self):
        js = (RAIZ / "descarga.js").read_text(encoding="utf-8")
        self.assertIn("window.manalabOrigen", js)
        self.assertIn("o.de(ruta)", js)
        self.assertIn('getItem("skipgc") === "t"', js)

    def test_origen_js_es_el_unico_sitio_que_arma_el_origen(self):
        for ruta in RAIZ.glob("*.js"):
            if ruta.name != "origen.js":
                self.assertNotIn("utm_campaign", ruta.read_text(encoding="utf-8"), ruta.name)

    def test_cada_dominio_y_app_de_origen_js_tiene_su_caso(self):
        """Quien añada un dominio a origen.js tiene que añadir su caso a CLASES (y con la misma clase)."""
        js = (RAIZ / "origen.js").read_text(encoding="utf-8")
        for app, clase in re.findall(r'"([a-z0-9.]+\.[a-z0-9.]+)": "([a-z]+)"', js):
            self.assertIn(f"android-app://{app}/", CLASES[clase])
        reglas = re.findall(r'\["([a-z]+)", /(.+)/\]', js)
        self.assertEqual({clase for clase, _ in reglas} | {"otro", "directo"}, set(CLASES))
        for clase, patron in reglas:
            for dominio in _alternativas(patron):
                with self.subTest(clase=clase, dominio=dominio):
                    self.assertTrue(any(re.search(rf"(^|\.){dominio}$", _host(r)) for r in CLASES[clase]), "falta su caso")

    def test_no_contar_no_esta_enlazada_ni_en_el_sitemap_ni_cuenta(self):
        pagina = (RAIZ / "no-contar" / "index.html").read_text(encoding="utf-8")
        self.assertRegex(pagina, r'<meta content="noindex, nofollow" name="robots"/>')
        self.assertNotIn("goatcounter", pagina)
        self.assertNotIn("gc.zgo.at", pagina)
        self.assertNotIn("no-contar", (RAIZ / "sitemap.xml").read_text(encoding="utf-8"))
        for ruta in RAIZ.rglob("*.html"):
            if {".git", "plantillas", "docs", "tools", "no-contar"} & set(ruta.relative_to(RAIZ).parts):
                continue
            self.assertNotIn("no-contar", ruta.read_text(encoding="utf-8"), f"{ruta.relative_to(RAIZ)} enlaza /no-contar/")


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

    def abrir(self, ruta: str, ancho: int = 1040, alto: int = 800, movil: bool = False, referente: str | None = None):
        contexto = self.nav.new_context(viewport={"width": ancho, "height": alto}, is_mobile=movil, has_touch=movil, device_scale_factor=2 if movil else 1)
        pagina = contexto.new_page()
        pagina.route("**/*", self.ruta_red)
        pagina.goto(f"{self.web.url}/{ruta}", wait_until="load", referer=referente)
        return contexto, pagina

    def ruta_red(self, r):
        """Todo lo de fuera se aborta; GoatCounter es el contador falso y el ZIP una descarga de verdad (la página no navega)."""
        url = r.request.url
        if "gc.zgo.at/count.js" in url:
            return r.fulfill(status=200, content_type="application/javascript", body=CONTADOR_FALSO)
        if url.endswith("-portable.zip"):
            return r.fulfill(status=200, headers={"Content-Disposition": "attachment; filename=manalab.zip"}, body="zip")
        if url == CORREO_URL:
            return r.fulfill(status=204, body="")
        return r.continue_() if url.startswith(self.web.url) else r.abort()

    def evento_del_boton_hero(self, ruta: str, referente: str | None = None) -> str:
        contexto, pagina = self.abrir(ruta, referente=referente)
        pagina.click(".actions a[data-descarga]")
        nombre = pagina.evaluate("window.__eventos[0].path")
        self.assertEqual(nombre, pagina.evaluate("window.__eventos[0].title"))
        contexto.close()
        return nombre

    def test_utm_campaign_va_en_el_nombre(self):
        self.assertEqual(self.evento_del_boton_hero("ja/index.html?utm_source=x&utm_campaign=Black-Friday%202026"),
                         "descarga-portada-ja-hero-utm-black_friday_2026")

    def test_sin_campaña_se_usa_utm_source(self):
        self.assertEqual(self.evento_del_boton_hero("index.html?utm_source=Instagram"), "descarga-portada-en-hero-utm-instagram")

    def test_clase_del_referente(self):
        """Un clic de verdad por clase: el navegador manda el referente y el nombre del evento lleva la clase."""
        for clase, referentes in CLASES.items():
            referente = referentes[0] or None
            with self.subTest(referente=referente):
                self.assertEqual(self.evento_del_boton_hero("es/index.html", referente), f"descarga-portada-es-hero-ref-{clase}")

    def test_cada_dominio_y_cada_app_tiene_su_clase(self):
        contexto, pagina = self.abrir("index.html")
        calcular = "([r]) => window.manalabOrigen.calcular('', r, 'manalab.es')"
        for clase, referentes in CLASES.items():
            for referente in referentes:
                with self.subTest(referente=referente):
                    self.assertEqual(pagina.evaluate(calcular, [referente]), f"ref-{clase}")
        contexto.close()

    def test_la_campana_manda_sobre_el_referente_nuevo(self):
        self.assertEqual(self.evento_del_boton_hero("index.html?utm_campaign=lanzamiento", "https://chatgpt.com/"),
                         "descarga-portada-en-hero-utm-lanzamiento")

    def test_normaliza_y_limita_la_longitud(self):
        nombre = self.evento_del_boton_hero("index.html?utm_campaign=" + "Ñandú!!%20" + "a" * 80)
        self.assertRegex(nombre, r"^descarga-portada-en-hero-utm-[a-z0-9_]{1,30}$")
        self.assertEqual(self.evento_del_boton_hero("index.html?utm_campaign=%3Cscript%3E"), "descarga-portada-en-hero-utm-script")
        # sin nada aprovechable en la campaña se cae al referente
        self.assertEqual(self.evento_del_boton_hero("index.html?utm_campaign=%21%21%21"), "descarga-portada-en-hero-ref-directo")

    def test_la_descarga_desde_otra_pagina_conserva_el_origen_de_la_primera(self):
        contexto, pagina = self.abrir("index.html?utm_campaign=lanzamiento", referente="https://t.co/x")
        pagina.goto(f"{self.web.url}/es/magic-online/", wait_until="load")   # otra página de la misma visita, sin parámetros
        pagina.click("a[data-descarga]")
        self.assertRegex(pagina.evaluate("window.__eventos[0].path"), r"^descarga-magic-online-es(-\w+)?-utm-lanzamiento$")
        contexto.close()

    def test_sin_sessionstorage_sigue_funcionando(self):
        contexto = self.nav.new_context()
        pagina = contexto.new_page()
        pagina.add_init_script("Object.defineProperty(window,'sessionStorage',{get(){throw new Error('bloqueado')}})")
        pagina.route("**/*", self.ruta_red)
        pagina.goto(f"{self.web.url}/index.html?utm_campaign=sin_almacen", wait_until="load")
        pagina.click(".actions a[data-descarga]")
        self.assertEqual(pagina.evaluate("window.__eventos[0].path"), "descarga-portada-en-hero-utm-sin_almacen")
        contexto.close()

    def test_lo_que_no_es_descarga_no_cambia(self):
        contexto, pagina = self.abrir("index.html?utm_campaign=bf")
        pagina.click("a[data-goatcounter-click=apoyo]", no_wait_after=True)
        self.assertEqual(pagina.evaluate("window.__eventos[0].path"), "apoyo")
        contexto.close()

    def test_telefono_correo_zip_y_compartir_llevan_el_origen(self):
        contexto, pagina = self.abrir("pt/index.html?utm_campaign=tiktok", 390, 844, movil=True)
        pagina.fill(".movil-correo input", "alguien@example.com")
        pagina.click(".movil-correo button")
        pagina.wait_for_function("window.__eventos.length >= 1")
        self.assertEqual(pagina.evaluate("window.__eventos[0].path"), "correo-movil-portada-pt-utm-tiktok")
        self.assertEqual(pagina.evaluate("window.__eventos[0].title"), "correo-movil-portada-pt-utm-tiktok")
        pagina.click(".movil-zip a")
        self.assertEqual(pagina.evaluate("window.__eventos[1].path"), "descarga-movil-portada-pt-utm-tiktok")
        contexto.close()

    def test_con_skipgc_ni_los_eventos_propios_ni_los_de_count_js_cuentan(self):
        contexto, pagina = self.abrir("index.html")
        pagina.evaluate("localStorage.setItem('skipgc','t')")
        pagina.click(".actions a[data-descarga]")
        self.assertEqual(pagina.evaluate("window.__eventos.length"), 0)
        contexto.close()
        contexto, pagina = self.abrir("es/index.html", 390, 844, movil=True)
        pagina.evaluate("localStorage.setItem('skipgc','t')")
        pagina.fill(".movil-correo input", "alguien@example.com")
        pagina.click(".movil-correo button")
        pagina.wait_for_selector(".movil-correo-estado:not(:empty)")
        # el contador falso de GoatCounter también se calla, así que se espía directamente la llamada de descarga.js
        pagina.evaluate("window.__llamadas=0; var c=window.goatcounter.count; window.goatcounter.count=function(v){window.__llamadas++; return c(v)}; 0")
        pagina.click(".movil-zip a")
        self.assertEqual(pagina.evaluate("window.__llamadas"), 0, "descarga.js llamó a goatcounter.count con skipgc puesto")
        contexto.close()

    def test_no_contar_pone_y_quita_la_marca_y_muestra_el_estado(self):
        contexto, pagina = self.abrir("no-contar/")
        self.assertIn("SÍ se cuentan", pagina.inner_text("#estado"))
        pagina.click("#cambiar")
        self.assertEqual(pagina.evaluate("localStorage.getItem('skipgc')"), "t")
        self.assertIn("NO se cuentan", pagina.inner_text("#estado"))
        pagina.reload()
        self.assertIn("NO se cuentan", pagina.inner_text("#estado"))
        pagina.click("#cambiar")
        self.assertIsNone(pagina.evaluate("localStorage.getItem('skipgc')"))
        self.assertIn("SÍ se cuentan", pagina.inner_text("#estado"))
        contexto.close()

    def test_no_contar_avisa_si_el_navegador_no_guarda(self):
        contexto = self.nav.new_context()
        pagina = contexto.new_page()
        pagina.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('bloqueado')}})")
        pagina.goto(f"{self.web.url}/no-contar/", wait_until="load")
        self.assertIn("No se puede guardar", pagina.inner_text("#estado"))
        self.assertTrue(pagina.is_hidden("#cambiar"))
        contexto.close()

    def test_correo_en_la_primera_pantalla_del_telefono_en_los_cuatro_idiomas(self):
        for idioma, ruta in PORTADAS.items():
            for ancho, alto in TAMANOS:
                with self.subTest(idioma=idioma, tamano=f"{ancho}x{alto}"):
                    contexto, pagina = self.abrir(ruta, ancho, alto, movil=True)
                    m = pagina.evaluate("""() => { const r = s => document.querySelector(s).getBoundingClientRect();
                      const c = r('.movil-caja'), k = r('[data-compartir]'), f = r('.movil-correo'), b = r('.movil-correo button'), h = r('h1'), s = r("p.lead");
                      return { cTop: c.top, kBottom: k.bottom, fTop: f.top, bBottom: b.bottom, hBottom: h.bottom, sTop: s.top, ancho: document.documentElement.scrollWidth,
                               titulo: getComputedStyle(document.querySelector('.movil-tit')).display }; }""")
                    self.assertLessEqual(m["bBottom"], alto - 120, "el botón de enviar debe verse aun con las barras del navegador")   # ~120 px de barras
                    self.assertGreaterEqual(m["cTop"], m["hBottom"], "la caja va después del título")
                    self.assertLessEqual(m["cTop"] - m["hBottom"], 40, "la caja va justo tras el título")
                    self.assertLessEqual(m["kBottom"], m["fTop"], "ML-490: el botón de compartir va antes del formulario de correo")
                    self.assertLessEqual(m["bBottom"], m["sTop"], "el bloque va antes de la frase de la portada")
                    self.assertNotEqual(m["titulo"], "none", "ML-490: con el botón de compartir delante, el título de la caja se ve")
                    self.assertLessEqual(m["ancho"], ancho)
                    contexto.close()

    def test_en_ordenador_no_hay_bloque_de_correo_y_el_orden_no_cambia(self):
        for ruta in PORTADAS.values():
            contexto, pagina = self.abrir(ruta, 1040, 800)
            self.assertEqual(pagina.locator(".movil-correo").count(), 0)
            self.assertEqual(pagina.evaluate("document.querySelector('[data-movil-aqui]').getBoundingClientRect().height"), 0)
            contexto.close()


if __name__ == "__main__":
    unittest.main()
