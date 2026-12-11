"""Falla a propósito mientras la política de privacidad lleve la marca de la fecha de encendido del análisis gratis (MON-03).

La frase aprobada dice «Desde el {fecha} ya no damos códigos de prueba»: la fecha la pone Eusebio el día que enciende el análisis gratis.
Hasta entonces la página lleva una marca invisible (`<span data-falta="fecha-encendido" hidden>`) y esta PR no se puede fusionar por
descuido. Para arreglarlo: escribir la fecha en el lugar de la marca, en `plantillas/paginas/privacy/index.pagina` (es y en), y ejecutar
`python3 tools/construir_web.py`."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_web

MARCA = 'data-falta="fecha-encendido"'
PAGINAS = ("privacy/index.html",)   # una sola página con el texto en español y en inglés


class TestFaltaFechaEncendido(unittest.TestCase):
    def test_la_privacidad_ya_lleva_la_fecha_de_encendido(self):
        con_marca = [p for p in PAGINAS if (construir_web.RAIZ / p).is_file() and MARCA in (construir_web.RAIZ / p).read_text(encoding="utf-8")]
        plantilla = (construir_web.RAIZ / "plantillas/paginas/privacy/index.pagina").read_text(encoding="utf-8")
        self.assertFalse(con_marca or MARCA in plantilla, "Falta la fecha de encendido (privacidad es y en: la marca data-falta=fecha-encendido sigue puesta)")


if __name__ == "__main__":
    unittest.main()
