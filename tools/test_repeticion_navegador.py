#!/usr/bin/env python3
"""ML-553: la página que abre una partida .manalab, en un navegador de verdad. Sin red: la web se sirve desde el disco como manalab.es y lo de
fuera se intercepta. Las partidas son inventadas (partidas_de_prueba.py).

Se prueba en los motores que Playwright tenga instalados (Chromium, Firefox, WebKit); los que falten se saltan y se dice cuáles.

Uso:  python3 tools/test_repeticion_navegador.py
"""
import copy
import gzip
import json
import mimetypes
import re
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_repeticion  # noqa: E402
import partidas_de_prueba as pruebas  # noqa: E402
from navegador_comun import esperar_hasta, esperar_pagina_estable  # noqa: E402
from test_repeticion_paginas import copia_con_ejemplos  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # silencio: sin Playwright las pruebas de navegador se saltan
    sync_playwright = None

RAIZ = Path(__file__).resolve().parent.parent
SITIO = "https://manalab.es"
RUTAS = construir_repeticion.RUTAS
ANCHOS = ((390, 844, True), (1366, 768, False), (1920, 1080, False))
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="146" height="204"><rect width="146" height="204" fill="#445"/></svg>'
CONTADOR = "https://manalab.goatcounter.com/count"
NOMBRE = "Zoltanito"
MB = 1024 * 1024


class Base(unittest.TestCase):
    motor = "chromium"
    raiz = RAIZ   # la carpeta que se sirve como manalab.es

    @classmethod
    def setUpClass(cls):
        if sync_playwright is None:
            raise unittest.SkipTest("hace falta playwright")
        cls.pw = sync_playwright().start()
        try:
            cls.nav = getattr(cls.pw, cls.motor).launch()
        except Exception as error:  # noqa: BLE001  silencio: el motor no está instalado y se dice al saltar la prueba
            cls.pw.stop()
            raise unittest.SkipTest(f"sin {cls.motor}: {str(error).splitlines()[0]}")

    @classmethod
    def tearDownClass(cls):
        cls.nav.close()
        cls.pw.stop()

    def abrir(self, idioma: str = "es", ancho: int = 1366, alto: int = 768, movil: bool = False, guion: str = "", cola: str = ""):
        """La página de ``idioma`` recién cargada. Deja en ``self`` lo pedido (``peticiones``) y los fallos de guion (``fallos``)."""
        opciones = {"viewport": {"width": ancho, "height": alto}, "has_touch": movil}
        if movil and self.motor != "firefox":   # Firefox no sabe imitar un teléfono
            opciones["is_mobile"] = True
        contexto = self.nav.new_context(**opciones)
        self.addCleanup(contexto.close)
        pagina = contexto.new_page()
        self.peticiones, self.fallos = [], []
        pagina.on("pageerror", lambda e: self.fallos.append(str(e)))
        pagina.on("console", lambda m: self.fallos.append(m.text) if "Content Security Policy" in m.text or "TrustedHTML" in m.text else None)
        pagina.route("**/*", self.atender)
        if guion:
            pagina.add_init_script(guion)
        pagina.goto(SITIO + RUTAS[idioma] + cola, wait_until="load")
        esperar_pagina_estable(pagina)
        return pagina

    def atender(self, ruta):
        peticion = ruta.request
        self.peticiones.append(peticion)
        url = urlparse(peticion.url)
        if url.netloc == "manalab.es":
            archivo = self.raiz / (url.path.lstrip("/") + ("index.html" if url.path.endswith("/") else ""))
            if not archivo.is_file():
                return ruta.fulfill(status=404, body="")
            return ruta.fulfill(status=200, body=archivo.read_bytes(), content_type=mimetypes.guess_type(archivo.name)[0] or "application/octet-stream")
        if url.path.endswith("-portable.zip"):
            return ruta.fulfill(status=200, headers={"Content-Disposition": "attachment; filename=manalab.zip"}, body="zip")
        return ruta.fulfill(status=200, body=SVG, content_type="image/svg+xml")

    def fuera(self) -> list:
        return [p for p in self.peticiones if urlparse(p.url).netloc != "manalab.es"]

    def eventos(self) -> list[str]:
        return [parse_qs(urlparse(p.url).query)["p"][0] for p in self.peticiones if p.url.startswith(CONTADOR)]

    @staticmethod
    def dar(pagina, contenido, nombre: str = "partida.manalab"):
        datos = contenido if isinstance(contenido, bytes) else pruebas.empaquetar(contenido)
        pagina.set_input_files("input[type=file]", {"name": nombre, "mimeType": "application/octet-stream", "buffer": datos})

    def ver(self, pagina, contenido, **mas):
        self.dar(pagina, contenido, **mas)
        pagina.wait_for_selector(".rep-sup")

    def aviso(self, pagina, contenido) -> str:
        self.dar(pagina, contenido)
        pagina.wait_for_selector("[data-rep=aviso]:not([hidden])")
        return pagina.inner_text("[data-rep=aviso]")

    def sin_desplazamiento_lateral(self, pagina):
        self.assertLessEqual(pagina.evaluate("document.documentElement.scrollWidth"), pagina.evaluate("innerWidth"), "la página se desplaza de lado")

    def quieta(self, pagina):
        """Espera a que acabe el desplazamiento suave hasta la mesa que sigue a abrir un archivo."""
        pagina.evaluate("""() => new Promise((listo) => { let y = -1, veces = 0;
            const mirar = () => { veces = scrollY === y ? veces + 1 : 0; y = scrollY; if (veces > 10) listo(); else requestAnimationFrame(mirar); }; mirar(); })""")

    def recorrer(self, pagina) -> list[str]:
        """Avanza hasta el último paso y devuelve lo que anuncia cada uno."""
        anuncios = [pagina.text_content(".rep-tit [role=status]")]
        while pagina.is_enabled(".rep-cab .primario"):
            pagina.click(".rep-cab .primario")
            anuncios.append(pagina.text_content(".rep-tit [role=status]"))
            self.sin_desplazamiento_lateral(pagina)
        return anuncios


class PartidasEnteras:
    """Se repite en cada motor: ver las dos partidas enteras a los tres anchos."""

    def test_arena_y_magic_online_se_ven_enteras_a_390_1366_y_1920(self):
        for ancho, alto, movil in ANCHOS:
            for nombre, partida, pasos in (("arena", pruebas.arena(), 20), ("mtgo", pruebas.mtgo(), 17), ("por turnos", pruebas.sin_eventos(pruebas.arena()), 5)):
                with self.subTest(partida=nombre, ancho=ancho):
                    pagina = self.abrir("es", ancho, alto, movil)
                    self.ver(pagina, pruebas.documento(partida))
                    self.assertEqual(len(self.recorrer(pagina)), pasos)
                    pagina.click("[data-vista=resumen]")
                    pagina.wait_for_selector(".rep-resumen")
                    self.sin_desplazamiento_lateral(pagina)
                    self.assertEqual(self.fallos, [])


class TestEnChromium(PartidasEnteras, Base):
    motor = "chromium"


class TestEnFirefox(PartidasEnteras, Base):
    motor = "firefox"


class TestEnWebKit(PartidasEnteras, Base):
    motor = "webkit"


class TestLoQueSeVe(Base):
    def test_las_frases_de_arena(self):
        pagina = self.abrir("es")
        self.ver(pagina, pruebas.documento(pruebas.arena()))
        frases = [a.split(". ", 1)[1] for a in self.recorrer(pagina)]
        self.assertEqual(frases, [
            "Mano inicial", "Mulligan 1: nueva mano", "Empieza tu turno 1", "Juegas Forest", "Lanzas Llanowar Elves", "Se resuelve Llanowar Elves",
            "Llanowar Elves recibe contadores (+1 +1/+1)", "Empieza el turno 2 del rival", "El rival roba una carta",
            "El rival lanza Lightning Bolt · Lightning Bolt apunta a Llanowar Elves", "Llanowar Elves muere por daño", "Fin del turno", "Empieza tu turno 3",
            "Atacas con Omnath, Locus of Creation", "Grizzly Bears bloquea a Omnath, Locus of Creation", "Omnath, Locus of Creation hace 4 de daño al rival",
            "Vida del rival: 20 → 16", "Se crea la ficha Elemental", "Forest es exiliada", "Final · Victoria"])

    def test_las_frases_de_magic_online_sin_nombres_y_en_los_cuatro_idiomas(self):
        esperadas = {"es": ["Endurance hace 3 de daño al rival", "Rival: otro evento", "Endurance recibe contadores (+1 aturdimiento)", "Windswept Heath es sacrificada"],
                     "en": ["Endurance deals 3 damage to the opponent", "Opponent: other event", "Endurance gets counters (+1 stun)"],
                     "pt": ["Endurance causa 3 de dano ao oponente", "Oponente: outro evento", "Endurance recebe marcadores (+1 atordoamento)"],
                     "ja": ["Enduranceが相手に3点のダメージを与える", "相手：その他のイベント", "Enduranceにカウンターが置かれる（+1 麻痺）"]}
        for idioma, frases in esperadas.items():
            with self.subTest(idioma=idioma):
                pagina = self.abrir(idioma)
                self.ver(pagina, pruebas.documento(pruebas.mtgo()))
                todo = "\n".join(self.recorrer(pagina))
                for frase in frases:
                    self.assertIn(frase, todo)
                html = pagina.evaluate("document.documentElement.outerHTML")
                self.assertNotIn("undefined", html)
                for nombre in (pruebas.YO, pruebas.RIVAL, "Zutanito"):
                    self.assertNotIn(nombre, todo + html)

    def test_la_mesa_cambia_con_cada_paso_y_los_jugadores_son_tu_y_rival(self):
        pagina = self.abrir("es")
        self.ver(pagina, pruebas.documento(pruebas.arena()))
        self.assertEqual(pagina.eval_on_selector_all(".rj-nom", "x => x.map(e => e.textContent)"), ["Rival", "Tú"])
        pagina.click(".rh.k-ataque")
        self.assertEqual(pagina.get_attribute(".rt.yo .permanentes .cp", "title"), "Omnath, Locus of Creation · girada")
        self.assertEqual(pagina.locator(".rt.yo .cp.ataca").count(), 1)
        pagina.click(".rl-seg >> nth=17")
        self.assertEqual(pagina.eval_on_selector_all(".rt.yo .permanentes .cp", "x => x.map(e => e.title.split(' · ')[0])"), ["Elemental", "Omnath, Locus of Creation"], "por nombre")
        pagina.click("[data-zona=cementerio_yo]")
        self.assertEqual(pagina.get_attribute(".rz-panel .cp", "title"), "Llanowar Elves")
        pagina.click(".rh.k-fin")
        self.assertEqual(pagina.eval_on_selector_all(".rj-vida b", "x => x.map(e => e.textContent)"), ["16", "20"])

    def test_al_abrirla_la_mesa_queda_entera_a_la_vista(self):
        pagina = self.abrir("es")
        self.ver(pagina, pruebas.documento(pruebas.arena()))
        arriba = lambda: pagina.evaluate("document.querySelector('.rep-mesa').getBoundingClientRect().top - document.querySelector('.cab').getBoundingClientRect().bottom")  # noqa: E731
        esperar_hasta(pagina, lambda: 0 <= arriba() < 40, "la mesa queda justo debajo de la cabecera", 5000)
        pagina.wait_for_timeout(400)
        self.assertTrue(0 <= arriba() < 40, arriba())
        self.assertLess(pagina.evaluate("document.querySelector('.rep-sup').getBoundingClientRect().bottom"), 768, "los controles también")

    def test_teclado_reproduccion_y_carta_ampliada(self):
        pagina = self.abrir("es")
        self.ver(pagina, pruebas.documento(pruebas.arena()))
        pagina.wait_for_function("() => document.querySelector('.rep').getBoundingClientRect().top < 200")
        paso = lambda: int(re.search(r"\d+", pagina.text_content(".rep-tit [role=status]")).group())  # noqa: E731
        pagina.keyboard.press("ArrowRight")
        self.assertEqual(paso(), 2)
        pagina.keyboard.press("Shift+ArrowRight")
        self.assertEqual(paso(), 3)
        pagina.keyboard.press("Shift+ArrowRight")
        self.assertEqual(paso(), 8)
        pagina.keyboard.press("Shift+ArrowLeft")
        self.assertEqual(paso(), 3)
        pagina.select_option(".rep-vel", "4")
        pagina.click(".rep-reproducir")
        esperar_hasta(pagina, lambda: paso() >= 5, "la reproducción avanza")
        pagina.click(".rep-reproducir")
        pagina.locator(".rt.yo .cp").first.click()
        pagina.wait_for_selector(".rep-zoom.fijo img")
        pagina.keyboard.press("Tab")
        self.assertEqual(pagina.evaluate("document.activeElement.textContent"), "Cerrar", "el foco no sale de la carta ampliada")
        pagina.keyboard.press("Escape")
        self.assertTrue(pagina.is_hidden(".rep-zoom"))

    def test_en_el_telefono_los_contadores_de_dos_cartas_juntas_no_se_pisan(self):
        partida = pruebas.arena()
        con_ctr = [{"n": n, "g": 90100 + i, "i": 100 + i, "criatura": 1, "pt": "2/2", "ctr": {clase: 2}} for i, (n, clase) in enumerate((("Bayou Groff", "1"), ("Grizzly Bears", "7"), ("Runeclaw Bear", "1")))]
        partida["detalle"]["eventos"][0]["d"]["cy"] = {"+": con_ctr}
        pagina = self.abrir("es", 390, 844, movil=True)
        self.ver(pagina, pruebas.documento(partida))
        pagina.click(".rl-seg >> nth=2")
        self.assertEqual(pagina.eval_on_selector_all(".rt.yo .cp-ctr", "x => x.map(e => e.innerText)"), ["+2", "×2", "+2"])
        cajas = pagina.eval_on_selector_all(".rt.yo .cp-ctr", "x => x.map(e => { const r = e.getBoundingClientRect(); return [r.left, r.right]; })")
        for izquierda, derecha in zip(cajas, cajas[1:]):
            self.assertLessEqual(izquierda[1], derecha[0])
        # las dos medidas de una vez: la página aún puede estar bajando hasta la mesa
        tapan = pagina.eval_on_selector_all(".rt.yo .cp:has(.cp-ctr)", """x => x.map(e => e.querySelector('.cp-ctr').getBoundingClientRect().bottom
            - e.querySelector('.cp-pt').getBoundingClientRect().top)""")
        self.assertEqual(len(tapan), 3)
        self.assertLessEqual(max(tapan), 1, "el contador no tapa la fuerza y la resistencia")
        self.assertIn("contador ×2", pagina.get_attribute(".rt.yo .cp >> nth=1", "title"), "el nombre entero sigue en la carta")

    def test_cada_carta_de_la_mesa_responde_al_clic(self):
        """La mesa inclinada pasa a 3D bajo el ratón: ninguna carta puede perder el clic en ese momento."""
        pagina = self.abrir("es")
        self.ver(pagina, pruebas.documento(pruebas.arena()))
        self.quieta(pagina)
        pagina.evaluate("document.documentElement.style.scrollBehavior = 'auto'")   # que Playwright no pulse con la página moviéndose
        probadas = 0
        while pagina.is_enabled(".rep-cab .primario"):
            for k in range(pagina.locator(".mesa-tapete .cp").count()):
                carta = pagina.locator(".mesa-tapete .cp").nth(k)
                titulo = carta.get_attribute("title").split(" · ")[0]
                carta.hover()
                pagina.mouse.down()
                pagina.mouse.up()
                pagina.wait_for_selector(".rep-zoom.fijo")
                self.assertEqual(pagina.inner_text(".rep-zoom-pie span"), titulo)
                pagina.keyboard.press("Escape")
                probadas += 1
            pagina.click(".rep-cab .primario")
        self.assertGreater(probadas, 20)

    def test_varias_partidas_dan_un_selector_y_una_sola_no(self):
        pagina = self.abrir("es")
        self.ver(pagina, pruebas.documento(pruebas.arena()))
        self.assertTrue(pagina.is_hidden("[data-rep=eleccion]"))
        repetida, otra, mtgo = pruebas.arena(1), pruebas.arena(2, resultado="derrota"), pruebas.mtgo()
        self.ver(pagina, pruebas.documento(otra, pruebas.arena(1), repetida, mtgo))
        pagina.wait_for_selector("[data-rep=selector] optgroup", state="attached")
        self.assertEqual(pagina.eval_on_selector_all("[data-rep=selector] option", "x => x.map(e => e.textContent)"),
                         ["Partida 1 · Victoria", "Partida 2 · Derrota", "Partida 1 · Derrota"])
        self.assertEqual(pagina.eval_on_selector_all("[data-rep=selector] optgroup", "x => x.map(e => e.label)"),
                         ["Encuentro 1 · MTG Arena · Standard · 30 nov 2026", "Encuentro 2 · Magic Online · Modern · 30 nov 2026"])
        pagina.select_option("[data-rep=selector]", "2")
        self.assertIn("de 17", pagina.text_content(".rep-tit [role=status]"))

    def test_las_notas_y_los_coaches_no_se_ensenan(self):
        partida = pruebas.arena()
        partida["notas"] = {"etiquetas": ["Secretisimo"], "nota": "Secretisimo", "nota_coach": "Secretisimo", "decisiva": True}
        partida["coaches"] = [{"coach": "Secretisimo", "texto": "Secretisimo", "pasos": {"T1e1": "Secretisimo"}}]
        pagina = self.abrir("es")
        self.ver(pagina, pruebas.documento(partida))
        self.recorrer(pagina)
        self.assertNotIn("Secretisimo", pagina.evaluate("document.documentElement.outerHTML"))

    def test_se_puede_soltar_el_archivo_en_cualquier_sitio(self):
        pagina = self.abrir("es")
        soltar = """([bytes, tipo]) => { const d = new DataTransfer(); d.items.add(new File([new Uint8Array(bytes)], 'x.manalab'));
            const e = new DragEvent(tipo, { bubbles: true, cancelable: true, dataTransfer: d }); document.querySelector('footer').dispatchEvent(e); return e.defaultPrevented; }"""
        datos = list(pruebas.empaquetar(pruebas.documento(pruebas.arena())))
        self.assertTrue(pagina.evaluate(soltar, [datos, "dragover"]))
        self.assertTrue(pagina.evaluate(soltar, [datos, "drop"]))
        pagina.wait_for_selector(".rep-mesa")


class TestErrores(Base):
    """Un archivo que provoca cada error, con su texto en español e inglés."""

    def comprobar(self, clave: str, contenido, guion: str = ""):
        for idioma in ("es", "en"):
            with self.subTest(clave=clave, idioma=idioma):
                pagina = self.abrir(idioma, guion=guion)
                self.assertEqual(self.aviso(pagina, contenido), construir_repeticion.TEXTOS[idioma]["errores"][clave])
                self.assertEqual(pagina.locator(".mlrep").count(), 0)
                self.assertFalse([e for e in self.eventos() if e.startswith("repeticion-")], "un archivo que no se abre no cuenta")
                self.assertEqual(self.fallos, [])

    def test_no_es_una_partida(self):
        bueno = pruebas.documento(pruebas.arena())
        for contenido in (b"hola", b"", b"\x1f\x8b\x08roto", pruebas.empaquetar(bueno)[:-40], gzip.compress(b'{"a": 1'), gzip.compress(b'{"formato": "\xff"}'),
                          [], {"a": 1}, {**bueno, "formato": "otra-cosa"}, {**bueno, "version": 0}, {**bueno, "version": "1"}, {**bueno, "partidas": []},
                          {**bueno, "partidas": [1, None]}, {**bueno, "partidas": {}}):
            self.comprobar("otro", contenido)

    def test_demasiados_objetos_para_el_analizador(self):
        self.comprobar("otro", gzip.compress(b'{"formato":"manalab-partidas","version":1,"partidas":[{"fila":{}}],"x":[' + b"{}," * 1_500_001 + b"0]}"))

    def test_version_mas_nueva(self):
        self.comprobar("nueva", pruebas.documento(pruebas.arena(), version=2))

    def test_sin_turnos(self):
        for detalle in (None, {}, {"linea": []}, {"linea": ["yo lanza: Opt"]}):
            self.comprobar("turnos", pruebas.documento({**pruebas.arena(), "detalle": detalle}))

    def test_mas_de_16_mb(self):
        self.comprobar("grande", b"\x1f\x8b" + bytes(16 * MB))

    def test_mas_de_200_partidas(self):
        partidas = [pruebas.arena(1, match_id_arena=f"p{k}") for k in range(201)]
        self.comprobar("muchas", pruebas.documento(*partidas))
        pagina = self.abrir("es")
        self.ver(pagina, pruebas.documento(*partidas[:200]))
        self.assertEqual(pagina.locator("[data-rep=selector] option").count(), 200)

    def test_mas_de_32_mb_descomprimido_y_se_corta_al_leer(self):
        bomba = gzip.compress(bytes(200 * MB))
        self.assertLess(len(bomba), MB)
        self.comprobar("abierto", bomba)
        espia = """window.__leido = 0; const leer = ReadableStreamDefaultReader.prototype.read;
            ReadableStreamDefaultReader.prototype.read = async function () { const r = await leer.call(this); if (r.value) window.__leido += r.value.length; return r; };"""
        pagina = self.abrir("es", guion=espia)
        self.aviso(pagina, bomba)
        leido = pagina.evaluate("window.__leido")
        self.assertGreater(leido, 32 * MB)
        self.assertLess(leido, 34 * MB, "se ha seguido descomprimiendo después de pasar el tope")

    def test_navegador_sin_descompresion(self):
        self.comprobar("navegador", pruebas.documento(pruebas.arena()), guion="delete window.DecompressionStream;")

    def test_tras_un_error_se_puede_abrir_otro_y_el_aviso_se_va(self):
        pagina = self.abrir("es")
        self.aviso(pagina, b"hola")
        self.ver(pagina, pruebas.documento(pruebas.arena()))
        self.assertTrue(pagina.is_hidden("[data-rep=aviso]"))
        self.aviso(pagina, b"hola")
        self.assertEqual(pagina.locator(".mlrep").count(), 0, "queda a la vista la partida anterior")

    def test_una_partida_sin_turnos_entre_otras_no_impide_ver_las_demas(self):
        pagina = self.abrir("es")
        self.ver(pagina, pruebas.documento({**pruebas.arena(1), "detalle": None}, pruebas.arena(2)))
        self.assertEqual(pagina.input_value("[data-rep=selector]"), "1")
        pagina.select_option("[data-rep=selector]", "0")
        self.assertEqual(pagina.inner_text("[data-rep=aviso]"), construir_repeticion.TEXTOS["es"]["errores"]["turnos"])


class TestLoQueSale(Base):
    """Qué se pide a la red y qué se cuenta."""

    def test_al_abrir_un_archivo_solo_se_piden_imagenes_a_scryfall_y_al_contador(self):
        pagina = self.abrir("es", cola="?dato=PrivadoDireccion#PrivadoFragmento")
        antes = len(self.peticiones)
        self.ver(pagina, pruebas.documento(pruebas.arena(), pruebas.mtgo()), nombre="PrivadoArchivo.manalab")
        self.recorrer(pagina)
        pagina.select_option("[data-rep=selector]", "1")
        self.recorrer(pagina)
        esperar_hasta(pagina, lambda: any("/mtgo/102?" in p.url for p in self.peticiones), "se pide la carta de Magic Online por su CatalogID")
        nuevas = self.peticiones[antes:]
        self.assertTrue(any("/arena/90003?" in p.url for p in nuevas))
        propias = {urlparse(p.url).path for p in nuevas if urlparse(p.url).netloc == "manalab.es"}
        self.assertLessEqual(propias, {f"/replay/simbolos/{c}.svg" for c in "WUBRG"} | {"/replay/flecha.svg"}, "archivos fijos del visor")
        for p in nuevas:
            if urlparse(p.url).netloc == "manalab.es":
                continue
            self.assertEqual((p.method, p.resource_type), ("GET", "image"), p.url)
            self.assertRegex(p.url, r"^https://(api\.scryfall\.com/cards/(arena|mtgo)/\d+\?format=image&version=(small|normal)$|manalab\.goatcounter\.com/count\?)")
        for p in self.fuera():
            self.assertNotIn("Privado", p.url + json.dumps(p.headers))
            self.assertNotIn("referer", p.headers)
            self.assertNotIn(pruebas.RIVAL, p.url)
        self.assertEqual(self.eventos(), ["/es/repeticion/", "repeticion-abierta-es"])

    def test_si_falla_la_imagen_por_numero_se_pide_por_nombre_y_si_no_queda_el_relleno(self):
        pagina = self.abrir("es")
        pagina.route("https://api.scryfall.com/**", lambda r: (self.peticiones.append(r.request), r.fulfill(status=404, body=""))[1])
        self.ver(pagina, pruebas.documento(pruebas.arena()))
        esperar_hasta(pagina, lambda: any("named?exact=Forest&" in p.url for p in self.peticiones), "se prueba por el nombre")
        esperar_hasta(pagina, lambda: pagina.locator(".rt-mano .cp img").count() == 0, "se quita la imagen que no llega")
        self.assertIn("Forest", pagina.inner_text(".rt-mano .cp >> nth=0"))
        self.assertEqual(len([p for p in self.peticiones if "named?exact=Forest&" in p.url]), 1, "la misma carta no se pide dos veces")

    def test_un_archivo_no_puede_pedir_miles_de_imagenes(self):
        pagina = self.abrir("es")
        pedidas = pagina.evaluate("""() => { const im = new window.ManaLabRepeticion.cartas.Imagenes('arena'), caja = document.querySelector('.rep-visor');
            for (let g = 1; g <= 500; g++) { const img = document.createElement('img'); caja.append(img); im.poner(img, { g }, 'small', () => {}); }
            for (let k = 0; k < 500; k++) { clearTimeout(im.reloj); im.siguiente(); }
            im.parar(); return im.pedidas; }""")
        self.assertEqual(pedidas, 400)
        pedidas = pagina.evaluate("""async () => { const im = new window.ManaLabRepeticion.cartas.Imagenes('arena'), caja = document.querySelector('.rep-visor');
            const iguales = [1, 2, 3].map(() => { const img = document.createElement('img'); caja.append(img); return img; });
            const poner = (img) => im.poner(img, { g: 7 }, 'small', () => {});
            poner(iguales[0]); clearTimeout(im.reloj); im.siguiente(); poner(iguales[1]); poner(iguales[2]);
            const enCola = im.cola.length;
            while (!iguales.every((i) => i.classList.contains('lista'))) await new Promise((r) => setTimeout(r, 20));
            im.parar(); return [im.pedidas, enCola]; }""")
        self.assertEqual(pedidas, [1, 0], "tres cartas iguales, una sola petición")

    def test_no_contar(self):
        pagina = self.abrir("es", guion="localStorage.setItem('skipgc', 't');")
        self.ver(pagina, pruebas.documento(pruebas.arena()))
        pagina.click("#enlace-descarga")
        pagina.wait_for_selector(".aviso-descarga")
        self.assertEqual(self.eventos(), [])

    def test_la_descarga_cuenta_con_su_idioma_y_su_origen(self):
        for idioma in RUTAS:
            with self.subTest(idioma=idioma):
                pagina = self.abrir(idioma, cola="?utm_campaign=Prueba")
                pagina.click("#enlace-descarga")
                esperar_hasta(pagina, lambda: len(self.eventos()) > 1, "se cuenta la descarga")
                self.assertEqual(self.eventos(), [RUTAS[idioma], f"descarga-repeticion-{idioma}-utm-prueba"])
                self.assertEqual(self.fallos, [])

    def test_en_el_telefono_sale_el_bloque_de_enviar_el_enlace(self):
        for idioma in RUTAS:
            with self.subTest(idioma=idioma):
                pagina = self.abrir(idioma, 390, 844, movil=True)
                pagina.wait_for_selector(".movil-caja [data-compartir]")
                self.assertTrue(pagina.is_hidden("#enlace-descarga"))
                self.sin_desplazamiento_lateral(pagina)
                self.assertEqual(pagina.get_attribute("[data-compartir]", "data-url"), SITIO + RUTAS[idioma])
                pagina.click(".movil-caja [data-compartir]")
                esperar_hasta(pagina, lambda: f"compartir-movil-repeticion-{idioma}-ref-directo" in self.eventos(), "se cuenta que ha pedido el enlace")
                self.assertEqual(self.fallos, [])

    def test_ningun_guion_de_terceros(self):
        self.abrir("es")
        self.assertEqual({p.resource_type for p in self.fuera()}, {"image"})


class TestPartidaDeEjemplo(Base):
    """El mecanismo de los ejemplos, con uno inventado en una copia de la web."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.temporal = tempfile.TemporaryDirectory()
        cls.raiz = copia_con_ejemplos(Path(cls.temporal.name), 2)

    @classmethod
    def tearDownClass(cls):
        cls.temporal.cleanup()
        super().tearDownClass()

    def test_se_abre_sola_y_se_cuenta_como_ejemplo(self):
        pagina = self.abrir("es", cola="ejemplo-1/")
        pagina.wait_for_selector(".rep-mesa")
        self.assertEqual(self.eventos(), ["/es/repeticion/ejemplo-1/", "repeticion-ejemplo-1"])
        self.assertEqual(self.fallos, [])
        self.ver(pagina, pruebas.documento(pruebas.mtgo()))
        self.assertEqual(self.eventos()[2:], ["repeticion-abierta-es"])

    def test_un_ejemplo_de_magic_online_tambien_se_ve_entero(self):
        for idioma, ancho, alto, movil in (("en", 1366, 768, False), ("es", 390, 844, True)):
            with self.subTest(idioma=idioma):
                pagina = self.abrir(idioma, ancho, alto, movil, cola="ejemplo-2/")
                pagina.wait_for_selector(".rep-sup")
                self.assertEqual(self.eventos(), [RUTAS[idioma] + "ejemplo-2/", "repeticion-ejemplo-2"])
                self.assertEqual(len(self.recorrer(pagina)), 17)
                self.assertNotIn(pruebas.RIVAL, pagina.evaluate("document.documentElement.outerHTML"))
                self.assertEqual(self.fallos, [])

    def test_la_pagina_principal_la_enlaza(self):
        pagina = self.abrir("ja")
        self.assertEqual(pagina.get_attribute(".rep-ejemplos li:first-child a", "href"), "/ja/replay/ejemplo-1/")
        self.sin_desplazamiento_lateral(pagina)


def _hojas(valor, camino=()):
    """Los caminos de todos los textos de un JSON."""
    if isinstance(valor, dict):
        for clave, v in valor.items():
            yield from _hojas(v, (*camino, clave))
    elif isinstance(valor, list):
        for k, v in enumerate(valor):
            yield from _hojas(v, (*camino, k))
    elif isinstance(valor, str):
        yield camino


def _con(doc: dict, camino: tuple, valor: object) -> dict:
    nuevo = copy.deepcopy(doc)
    donde = nuevo
    for clave in camino[:-1]:
        donde = donde[clave]
    donde[camino[-1]] = valor
    return nuevo


class TestArchivoMalintencionado(Base):
    HTML = f'{NOMBRE}<img src=x onerror="window.__malo=1"><script>window.__malo=1</script>'
    # Monta cada documento en el visor y devuelve los que dejan pasar el nombre, crean un elemento o lanzan un error. La línea de tiempo ya lleva la
    # frase de todos los pasos; de las mesas se pinta una de cada cinco, empezando por otra en cada documento
    PROBAR = """([docs, nombre]) => { const llano = (k, v) => (v instanceof Map ? [...v] : v instanceof Set ? [...v] : v); const M = window.ManaLabRepeticion, malos = [], hueco = document.querySelector('.rep-visor');
        docs.forEach((doc, k) => { let partidas = [];
          try { partidas = M.leer.encuentrosDe(doc).flatMap((e) => e.partidas); } catch (e) { if (!(e instanceof M.leer.ErrorDeArchivo)) malos.push([k, 'lee: ' + e]); return; }
          for (const p of partidas) { try {
              const partida = p.abrir();
              if (/[<>]/.test(JSON.stringify(partida, llano)) || JSON.stringify(partida, llano).includes(nombre)) malos.push([k, 'lo deja pasar validar.js']);
              const v = M.visor.montar(hueco, { partida, idioma: 'es' }), n = hueco.querySelectorAll('.rl-seg').length;
              for (let i = k % 5; i < n; i += 5) { v.ir(i);
                const z = hueco.querySelector('[data-zona]'); if (z) z.click();
                if (hueco.innerHTML.includes(nombre) || hueco.querySelector('script, [onerror], img[src="x"], iframe, a')) { malos.push([k, i, hueco.innerHTML.slice(Math.max(0, hueco.innerHTML.indexOf(nombre) - 80)).slice(0, 200)]); break; } }
              hueco.querySelector('[data-vista=resumen]').click();
              if (hueco.innerHTML.includes(nombre)) malos.push([k, 'resumen']);
              v.destruir(); } catch (e) { malos.push([k, 'pinta: ' + e.stack]); } } });
        return malos; }"""

    def base(self, *partidas: dict) -> dict:
        doc = pruebas.documento(*(partidas or (pruebas.arena(1), pruebas.sin_eventos(pruebas.arena(2)), pruebas.mtgo())))
        doc["jugador"] = NOMBRE
        texto = json.dumps(doc, ensure_ascii=False).replace(pruebas.RIVAL, NOMBRE).replace(pruebas.YO, NOMBRE + "Dos")
        return json.loads(texto)

    def bases(self) -> list[dict]:
        """Un archivo por clase de partida: así cada variante solo pinta la suya."""
        return [self.base(p) for p in (pruebas.arena(), pruebas.sin_eventos(pruebas.arena()), pruebas.mtgo())]

    def test_un_nombre_o_html_en_cualquier_campo_ni_se_ve_ni_se_ejecuta(self):
        caminos = [(base, c) for base in self.bases() for c in _hojas(base) if c[-1] not in ("jugador", "oponente")]
        self.assertGreater(len(caminos), 200)
        docs, etiquetas = [], []
        for base, camino in caminos:
            for valor in (NOMBRE, self.HTML, "yo lanza: Opt<b>x</b>", "Opt<b>x</b>", f"yo lanza: {self.HTML}", f"rival lanza: {NOMBRE}", f"yo daño: Opt → {NOMBRE} (3)", f"yo ataca con: Opt, {NOMBRE}, Elk",
                          f"{NOMBRE}'s Opt creates a {NOMBRE} token.", f"rival puts a {NOMBRE} counter on {NOMBRE}.", f"{NOMBRE} blocks {NOMBRE}."):
                docs.append(_con(base, camino, valor))
                etiquetas.append((camino, valor))
        pagina = self.abrir("es")
        for k in range(0, len(docs), 100):
            malos = pagina.evaluate(self.PROBAR, [docs[k:k + 100], NOMBRE])
            self.assertEqual([(etiquetas[k + m[0]], m[1:]) for m in malos], [])
        self.assertIsNone(pagina.evaluate("window.__malo ?? null"))
        self.assertEqual(self.fallos, [])
        for p in self.fuera():
            self.assertNotIn(NOMBRE, p.url)

    def test_valores_de_otro_tipo_en_cualquier_campo_no_rompen_el_visor(self):
        caminos = {json.dumps([k, c[:n]]): (base, c[:n]) for k, base in enumerate(self.bases()) for c in _hojas(base) for n in range(1, len(c) + 1)}
        docs = [_con(base, c, valor) for base, c in caminos.values() for valor in (None, -1e30, True, [[]], {"__proto__": {"x": 1}, NOMBRE: NOMBRE}, [NOMBRE, 3])]
        pagina = self.abrir("es")
        for k in range(0, len(docs), 100):
            self.assertEqual(pagina.evaluate(self.PROBAR, [docs[k:k + 100], NOMBRE]), [])
        self.assertEqual(self.fallos, [])

    def test_todos_los_campos_a_la_vez_por_el_camino_real(self):
        doc = self.base()
        cerrados = {"formato", "plataforma", "match_id_arena", "q", "k", "f", "a", "resultado", "turno"}
        for camino in list(_hojas(doc)):
            if camino[-1] in cerrados:
                continue
            donde = doc
            for clave in camino[:-1]:
                donde = donde[clave]
            viejo = donde[camino[-1]]
            if "linea" in camino and ": " in viejo:   # la línea sigue siendo una jugada, con el nombre donde iba la carta
                donde[camino[-1]] = viejo.split(": ", 1)[0] + ": " + self.HTML
            elif "linea" not in camino and camino[-1] not in ("jugador", "oponente"):
                donde[camino[-1]] = self.HTML
        for p in doc["partidas"]:
            p["notas"], p["coaches"] = {"nota": self.HTML}, [{"coach": self.HTML, "texto": self.HTML}]
        pagina = self.abrir("es")
        self.ver(pagina, doc, nombre=NOMBRE + ".manalab")
        for k in range(3):
            pagina.select_option("[data-rep=selector]", str(k))
            for anuncio in self.recorrer(pagina):
                self.assertNotIn(NOMBRE, anuncio)
            self.assertNotIn(NOMBRE, pagina.evaluate("document.documentElement.outerHTML"))
        self.assertIn("Carta desconocida", pagina.inner_text(".rep-visor"))
        self.assertIsNone(pagina.evaluate("window.__malo ?? null"))
        for p in self.fuera():
            self.assertNotIn(NOMBRE, p.url)


if __name__ == "__main__":
    unittest.main()
