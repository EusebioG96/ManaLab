#!/usr/bin/env python3
"""ML-490: datos estructurados de marca. Sin red.

El nodo ``Organization`` (``https://manalab.es/#org``) declara el nombre alternativo «Mana Lab» (así también se busca la marca) y los cuatro
perfiles de la marca en ``sameAs`` (X, GitHub, Instagram y Metafy, sin UTM: son de identidad). Lo lleva idéntico cada página que lo declara,
y el ``WebSite`` de las cuatro portadas lleva el mismo ``alternateName``. Todo el JSON-LD de las portadas se lee con ``json.loads``.

Uso:  python3 tools/test_jsonld_marca.py
"""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_web  # noqa: E402

RAIZ = construir_web.RAIZ
PORTADAS = ("index.html", "es/index.html", "pt/index.html", "ja/index.html")
ID_ORG = "https://manalab.es/#org"
SAME_AS = ["https://x.com/ManaLabApp", "https://github.com/EusebioG96/ManaLab", "https://www.instagram.com/manalabapp/", "https://metafy.gg/@manalab"]
BLOQUE_LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def _nodos(ruta: str) -> list[dict]:
    """Todos los nodos del JSON-LD de una página (aplana ``@graph``)."""
    nodos: list[dict] = []
    for bloque in BLOQUE_LD.findall((RAIZ / ruta).read_text(encoding="utf-8")):
        datos = json.loads(bloque)
        nodos += datos.get("@graph", [datos]) if isinstance(datos, dict) else datos
    return nodos


def _organizaciones(ruta: str) -> list[dict]:
    return [n for n in _nodos(ruta) if n.get("@id") == ID_ORG and n.get("@type") == "Organization"]


def _paginas_con_organizacion() -> list[str]:
    paginas = []
    for ruta in sorted(RAIZ.rglob("*.html")):
        relativa = ruta.relative_to(RAIZ)
        if {".git", "plantillas", "docs", "tools", "guia"} & set(relativa.parts):
            continue
        if '"@type": "Organization"' in ruta.read_text(encoding="utf-8"):
            paginas.append(relativa.as_posix())
    return paginas


class TestJsonldMarca(unittest.TestCase):
    def test_el_jsonld_de_las_cuatro_portadas_se_lee_con_json_loads(self):
        for ruta in PORTADAS:
            with self.subTest(ruta=ruta):
                self.assertTrue(_nodos(ruta))

    def test_cada_pagina_con_organization_lo_lleva_identico_al_de_la_portada_inglesa(self):
        referencia = _organizaciones("index.html")
        self.assertEqual(len(referencia), 1)
        paginas = _paginas_con_organizacion()
        self.assertIn("index.html", paginas)
        self.assertGreaterEqual(len(paginas), 10)   # el encargo habla de 10; hoy son 15 plantillas, todas con el mismo nodo
        for ruta in paginas:
            with self.subTest(ruta=ruta):
                self.assertEqual(_organizaciones(ruta), referencia)

    def test_organization_lleva_alternatename_y_los_cuatro_sameas_sin_utm(self):
        org = _organizaciones("index.html")[0]
        self.assertEqual(org["alternateName"], "Mana Lab")
        self.assertEqual(org["sameAs"], SAME_AS)
        self.assertEqual(org["name"], "ManaLab")
        self.assertFalse([u for u in org["sameAs"] if "utm_" in u or "?" in u])

    def test_el_website_de_las_cuatro_portadas_lleva_alternatename(self):
        for ruta in PORTADAS:
            with self.subTest(ruta=ruta):
                webs = [n for n in _nodos(ruta) if n.get("@type") == "WebSite"]
                self.assertEqual(len(webs), 1)
                self.assertEqual((webs[0]["name"], webs[0]["alternateName"]), ("ManaLab", "Mana Lab"))

    def test_el_resto_del_grafo_de_las_portadas_no_lleva_el_nombre_alternativo(self):
        for ruta in PORTADAS:
            with self.subTest(ruta=ruta):
                otros = [n for n in _nodos(ruta) if n.get("@type") not in ("Organization", "WebSite")]
                self.assertTrue(otros)
                self.assertFalse([n for n in otros if "alternateName" in n])


if __name__ == "__main__":
    unittest.main()
