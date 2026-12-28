#!/usr/bin/env python3
"""Publica una partida .manalab como ejemplo de la página que las abre, con dirección e imagen propias (ML-553).

Uso:  python3 tools/publicar_ejemplo.py partida.manalab

Del archivo solo sale lo que la página necesita para dibujar la partida (lista de permitidos): se quedan fuera los nombres de los
jugadores, las notas, los datos de coach, los mazos y cualquier línea de la cronología que no sea una jugada reconocida (chat incluido).
Si después queda algún nombre, no publica nada. Limpia, escribe ``replay/ejemplos/<n>.manalab``, hace la imagen de redes con Playwright,
apunta el ejemplo en ``ejemplos.json`` y regenera la web. Volver a publicar con el mismo ``--slug`` sustituye el ejemplo.

Opciones: ``--slug``, ``--nombre NOMBRE`` (otro nombre que no puede salir; repetible), ``--imagen foto.jpg`` (1200×630, en vez de hacerla).
"""
import argparse
import gzip
import json
import mimetypes
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir_repeticion  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
MAX_BYTES = 16 * 1024 * 1024            # el mismo tope que la página
ANCHO, ALTO = 1200, 630                 # la imagen que enseña un enlace pegado
JUEGOS = {"arena": "MTG Arena", "mtgo": "Magic Online"}
FILA = ("partida", "plataforma", "formato", "turno", "resultado", "motivo", "mulligans", "mano_inicial", "mano_final", "colores_oponente")
DETALLE = ("plataforma", "inferido", "version", "resultado", "vidas_finales", "linea", "truncada", "eventos", "eventos_v", "pila_v",
           "manos", "al_fondo", "fotos", "momentos")
EVENTO = ("l", "f", "i", "ob", "d", "k", "q", "c", "g", "a", "x", "ct", "z", "h", "fi", "gi", "pa", "pr")
CARTA = ("i", "n", "g", "col", "q", "pt", "lealtad", "danio", "bloquea", "ctr", "girada", "tierra", "criatura", "planeswalker", "ficha",
         "ataca", "bloqueada", "hab")
LISTAS = ("mano", "pila", "cy", "cr", "gy", "gr", "ey", "er")
FOTO = ("turno", "final", "vidas", "zonas")
# Las formas de línea que entiende replay/lineas.js, ya sin nombres. Cualquier otra se vacía (los eventos apuntan a la línea por su número).
LINEAS = tuple(re.compile(p) for p in (
    r"— Turno \d{1,4} \((?:yo|rival)\) —",
    r"vida (?:yo|rival): -?\d{1,6} → -?\d{1,6}",
    r"(?:yo|rival) (?:apunta|daño|habilidad|ataca con|bloquea|crea ficha): .{1,600}",
    r"(?:yo|rival) (?:juega tierra|lanza|es anulada|es destruida|muere por daño|muere \(resistencia 0\)|es sacrificada|es exiliada"
    r"|se descarta|va al cementerio desde la biblioteca|vuelve a la mano|roba): .{1,300}",
    r"(?:yo|rival) puts .{1,200} (?:into their graveyard|on (?:the )?(?:top|bottom) of their library)\.?",
    r"(?:yo|rival) (?:puts|removes) .{1,40} counters? (?:on|from) .{1,200}",
    r"(?:yo|rival)'s [^:]{1,150} creates [^:]{1,200}",
    r"(?!(?:yo|rival) )[^:]{1,150} blocks [^:]{1,200}",
))
TEXTOS = {   # título, descripción y texto de la imagen; {juego} y {formato}. ja y pt no los ha revisado un nativo.
    "en": ("{juego} {formato} game, turn by turn", "Watch a {juego} {formato} game turn by turn in your browser. Player names are removed.",
           "Board of a {juego} {formato} game replayed turn by turn"),
    "es": ("Partida de {formato} en {juego}, turno a turno",
           "Mira una partida de {formato} en {juego} turno a turno en tu navegador. Sin nombres de jugadores.",
           "Mesa de una partida de {formato} en {juego} repetida turno a turno"),
    "pt": ("Partida de {formato} no {juego}, turno a turno",
           "Veja uma partida de {formato} no {juego} turno a turno no seu navegador. Sem nomes de jogadores.",
           "Mesa de uma partida de {formato} no {juego} revista turno a turno"),
    "ja": ("{juego}の{formato}対戦をターンごとに", "{juego}の{formato}対戦をブラウザでターンごとに見返せます。プレイヤー名は含まれません。",
           "{juego}の{formato}対戦をターンごとに再現した盤面"),
}


class NoSePublica(Exception):
    """El ejemplo no se puede publicar; el mensaje dice por qué."""


def _solo(dato: object, claves: tuple) -> dict:
    return {k: dato[k] for k in claves if k in dato} if isinstance(dato, dict) else {}


def _cartas(lista: object) -> list:
    return [_solo(c, CARTA) for c in lista if isinstance(c, dict)] if isinstance(lista, list) else []


def _cambio(d: object) -> dict:
    """El cambio de tablero de un evento, solo con las claves conocidas."""
    salida = _solo(d, ("v", "z"))
    for clave in LISTAS:
        lista = d.get(clave) if isinstance(d, dict) else None
        if not isinstance(lista, dict):
            continue
        nueva = {k: _cartas(lista[k]) for k in ("+", "=") if k in lista}
        if "-" in lista:
            nueva["-"] = lista["-"]
        if isinstance(lista.get("~"), dict):
            nueva["~"] = {i: _solo(p, CARTA) for i, p in lista["~"].items() if re.fullmatch(r"-?\d{1,10}", i)}
        salida[clave] = nueva
    return salida


def _foto(f: object) -> dict:
    salida = _solo(f, FOTO)
    for clave in ("mano", "pila", "campo_yo", "campo_rival"):
        salida[clave] = _cartas(f.get(clave)) if isinstance(f, dict) else []
    for clave in ("cementerio", "exilio"):
        lados = f.get(clave) if isinstance(f, dict) else None
        if isinstance(lados, dict):
            salida[clave] = {q: _cartas(lados.get(q)) for q in ("yo", "rival")}
    return salida


def nombres_de(doc: dict, extra: list) -> dict:
    """{"yo": [...], "rival": [...]}: cómo pueden aparecer los jugadores (con y sin «#12345» y sin guiones de los bordes)."""
    lados = {"yo": {doc.get("jugador")}, "rival": set()}
    for p in doc["partidas"]:
        lados["yo"].add(p["fila"].get("jugador"))
        lados["rival"].add(p["fila"].get("oponente"))
    for lado, valores in lados.items():
        limpios = {v.strip() for v in valores if isinstance(v, str) and v.strip()}
        limpios |= {v.split("#")[0].strip() for v in limpios}
        limpios |= {v.strip("_-. ") for v in limpios}
        lados[lado] = sorted((v for v in limpios if v), key=len, reverse=True)
    if not (lados["yo"] and lados["rival"]):
        raise NoSePublica("el archivo no trae el nombre de los dos jugadores: no se puede comprobar que no quede ninguno")
    lados["extra"] = [n.strip() for n in extra if n.strip()]
    return lados


def _patron(nombre: str) -> re.Pattern:
    """Un nombre largo se busca también pegado a otras letras; uno corto, solo como palabra (si no, saldría dentro de media carta)."""
    cuerpo = re.escape(nombre)
    return re.compile(cuerpo if len(nombre) >= 5 else rf"(?<!\w){cuerpo}(?!\w)", re.IGNORECASE)


def _linea(texto: object, nombres: dict) -> str:
    """La línea con los jugadores como «yo» y «rival», o «» si no es una jugada reconocida."""
    if not isinstance(texto, str):
        return ""
    for lado in ("rival", "yo"):
        for nombre in nombres[lado]:
            texto = re.sub(rf"(?<!\w){re.escape(nombre)}(?!\w)", lado, texto, flags=re.IGNORECASE)
    texto = " ".join(texto.split())
    return texto if any(p.fullmatch(texto) for p in LINEAS) else ""


def _detalle(det: object, nombres: dict) -> dict:
    salida = _solo(det, DETALLE)
    salida["linea"] = [_linea(t, nombres) for t in salida.get("linea") or []]
    if "inferido" in salida:
        salida["inferido"] = {}
    if isinstance(salida.get("eventos"), list):
        salida["eventos"] = [{**_solo(e, EVENTO), **({"d": _cambio(e["d"])} if isinstance(e, dict) and "d" in e else {})}
                             for e in salida["eventos"]]
    salida["fotos"] = [_foto(f) for f in salida.get("fotos") or []]
    salida["momentos"] = [{"k": "fin", "turno": m.get("turno"), "foto": _foto(m.get("foto"))}
                          for m in salida.get("momentos") or [] if isinstance(m, dict) and m.get("k") == "fin"]
    return salida


def _textos_de(dato: object):
    """Todas las cadenas del documento; de las claves, solo las de dentro de los datos (los nombres de campo son fijos)."""
    if isinstance(dato, str):
        yield dato
    elif isinstance(dato, dict):
        for valor in dato.values():
            yield from _textos_de(valor)
    elif isinstance(dato, list):
        for valor in dato:
            yield from _textos_de(valor)


def limpiar(doc: object, extra: list = ()) -> dict:
    """El documento .manalab que se puede publicar. Lanza NoSePublica si no es una exportación o si queda algún nombre."""
    if not isinstance(doc, dict) or doc.get("formato") != "manalab-partidas" or doc.get("version") != 1:
        raise NoSePublica("no es una exportación de partidas de ManaLab que se sepa leer")
    partidas = [p for p in doc.get("partidas") or [] if isinstance(p, dict) and isinstance(p.get("fila"), dict)]
    if not partidas:
        raise NoSePublica("el archivo no trae partidas")
    if len({p["fila"].get("match_id_arena") or p["fila"].get("match") for p in partidas}) > 1:
        raise NoSePublica("el archivo trae más de un match: exporta solo el del ejemplo")
    nombres = nombres_de({**doc, "partidas": partidas}, list(extra))
    limpio = {"formato": "manalab-partidas", "version": 1, "jugador": "", "partidas": [
        {"fila": {**_solo(p["fila"], FILA), "fecha": str(p["fila"].get("fecha", ""))[:10], "jugador": "", "oponente": "",
                  "match_id_arena": "ejemplo"},
         "detalle": _detalle(p.get("detalle"), nombres)} for p in partidas], "mazos": {}}
    comprobar_sin_nombres(list(_textos_de(limpio)), nombres)
    return limpio


def comprobar_sin_nombres(textos: list, nombres: dict) -> None:
    """Lanza NoSePublica si algún nombre sale en alguno de los textos. No dice en cuál: el mensaje puede acabar en un registro."""
    for lado, etiqueta in (("yo", "tuyo"), ("rival", "del rival"), ("extra", "de --nombre")):
        for nombre in nombres[lado]:
            patron = _patron(nombre)
            if any(patron.search(t) for t in textos):
                raise NoSePublica(f"queda un nombre {etiqueta} en la partida (¿una carta que se llama igual?): no se publica nada")


def leer(ruta: Path) -> dict:
    with open(ruta, "rb") as f:
        datos = f.read(MAX_BYTES + 1)
    if datos[:2] == b"\x1f\x8b":
        with gzip.GzipFile(ruta) as z:
            datos = z.read(2 * MAX_BYTES + 1)
    if len(datos) > 2 * MAX_BYTES:
        raise NoSePublica("el archivo es demasiado grande")
    try:
        return json.loads(datos)
    except ValueError as error:
        raise NoSePublica("no es una partida de ManaLab (no se puede leer)") from error


def hacer_imagen(raiz: Path, ruta: str, destino: Path) -> None:
    """Abre la página del ejemplo en Chromium (servida desde ``raiz``) y guarda la mesa en ``destino`` a 1200×630."""
    try:
        from playwright.sync_api import Error, sync_playwright   # solo hace falta para la imagen
    except ImportError as error:
        raise NoSePublica("hace falta Playwright para la imagen (o pásala con --imagen)") from error

    def atender(peticion):
        url = urlparse(peticion.request.url)
        if url.netloc != "manalab.es":
            return peticion.continue_() if url.netloc.endswith("scryfall.io") or url.netloc == "api.scryfall.com" else peticion.abort()
        archivo = raiz / (url.path.lstrip("/") + ("index.html" if url.path.endswith("/") else ""))
        if not archivo.is_file():
            return peticion.fulfill(status=404, body="")
        return peticion.fulfill(status=200, body=archivo.read_bytes(),
                                content_type=mimetypes.guess_type(archivo.name)[0] or "application/octet-stream")

    with sync_playwright() as pw:
        navegador = pw.chromium.launch()
        try:
            pagina = navegador.new_page(viewport={"width": ANCHO, "height": ALTO}, reduced_motion="reduce")
            pagina.route("**/*", atender)
            pagina.goto("https://manalab.es" + ruta, wait_until="load")
            pagina.wait_for_selector(".rep-sup", timeout=15000)
            for _ in range(8):   # unos pasos, para que la mesa no salga vacía
                if pagina.is_enabled(".rep-cab .primario"):
                    pagina.click(".rep-cab .primario")
            pagina.evaluate("document.querySelector('[data-rep=visor]').scrollIntoView({block: 'start', behavior: 'instant'})")
            pagina.wait_for_timeout(2500)   # las imágenes de las cartas
            pagina.screenshot(path=str(destino), type="jpeg", quality=88)
        except Error as error:
            raise NoSePublica(f"la página no abre la partida limpia: {str(error).splitlines()[0]}") from error
        finally:
            navegador.close()


def _entrada(raiz: Path, doc: dict, slug: str | None) -> dict:
    fila = doc["partidas"][0]["fila"]
    juego = "mtgo" if fila.get("plataforma") == "mtgo" else "arena"
    formato = fila.get("formato") or ""
    formato = formato if re.fullmatch(r"[A-Za-z]{1,20}", formato) else ""
    slug = slug or "-".join(filter(None, [JUEGOS[juego].lower().replace(" ", "-"), formato.lower()]))
    if not construir_repeticion._SLUG.fullmatch(slug):
        raise NoSePublica("el slug solo admite minúsculas, números y guiones")
    ejemplos = construir_repeticion.leer_ejemplos(raiz)
    usados = {e["n"] for e in ejemplos if e["slug"] != slug}
    previo = next((e["n"] for e in ejemplos if e["slug"] == slug), None)
    libre = next((n for n in range(1, construir_repeticion.MAX_EJEMPLOS + 1) if n not in usados), None)
    if previo is None and libre is None:
        raise NoSePublica("ya está el máximo de ejemplos")
    n = previo or libre
    textos = {}
    for idioma, plantillas in TEXTOS.items():
        titulo, descripcion, alt = (" ".join(p.format(juego=JUEGOS[juego], formato=formato).split()) for p in plantillas)
        if not formato:   # sin formato no queda «de  en»
            titulo, descripcion, alt = (re.sub(r"(Partida|partida) (de|em) (en|no) ", r"\1 \3 ", t) for t in (titulo, descripcion, alt))
        textos[idioma] = {"titulo": titulo, "descripcion": descripcion, "imagen_alt": alt}
    return {"n": n, "slug": slug, "archivo": f"replay/ejemplos/{n}.manalab", "imagen": f"img/repeticion_{n}.jpg", "textos": textos}


def _construir(raiz: Path) -> None:
    subprocess.run([sys.executable, str(raiz / "tools" / "construir_web.py")], check=True, cwd=raiz, stdout=subprocess.DEVNULL)


def publicar(raiz: Path, ruta: Path, slug: str | None = None, extra: list = (), imagen: Path | None = None) -> str:
    """Publica el ejemplo en ``raiz`` y devuelve su dirección. Si algo falla, deja la web como estaba."""
    doc = limpiar(leer(ruta), extra)
    entrada = _entrada(raiz, doc, slug)
    lista = raiz / construir_repeticion.CARPETA / "ejemplos.json"
    archivo, foto = raiz / entrada["archivo"], raiz / entrada["imagen"]
    antes = {p: p.read_bytes() if p.is_file() else None for p in (lista, archivo, foto)}
    ejemplos = [e for e in construir_repeticion.leer_ejemplos(raiz) if e["slug"] != entrada["slug"]] + [entrada]
    try:
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_bytes(gzip.compress(json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0))
        shutil.copyfile(imagen or raiz / construir_repeticion.IMAGEN, foto)   # provisional si se va a hacer la de la mesa
        lista.write_text(json.dumps(ejemplos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        _construir(raiz)
        if imagen is None:
            hacer_imagen(raiz, construir_repeticion.RUTAS["en"] + entrada["slug"] + "/", foto)
    except BaseException:
        for camino, contenido in antes.items():
            if contenido is None:
                camino.unlink(missing_ok=True)
            else:
                camino.write_bytes(contenido)
        _construir(raiz)   # quita las páginas del ejemplo que no llegó a publicarse
        raise
    return construir_repeticion.SITIO + construir_repeticion.RUTAS["en"] + entrada["slug"] + "/"


def principal(argumentos: list[str] | None = None, raiz: Path = RAIZ) -> int:
    analizador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analizador.add_argument("partida", type=Path)
    analizador.add_argument("--slug")
    analizador.add_argument("--nombre", action="append", default=[])
    analizador.add_argument("--imagen", type=Path)
    a = analizador.parse_args(argumentos)
    try:
        direccion = publicar(raiz, a.partida, a.slug, a.nombre, a.imagen)
    except (NoSePublica, OSError) as error:
        print(f"No se ha publicado: {error}", file=sys.stderr)
        return 1
    print(f"Publicado en {direccion}\nMira la imagen y la página, y haz commit de lo que ha cambiado.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
