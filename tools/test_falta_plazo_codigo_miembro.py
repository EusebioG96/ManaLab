"""Falla a propósito mientras la política de privacidad lleve la marca del plazo de conservación del código de miembro (MON-10).

La frase aprobada dice «la huella del código, mientras sea válido y [X días] después»: el plazo lo decide Marketing.
Hasta entonces la página lleva una marca invisible (`<span data-falta="plazo-codigo-miembro" hidden>`) y esta PR no se puede fusionar por
descuido. Para arreglarlo: escribir el plazo en el lugar de la marca, en `plantillas/paginas/privacy/index.pagina` (es y en), y ejecutar
`python3 tools/construir_web.py`."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_web

MARCA = 'data-falta="plazo-codigo-miembro"'
PAGINAS = ("privacy/index.html",)   # una sola página con el texto en español y en inglés


class TestFaltaPlazoCodigoMiembro(unittest.TestCase):
    def test_la_privacidad_ya_lleva_el_plazo_del_codigo_de_miembro(self):
        con_marca = [p for p in PAGINAS if (construir_web.RAIZ / p).is_file() and MARCA in (construir_web.RAIZ / p).read_text(encoding="utf-8")]
        plantilla = (construir_web.RAIZ / "plantillas/paginas/privacy/index.pagina").read_text(encoding="utf-8")
        self.assertFalse(con_marca or MARCA in plantilla, "Falta el plazo del código de miembro (privacidad es y en: la marca data-falta=plazo-codigo-miembro sigue puesta)")


if __name__ == "__main__":
    unittest.main()
