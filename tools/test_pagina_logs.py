"""Página /logs/: guías en PDF para enviar los logs de las partidas (se pasa por enlace directo, no para buscadores)."""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PAGINA = RAIZ / "logs" / "index.html"
PDF = (
    "/logs/manalab_send_your_logs_en.pdf",
    "/logs/manalab_enviar_logs_es.pdf",
    "/logs/manalab_enviar_logs_pt-br.pdf",
    "/logs/manalab_log_okurikata_ja.pdf",
)


class TestPaginaLogs(unittest.TestCase):
    def setUp(self):
        self.assertTrue(PAGINA.is_file(), "falta logs/index.html")
        self.html = PAGINA.read_text(encoding="utf-8")

    def test_enlaza_a_los_cuatro_pdf_y_existen(self):
        enlaces = re.findall(r'href="(/logs/[^"]+\.pdf)"', self.html)
        self.assertEqual(sorted(enlaces), sorted(PDF))
        for ruta in PDF:
            archivo = RAIZ / ruta.lstrip("/")
            with self.subTest(ruta):
                self.assertTrue(archivo.is_file())
                self.assertTrue(archivo.read_bytes().startswith(b"%PDF"))

    def test_noindex_y_fuera_del_sitemap(self):
        self.assertIn('<meta name="robots" content="noindex"', self.html)
        self.assertNotIn("/logs/", (RAIZ / "sitemap.xml").read_text(encoding="utf-8").replace("detailed-logs/", ""))

    def test_lleva_el_correo_y_el_idioma_de_cada_boton(self):
        self.assertIn("mailto:manalab.app@gmail.com", self.html)
        for texto in ("English", "Español", "Português (Brasil)", "日本語"):
            self.assertIn(f">{texto}</a>", self.html)

    def test_sin_enlace_desde_cabecera_ni_pie(self):
        for pagina in ("index.html", "es/index.html", "privacy/index.html"):
            self.assertNotIn('href="/logs/"', (RAIZ / pagina).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
