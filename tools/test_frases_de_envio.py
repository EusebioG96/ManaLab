#!/usr/bin/env python3
"""Lo que la web dice que ManaLab envía «solo si lo pides» tiene que ser verdad (PR #76, antes del post de r/MTGO).

La 3.2.1 manda sola el aviso anónimo de uso cada día, copia las partidas a la carpeta compartida tras cada partida si hay modo equipo
(`manalab_app_registro`, `manalab_app_hilos`) y envía el resumen de «Tu semana» cada vez que se abre la pantalla con AI Coach.

Uso:  python3 tools/test_frases_de_envio.py
"""
import html
import json
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
IDIOMAS_GUIA = ("es", "en", "de", "fr", "it", "pt", "ja", "ko", "zh")

# Frases que no pueden volver, en ninguna página ni plantilla.
FALSAS = (
    "sends data out only when you ask", "Solo envía datos cuando pides", "Never your history", "Nunca tu historial",
    "Nie deinen Verlauf", "Jamais votre historique", "Mai la tua cronologia", "Nunca seu histórico", "履歴全体は決して送りません",
    "내 기록 전체는 절대", "绝不会发送你的历史记录", "of your numbers once a week", "una vez por semana un resumen",
    "uma vez por semana um resumo", "週1回、AIが文章を書くために",
)
AVISO = {
    "magic-online/index.html":
        "Once a day it also sends an anonymous usage notice: version, language, and whether it's your first time that week, that month "
        "or on that PC. Your games are sent only when you ask for something; if you set up team mode, they are then copied to your "
        "shared folder automatically.",
    "es/magic-online/index.html":
        "Una vez al día envía también un aviso anónimo de uso: versión, idioma y si es tu primera vez esa semana, ese mes o en ese PC. "
        "Tus partidas solo se envían cuando pides algo; si configuras el modo equipo, a partir de ahí se copian solas a tu carpeta "
        "compartida.",
}
# La palabra con la que cada guía dice que el modo equipo copia las partidas él solo.
SOLAS = {"es": "se copian solas", "en": "copied to your shared folder automatically", "de": "automatisch in deinen geteilten Ordner",
         "fr": "copiées automatiquement", "it": "copiate da sole", "pt": "copiadas sozinhas", "ja": "自動でコピー", "ko": "자동으로 복사",
         "zh": "自动复制"}
PORTADAS = ("index.html", "es/index.html", "pt/index.html", "ja/index.html", "magic-online/index.html", "es/magic-online/index.html")


def leer(ruta: str) -> str:
    return (RAIZ / ruta).read_text(encoding="utf-8")


def llano(trozo: str) -> str:
    """El texto de un trozo de HTML, sin etiquetas ni entidades y con los espacios normalizados."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", trozo)).split())


def preguntas_jsonld(pagina: str) -> dict:
    """{pregunta: respuesta} de todos los FAQPage del JSON-LD de la página."""
    salida = {}
    for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', pagina, re.S):
        datos = json.loads(bloque)
        for nodo in datos.get("@graph", [datos]):
            if nodo.get("@type") == "FAQPage":
                salida.update({p["name"]: " ".join(p["acceptedAnswer"]["text"].split()) for p in nodo["mainEntity"]})
    return salida


def respuestas_visibles(pagina: str) -> dict:
    """{pregunta: respuesta que se ve} de cada <details> de preguntas; la respuesta es su primer párrafo."""
    pares = re.findall(r"<details[^>]*>\s*<summary>(.*?)</summary>\s*<p>(.*?)</p>", pagina, re.S)
    return {llano(q): llano(r) for q, r in pares}


class TestFrasesDeEnvio(unittest.TestCase):
    def test_las_frases_falsas_no_vuelven(self):
        archivos = [*RAIZ.glob("**/*.html"), *RAIZ.glob("plantillas/**/*.pagina"), *RAIZ.glob("plantillas/**/*.txt"), *RAIZ.glob("*.txt")]
        self.assertGreater(len(archivos), 50)
        for archivo in archivos:
            texto = html.unescape(archivo.read_text(encoding="utf-8"))
            for frase in FALSAS:
                with self.subTest(archivo=str(archivo.relative_to(RAIZ)), frase=frase):
                    self.assertNotIn(frase, texto)

    def test_magic_online_cuenta_el_aviso_en_el_texto_y_en_el_jsonld(self):
        for ruta, frase in AVISO.items():
            pagina = leer(ruta)
            for donde, respuestas in (("texto", respuestas_visibles(pagina)), ("JSON-LD", preguntas_jsonld(pagina))):
                with self.subTest(pagina=ruta, donde=donde):
                    self.assertEqual(sum(frase in r for r in respuestas.values()), 1)

    def test_texto_y_jsonld_responden_lo_mismo_sobre_los_datos(self):
        for ruta in PORTADAS:
            pagina = leer(ruta)
            visibles, jsonld = respuestas_visibles(pagina), preguntas_jsonld(pagina)
            sobre_datos = [q for q, r in jsonld.items() if "AI Coach" in r and ("Your week" in r or "Tu semana" in r
                                                                                or "Sua semana" in r or "週間ふりかえり" in r)]
            with self.subTest(pagina=ruta):
                self.assertTrue(sobre_datos)
                for pregunta in sobre_datos:
                    # la respuesta del JSON-LD va sin el enlace: el texto visible tiene que contener sus mismas frases sobre envíos
                    for frase in re.split(r"(?<=[.。])\s*", jsonld[pregunta]):
                        if re.search(r"send|envía|envia|送信|Your week|Tu semana|Sua semana", frase):
                            self.assertIn(frase, visibles[pregunta])

    def test_las_guias_dicen_que_el_modo_equipo_copia_solo(self):
        for idioma in IDIOMAS_GUIA:
            seccion = re.search(r'<section id="privacidad">.*?</section>', leer(f"guia/guia_manalab_{idioma}.html"), re.S)
            with self.subTest(idioma=idioma):
                self.assertIn(SOLAS[idioma], llano(seccion.group(0)))


if __name__ == "__main__":
    unittest.main()
