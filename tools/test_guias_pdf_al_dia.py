"""Issue #19: avisa si el HTML de una guía cambió y su PDF no se regeneró (compara huellas, sin navegador).

Si falla: `python3 tools/generar_pdfs_guia.py` (necesita Playwright/Chromium) y sube los PDF, el ZIP y el manifiesto.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generar_pdfs_guia as G  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent


def desfasadas(guia: Path) -> list[str]:
    """Idiomas cuyo HTML ya no coincide con la huella con la que se generó el PDF (o sin manifiesto/PDF)."""
    manifiesto = guia / G.MANIFIESTO
    if not manifiesto.is_file():
        return list(G.IDIOMAS)
    guardadas = json.loads(manifiesto.read_text(encoding="utf-8")).get("html_sha256", {})
    actuales = G.huellas_de(guia)
    return [i for i in G.IDIOMAS if guardadas.get(i) != actuales[i] or not (guia / f"guia_manalab_{i}.pdf").is_file()]


class TestPdfDeLasGuiasAlDia(unittest.TestCase):
    def test_los_pdf_del_repo_corresponden_a_su_html(self):
        self.assertEqual(desfasadas(RAIZ / "guia"), [], "PDF desfasado: ejecuta python3 tools/generar_pdfs_guia.py")


class TestDeteccionDeDesfase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.guia = Path(self.dir.name)
        for i in G.IDIOMAS:
            (self.guia / f"guia_manalab_{i}.html").write_text(f"<h1>{i}</h1>", encoding="utf-8")
            (self.guia / f"guia_manalab_{i}.pdf").write_bytes(b"%PDF")
        (self.guia / G.MANIFIESTO).write_bytes(G.manifiesto_bytes(G.huellas_de(self.guia)))

    def test_al_dia(self):
        self.assertEqual(desfasadas(self.guia), [])

    def test_cambiar_un_texto_sin_regenerar_se_detecta_solo_en_ese_idioma(self):
        (self.guia / "guia_manalab_ja.html").write_text("<h1>otro texto</h1>", encoding="utf-8")
        self.assertEqual(desfasadas(self.guia), ["ja"])

    def test_los_saltos_de_linea_no_cuentan(self):
        (self.guia / "guia_manalab_es.html").write_bytes(b"<h1>es</h1>\r\n")
        (self.guia / "guia_manalab_en.html").write_bytes(b"a\nb\n")
        self.guia.joinpath(G.MANIFIESTO).write_bytes(G.manifiesto_bytes(G.huellas_de(self.guia)))
        (self.guia / "guia_manalab_en.html").write_bytes(b"a\r\nb\r\n")
        self.assertEqual(desfasadas(self.guia), [])

    def test_sin_manifiesto_o_sin_pdf_se_avisa(self):
        (self.guia / "guia_manalab_fr.pdf").unlink()
        self.assertEqual(desfasadas(self.guia), ["fr"])
        (self.guia / G.MANIFIESTO).unlink()
        self.assertEqual(desfasadas(self.guia), list(G.IDIOMAS))


if __name__ == "__main__":
    unittest.main()
