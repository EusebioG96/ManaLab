"""El comando que publica una partida como ejemplo (ML-553): ningún nombre, nota ni dato de coach sale, y el enlace trae su imagen.

Uso:  python3 tools/test_publicar_ejemplo.py
"""
import contextlib
import copy
import gzip
import io
import json
import re
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import partidas_de_prueba as pruebas  # noqa: E402
import publicar_ejemplo  # noqa: E402

RAIZ = TOOLS.parent
SECRETOS = ("NOTA-PRIVADA", "COACH-PRIVADO", "MensajeDeChat", "MazoConApellido")


def partida_con_todo() -> dict:
    """Una partida de Magic Online con nombres, notas, coach, chat y el nombre del mazo metidos donde pueden venir."""
    p = pruebas.mtgo(mazo="MazoConApellido", match="MazoConApellido 1")
    p["notas"] = {"etiquetas": [], "decisiva": False, "nota": "NOTA-PRIVADA", "nota_coach": "COACH-PRIVADO"}
    p["coaches"] = [{"coach": "COACH-PRIVADO", "texto": "NOTA-PRIVADA"}]
    p["detalle"]["linea"] += [f"{pruebas.RIVAL}: MensajeDeChat", "rival says MensajeDeChat"]
    p["detalle"]["chat"] = ["MensajeDeChat"]
    p["detalle"]["eventos"][0]["nota"] = "NOTA-PRIVADA"
    p["detalle"]["eventos"][0]["d"]["mano"]["+"][0]["nota"] = "NOTA-PRIVADA"
    return p


def archivo(carpeta: Path, *partidas: dict) -> Path:
    ruta = carpeta / "partida.manalab"
    ruta.write_bytes(pruebas.empaquetar(pruebas.documento(*partidas)))
    return ruta


def tamano_jpg(datos: bytes) -> tuple:
    """(ancho, alto) del primer marco SOF del JPEG."""
    i = 2
    while i < len(datos):
        marca, largo = datos[i + 1], struct.unpack(">H", datos[i + 2:i + 4])[0]
        if marca in (0xC0, 0xC1, 0xC2):
            alto, ancho = struct.unpack(">HH", datos[i + 5:i + 9])
            return ancho, alto
        i += 2 + largo
    raise ValueError("sin marco")


class TestLimpiar(unittest.TestCase):
    def test_no_sale_ningun_nombre_nota_ni_chat(self):
        limpio = json.dumps(publicar_ejemplo.limpiar(pruebas.documento(partida_con_todo())), ensure_ascii=False)
        for secreto in (pruebas.YO, pruebas.RIVAL, "Zutanito", "Perenganita", *SECRETOS):
            self.assertNotIn(secreto.lower(), limpio.lower())

    def test_las_jugadas_se_conservan_con_los_jugadores_como_yo_y_rival(self):
        original = partida_con_todo()["detalle"]
        det = publicar_ejemplo.limpiar(pruebas.documento(partida_con_todo()))["partidas"][0]["detalle"]
        self.assertEqual(len(det["linea"]), len(original["linea"]))   # los eventos apuntan a la línea por su número
        for linea in ("yo lanza: Endurance", "yo daño: Endurance → rival (3)", "Endurance blocks Shardless Agent.", "vida rival: 20 → 17"):
            self.assertIn(linea, det["linea"])
        self.assertEqual(det["linea"][-2:], ["", ""])
        self.assertEqual(len(det["eventos"]), len(original["eventos"]))

    def test_se_niega_si_queda_un_nombre_en_una_carta(self):
        p = pruebas.arena()
        p["detalle"]["eventos"][0]["d"]["mano"]["+"][0]["n"] = f"Carta de {pruebas.RIVAL}"
        with self.assertRaisesRegex(publicar_ejemplo.NoSePublica, "del rival"):
            publicar_ejemplo.limpiar(pruebas.documento(p))
        with self.assertRaisesRegex(publicar_ejemplo.NoSePublica, "--nombre"):
            publicar_ejemplo.limpiar(pruebas.documento(pruebas.arena()), ["Llanowar"])

    def test_se_niega_sin_los_dos_nombres_o_con_dos_matches(self):
        with self.assertRaisesRegex(publicar_ejemplo.NoSePublica, "dos jugadores"):
            publicar_ejemplo.limpiar(pruebas.documento(pruebas.arena(oponente="")))
        with self.assertRaisesRegex(publicar_ejemplo.NoSePublica, "más de un match"):
            publicar_ejemplo.limpiar(pruebas.documento(pruebas.arena(), pruebas.mtgo()))


class TestPublicar(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name)
        self.raiz = self.carpeta / "web"
        shutil.copytree(RAIZ, self.raiz, ignore=shutil.ignore_patterns(".git", "video", "__pycache__", "*.pdf", "*.zip"))
        self.lista = self.raiz / "plantillas" / "repeticion" / "ejemplos.json"
        self.lista.write_text("[]\n", encoding="utf-8")

    def publicar(self, ruta: Path, *mas: str) -> int:
        self.salida = io.StringIO()
        imagen = str(self.raiz / "img" / "og-3.0.jpg")
        with contextlib.redirect_stdout(self.salida), contextlib.redirect_stderr(self.salida):
            return publicar_ejemplo.principal([str(ruta), "--imagen", imagen, *mas], self.raiz)

    def test_publica_con_direccion_e_imagen_propias(self):
        self.assertEqual(self.publicar(archivo(self.carpeta, partida_con_todo())), 0, self.salida.getvalue())
        with gzip.open(self.raiz / "replay" / "ejemplos" / "1.manalab") as f:
            self.assertNotIn(b"NOTA-PRIVADA", f.read())
        for ruta in ("replay", "es/repeticion", "pt/replay", "ja/replay"):
            pagina = (self.raiz / ruta / "magic-online-modern" / "index.html").read_text(encoding="utf-8")
            url = f"https://manalab.es/{ruta}/magic-online-modern/"
            self.assertIn(f'<meta content="{url}" property="og:url"/>', pagina)
            self.assertIn('<meta content="https://manalab.es/img/repeticion_1.jpg" property="og:image"/>', pagina)
            self.assertIn('<meta content="https://manalab.es/img/repeticion_1.jpg" name="twitter:image"/>', pagina)
            self.assertIn('<meta content="summary_large_image" name="twitter:card"/>', pagina)
            ancho, alto = (int(re.search(rf'<meta content="(\d+)" property="og:image:{lado}"/>', pagina)[1]) for lado in ("width", "height"))
            self.assertEqual(tamano_jpg((self.raiz / "img" / "repeticion_1.jpg").read_bytes()), (ancho, alto))
        self.assertIn("/replay/magic-online-modern/</loc>", (self.raiz / "sitemap.xml").read_text(encoding="utf-8"))

    def test_volver_a_publicar_sustituye_y_no_repite(self):
        ruta = archivo(self.carpeta, partida_con_todo())
        self.assertEqual((self.publicar(ruta), self.publicar(ruta)), (0, 0), self.salida.getvalue())
        self.assertEqual([e["n"] for e in json.loads(self.lista.read_text(encoding="utf-8"))], [1])

    def test_si_queda_un_nombre_no_escribe_nada(self):
        antes = (self.raiz / "sitemap.xml").read_bytes()
        p = copy.deepcopy(partida_con_todo())
        p["detalle"]["eventos"][0]["d"]["mano"]["+"][0]["n"] = pruebas.RIVAL
        self.assertEqual(self.publicar(archivo(self.carpeta, p)), 1)
        self.assertIn("No se ha publicado", self.salida.getvalue())
        self.assertNotIn("Zutanito", self.salida.getvalue())
        self.assertEqual(json.loads(self.lista.read_text(encoding="utf-8")), [])
        self.assertFalse((self.raiz / "replay" / "ejemplos").exists())
        self.assertEqual((self.raiz / "sitemap.xml").read_bytes(), antes)

    def test_si_falla_la_imagen_la_web_queda_como_estaba(self):
        fallo = mock.patch.object(publicar_ejemplo, "hacer_imagen", side_effect=publicar_ejemplo.NoSePublica("sin imagen"))
        with fallo, self.assertRaises(publicar_ejemplo.NoSePublica):
            publicar_ejemplo.publicar(self.raiz, archivo(self.carpeta, partida_con_todo()))
        self.assertEqual(json.loads(self.lista.read_text(encoding="utf-8")), [])
        for sobra in ("replay/ejemplos/1.manalab", "img/repeticion_1.jpg", "replay/magic-online-modern"):
            self.assertFalse((self.raiz / sobra).exists(), sobra)


if __name__ == "__main__":
    unittest.main()
