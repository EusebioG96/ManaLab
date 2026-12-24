#!/usr/bin/env python3
"""Genera las páginas que abren una partida .manalab en el navegador (ML-553): /replay/, /es/repeticion/, /ja/replay/ y /pt/replay/.

Las usa ``construir_web.py``. De aquí salen los textos de la página en cada idioma, su política de seguridad (CSP) y, si las hay, las
páginas de las partidas de ejemplo. El programa que lee y pinta la partida está en ``replay/*.js``. Solo biblioteca estándar.

Partidas de ejemplo: ``plantillas/repeticion/ejemplos.json``, una lista (vacía: no se genera nada y la página no enseña ningún hueco). Cada una:
    {"n": 1, "slug": "mono-red-vs-control", "archivo": "replay/ejemplos/1.manalab", "imagen": "img/repeticion_1.jpg",
     "textos": {"en": {"titulo": "…", "descripcion": "…", "imagen_alt": "…"}, "es": {…}, "pt": {…}, "ja": {…}}}
y sale en ``/replay/<slug>/`` y sus tres idiomas, con su imagen de redes (JPEG de 1200×630), su entrada en el sitemap y su tarjeta en la página.
"""
import base64
import hashlib
import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

SITIO = "https://manalab.es"
CARPETA = Path("plantillas") / "repeticion"
CARPETA_PAGINAS = Path("plantillas") / "paginas"
RUTAS = {"en": "/replay/", "es": "/es/repeticion/", "pt": "/pt/replay/", "ja": "/ja/replay/"}
ETIQUETAS = {"en": "en", "es": "es", "pt": "pt-BR", "ja": "ja"}   # lang y hreflang
LOCALES = {"en": "en_US", "es": "es_ES", "pt": "pt_BR", "ja": "ja_JP"}
CABECERAS = {"en": "cabecera_en 1=p", "es": "cabecera_es 1=l", "pt": "cabecera_pt 1=f", "ja": "cabecera_ja_interior 1=e"}
PIES = {"en": "pie_en 2=c", "es": "pie_es 2=b", "pt": "pie_pt_learn", "ja": "pie_ja_learn"}
IMAGEN = "img/og-3.0.jpg"
# En este orden: cada uno usa lo que han dejado los anteriores
GUIONES = ("textos", "lineas", "validar", "leer", "pasos", "cartas", "frases", "mesa", "visor", "contar", "pagina")
MAX_EJEMPLOS = 6
_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_HUECO = re.compile(r"\[\[(\w+)\]\]")
_ESTILO_EN_LINEA = re.compile(r'<[a-z][a-z0-9]*\b[^<>]*? style="([^"]*)"[^<>]*>')
_HOJA = re.compile(r"<style>(.*?)</style>", re.S)
MARCA_CSP = "{{CSP}}"

# Los errores van por la clave de ErrorDeArchivo (replay/leer.js) y «turnos». ja y pt no los ha revisado un nativo.
TEXTOS = {
    "en": {
        "titulo": "Watch a game turn by turn",
        "descripcion": "Open a .manalab file from MTG Arena or Magic Online and watch the game turn by turn. The file is read in your browser and isn't uploaded.",
        "zona": "Drop a .manalab file here or choose one",
        "privado": "The file is read in your browser and isn't uploaded. Card images load from Scryfall.",
        "descarga": "Save your own games with ManaLab. It's free.",
        "elige": "Choose a game", "ejemplos": "Example games",
        "imagen_alt": "ManaLab dashboard with today's session, win streak and a match in progress",
        "errores": {
            "otro": "This isn't a ManaLab game file.",
            "nueva": "This file comes from a newer version of ManaLab than this page can read.",
            "turnos": "This game was saved without its turns, so there's nothing to replay.",
            "grande": "This file is over 16 MB, the most this page can open.",
            "abierto": "This file is over 32 MB once unzipped, the most this page can open.",
            "muchas": "This file has more than 200 games, the most this page can open.",
            "navegador": "This browser can't open the file. Update it or try another one."}},
    "es": {
        "titulo": "Mira una partida turno a turno",
        "descripcion": "Abre un archivo .manalab de MTG Arena o Magic Online y mira la partida turno a turno. El archivo se lee en tu navegador y no se sube.",
        "zona": "Suelta aquí un archivo .manalab o elígelo",
        "privado": "El archivo se lee en tu navegador y no se sube. Las imágenes de las cartas vienen de Scryfall.",
        "descarga": "Guarda tus partidas con ManaLab. Es gratis.",
        "elige": "Elige una partida", "ejemplos": "Partidas de ejemplo",
        "imagen_alt": "Panel de ManaLab con la sesión de hoy, la racha de victorias y una partida en curso",
        "errores": {
            "otro": "Este archivo no es una partida de ManaLab.",
            "nueva": "Este archivo es de una versión de ManaLab más nueva que la que lee esta página.",
            "turnos": "Esta partida se guardó sin sus turnos y no se puede repetir.",
            "grande": "El archivo pasa de 16 MB, lo máximo que abre esta página.",
            "abierto": "El archivo pasa de 32 MB al descomprimirlo, lo máximo que abre esta página.",
            "muchas": "El archivo trae más de 200 partidas, lo máximo que abre esta página.",
            "navegador": "Este navegador no puede abrir el archivo. Actualízalo o prueba con otro."}},
    "pt": {
        "titulo": "Veja uma partida turno a turno",
        "descripcion": "Abra um arquivo .manalab do MTG Arena ou do Magic Online e veja a partida turno a turno. O arquivo é lido no seu navegador e não é enviado.",
        "zona": "Solte aqui um arquivo .manalab ou escolha um",
        "privado": "O arquivo é lido no seu navegador e não é enviado. As imagens das cartas vêm do Scryfall.",
        "descarga": "Salve suas partidas com o ManaLab. É grátis.",
        "elige": "Escolha uma partida", "ejemplos": "Partidas de exemplo",
        "imagen_alt": "Painel do ManaLab com a sessão de hoje, a sequência de vitórias e uma partida em andamento",
        "errores": {
            "otro": "Este arquivo não é uma partida do ManaLab.",
            "nueva": "Este arquivo é de uma versão do ManaLab mais nova do que a que esta página lê.",
            "turnos": "Esta partida foi salva sem os turnos, então não há o que rever.",
            "grande": "O arquivo passa de 16 MB, o máximo que esta página abre.",
            "abierto": "O arquivo passa de 32 MB ao ser descompactado, o máximo que esta página abre.",
            "muchas": "O arquivo tem mais de 200 partidas, o máximo que esta página abre.",
            "navegador": "Este navegador não consegue abrir o arquivo. Atualize-o ou tente outro."}},
    "ja": {
        "titulo": "ゲームをターンごとに見返す",
        "descripcion": "MTGアリーナやMagic Onlineの.manalabファイルを開いて、ゲームをターンごとに見返せます。ファイルはブラウザ内で読み込まれ、アップロードされません。",
        "zona": "ここに.manalabファイルをドロップするか、選択してください",
        "privado": "ファイルはブラウザ内で読み込まれ、アップロードされません。カード画像はScryfallから読み込みます。",
        "descarga": "ManaLabで自分のゲームを保存しましょう。無料です。",
        "elige": "ゲームを選ぶ", "ejemplos": "サンプルゲーム",
        "imagen_alt": "ManaLabのダッシュボード。今日のセッション、連勝記録、進行中の対戦",
        "errores": {
            "otro": "これはManaLabのゲームファイルではありません。",
            "nueva": "このファイルは、このページが対応していない新しいバージョンのManaLabで作成されています。",
            "turnos": "このゲームはターンの記録なしで保存されているため、再生できません。",
            "grande": "ファイルが16 MBを超えています。このページで開けるのは16 MBまでです。",
            "abierto": "展開後のサイズが32 MBを超えています。このページで開けるのは32 MBまでです。",
            "muchas": "ファイルに200を超えるゲームが入っています。このページで開けるのは200ゲームまでです。",
            "navegador": "このブラウザではファイルを開けません。ブラウザを更新するか、別のブラウザをお試しください。"}},
}


def _leer(ruta: Path) -> str:
    with open(ruta, encoding="utf-8", newline="") as f:
        return f.read()


def _escapar(texto: str) -> str:
    """Para el cuerpo y para atributos entre comillas dobles; el apóstrofo se queda como en el resto de la web."""
    return html.escape(texto, quote=False).replace('"', "&quot;")


# ------------------------------------------------------------------ partidas de ejemplo
def leer_ejemplos(raiz: Path) -> list[dict]:
    """Las partidas de ejemplo de ``raiz``, por su número. Lanza ValueError si a alguna le falta algo (antes de escribir nada)."""
    ejemplos = json.loads(_leer(raiz / CARPETA / "ejemplos.json"))
    if not isinstance(ejemplos, list) or len(ejemplos) > MAX_EJEMPLOS:
        raise ValueError(f"ejemplos.json: se espera una lista de {MAX_EJEMPLOS} partidas como mucho")
    for e in ejemplos:
        if e.get("n") not in range(1, MAX_EJEMPLOS + 1) or not _SLUG.fullmatch(e.get("slug", "")):
            raise ValueError(f"ejemplos.json: número o slug no válido: {e.get('n')!r}, {e.get('slug')!r}")
        for clave, sufijo in (("archivo", ".manalab"), ("imagen", ".jpg")):
            if not e.get(clave, "").endswith(sufijo) or not (raiz / e[clave]).is_file():
                raise ValueError(f"ejemplos.json: {e['slug']}: falta {clave} ({sufijo})")
        for idioma in RUTAS:
            if any(not e.get("textos", {}).get(idioma, {}).get(k) for k in ("titulo", "descripcion", "imagen_alt")):
                raise ValueError(f"ejemplos.json: {e['slug']}: faltan textos en {idioma}")
    if len({e["n"] for e in ejemplos}) != len(ejemplos) or len({e["slug"] for e in ejemplos}) != len(ejemplos):
        raise ValueError("ejemplos.json: número o slug repetido")
    return sorted(ejemplos, key=lambda e: e["n"])


def _ruta(idioma: str, ejemplo: dict | None) -> str:
    """La dirección de una página: ``/es/repeticion/`` o ``/es/repeticion/<slug>/``."""
    return RUTAS[idioma] + (f"{ejemplo['slug']}/" if ejemplo else "")


def _html_ejemplos(idioma: str, ejemplos: list[dict]) -> str:
    """La sección con las tarjetas de los ejemplos; sin ejemplos, nada."""
    if not ejemplos:
        return ""
    tarjetas = "".join(
        f'<li><a href="{_ruta(idioma, e)}"><img alt="" height="630" loading="lazy" src="/{e["imagen"]}" width="1200"/>'
        f'<b>{_escapar(e["textos"][idioma]["titulo"])}</b></a></li>\n' for e in ejemplos)
    return (f'<section class="seccion" id="ejemplos">\n<div class="envoltura">\n<h2>{TEXTOS[idioma]["ejemplos"]}</h2>\n'
            f'<ul class="rep-ejemplos">\n{tarjetas}</ul>\n</div>\n</section>\n')


# ------------------------------------------------------------------ páginas
def _json_ld(idioma: str, ruta: str, titulo: str, descripcion: str, imagen: str) -> str:
    url = SITIO + ruta
    grafo = [{"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": f"{titulo} · ManaLab", "description": descripcion,
              "inLanguage": ETIQUETAS[idioma], "isPartOf": {"@id": SITIO + "/#website"}, "about": {"@id": SITIO + "/#app"},
              "primaryImageOfPage": {"@type": "ImageObject", "url": f"{SITIO}/{imagen}"}}]
    cuerpo = json.dumps({"@context": "https://schema.org", "@graph": grafo}, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{cuerpo}</script>'


def _datos(idioma: str, ruta: str, ejemplo: dict | None) -> str:
    """Los atributos ``data-*`` que lee replay/pagina.js."""
    datos = {"idioma": idioma, "ruta": ruta, **{"e-" + clave: texto for clave, texto in TEXTOS[idioma]["errores"].items()}}
    if ejemplo:
        datos.update({"ejemplo": "/" + ejemplo["archivo"], "ejemplo-n": str(ejemplo["n"])})
    return " ".join(f'data-{clave}="{_escapar(texto)}"' for clave, texto in datos.items())


def _alternativas(ejemplo: dict | None) -> str:
    enlaces = [(ETIQUETAS[i], _ruta(i, ejemplo)) for i in RUTAS] + [("x-default", _ruta("en", ejemplo))]
    return "\n".join(f'<link href="{SITIO}{ruta}" hreflang="{etiqueta}" rel="alternate"/>' for etiqueta, ruta in enlaces)


def construir_pagina(raiz: Path, idioma: str, ejemplo: dict | None, ejemplos: list[dict]) -> str:
    """El texto de la .pagina de un idioma: la principal o, con ``ejemplo``, la de esa partida."""
    t = TEXTOS[idioma]
    propios = ejemplo["textos"][idioma] if ejemplo else t
    ruta, imagen = _ruta(idioma, ejemplo), ejemplo["imagen"] if ejemplo else IMAGEN
    valores = {
        **{clave: _escapar(t[clave]) for clave in ("zona", "privado", "descarga", "elige")},
        **{clave: _escapar(propios[clave]) for clave in ("titulo", "descripcion", "imagen_alt")},
        "lang": ETIQUETAS[idioma], "locale": LOCALES[idioma], "ruta": ruta, "imagen": imagen, "alternativas": _alternativas(ejemplo),
        "json_ld": _json_ld(idioma, ruta, propios["titulo"], propios["descripcion"], imagen), "datos": _datos(idioma, ruta, ejemplo),
        "cabecera": "{{> %s}}" % CABECERAS[idioma], "pie": "{{> %s}}" % PIES[idioma],
        "ejemplos": _html_ejemplos(idioma, [e for e in ejemplos if e is not ejemplo]),
        "bloque_descarga": _leer(raiz / CARPETA / f"descarga.{idioma}.txt").rstrip("\n").replace("[[ruta]]", ruta),
        "guiones": "\n".join(f'<script defer src="/replay/{g}.js"></script>' for g in GUIONES),
    }
    return _HUECO.sub(lambda m: valores[m.group(1)], _leer(raiz / CARPETA / "pagina.txt"))


def generar(raiz: Path) -> dict[Path, str]:
    """Las .pagina de la familia (ruta relativa a la raíz -> texto): las cuatro principales y cuatro por cada ejemplo."""
    ejemplos = leer_ejemplos(raiz)
    return {CARPETA_PAGINAS / _ruta(i, e).strip("/") / "index.pagina": construir_pagina(raiz, i, e, ejemplos)
            for e in [None, *ejemplos] for i in RUTAS}


def _de_ejemplos_retirados(raiz: Path, vigentes: set[Path]) -> list[Path]:
    """Las .pagina de ejemplos que ya no están en ejemplos.json."""
    return [p.relative_to(raiz) for r in RUTAS.values() for p in sorted((raiz / CARPETA_PAGINAS / r.strip("/")).glob("*/index.pagina"))
            if p.relative_to(raiz) not in vigentes]


def distintas(raiz: Path) -> list[Path]:
    """Las .pagina del disco que no coinciden con lo generado, faltan o sobran."""
    paginas = generar(raiz)
    return [r for r, texto in paginas.items() if not (raiz / r).is_file() or _leer(raiz / r) != texto] + _de_ejemplos_retirados(raiz, set(paginas))


def escribir(raiz: Path) -> None:
    """Escribe las .pagina que cambian y borra las páginas (fuente y HTML) de los ejemplos retirados."""
    paginas = generar(raiz)
    for ruta in _de_ejemplos_retirados(raiz, set(paginas)):
        shutil.rmtree((raiz / ruta).parent)
        shutil.rmtree((raiz / ruta.relative_to(CARPETA_PAGINAS)).parent, ignore_errors=True)
    for ruta, texto in paginas.items():
        destino = raiz / ruta
        if destino.is_file() and _leer(destino) == texto:
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(destino, "w", encoding="utf-8", newline="") as f:
            f.write(texto)


def slug_de(relativa: Path) -> str | None:
    """De un .html de la familia, el slug de su ejemplo («» en las cuatro principales); None si no es de la familia."""
    ruta = "/" + relativa.as_posix().removesuffix("index.html")
    propia = next((r for r in RUTAS.values() if ruta.startswith(r)), None)
    return None if propia is None else ruta[len(propia):].strip("/")


# ------------------------------------------------------------------ remates del HTML ya montado
def _huella(texto: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(texto.encode("utf-8")).digest()).decode("ascii") + "'"


def _sin_estilos_en_linea(pagina: str) -> str:
    """Pasa cada ``style="…"`` (los trae el pie común) a una clase con su regla en una hoja: así la CSP no tiene que admitirlos."""
    clases: dict[str, str] = {}

    def cambiar(m: re.Match) -> str:
        nombre = clases.setdefault(m.group(1), f"fijo-{len(clases) + 1}")
        etiqueta = m.group(0).replace(f' style="{m.group(1)}"', "", 1)
        if ' class="' in etiqueta:
            return etiqueta.replace(' class="', f' class="{nombre} ', 1)
        return re.sub(r"^<([a-z][a-z0-9]*)", rf'<\1 class="{nombre}"', etiqueta)
    pagina = _ESTILO_EN_LINEA.sub(cambiar, pagina)
    reglas = "".join(f".{nombre}{{{html.unescape(estilo)}}}" for estilo, nombre in clases.items())
    return pagina.replace("</head>", f"<style>{reglas}</style>\n</head>", 1) if reglas else pagina


def politica(pagina: str) -> str:
    """La política de seguridad de una página ya montada: solo guiones propios (ninguno en línea), hojas propias o con la huella de las que
    lleva el HTML, imágenes propias, de Scryfall y del contador, y conexiones solo con la propia web.
    Con Trusted Types, además, ningún guion puede escribir HTML a partir de un texto (donde el navegador lo admite)."""
    huellas = " ".join(dict.fromkeys(_huella(hoja) for hoja in _HOJA.findall(pagina)))
    return "; ".join([
        "default-src 'none'", "script-src 'self'", f"style-src 'self' {huellas}", "font-src 'self'",
        "img-src 'self' https://api.scryfall.com https://cards.scryfall.io https://manalab.goatcounter.com",
        "connect-src 'self'", "base-uri 'none'", "form-action 'none'",
        "require-trusted-types-for 'script'", "trusted-types 'none'"])


def rematar(pagina: str, relativa: Path) -> str:
    """Lo último que se hace con una página de la familia; las demás quedan igual. En las de ejemplo, los enlaces de idioma de la cabecera
    llevan al mismo ejemplo; y en todas se escribe la CSP, que depende del HTML definitivo."""
    slug = slug_de(relativa)
    if slug is None:
        return pagina
    if slug:
        for ruta in RUTAS.values():
            pagina = pagina.replace(f'class="idioma" href="{ruta}"', f'class="idioma" href="{ruta}{slug}/"')
    pagina = _sin_estilos_en_linea(pagina)
    return pagina.replace(MARCA_CSP, f'<meta content="{politica(pagina)}" http-equiv="Content-Security-Policy"/>', 1)


def actualizar_sitemap(texto: str, raiz: Path) -> str:
    """``texto`` (sitemap.xml) con una entrada por página de la familia: añade las que faltan y quita las de ejemplos retirados."""
    vigentes = {SITIO + _ruta(i, e): e for e in [None, *leer_ejemplos(raiz)] for i in RUTAS}

    def conservar(m: re.Match) -> str:
        url = m.group(1)
        familia = any(url.startswith(SITIO + r) for r in RUTAS.values())
        return "" if familia and url not in vigentes else m.group(0)
    texto = re.sub(r"  <url>\s*<loc>([^<]*)</loc>.*?</url>\n", conservar, texto, flags=re.S)
    nuevas = ""
    for url, e in vigentes.items():
        if f"<loc>{url}</loc>" in texto:
            continue
        enlaces = [(ETIQUETAS[i], _ruta(i, e)) for i in RUTAS] + [("x-default", _ruta("en", e))]
        alternativas = "".join(f'    <xhtml:link rel="alternate" hreflang="{h}" href="{SITIO}{r}"/>\n' for h, r in enlaces)
        nuevas += f"  <url>\n    <loc>{url}</loc>\n    <lastmod>{date.today().isoformat()}</lastmod>\n{alternativas}  </url>\n"
    return texto.replace("</urlset>", nuevas + "</urlset>")
