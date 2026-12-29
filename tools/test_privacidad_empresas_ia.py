#!/usr/bin/env python3
"""Ningún texto de la web nombra a las empresas de IA que reciben datos ni sus países (decisión de Eusebio, 25/12/2026): la política dice, en
español y en inglés, que van a empresas de IA con servidores fuera de España, sin prometer qué hacen con ellos, y cómo preguntar. Dice
también qué se manda: la pregunta del jugador en el análisis de pago, y ni pregunta ni nombre del mazo en el gratis.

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
    "es": {"Análisis con IA": ("y tu pregunta, si escribes una", "siempre que los reconozca", "ahí ManaLab no quita ningún nombre"),
           "Análisis gratis semanal.": ("sin el nombre que le pusiste al mazo y sin ninguna pregunta",)},
    "en": {"AI analysis": ("and your question, if you write one", "as long as it recognizes them", "ManaLab doesn't remove any names from them"),
           "Free weekly analysis.": ("without the name you gave the deck and without any question",)},
}
FECHA = {"es": "<strong>Última actualización:</strong> 29 de diciembre de 2026</p>",
         "en": "<strong>Last updated:</strong> 29 December 2026</p>"}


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


if __name__ == "__main__":
    unittest.main()
