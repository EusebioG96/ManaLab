#!/usr/bin/env python3
"""Cuenta las descargas reales del ZIP de ManaLab y escribe datos/descargas.json (solo biblioteca estándar).

Es la ÚNICA herramienta de la web que usa la red para esta cifra: construir_web.py y construir_portada.py solo leen el JSON.
Suma ``download_count`` de los assets de las releases PUBLICADAS (ni borrador ni prerrelease) de EusebioG96/ManaLab cuyo nombre es
``ManaLab-portable.zip`` o ``ManaLab-X.Y.Z-portable.zip``; no cuentan las firmas ``.sha256``, el manual en PDF ni los archivos de código fuente.
La API de GitHub se recorre con paginación y, si existe ``GITHUB_TOKEN``, autenticada.

Uso:  python3 tools/actualizar_descargas.py [salida]      (por defecto datos/descargas.json en la raíz del repositorio)
Variables: GITHUB_REPOSITORY (por defecto EusebioG96/ManaLab), GITHUB_TOKEN (opcional).
Si algo falla sale con 1 y NO toca el JSON anterior.
"""
import datetime
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

REPO = os.environ.get("GITHUB_REPOSITORY") or "EusebioG96/ManaLab"
FUENTE = f"GitHub Releases {REPO}"
ASSET_ZIP = re.compile(r"^ManaLab(-\d+\.\d+\.\d+)?-portable\.zip$")
POR_PAGINA = 100
MAX_PAGINAS = 20


def _get(url: str, token: str | None) -> list:
    cab = {"Accept": "application/vnd.github+json", "User-Agent": "manalab-descargas"}
    if token:
        cab["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=30) as r:
        return json.loads(r.read(5_000_000))


def contar(releases: list) -> tuple[int, int]:
    """(total de descargas, releases contadas) de una lista de releases de la API de GitHub."""
    total = versiones = 0
    for r in releases:
        if r.get("draft") or r.get("prerelease"):
            continue
        cuenta = [a for a in r.get("assets") or [] if ASSET_ZIP.fullmatch(str(a.get("name", "")))]
        if not cuenta:
            continue
        versiones += 1
        total += sum(int(a.get("download_count") or 0) for a in cuenta)
    return total, versiones


def recoger(token: str | None, leer=_get) -> list:
    """Todas las releases, página a página, hasta que una página venga corta."""
    todas = []
    for pagina in range(1, MAX_PAGINAS + 1):
        trozo = leer(f"https://api.github.com/repos/{REPO}/releases?per_page={POR_PAGINA}&page={pagina}", token)
        if not isinstance(trozo, list):
            raise ValueError("la API no devolvió una lista de releases")
        todas.extend(trozo)
        if len(trozo) < POR_PAGINA:
            return todas
    raise ValueError("demasiadas páginas de releases")


def datos(releases: list, hoy: datetime.date) -> dict:
    total, versiones = contar(releases)
    if total < 1 or versiones < 1:
        raise ValueError("no se encontró ninguna descarga del ZIP; no se escribe cifra")
    return {"total": total, "corte": hoy.isoformat(), "versiones": versiones, "fuente": FUENTE}


def main(argv: list[str]) -> int:
    salida = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent / "datos" / "descargas.json"
    try:
        nuevos = datos(recoger(os.environ.get("GITHUB_TOKEN") or None), datetime.datetime.now(datetime.timezone.utc).date())
    except (OSError, ValueError) as error:
        print(f"no se pudo actualizar las descargas: {error}", file=sys.stderr)
        return 1
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(nuevos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{salida}: {nuevos['total']} descargas en {nuevos['versiones']} versiones a {nuevos['corte']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
