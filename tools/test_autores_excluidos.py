#!/usr/bin/env python3
"""ML-446: las guías de los autores de tools/autores_excluidos.json no salen en Learn (HTML generado en los 4 idiomas ni copia learn/guias.json).
Sin red ni navegador.

Uso:  python3 -m pytest tools/test_autores_excluidos.py
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
import actualizar_guias_web  # noqa: E402
import construir_web  # noqa: E402
import guias_web  # noqa: E402

PAGINAS = ("learn/index.html", "es/aprender/index.html", "pt/aprender/index.html", "ja/learn/index.html")
EXCLUIDO = "Yuya Hosokawa (yuyan)"


def guia(i: int, *autores: str, compras: int = 1) -> dict:
    return {"name": f"Guía de prueba {i}", "description": "d", "url": f"https://metafy.gg/guides/view/g{i}", "cover_url": "", "price": None,
            "subscriber_only": False, "authors": [{"name": a} for a in autores], "average_rating": None, "review_count": 0,
            "total_reading_time_minutes": 5, "purchase_count": compras}


# La del excluido es la MÁS comprada: sin exclusión saldría la primera de la primera página.
GUIAS = [guia(1, EXCLUIDO, compras=900), guia(2, "Lucía Ferrer (lucia)", compras=50), guia(3, "Otro Autor (otro)", compras=40),
         guia(4, "Lucía Ferrer (lucia)", EXCLUIDO, compras=30), guia(5, "Sin handle", compras=20)]


def construir_con(excluidos: object, guias: list = GUIAS) -> Path:
    """Construye la web en una carpeta temporal con esas guías y ese archivo de exclusión (None = sin archivo); devuelve la salida."""
    base = Path(tempfile.mkdtemp())
    repo = base / "repo"
    (repo / "learn").mkdir(parents=True)
    (repo / "tools").mkdir()
    shutil.copytree(RAIZ / "plantillas", repo / "plantillas")
    shutil.copy(RAIZ / "version.json", repo / "version.json")
    contenido = json.loads((RAIZ / "contenido.json").read_text(encoding="utf-8"))
    contenido["destacados"] = []
    (repo / "contenido.json").write_text(json.dumps(contenido), encoding="utf-8")
    (repo / "learn" / "guias.json").write_text(json.dumps({"v": 1, "actualizada": "2026-11-28T12:00:00.000Z", "guias": guias}), encoding="utf-8")
    if excluidos is not None:
        (repo / "tools" / "autores_excluidos.json").write_text(json.dumps({"autores": excluidos}), encoding="utf-8")
    salida = base / "salida"
    construir_web.construir(repo, salida)
    return salida


def paginas(salida: Path) -> dict:
    return {p: (salida / p).read_text(encoding="utf-8") for p in PAGINAS}


class LearnSinAutoresExcluidos(unittest.TestCase):
    def comprobar(self, excluidos: object, esperadas: list) -> None:
        for ruta, html in paginas(construir_con(excluidos)).items():
            for i in range(1, 6):
                self.assertEqual(f"Guía de prueba {i}" in html, i in esperadas, f"{ruta}: guía {i}")
                self.assertEqual(f"/guides/view/g{i}" in html, i in esperadas, f"{ruta}: enlace de la guía {i}")

    def test_el_excluido_no_sale_en_los_cuatro_idiomas_ni_solo_ni_acompanado(self):
        self.comprobar(["yuyan"], [2, 3, 5])

    def test_sin_archivo_o_con_lista_vacia_sale_todo_como_hoy(self):
        self.comprobar(None, [1, 2, 3, 4, 5])
        self.comprobar([], [1, 2, 3, 4, 5])
        self.comprobar(["ninguno", "yuya"], [1, 2, 3, 4, 5])   # ni un prefijo del handle ni parte del nombre cuentan

    def test_mayusculas_arroba_nombre_entero_y_varios_autores(self):
        self.comprobar(["@YuYan"], [2, 3, 5])
        self.comprobar([" yuya hosokawa (YUYAN) "], [2, 3, 5])
        self.comprobar(["yuyan", "@OTRO", "Sin handle"], [2])

    def test_la_cuenta_y_el_numero_de_guias_son_las_que_quedan(self):
        html = paginas(construir_con(["yuyan"]))["learn/index.html"]
        self.assertEqual(html.count('class="guia'), 3)
        self.assertIn("3 guides", html)

    def test_un_archivo_de_exclusion_mal_formado_no_se_ignora(self):
        raiz = Path(tempfile.mkdtemp())
        (raiz / "tools").mkdir()
        for malo in ('{"autores": "yuyan"}', "[1]", "no es json", '{"autores": [3]}'):
            (raiz / "tools" / "autores_excluidos.json").write_text(malo, encoding="utf-8")
            with self.assertRaises(ValueError, msg=malo):
                guias_web.leer_autores_excluidos(raiz)


class CopiaDeLaLista(unittest.TestCase):
    def test_actualizar_guarda_la_copia_sin_los_autores_excluidos(self):
        raiz = Path(tempfile.mkdtemp())
        (raiz / "tools").mkdir()
        (raiz / "tools" / "autores_excluidos.json").write_text('{"autores": ["@yuyan"]}', encoding="utf-8")
        texto = json.dumps({"v": 1, "actualizada": "2026-11-28T12:00:00.000Z", "guias": GUIAS})
        self.assertTrue(actualizar_guias(raiz, texto).startswith("guardada (3 guías)"))
        copia = json.loads((raiz / "learn" / "guias.json").read_text(encoding="utf-8"))
        self.assertEqual([g["name"] for g in copia["guias"]], ["Guía de prueba 2", "Guía de prueba 3", "Guía de prueba 5"])

    def test_el_repositorio_real_no_lleva_guias_de_autores_excluidos(self):
        excluidos = guias_web.leer_autores_excluidos(RAIZ)
        self.assertIn("yuyan", excluidos)
        copia = guias_web.validar_texto((RAIZ / "learn" / "guias.json").read_text(encoding="utf-8"))["guias"]
        self.assertTrue(copia)
        self.assertEqual(guias_web.sin_autores_excluidos(copia, excluidos), copia)
        for ruta in PAGINAS:
            html = (RAIZ / ruta).read_text(encoding="utf-8")
            for guia_cruda in json.loads((RAIZ / "learn" / "guias.json").read_text(encoding="utf-8"))["guias"]:
                self.assertNotIn("(yuyan)", json.dumps(guia_cruda, ensure_ascii=False))
            self.assertNotIn("(yuyan)", html, ruta)


def actualizar_guias(raiz: Path, texto: str) -> str:
    return actualizar_guias_web.actualizar(raiz, texto)


if __name__ == "__main__":
    unittest.main()
