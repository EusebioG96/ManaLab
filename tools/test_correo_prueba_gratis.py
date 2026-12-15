"""MON-03: la prueba gratis por correo se retiró de la web, así que ningún enlace «mailto:» lleva ya el asunto con el que el
script de Gmail (servidor_ia/gmail/Codigo.gs) contestaba solo con un código de prueba. Antes (ML-376) este test exigía
justo lo contrario: que cada enlace de prueba llevara ese asunto."""
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_web

RAIZ = construir_web.RAIZ
ASUNTOS_DE_PRUEBA = ("Prueba gratis de la IA", "Free AI trial")   # los que reconoce Codigo.gs
ENLACE = re.compile(r'href="mailto:manalab\.app@gmail\.com([^"]*)"')


class TestCorreoPruebaGratis(unittest.TestCase):
    def test_ningun_correo_de_la_web_pide_la_prueba_gratis(self):
        vistos = 0
        for pagina in construir_web.listar_paginas(RAIZ):
            for resto in ENLACE.findall((RAIZ / pagina).read_text(encoding="utf-8")):
                vistos += 1
                asunto = re.search(r"[?&]subject=([^&]*)", resto.replace("&amp;", "&"))
                with self.subTest(pagina=pagina.as_posix()):
                    self.assertTrue(asunto is None or unquote(asunto.group(1)) not in ASUNTOS_DE_PRUEBA)
        self.assertGreaterEqual(vistos, 5)   # los correos de contacto siguen ahí

    def test_la_web_no_ofrece_ya_la_prueba_por_correo(self):
        frases = ("Ask for a free trial", "Pide una prueba gratis", "Peça um teste grátis", "無料トライアルを申し込めます",
                  # botones de pedir la prueba que describían las guías (en, es, pt, ja, ko, fr, it, zh, de)
                  "Pedir prueba gratis", "Pedir teste grátis", "無料トライアルを申し込む", "무료 체험 신청", "Demander un essai gratuit",
                  "Richiedi la prova gratuita", "申请免费试用", "Gratis-Test anfragen")
        for pagina in construir_web.listar_paginas(RAIZ):
            texto = (RAIZ / pagina).read_text(encoding="utf-8")
            for frase in frases:
                with self.subTest(pagina=pagina.as_posix(), frase=frase):
                    self.assertNotIn(frase, texto)

    def test_la_frase_nueva_esta_en_las_paginas_que_ofrecian_la_prueba(self):
        for ruta, frase in (("index.html", "ManaLab gives you one free analysis every week."),
                            ("es/index.html", "Con ManaLab tienes un análisis gratis cada semana."),
                            ("ja/index.html", "毎週1回、無料で分析できます。"),
                            ("pt/index.html", "O ManaLab tem uma análise grátis por semana.")):
            with self.subTest(pagina=ruta):
                # portada V3: solo en el bloque de la IA (sus preguntas son las de la maqueta)
                self.assertEqual((RAIZ / ruta).read_text(encoding="utf-8").count(frase), 1)


if __name__ == "__main__":
    unittest.main()
