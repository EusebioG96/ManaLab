#!/usr/bin/env python3
"""Pregunta «la ventana se queda en negro» en la FAQ de las 4 portadas (en, es, pt-BR, ja). Sin red.

Comprueba sobre los .html generados: que el <details id="pantalla-negra"> va justo después de la pregunta de SmartScreen,
que la respuesta lleva el enlace de WebView2 (pestaña nueva, noopener), la ruta %LOCALAPPDATA%\\ManaLab y registro.log, que el
JSON-LD FAQPage es válido, lleva la pregunta con el texto visible en texto plano y que hay tantas preguntas en el JSON-LD como a la vista.
Las mutaciones (quitar el id, romper el enlace, borrar la pregunta del JSON-LD) se aplican en memoria y el comprobador debe detectarlas.

Uso:  python3 tools/test_faq_pantalla_negra.py
"""
import html as html_lib
import json
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PORTADAS = {"en": RAIZ / "index.html", "es": RAIZ / "es" / "index.html", "pt": RAIZ / "pt" / "index.html", "ja": RAIZ / "ja" / "index.html"}
PREGUNTAS = {  # (SmartScreen, pantalla negra)
    "en": ("Windows protected your PC", "ManaLab opens but the window stays black. What can I do?"),
    "es": ("Windows protegió su PC", "ManaLab se abre pero la ventana se queda en negro. ¿Qué puedo hacer?"),
    "pt": ("O Windows protegeu o computador", "O ManaLab abre, mas a janela fica preta. O que posso fazer?"),
    "ja": ("WindowsによってPCが保護されました", "ManaLabを開いてもウィンドウが真っ黒のままです。どうすればよいですか？"),
}
ENLACE_WEBVIEW2 = "https://developer.microsoft.com/microsoft-edge/webview2/"
RUTA_LOG = "%LOCALAPPDATA%\\ManaLab"
_DETAILS = re.compile(r"<details([^>]*)><summary>(.*?)</summary>(.*?)</details>", re.S)
_JSON_LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def texto_plano(fragmento):
    # los párrafos se separan con un espacio; el resto de etiquetas (enlaces, spans) no añaden ninguno
    sin_etiquetas = re.sub(r"<[^>]+>", "", fragmento.replace("</p>", "</p> "))
    return " ".join(html_lib.unescape(sin_etiquetas).split())


def faq_visible(html):
    """Lista de (atributos del details, pregunta, respuesta en HTML) de la FAQ de la portada, en orden."""
    return [(a, texto_plano(q), r) for a, q, r in _DETAILS.findall(html) if "data-solo-pc" not in a]


def faq_json_ld(html):
    """Lista de (pregunta, respuesta) del FAQPage; falla si el JSON-LD no es JSON válido."""
    ld = json.loads(_JSON_LD.search(html).group(1))
    return [(q["name"], q["acceptedAnswer"]["text"]) for n in ld["@graph"] if n["@type"] == "FAQPage" for q in n["mainEntity"]]


def comprobar(html, idioma):
    """Devuelve la lista de fallos de la pregunta de pantalla negra en esta portada (vacía si todo está bien)."""
    fallos = []
    smartscreen, negra = PREGUNTAS[idioma]
    visibles = faq_visible(html)
    preguntas = [q for _, q, _ in visibles]
    # En la portada V3 la pregunta de SmartScreen ya no está en la FAQ (vive en /magic-online/); la de pantalla negra es la última.
    atributos, pregunta, respuesta = visibles[-1]
    if atributos.strip() != 'id="pantalla-negra"':
        fallos.append(f"falta details id=pantalla-negra como última pregunta de la FAQ: {atributos!r}")
    if pregunta != negra:
        fallos.append(f"pregunta distinta: {pregunta!r}")
    if f'href="{ENLACE_WEBVIEW2}" target="_blank" rel="noopener"' not in respuesta:
        fallos.append("falta el enlace de WebView2 con target=_blank y rel=noopener")
    for necesario in (RUTA_LOG, "registro.log", "ManaLab.exe", "Evergreen Bootstrapper"):
        if necesario not in html_lib.unescape(respuesta):
            fallos.append(f"la respuesta no contiene {necesario}")
    try:
        en_json = faq_json_ld(html)
    except (ValueError, AttributeError, KeyError) as error:
        return fallos + [f"JSON-LD no válido: {error!r}"]
    textos = [a for q, a in en_json if q == negra]
    if len(textos) != 1:
        fallos.append("la pregunta no está (una sola vez) en el JSON-LD")
    elif textos[0] != texto_plano(respuesta):
        fallos.append("el texto del JSON-LD no coincide con el visible")
    if len(en_json) != len(visibles):
        fallos.append(f"preguntas visibles {len(visibles)} y en el JSON-LD {len(en_json)}")
    return fallos


class TestFaqPantallaNegra(unittest.TestCase):
    def test_cada_portada_cumple(self):
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                self.assertEqual(comprobar(ruta.read_text(encoding="utf-8"), idioma), [])

    def test_el_script_de_la_portada_abre_el_details_por_su_id(self):
        for idioma, ruta in PORTADAS.items():
            with self.subTest(idioma=idioma):
                html = ruta.read_text(encoding="utf-8")
                self.assertIn('src="/portada.js"', html)   # el script (location.hash + getElementById) vive ahora en portada.js
                js = (RAIZ / "portada.js").read_text(encoding="utf-8")
                self.assertIn("location.hash", js)
                self.assertIn("getElementById", js)
                self.assertEqual(html.count('id="pantalla-negra"'), 1)

    def test_mutaciones_las_detecta_el_comprobador(self):
        for idioma, ruta in PORTADAS.items():
            html = ruta.read_text(encoding="utf-8")
            _, negra = PREGUNTAS[idioma]
            mutaciones = {
                "sin id": html.replace('<details id="pantalla-negra">', "<details>"),
                "enlace roto": html.replace(f'href="{ENLACE_WEBVIEW2}"', 'href="https://developer.microsoft.com/otra/"'),
                "sin noopener": html.replace(f'href="{ENLACE_WEBVIEW2}" target="_blank" rel="noopener"', f'href="{ENLACE_WEBVIEW2}"'),
                "sin ruta del log": html.replace(RUTA_LOG, "%TEMP%", 1),
                "fuera de sitio": re.sub(r'(<details><summary>)(.*?)(<details id="pantalla-negra">.*?</details>\n?)', r"\3\1\2", html.replace('<details data-solo-pc>', '<details data-solo-pc>', 1), count=1, flags=re.S),
                "sin la pregunta en el JSON-LD": re.sub(r', \{"@type": "Question", "name": "' + re.escape(negra) + r'".*?\}\}(?=\])', "", html, count=1),
            }
            for nombre, mutado in mutaciones.items():
                with self.subTest(idioma=idioma, mutacion=nombre):
                    self.assertNotEqual(mutado, html, "la mutación no cambió nada")
                    self.assertNotEqual(comprobar(mutado, idioma), [])


if __name__ == "__main__":
    unittest.main()
