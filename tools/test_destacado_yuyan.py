#!/usr/bin/env python3
"""ML-445: el creador destacado «Yuya Hosokawa» (id yuyan) está EN PAUSA. No sale en contenido.json ni en las cuatro páginas Learn
(/learn/, /es/aprender/, /pt/aprender/, /ja/learn/), pero se conserva todo lo necesario para reponerlo con un solo cambio: sus imágenes en
img/destacados/ y su entrada en docs/destacados_en_pausa/yuyan_entrada.json (que sigue siendo una entrada válida para la app).
Para reponerlo: copiar esa entrada a `destacados` de contenido.json, ejecutar tools/construir_web.py y actualizar estos tests.
Sin navegador.

Uso:  python3 -m pytest tools/test_destacado_yuyan.py
"""
import json
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
import construir_learn  # noqa: E402
from test_contenido_remoto import validar  # noqa: E402
from test_destacado_tcgacademy import LOCAL, MAX_FONDO, MAX_FOTO, tarjetas  # noqa: E402

IDIOMAS = ("learn/", "es/aprender/", "pt/aprender/", "ja/learn/")
ENTRADA = RAIZ / "docs" / "destacados_en_pausa" / "yuyan_entrada.json"


def en_pausa() -> dict:
    return json.loads(ENTRADA.read_text(encoding="utf-8"))


class YuyaEnPausaTest(unittest.TestCase):
    def test_no_esta_en_contenido_json(self):
        ids = [d["id"] for d in json.loads((RAIZ / "contenido.json").read_text(encoding="utf-8"))["destacados"]]
        self.assertEqual(ids, ["pcpalhares", "tcgacademy", "aggroacademy"])

    def test_no_sale_en_ningun_sitio_de_learn(self):
        for ruta in IDIOMAS:
            with self.subTest(ruta=ruta):
                html = (RAIZ / ruta / "index.html").read_text(encoding="utf-8")
                self.assertNotIn("yuyan", html.lower())
                self.assertNotIn("Yuya", html)
                self.assertEqual([t["attrs"].get("data-id") for t in tarjetas(ruta)], ["pcpalhares", "tcgacademy", "aggroacademy"])

    def test_el_generador_no_lo_lee(self):
        self.assertEqual([d["id"] for d in construir_learn.leer_destacados(RAIZ)], ["pcpalhares", "tcgacademy", "aggroacademy"])

    def test_la_entrada_guardada_es_valida_y_se_puede_reponer(self):
        d = en_pausa()
        self.assertEqual(d["id"], "yuyan")
        self.assertNotIn("hasta", d)
        contenido = json.loads((RAIZ / "contenido.json").read_text(encoding="utf-8"))
        contenido["destacados"].append(d)
        self.assertEqual(validar(contenido, 100), [])

    def test_las_imagenes_se_conservan_y_pesan_lo_esperado(self):
        d = en_pausa()
        for campo, limite in (("foto", MAX_FOTO), ("fondo", MAX_FONDO)):
            with self.subTest(campo=campo):
                self.assertTrue(d[campo].startswith(LOCAL), "imagen propia, no de otro dominio")
                datos = (RAIZ / "img" / "destacados" / d[campo][len(LOCAL):]).read_bytes()
                self.assertGreater(len(datos), 1000)
                self.assertLessEqual(len(datos), limite)
                self.assertEqual(datos[:4] + datos[8:12], b"RIFFWEBP")


if __name__ == "__main__":
    unittest.main()
