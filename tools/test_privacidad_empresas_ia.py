#!/usr/bin/env python3
"""Ningún texto de la web nombra a las empresas de IA que reciben datos ni sus países (decisión de Eusebio, 25/12/2026): la política dice, en
español y en inglés, que van a empresas de IA con servidores fuera de España, sin prometer qué hacen con ellos, y cómo preguntar. Dice
también qué se manda: la pregunta del jugador en el análisis de pago, y ni pregunta ni nombre del mazo en el gratis.

Las páginas de seguridad, las de Magic Online y las guías dicen lo mismo en pocas palabras, sin prometer que no sale ningún nombre.

Uso:  python3 tools/test_privacidad_empresas_ia.py
"""
import hashlib
import re
import unittest
from itertools import pairwise
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PAGINA = RAIZ / "privacy" / "index.html"
# huellas (SHA-256, 16 cifras) de los nombres que no pueden salir: así el test tampoco los escribe
HUELLAS = frozenset({
    "053ea4804ef1bb33",
    "60965168ce762e94",
    "6f7ac1823da81d2e",
    "7d3194f79e645c42",
    "c70eca6b0f88f44d",
    "c857d09db23e6822",
})
PAISES = re.compile(r"Estados Unidos|EE\.\s?UU|United States|\bChina\b")
PROMESAS = re.compile(r"entrenar|\btrain", re.IGNORECASE)   # no todas las empresas dicen si entrenan con los datos: la política no promete nada
CORREO = 'href="mailto:manalab.app@gmail.com"'
# idioma: (ancla de las empresas, la frase de los servidores y los puntos del apartado 3 que mandan datos a la IA)
PUNTOS = {
    "es": ("empresas-ia", "servidores fuera de España", ("Análisis con IA", "Análisis gratis semanal.", "Informe semanal («Tu semana»).")),
    "en": ("ai-companies", "servers outside Spain", ("AI analysis", "Free weekly analysis.", "Weekly report (“Your week”).")),
}
# idioma: {punto: frases sobre lo que se envía}
ENVIA = {
    "es": {"Análisis con IA": ("un resumen de las otras partidas del match", "y tu pregunta, si escribes una", "siempre que los reconozca", "ahí ManaLab no quita ningún nombre"),
           "Análisis gratis semanal.": ("un resumen de las otras partidas del match",
                                        "sin el nombre que le pusiste al mazo y sin ninguna pregunta",)},
    "en": {"AI analysis": ("a summary of the other games of the match", "and your question, if you write one",
                           "as long as it recognizes them", "ManaLab doesn't remove any names from them"),
           "Free weekly analysis.": ("a summary of the other games of the match",
                                     "without the name you gave the deck and without any question",)},
}
FECHA = {"es": "<strong>Última actualización:</strong> 1 de enero de 2027</p>",
         "en": "<strong>Last updated:</strong> 1 January 2027</p>"}
# página de seguridad: (lo que se envía y qué nombres se quitan, adónde van los datos)
SEGURIDAD = {
    "safety": ("as long as it recognizes them; the rest of the question is sent as you write it",
               "AI companies with servers outside Spain and the European Union"),
    "es/seguridad": ("siempre que los reconozca; el resto de la pregunta va tal como la escribes",
                     "empresas de IA con servidores fuera de España y de la Unión Europea"),
    "ja/safety": ("認識できる限り取り除きます。質問のそれ以外の部分は、書いたとおりに送ります", "スペインと欧州連合（EU）の外にサーバーを置くAI企業"),
}
# página de Magic Online: (la frase que dice la verdad, la promesa que no puede volver)
MAGIC_ONLINE = {
    "magic-online": ("from the question too, as long as it recognizes them", "never your name"),
    "es/magic-online": ("también de la pregunta, siempre que los reconozca", "nunca tu nombre"),
}
# guía: (punto de privacidad: el nombre del mazo y la pregunta van, salvo en el gratis; apartado del coach IA; promesa que no puede volver)
GUIAS = {
    "es": ("salvo en el análisis gratis semanal", "siempre que los reconozca", "sin nombres)"),
    "en": ("except in the free weekly analysis", "as long as it recognizes them", "no names)"),
    "de": ("außer bei der wöchentlichen Gratis-Analyse", "sofern es sie erkennt", "ohne Namen)"),
    "fr": ("sauf dans l'analyse gratuite hebdomadaire", "à condition de les reconnaître", "sans noms)"),
    "it": ("tranne nell'analisi gratuita settimanale", "purché li riconosca", "senza nomi)"),
    "pt": ("menos na análise grátis semanal", "desde que os reconheça", "sem nomes)"),
    "ja": ("週1回の無料分析では含まれません", "認識できる限り取り除きます", "名前なし）"),
    "ko": ("주간 무료 분석에는 포함되지 않습니다", "인식하는 한 제거합니다", "이름 제외)"),
    "zh": ("但每周免费分析不会", "删除它识别出的你和对手的名字", "不含名字）"),
}


def _leer(ruta: str) -> str:
    return (RAIZ / ruta).read_text(encoding="utf-8").replace("&#x27;", "'")


def _nombra_una_empresa(texto: str) -> bool:
    """¿Sale en `texto` alguno de los nombres vetados, como una palabra o partido en dos?"""
    palabras = re.findall(r"[a-z]+", texto.lower())
    candidatas = set(palabras) | {a + b for a, b in pairwise(palabras)}
    return any(hashlib.sha256(p.encode()).hexdigest()[:16] in HUELLAS for p in candidatas)


def _textos_publicados() -> list[Path]:
    """Las páginas generadas y los demás archivos de texto que lee el público o la app."""
    paginas = [p for p in RAIZ.rglob("*.html") if not {".git", "node_modules"} & set(p.parts)]
    return paginas + [RAIZ / "llms.txt", RAIZ / "contenido.json"]


def _seccion(idioma: str) -> str:
    return PAGINA.read_text(encoding="utf-8").split(f'<section lang="{idioma}"')[1].split("</section>")[0]


def _punto(idioma: str, titulo: str) -> str:
    return _seccion(idioma).split(f"<strong>{titulo}</strong>")[1].split("</li>")[0]


class TestEmpresasDeIa(unittest.TestCase):
    def test_ningun_texto_de_la_web_nombra_a_las_empresas_de_ia(self):
        textos = _textos_publicados()
        self.assertGreater(len(textos), 25)
        for ruta in textos:
            with self.subTest(archivo=str(ruta.relative_to(RAIZ))):
                self.assertFalse(_nombra_una_empresa(ruta.read_text(encoding="utf-8")))

    def test_la_politica_no_nombra_paises_ni_promete_sobre_el_entrenamiento(self):
        for idioma in PUNTOS:
            for patron in (PAISES, PROMESAS):
                with self.subTest(idioma=idioma, patron=patron.pattern):
                    self.assertIsNone(patron.search(_seccion(idioma)))

    def test_cada_punto_que_manda_datos_a_la_ia_dice_donde_estan_los_servidores(self):
        for idioma, (_ancla, frase, puntos) in PUNTOS.items():
            for titulo in puntos:
                with self.subTest(idioma=idioma, punto=titulo):
                    self.assertIn(frase, _punto(idioma, titulo))

    def test_dice_que_se_envia_la_pregunta_y_que_el_gratis_no_la_lleva(self):
        for idioma, puntos in ENVIA.items():
            for titulo, frases in puntos.items():
                for frase in frases:
                    with self.subTest(idioma=idioma, frase=frase):
                        self.assertIn(frase, _punto(idioma, titulo))

    def test_terceros_tiene_un_solo_punto_con_el_correo_para_preguntar(self):
        for idioma, (ancla, frase, _puntos) in PUNTOS.items():
            seccion = _seccion(idioma)
            with self.subTest(idioma=idioma):
                punto = seccion.split(f'<li id="{ancla}">')[1].split("</li>")[0]
                self.assertNotIn("<ul", punto)
                self.assertIn(frase, punto)
                self.assertIn(CORREO, punto)
                self.assertGreaterEqual(seccion.count(f'href="#{ancla}"'), 3)

    def test_la_fecha_de_la_politica(self):
        for idioma, fecha in FECHA.items():
            with self.subTest(idioma=idioma):
                self.assertIn(fecha, _seccion(idioma))


class TestResumenesDeLaWeb(unittest.TestCase):
    def test_seguridad_dice_que_nombres_se_quitan_y_donde_van_los_datos(self):
        for pagina, frases in SEGURIDAD.items():
            texto = _leer(f"{pagina}/index.html")
            for frase in frases:
                with self.subTest(pagina=pagina, frase=frase):
                    self.assertIn(frase, texto)

    def test_magic_online_no_promete_que_nunca_sale_tu_nombre(self):
        for pagina, (frase, promesa) in MAGIC_ONLINE.items():
            texto = _leer(f"{pagina}/index.html")
            with self.subTest(pagina=pagina):
                self.assertEqual(texto.count(frase), 2)     # el texto visible y el JSON-LD
                self.assertNotIn(promesa, texto)

    def test_las_guias_dicen_que_nombres_van_en_el_analisis(self):
        for idioma, (punto, coach, promesa) in GUIAS.items():
            texto = _leer(f"guia/guia_manalab_{idioma}.html")
            with self.subTest(idioma=idioma):
                self.assertIn(punto, texto)
                self.assertIn(coach, texto)
                self.assertNotIn(promesa, texto)


if __name__ == "__main__":
    unittest.main()
