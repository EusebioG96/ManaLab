#!/usr/bin/env python3
"""ML-553: las páginas que abren una partida .manalab, sobre los archivos y sin navegador: textos, idiomas, política de seguridad, eventos y el
mecanismo de las partidas de ejemplo (en una copia de la web, con partidas inventadas).

Uso:  python3 tools/test_repeticion_paginas.py
"""
import base64
import hashlib
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_repeticion as repeticion  # noqa: E402
import construir_web  # noqa: E402
import partidas_de_prueba as pruebas  # noqa: E402

RAIZ = construir_web.RAIZ
RUTAS = repeticion.RUTAS
GUIONES = sorted((RAIZ / "replay").glob("*.js"))
# Lo aprobado, letra por letra
APROBADOS = {
    "en": {"titulo": "Watch a game turn by turn", "zona": "Drop a .manalab file here or choose one",
           "privado": "The file is read in your browser and isn't uploaded. Card images load from Scryfall.",
           "descarga": "Save your own games with ManaLab. It's free.", "otro": "This isn't a ManaLab game file.",
           "nueva": "This file comes from a newer version of ManaLab than this page can read.",
           "turnos": "This game was saved without its turns, so there's nothing to replay.",
           "grande": "This file is over 16 MB, the most this page can open.", "navegador": "This browser can't open the file. Update it or try another one."},
    "es": {"titulo": "Mira una partida turno a turno", "zona": "Suelta aquí un archivo .manalab o elígelo",
           "privado": "El archivo se lee en tu navegador y no se sube. Las imágenes de las cartas vienen de Scryfall.",
           "descarga": "Guarda tus partidas con ManaLab. Es gratis.", "otro": "Este archivo no es una partida de ManaLab.",
           "nueva": "Este archivo es de una versión de ManaLab más nueva que la que lee esta página.",
           "turnos": "Esta partida se guardó sin sus turnos y no se puede repetir.",
           "grande": "El archivo pasa de 16 MB, lo máximo que abre esta página.",
           "navegador": "Este navegador no puede abrir el archivo. Actualízalo o prueba con otro."}}


def html_de(idioma: str, raiz: Path = RAIZ, slug: str = "") -> str:
    return (raiz / RUTAS[idioma].strip("/") / slug / "index.html").read_text(encoding="utf-8")


def ejemplo(n: int) -> dict:
    textos = {i: {"titulo": f"Ejemplo {n} ({i})", "descripcion": f"Descripción de la partida de ejemplo número {n}, escrita para la prueba en {i}.", "imagen_alt": f"Mesa {n}"} for i in RUTAS}
    return {"n": n, "slug": f"ejemplo-{n}", "archivo": f"replay/ejemplos/{n}.manalab", "imagen": f"img/repeticion_{n}.jpg", "textos": textos}


def copia_con_ejemplos(destino: Path, cuantos: int) -> Path:
    """Una copia de la web en ``destino`` con ``cuantos`` ejemplos inventados, ya construida."""
    raiz = destino / "web"
    shutil.copytree(RAIZ, raiz, ignore=shutil.ignore_patterns(".git", "video", "__pycache__", "*.pdf"))
    (raiz / "video").symlink_to(RAIZ / "video")
    (raiz / "replay" / "ejemplos").mkdir(exist_ok=True)
    for n in range(1, cuantos + 1):
        (raiz / f"replay/ejemplos/{n}.manalab").write_bytes(pruebas.empaquetar(pruebas.documento(pruebas.mtgo() if n == 2 else pruebas.arena())))   # el segundo, de Magic Online
        shutil.copy(RAIZ / repeticion.IMAGEN, raiz / f"img/repeticion_{n}.jpg")
    poner_ejemplos(raiz, [ejemplo(n) for n in range(1, cuantos + 1)])
    return raiz


def poner_ejemplos(raiz: Path, ejemplos: list[dict]) -> None:
    (raiz / repeticion.CARPETA / "ejemplos.json").write_text(json.dumps(ejemplos), encoding="utf-8")
    repeticion.escribir(raiz)
    construir_web.construir(raiz, raiz)


class TestTextosEIdiomas(unittest.TestCase):
    def test_los_textos_aprobados_estan_en_la_pagina(self):
        for idioma, textos in APROBADOS.items():
            pagina = html_de(idioma)
            for clave, texto in textos.items():
                with self.subTest(idioma=idioma, clave=clave):
                    self.assertIn(texto, pagina)

    def test_los_cuatro_idiomas_tienen_los_mismos_textos(self):
        def claves(v):
            return {k: claves(x) for k, x in v.items()} if isinstance(v, dict) else None
        for idioma in RUTAS:
            self.assertEqual(claves(repeticion.TEXTOS[idioma]), claves(repeticion.TEXTOS["en"]))
        # los del visor (JavaScript): cada bloque de idioma nombra las mismas claves
        js = (RAIZ / "replay" / "textos.js").read_text(encoding="utf-8")
        for bloque in ("FRASES", "ROTULOS", "CONTADORES"):
            cuerpo = re.search(rf"const {bloque} = \{{\n(.*?)\n  \}};", js, re.S).group(1)
            partes = re.split(r"^    (en|es|pt|ja): ", cuerpo, flags=re.M)
            por_idioma = {partes[k]: set(re.findall(r"[{,]\s*(\w+): (?=[\"\[{])", partes[k + 1])) for k in range(1, len(partes), 2)}
            self.assertEqual(set(por_idioma), set(RUTAS))
            self.assertEqual(len({frozenset(c) for c in por_idioma.values()}), 1, bloque)

    def test_cada_error_que_lanza_el_lector_tiene_texto(self):
        js = (RAIZ / "replay" / "leer.js").read_text(encoding="utf-8")
        lanzados = set(re.findall(r'ErrorDeArchivo\("(\w+)"\)', js)) | set(re.findall(r'LIMITES\.\w+, "(\w+)"\)', js))
        self.assertEqual(lanzados | {"turnos"}, set(repeticion.TEXTOS["en"]["errores"]))

    def test_hreflang_reciproco_y_enlaces_de_idioma(self):
        for idioma in RUTAS:
            pagina = html_de(idioma)
            for otro, ruta in RUTAS.items():
                self.assertIn(f'<link href="https://manalab.es{ruta}" hreflang="{repeticion.ETIQUETAS[otro]}" rel="alternate"/>', pagina)
                if otro != idioma:
                    self.assertEqual(pagina.count(f'class="idioma" href="{ruta}"'), 2, "en la fila y en el menú del teléfono")


class TestSeguridad(unittest.TestCase):
    def test_politica_cerrada_y_con_la_huella_de_cada_hoja(self):
        for idioma in RUTAS:
            with self.subTest(idioma=idioma):
                pagina = html_de(idioma)
                politica = re.search(r'<meta content="([^"]*)" http-equiv="Content-Security-Policy"/>', pagina)
                self.assertLess(politica.start(), pagina.index("<link"), "va antes de lo primero que se carga")
                partes = {p.split(" ", 1)[0]: p.split(" ")[1:] for p in politica.group(1).split("; ")}
                self.assertNotIn("unsafe", politica.group(1))
                self.assertEqual(partes["default-src"], ["'none'"])
                self.assertEqual(partes["script-src"], ["'self'"])
                self.assertEqual(partes["connect-src"], ["'self'"])
                self.assertEqual(set(partes["img-src"]), {"'self'", "https://api.scryfall.com", "https://cards.scryfall.io", "https://manalab.goatcounter.com"})
                self.assertEqual((partes["base-uri"], partes["form-action"], partes["trusted-types"]), (["'none'"],) * 3)
                huellas = {"'sha256-" + base64.b64encode(hashlib.sha256(h.encode()).digest()).decode() + "'" for h in re.findall(r"<style>(.*?)</style>", pagina, re.S)}
                self.assertEqual(set(partes["style-src"]), {"'self'"} | huellas)

    def test_sin_guiones_ni_estilos_en_linea_ni_de_terceros(self):
        for idioma in RUTAS:
            with self.subTest(idioma=idioma):
                pagina = html_de(idioma)
                self.assertIn('<meta content="no-referrer" name="referrer"/>', pagina)
                guiones = [g for g in re.findall(r"<script([^>]*)>", pagina) if "application/ld+json" not in g]
                self.assertTrue(guiones)
                for g in guiones:
                    self.assertRegex(g, r'src="/[a-z]')
                self.assertNotRegex(pagina, r'\sstyle="|\son[a-z]+="|javascript:')
                for ajeno in ("gc.zgo.at", "mdn.metafy.gg", "hueco-mdn"):
                    self.assertNotIn(ajeno, pagina)

    def test_el_programa_no_escribe_html_ni_guarda_ni_lee_la_direccion(self):
        self.assertGreater(len(GUIONES), 8)
        for guion in GUIONES:
            js = re.sub(r"/\*.*?\*/|(?<!:)//[^\n]*", "", guion.read_text(encoding="utf-8"), flags=re.S)
            for prohibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "location.href", "location.hash", "location.search",
                              "document.cookie", "setItem", "XMLHttpRequest", "sendBeacon", "postMessage", "console."):
                self.assertNotIn(prohibido, js, guion.name)

    def test_solo_estas_paginas_cambian_su_html_al_final(self):
        self.assertEqual(repeticion.rematar('<p style="x">{{CSP}}</p>', Path("es/index.html")), '<p style="x">{{CSP}}</p>')


class TestSinEjemplos(unittest.TestCase):
    def test_hoy_no_hay_ejemplos_ni_hueco(self):
        self.assertEqual(repeticion.leer_ejemplos(RAIZ), [])
        for idioma in RUTAS:
            pagina = html_de(idioma)
            self.assertNotIn('class="rep-ejemplos"', pagina)
            self.assertNotIn('id="ejemplos"', pagina)
            self.assertNotIn(repeticion.TEXTOS[idioma]["ejemplos"], pagina)

    def test_el_sitemap_esta_al_dia(self):
        texto = (RAIZ / "sitemap.xml").read_text(encoding="utf-8")
        self.assertEqual(repeticion.actualizar_sitemap(texto, RAIZ), texto)


class TestConEjemplos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporal = tempfile.TemporaryDirectory()
        cls.raiz = copia_con_ejemplos(Path(cls.temporal.name), 6)

    @classmethod
    def tearDownClass(cls):
        cls.temporal.cleanup()

    def test_cada_ejemplo_tiene_direccion_imagen_y_evento_propios_en_los_cuatro_idiomas(self):
        for idioma, ruta in RUTAS.items():
            principal = html_de(idioma, self.raiz)
            for n in range(1, 7):
                with self.subTest(idioma=idioma, n=n):
                    pagina = html_de(idioma, self.raiz, f"ejemplo-{n}")
                    self.assertIn(f'<li><a href="{ruta}ejemplo-{n}/">', principal)
                    self.assertIn(f'<link href="https://manalab.es{ruta}ejemplo-{n}/" rel="canonical"/>', pagina)
                    self.assertIn(f'<meta content="https://manalab.es/img/repeticion_{n}.jpg" property="og:image"/>', pagina)
                    self.assertIn(f'data-ejemplo="/replay/ejemplos/{n}.manalab" data-ejemplo-n="{n}"', pagina)
                    self.assertIn(f'data-goatcounter-click="descarga-repeticion-ejemplo-{n}-{idioma}"', pagina)
                    self.assertIn(f"<h1>Ejemplo {n} ({idioma})</h1>", pagina)
                    self.assertEqual(pagina.count("ejemplo-%d/\" hreflang" % n), 5 + 6, "cinco alternativas y tres idiomas en dos menús")

    def test_sitemap_con_ejemplos_y_sin_ellos(self):
        original = (RAIZ / "sitemap.xml").read_text(encoding="utf-8")
        con = repeticion.actualizar_sitemap(original, self.raiz)
        self.assertEqual(con.count("<url>"), original.count("<url>") + 24)
        self.assertIn("<loc>https://manalab.es/es/repeticion/ejemplo-6/</loc>", con)
        self.assertEqual(repeticion.actualizar_sitemap(con, RAIZ), original)

    def test_al_retirar_un_ejemplo_se_borran_sus_paginas(self):
        poner_ejemplos(self.raiz, [ejemplo(n) for n in range(1, 6)])
        try:
            for ruta in RUTAS.values():
                self.assertFalse((self.raiz / ruta.strip("/") / "ejemplo-6").exists())
                self.assertTrue((self.raiz / ruta.strip("/") / "ejemplo-5" / "index.html").is_file())
        finally:
            poner_ejemplos(self.raiz, [ejemplo(n) for n in range(1, 7)])

    def test_un_ejemplo_incompleto_detiene_la_construccion(self):
        sin_portugues = ejemplo(1)
        del sin_portugues["textos"]["pt"]
        malos = ([{**ejemplo(1), "archivo": "replay/ejemplos/9.manalab"}], [{**ejemplo(1), "slug": "../fuera"}], [{**ejemplo(1), "n": 7}], [sin_portugues],
                 [ejemplo(1), {**ejemplo(2), "slug": "ejemplo-1"}], [ejemplo(n) for n in range(1, 8)])
        archivo = self.raiz / repeticion.CARPETA / "ejemplos.json"
        bueno = archivo.read_text(encoding="utf-8")
        try:
            for malo in malos:
                archivo.write_text(json.dumps(malo), encoding="utf-8")
                with self.assertRaises(ValueError):
                    repeticion.leer_ejemplos(self.raiz)
        finally:
            archivo.write_text(bueno, encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
