#!/usr/bin/env python3
"""ML-464: el creador destacado «Aggro Academy» (id aggroacademy, @ethan-mtg en Metafy) en las cuatro páginas Learn (/learn/, /es/aprender/,
/pt/aprender/, /ja/learn/): va el tercero, con «Ver en Metafy» a su perfil y una sola casilla (guías). Su campo `articulos` es válido pero
NO se pinta (ni la web ni las apps 3.0.2 y 3.1 lo leen). Sus imágenes son locales de img/destacados/, miden y pesan lo acordado, y no caduca
(sin `hasta`: lo decide el dueño). Yuya (yuyan) sigue en pausa. Sin navegador.

Uso:  python3 -m pytest tools/test_destacado_aggroacademy.py
"""
import io
import json
import sys
import unittest
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
import construir_learn  # noqa: E402
import guias_web  # noqa: E402
from test_contenido_remoto import validar  # noqa: E402
from test_destacado_tcgacademy import LOCAL, MAX_FONDO, tarjetas  # noqa: E402

PAGINAS = ("learn/", "es/aprender/", "pt/aprender/", "ja/learn/")
MAX_FOTO_AGGRO = 30 * 1024   # bytes (la ficha de creador destacado: 240×240 WebP, 30 kB)
MEDIDAS = {"foto": (240, 240), "fondo": (1200, 430)}   # píxeles que pide la ficha


def entrada() -> dict:
    return next(d for d in json.loads((RAIZ / "contenido.json").read_text(encoding="utf-8"))["destacados"] if d["id"] == "aggroacademy")


class AggroAcademyTest(unittest.TestCase):
    def test_es_el_tercero_y_sin_hasta(self):
        ids = [d["id"] for d in json.loads((RAIZ / "contenido.json").read_text(encoding="utf-8"))["destacados"]]
        self.assertEqual(ids, ["pcpalhares", "tcgacademy", "aggroacademy"])
        self.assertNotIn("hasta", entrada(), "sin «hasta»: lo decide el dueño")
        self.assertEqual([d["id"] for d in construir_learn.leer_destacados(RAIZ)], ids)

    def test_los_textos_son_los_revisados_por_diseno(self):
        d = entrada()
        self.assertEqual((d["nombre"], d["linea"]), ("Aggro Academy", "Modern, Standard, Pioneer"))
        self.assertEqual(d["frase"], "Founded by ethanmtg, Aggro Academy specialises in aggro strategies! In-depth deck guides, updated "
                                     "sideboard guides and strategy articles.")
        self.assertLessEqual(len(d["frase"]), 140)

    def test_la_entrada_cumple_la_validacion_de_la_web_y_la_del_generador(self):
        contenido = json.loads((RAIZ / "contenido.json").read_text(encoding="utf-8"))
        self.assertEqual(validar(contenido, 100), [])
        normalizada = guias_web.validar_destacados([entrada()])
        self.assertEqual(len(normalizada), 1, "el generador no la descarta por llevar «articulos»")
        self.assertEqual(normalizada[0]["guias"], entrada()["guias"])
        self.assertNotIn("articulos", normalizada[0], "el generador de la web ignora «articulos»")

    def test_en_las_cuatro_paginas_va_la_tercera_con_perfil_y_solo_la_casilla_de_guias(self):
        for ruta in PAGINAS:
            with self.subTest(ruta=ruta):
                t = tarjetas(ruta)[2]
                self.assertEqual(t["attrs"].get("data-id"), "aggroacademy")
                self.assertNotIn("data-hasta", t["attrs"])
                principal = [e for e in t["enlaces"] if "d2cta" in e["clase"]]
                casillas = [e for e in t["enlaces"] if "d2cas" in e["clase"]]
                self.assertEqual([e["href"] for e in principal], ["https://metafy.gg/@ethan-mtg?utm_source=Manalab"])
                self.assertEqual([(e["cas"], e["href"]) for e in casillas], [("guias", "https://metafy.gg/@ethan-mtg/guides?utm_source=Manalab")])
                self.assertEqual(len(t["enlaces"]), 2, "«articulos» no se pinta")
                self.assertNotIn("/posts", (RAIZ / ruta / "index.html").read_text(encoding="utf-8"))
                for e in principal + casillas:
                    self.assertIn("sponsored", e["rel"])

    def test_las_imagenes_son_locales_miden_y_pesan_lo_acordado(self):
        d = entrada()
        for campo, limite in (("foto", MAX_FOTO_AGGRO), ("fondo", MAX_FONDO)):
            with self.subTest(campo=campo):
                self.assertTrue(d[campo].startswith(LOCAL), "imagen propia, no de otro dominio")
                datos = (RAIZ / "img" / "destacados" / d[campo][len(LOCAL):]).read_bytes()
                self.assertLessEqual(len(datos), limite)
                imagen = Image.open(io.BytesIO(datos))
                self.assertEqual((imagen.format, imagen.size), ("WEBP", MEDIDAS[campo]))
        for ruta in PAGINAS:
            with self.subTest(ruta=ruta):
                self.assertEqual(sorted(i["src"] for i in tarjetas(ruta)[2]["imgs"]), sorted([d["foto"], d["fondo"]]))

    def test_yuya_sigue_en_pausa(self):
        for ruta in PAGINAS:
            with self.subTest(ruta=ruta):
                self.assertNotIn("yuyan", (RAIZ / ruta / "index.html").read_text(encoding="utf-8").lower())


if __name__ == "__main__":
    unittest.main()
