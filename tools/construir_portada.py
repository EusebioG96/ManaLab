#!/usr/bin/env python3
"""Genera las nueve portadas (en, es, pt, ja, fr, de, it, ko, zh) desde una sola plantilla (portada V3). Solo biblioteca estándar.

Entradas (todo bajo plantillas/, salvo datos/descargas.json):
    plantillas/portada/portada.tpl            marcado común; marcas {{t:clave}} (texto), {{a:clave}} (atributo), {{v:nombre}} (HTML calculado)
                                               y bloques {{#bandera}}…{{/bandera}} / {{^bandera}}…{{/bandera}}
    plantillas/portada/textos/<código>.json   textos de la maqueta aprobada en ese idioma (las nueve con las mismas claves)
    plantillas/portada/actuales/<código>/     lo que ya tenían en producción en, es, pt y ja y se conserva tal cual (aviso, nota de descarga,
                                               bloque del teléfono, SmartScreen, pantalla negra, formulario de contacto, pie, metadatos)
    plantillas/portada/idiomas.json           nombre nativo, etiqueta HTML, ruta y locale de cada idioma
    datos/descargas.json                      cifra real de descargas (lo escribe tools/actualizar_descargas.py; si falta o no vale, no hay franja)

Salida: plantillas/paginas/index.pagina y plantillas/paginas/<código>/index.pagina, con las marcas de siempre ({{VERSION}}, {{EVENTO:…}},
{{CORREO_MOVIL …}}, {{SUSCRIPCION_IA …}}, {{APOYO_METAFY …}}, {{HUECO_MDN}}, {{CITA_SALVATTO}}) para que construir_web.py haga el resto.

Uso:
    python3 tools/construir_portada.py              escribe las nueve .pagina
    python3 tools/construir_portada.py --comprobar  no escribe; sale con 1 si alguna .pagina no coincide con lo generado
construir_web.py llama a ``generar`` en cada construcción, así que las .pagina del disco solo sirven para listar las páginas y para git.
"""
import argparse
import datetime
import html
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = Path("plantillas") / "portada"
ARCHIVO_DESCARGAS = Path("datos") / "descargas.json"
ORDEN = ("en", "es", "pt", "ja", "fr", "de", "it", "ko", "zh")
CON_ACTUALES = ("en", "es", "pt", "ja")   # idiomas que ya tenían portada en producción: conservan sus textos y bloques actuales
CJK = ("ja", "ko", "zh")                   # sin espacios alrededor de los enlaces dentro de una frase
SITIO = "https://manalab.es"
ZIP = "https://github.com/EusebioG96/ManaLab/releases/download/v{{VERSION}}/ManaLab-{{VERSION}}-portable.zip"
CLAVES_FICTICIAS = ("players", "monthly", "sample", "voices", "fictional", "quote1", "quote2", "quote3")

ICO_DESCARGA = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/></svg>'
ICO_PLAY = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M6 4v16l13-8Z"/></svg>'
ICO_EXPANDIR = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 9V4h5m6 0h5v5M4 15v5h5m6 0h5v-5"/></svg>'

# Dónde está cada página de destino por idioma. None = no hay versión en ese idioma: se enlaza la inglesa y se marca (EN).
LEARN = {"en": "/learn/", "es": "/es/aprender/", "pt": "/pt/aprender/", "ja": "/ja/learn/"}
MTGO = {"es": "/es/magic-online/"}
DRAFT = {"ja": "/ja/mtg-arena-draft-tracker/"}
LOGS = {"en": "/detailed-logs/", "es": "/es/registro-detallado/"}
SEGURIDAD = {"es": "/es/seguridad/", "ja": "/ja/safety/"}
IDIOMA_DE_DESTINO = {"learn": ("en", "es", "pt", "ja"), "mtgo": ("en", "es"), "draft": ("en", "ja"), "logs": ("en", "es"), "seguridad": ("en", "es", "ja")}
RUTA_INGLES = {"learn": "/learn/", "mtgo": "/magic-online/", "draft": "/mtg-arena-draft-tracker/", "logs": "/detailed-logs/", "seguridad": "/safety/"}
RUTA_LOCAL = {"learn": LEARN, "mtgo": MTGO, "draft": DRAFT, "logs": LOGS, "seguridad": SEGURIDAD}

# Preguntas tal como se le hacen a un asistente de IA (Marketing, 15/12): solo en inglés. Van tras la de Magic Online; la respuesta es HTML.
PREGUNTAS_EXTRA = {
    "en": (
        ("How can I see my mulligan and play/draw stats in MTG Arena?",
         'Turn on <a href="/detailed-logs/">Detailed Logs</a> in Arena once, then install ManaLab and play as usual. For every game it saves the hand you kept, '
         "each mulligan and whether you were on the play or on the draw. In Statistics you see your win rate by number of mulligans for each deck, and on the play "
         "vs. on the draw for each deck and each matchup. It works the same with Magic Online."),
        ("Can I see my MTG Arena match history and win rate?",
         "Yes. Once installed, ManaLab saves every Arena game you play: the result, your deck, the opponent's deck, hands, mulligans, play or draw and a "
         "step-by-step replay. You see your win rate by game and by match, overall, by deck and by matchup. Bo1 and Bo3 are both recorded. "
         'How it works: <a href="/mtg-arena-match-history/">MTG Arena match history</a>'),
        ("Is there an MTG Arena overlay that shows draw odds?",
         "Yes. ManaLab's optional overlay is a separate window with the cards left in your library, your odds of drawing each one and the cards your opponent has "
         "revealed. It only uses public information or what follows from cards already played. It also works with Magic Online, where it can show less. "
         'More: <a href="/overlay/">MTG Arena overlay</a>'),
    ),
}

MESES = {
    "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"),
    "es": ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"),
    "pt": ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"),
    "fr": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"),
    "de": ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"),
    "it": ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"),
}
FORMATO_FECHA = {"en": "{mes} {d}, {a}", "es": "{d} de {mes} de {a}", "pt": "{d} de {mes} de {a}", "fr": "{d} {mes} {a}", "de": "{d}. {mes} {a}",
                 "it": "{d} {mes} {a}", "ja": "{a}年{m}月{d}日", "ko": "{a}년 {m}월 {d}일", "zh": "{a}年{m}月{d}日"}
SEPARADOR_MILES = {"en": ",", "ja": ",", "ko": ",", "zh": ",", "es": ".", "pt": ".", "de": ".", "it": ".", "fr": " "}


def _leer(ruta: Path) -> str:
    with open(ruta, encoding="utf-8", newline="") as f:
        return f.read()


def _json(raiz: Path, relativa: Path) -> dict:
    return json.loads(_leer(raiz / relativa))


def idiomas(raiz: Path = RAIZ) -> dict:
    return _json(raiz, CARPETA / "idiomas.json")


def textos(raiz: Path, codigo: str) -> dict:
    return _json(raiz, CARPETA / "textos" / f"{codigo}.json")


def ruta_pagina(codigo: str) -> Path:
    """Ruta (relativa a la raíz) de la .pagina de un idioma."""
    return Path("plantillas/paginas/index.pagina") if codigo == "en" else Path(f"plantillas/paginas/{codigo}/index.pagina")


def ruta_html(codigo: str) -> Path:
    return Path("index.html") if codigo == "en" else Path(f"{codigo}/index.html")


def rutas_portadas() -> tuple[Path, ...]:
    """Las nueve .html de las portadas, en el orden de ORDEN."""
    return tuple(ruta_html(c) for c in ORDEN)


# --------------------------------------------------------------------------- datos de descargas

def leer_descargas(raiz: Path = RAIZ) -> dict | None:
    """datos/descargas.json validado, o None si falta o no vale (entonces no hay franja de cifras)."""
    try:
        d = json.loads(_leer(raiz / ARCHIVO_DESCARGAS))
        total, corte = d["total"], d["corte"]
        if isinstance(total, bool) or not isinstance(total, int) or total < 1:
            return None
        if not isinstance(corte, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", corte):
            return None
        datetime.date.fromisoformat(corte)
        return {"total": total, "corte": corte}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def fecha_legible(iso: str, codigo: str) -> str:
    a, m, d = (int(x) for x in iso.split("-"))
    return FORMATO_FECHA[codigo].format(a=a, m=m, d=d, mes=MESES[codigo][m - 1] if codigo in MESES else "")


def numero_legible(n: int, codigo: str) -> str:
    return f"{n:,}".replace(",", SEPARADOR_MILES[codigo])


# --------------------------------------------------------------------------- motor de la plantilla

def _txt(valor: str) -> str:
    return html.escape(valor, quote=False)


def _attr(valor: str) -> str:
    return html.escape(valor, quote=True).replace("&#x27;", "'")   # los atributos van entre comillas dobles


_BLOQUE = re.compile(r"\{\{([#^])(\w+)\}\}(.*?)\{\{/\2\}\}", re.S)


def renderizar(plantilla: str, t: dict, v: dict, banderas: dict) -> str:
    """Resuelve bloques condicionales y marcas {{t:}}, {{a:}} y {{v:}}. Lanza KeyError si falta una clave."""
    def bloque(m: re.Match) -> str:
        activa = bool(banderas[m.group(2)])
        return m.group(3) if activa == (m.group(1) == "#") else ""
    anterior = None
    while anterior != plantilla:
        anterior, plantilla = plantilla, _BLOQUE.sub(bloque, plantilla)

    def marca(m: re.Match) -> str:
        tipo, clave = m.group(1), m.group(2)
        if tipo == "t":
            return _txt(t[clave])
        if tipo == "a":
            return _attr(t[clave])
        return v[clave]
    return re.sub(r"\{\{([tav]):(\w+)\}\}", marca, plantilla)


# --------------------------------------------------------------------------- piezas por idioma

def _destino(codigo: str, clave: str) -> tuple[str, bool]:
    """(ruta, es_en_otro_idioma): la página de destino de ``clave`` para el idioma ``codigo``."""
    local = RUTA_LOCAL[clave].get(codigo)
    if local:
        return local, False
    return RUTA_INGLES[clave], codigo != "en"


def enlace_marcado(codigo: str, clave: str, texto: str, flecha: bool = False, clase: str = "") -> str:
    """Enlace a una página que puede no existir en el idioma: si va a la inglesa, ``hreflang="en"`` y «(EN)»."""
    ruta, ingles = _destino(codigo, clave)
    fin = " →" if flecha else ""
    if ingles:
        return f'<a href="{ruta}" hreflang="en">{_txt(texto)} (EN){fin}</a>'
    return f'<a href="{ruta}">{_txt(texto)}{fin}</a>'


def _actual(raiz: Path, codigo: str, nombre: str) -> str:
    """Un bloque que la portada de producción ya tenía; vacío en los idiomas nuevos."""
    ruta = raiz / CARPETA / "actuales" / codigo / nombre
    return _leer(ruta).rstrip("\n") + "\n" if ruta.is_file() else ""


def _mover_aviso(raiz: Path, codigo: str) -> str:
    texto = _actual(raiz, codigo, "aviso.frag")
    return ("<!-- aviso de la versión nueva: quitar o cambiar en la siguiente release -->\n" + texto) if texto else ""


def _nav(t: dict, codigo: str) -> str:
    learn, ingles = _destino(codigo, "learn")
    hl = ' hreflang="en"' if ingles else ""
    return (f'<a href="#funciones">{_txt(t["features"])}</a><a href="#empezar">{_txt(t["start"])}</a><a href="#mtgo">MTGO</a>'
            f'<a href="#preguntas">{_txt(t["faq"])}</a><a href="{learn}"{hl}>{_txt(t["learn"])} ↗</a>')


def _selector(codigo: str, datos: dict) -> str:
    filas = []
    for c in ORDEN:
        d = datos[c]
        actual = ' aria-current="true"' if c == codigo else ""
        filas.append(f'<li><a href="{d["ruta"]}" hreflang="{d["html"]}" lang="{d["html"]}"{actual}>{_txt(d["nombre"])}</a></li>\n')
    return "".join(filas)


def _suscripcion_ia(raiz: Path, codigo: str, t: dict) -> str:
    texto = f'{t["aiLink"]} ↗'
    if codigo in CON_ACTUALES:
        actual = _actual(raiz, codigo, "suscripcion_ia.txt")
        pronto = re.search(r'pronto="([^"]*)"', actual).group(1)
    else:
        pronto = _attr(t["aiLink"])
    return ('{{SUSCRIPCION_IA clase="btn alt" estilo="" medicion="metafy-ia-' + codigo + '" texto="' + _attr(texto) + '" pronto="' + pronto + '"}}')


def _datos_extra(raiz: Path, codigo: str) -> str:
    """Las frases aprobadas sobre otros envíos de datos (``actuales/<idioma>/datos_*.txt``, por orden de nombre), a continuación de la respuesta.

    Un archivo por función, para que las PR que añaden una no choquen entre sí. Un idioma sin archivo remite a la política de privacidad.
    """
    rutas = sorted((raiz / CARPETA / "actuales" / codigo).glob("datos_*.txt"))
    sep = "" if codigo in CJK else " "
    return "".join(sep + _txt(_leer(r).strip()) for r in rutas)


def _preguntas(raiz: Path, codigo: str, t: dict) -> list[tuple[str, str, str]]:
    """Las preguntas visibles: (id, pregunta, respuesta en HTML). Las seis de la maqueta y, donde ya existía, la de la pantalla negra."""
    sep = "" if codigo in CJK else " "
    seguridad, ingles = _destino(codigo, "seguridad")
    hl = ' hreflang="en"' if ingles else ""
    marca = " (EN)" if ingles else ""
    items = [
        ("", t["freeQ"], _txt(t["freeA"])),
        ("", t["accountQ"], _txt(t["accountA"])),
        ("magic-online", t["mtgoQ"], _txt(t["mtgoA"])),
        *(("", pregunta, respuesta) for pregunta, respuesta in PREGUNTAS_EXTRA.get(codigo, ())),
        ("", t["dataQ"], f'{_txt(t["dataPrefix"])}{sep}<a href="/privacy/">{_txt(t["privacyLink"])}</a>{sep}{_txt(t["dataSuffix"])}{_datos_extra(raiz, codigo)}'),
        ("", t["verifyQ"], f'{_txt(t["verifyPrefix"])}{sep}<a href="{seguridad}"{hl}>{_txt(t["checkLink"])}{marca}</a>{sep}{_txt(t["verifySuffix"])}'),
        ("", t["macQ"], _txt(t["macA"])),
    ]
    negra = _actual(raiz, codigo, "pantalla_negra.frag")
    if negra:
        m = re.fullmatch(r'<details id="pantalla-negra"><summary>(.*?)</summary>\n(.*?)</details>\n?', negra, re.S)
        items.append(("pantalla-negra", html.unescape(m.group(1)), m.group(2).strip()))
    return items


def _html_preguntas(items: list[tuple[str, str, str]]) -> str:
    filas = []
    for ident, pregunta, respuesta in items:
        abre = f'<details id="{ident}">' if ident else "<details>"
        cuerpo = respuesta if respuesta.startswith("<p>") else f"<p>{respuesta}</p>"
        filas.append(f"{abre}<summary>{_txt(pregunta)}</summary>{cuerpo}</details>")
    return "\n".join(filas) + "\n"


def _texto_plano(fragmento: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", fragmento.replace("</p>", "</p> "))).split())


def _pie(raiz: Path, codigo: str, t: dict) -> str:
    """Pie: los enlaces que ya tenía el pie de ese idioma + Learn + el aviso de Wizards en inglés y los créditos."""
    base = _actual(raiz, codigo if codigo in CON_ACTUALES else "en", "pie.frag")
    learn, ingles = _destino(codigo, "learn")
    etiqueta_learn = t["learn"] + (" (EN)" if ingles else "")
    hl = ' hreflang="en"' if ingles else ""
    enlace_learn = f'<a href="{learn}"{hl}>{_txt(etiqueta_learn)}</a>\n'
    if codigo not in CON_ACTUALES:
        base = _pie_ingles_a_idioma(base, t)
    base = re.sub(r'(<span id="version">.*?</span>\n)', lambda m: m.group(1) + enlace_learn, base, count=1, flags=re.S)
    legal = ('<p class="legal">ManaLab is unofficial Fan Content permitted under the Fan Content Policy. Not approved/endorsed by Wizards. '
             'Portions of the materials used are property of Wizards of the Coast. © Wizards of the Coast LLC. ' + _txt(t["credits"]) + "</p>")
    base, n = re.subn(r'<p class="legal">.*?</p>', lambda m: legal, base, flags=re.S)
    if n != 1:
        raise ValueError(f"{codigo}: el pie no tiene el párrafo legal")
    if codigo not in CON_ACTUALES:
        base = re.sub(r'<nav class="fila guias" aria-label="Guides"><b>User guide:</b>', lambda m: f'<nav class="fila guias" aria-label="{_attr(t["guide"])}"><b>{_txt(t["guide"])}</b>', base)
    return base


def _pie_ingles_a_idioma(pie_en: str, t: dict) -> str:
    """El pie inglés para fr, de, it, ko y zh: lo que la maqueta traduce (coaches, novedades, seguridad, contacto) con «(EN)»; el resto, en inglés."""
    etiquetas = {"/novedades/": t["releases"], "/coaches/": t["coaches"], "/safety/": t["safety"], "/privacy/": t["privacy"], "#contacto": t["contact"], "#preguntas": t["faq"]}

    def cambiar(m: re.Match) -> str:
        atributos, href, resto, _texto = m.group(1), m.group(2), m.group(3), m.group(4)
        if href not in etiquetas:
            return m.group(0)
        marca = "" if href in ("#preguntas", "/privacy/") else " (EN)"
        nuevo_href = "/#contacto" if href == "#contacto" else href
        hl = "" if href in ("#preguntas", "/privacy/") else ' hreflang="en"'
        return f'<a{atributos}href="{nuevo_href}"{hl}{resto}>{_txt(etiquetas[href])}{marca}</a>'
    return re.sub(r'<a((?: [\w-]+(?:="[^"]*")?)*? )href="([^"]*)"((?: [\w-]+="[^"]*")*)>(.*?)</a>', cambiar, pie_en)


def _bloque_movil_nuevo(codigo: str, t: dict, datos: dict) -> str:
    """El bloque del teléfono de los idiomas nuevos: título «copiar el enlace», botón copiar y el ZIP; sin correo ni textos nuevos."""
    return ('<template id="bloque-movil"><div class="movil-caja">\n'
            f'<h4 class="movil-tit">{_txt(t["copyPC"])}</h4>\n'
            f'<p><button class="btn" data-compartir data-copiado="{_attr(t["copied"])}" data-titulo="{{{{EVENTO:compartir-movil}}}}" '
            f'data-url="{SITIO}{datos[codigo]["ruta"]}" type="button"><span>{_txt(t["copy"])}</span></button></p>\n'
            '<p aria-live="polite" class="movil-estado" role="status"></p>\n'
            f'<p class="movil-zip"><a href="{ZIP}" download data-descarga data-titulo="{{{{EVENTO:descarga-movil}}}}" rel="noopener">{_txt(t["downloadFull"])}</a></p>\n'
            '</div></template>\n')


# --------------------------------------------------------------------------- cabecera <head> y datos estructurados

def _meta(nombre: str, contenido: str, tipo: str = "name") -> str:
    return f'<meta content="{_attr(contenido)}" {tipo}="{nombre}"/>\n'


def _json_ld(codigo: str, datos: dict, t: dict, cab: dict, preguntas: list) -> str:
    d = datos[codigo]
    url = SITIO + d["ruta"]
    raiz_sitio = codigo in ("en", "es")
    todos = [datos[c]["html"] for c in ORDEN]
    web = {"@type": "WebSite", "@id": (SITIO + "/" if raiz_sitio else url) + "#website",
           "name": "ManaLab", "alternateName": "Mana Lab", "url": SITIO + "/" if raiz_sitio else url,
           "inLanguage": todos if raiz_sitio else d["html"], "publisher": {"@id": SITIO + "/#org"}}
    org = {"@type": "Organization", "@id": SITIO + "/#org", "name": "ManaLab", "url": SITIO + "/",
           "logo": {"@type": "ImageObject", "url": SITIO + "/img/icono-192.png", "width": 192, "height": 192}, "alternateName": "Mana Lab",
           "sameAs": ["https://x.com/ManaLabApp", "https://github.com/EusebioG96/ManaLab", "https://www.instagram.com/manalabapp/", "https://metafy.gg/@manalab"]}
    app = {"@type": "SoftwareApplication", "name": "ManaLab", "url": url, "description": cab["description"], "applicationCategory": "GameApplication",
           "operatingSystem": "Windows 10, Windows 11", "softwareVersion": "{{VERSION}}", "downloadUrl": "https://github.com/EusebioG96/ManaLab/releases/latest",
           "image": SITIO + "/img/og-3.0.jpg", "screenshot": cab["screenshot"], "inLanguage": todos, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
           "@id": url + "#app", "isPartOf": {"@id": web["@id"]}, "publisher": {"@id": SITIO + "/#org"}, "mainEntityOfPage": url,
           "applicationSubCategory": cab["app_subcategory"]}
    faq = {"@type": "FAQPage", "inLanguage": d["html"], "mainEntity": [
        {"@type": "Question", "name": _texto_plano(p), "acceptedAnswer": {"@type": "Answer", "text": _texto_plano(r)}} for _, p, r in preguntas]}
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [web, org, app, faq]}, ensure_ascii=False) + "</script>\n"


def _cabecera_actual(raiz: Path, codigo: str, t: dict) -> dict:
    ruta = raiz / CARPETA / "actuales" / codigo / "cabecera.json"
    if ruta.is_file():
        return json.loads(_leer(ruta))
    alt = raiz / CARPETA / "actuales" / codigo / "og_image_alt.txt"   # el texto alternativo que ya tiene la guía de ese idioma
    return {"title": f"ManaLab — {t['category']}", "description": t["lead"], "og_image_alt": _leer(alt).strip() if alt.is_file() else t["mtgoAlt"],
            "app_subcategory": "MTG Arena and Magic Online match tracker",
            "screenshot": [SITIO + "/img/en_repeticion.jpg", SITIO + "/img/en_panel.jpg", SITIO + "/img/en_partida.jpg", SITIO + "/img/en_estadisticas.jpg"]}


def _head(raiz: Path, codigo: str, datos: dict, t: dict, preguntas: list) -> str:
    d = datos[codigo]
    cab = _cabecera_actual(raiz, codigo, t)
    url = SITIO + d["ruta"]
    h = ['<!doctype html>\n', f'<html lang="{d["html"]}">\n', '<head><meta charset="utf-8"/>\n']
    if codigo == "en":
        h.append(_meta("metafy-mdn-verification", "GzJ4iPxMdrQFikni_faZaWnrT8ExufyXTrwU7Oi0S9E"))
    h.append(_meta("viewport", "width=device-width, initial-scale=1, viewport-fit=cover"))
    h.append(f'<title>{_txt(cab["title"])}</title>\n')
    h.append(_meta("description", cab["description"]))
    h.append(f'<link href="{url}" rel="canonical"/>\n')
    for c in ORDEN:
        h.append(f'<link href="{SITIO}{datos[c]["ruta"]}" hreflang="{datos[c]["html"]}" rel="alternate"/>\n')
    h.append(f'<link href="{SITIO}/" hreflang="x-default" rel="alternate"/>\n')
    h.append(_meta("theme-color", "#0d100f"))
    h.append('<link href="/img/favicon-32.png" rel="icon" sizes="32x32" type="image/png"/>\n<link href="/img/icono-192.png" rel="icon" sizes="192x192" type="image/png"/>\n'
             '<link href="/img/apple-touch-icon.png" rel="apple-touch-icon"/>\n')
    h.append(_meta("og:type", "website", "property") + _meta("og:site_name", "ManaLab", "property") + _meta("og:locale", d["locale"], "property"))
    h.append(_meta("og:title", cab["title"], "property") + _meta("og:description", cab["description"], "property") + _meta("og:url", url, "property"))
    h.append(_meta("og:image", SITIO + "/img/og-3.0.jpg", "property") + _meta("og:image:width", "1200", "property") + _meta("og:image:height", "630", "property"))
    if cab["og_image_alt"]:
        h.append(_meta("og:image:alt", cab["og_image_alt"], "property"))
    h.append(_meta("twitter:card", "summary_large_image") + _meta("twitter:site", "@ManaLabApp") + _meta("twitter:title", cab["title"]))
    h.append(_meta("twitter:description", cab["description"]) + _meta("twitter:image", SITIO + "/img/og-3.0.jpg"))
    h.append(_json_ld(codigo, datos, t, cab, preguntas))
    h.append('<link rel="preload" href="/fuentes/marcellus-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>'
             '<link rel="preload" href="/fuentes/geist-sans-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>'
             '<link rel="preload" as="image" href="/video/manalab-3.0-poster.jpg"><style>{{> css_portada}}</style></head>\n')
    return "".join(h)


# --------------------------------------------------------------------------- una portada

_VIDEO_FUNCION = re.compile(r"/video/funciones/([\w-]+)\.(mp4|jpg)")


def _videos_idioma(raiz: Path, codigo: str, cuerpo: str) -> str:
    """Cambia cada vídeo de funciones y su póster por los del idioma (``<nombre>-<idioma>``) si ese vídeo está en ``plantillas/video_fechas.json``."""
    propios = _json(raiz, Path("plantillas") / "video_fechas.json")

    def cambiar(m: re.Match) -> str:
        nombre = f"video/funciones/{m.group(1)}-{codigo}"
        return f"/{nombre}.{m.group(2)}" if f"{nombre}.mp4" in propios else m.group(0)
    return _VIDEO_FUNCION.sub(cambiar, cuerpo)


def construir_pagina(raiz: Path, codigo: str) -> str:
    """El texto de la .pagina de un idioma."""
    datos = idiomas(raiz)
    t = textos(raiz, codigo)
    d = datos[codigo]
    sep = "" if codigo in CJK else " "
    con_actual = codigo in CON_ACTUALES
    descargas = leer_descargas(raiz)
    items = _preguntas(raiz, codigo, t)
    seguridad, seg_ingles = _destino(codigo, "seguridad")
    contacto = _actual(raiz, codigo, "contacto.frag").replace('<section class="seccion" id="contacto">', '<section class="wrap" id="contacto">')
    apoyo = _actual(raiz, codigo, "apoyo_metafy.txt").strip()
    nota = _actual(raiz, codigo, "nota_descarga.frag")
    idiomas_meta = "" if descargas else f" · 9 {t['languages']}"
    smart = _actual(raiz, codigo, "smartscreen.frag")
    movil = _actual(raiz, codigo, "bloque_movil.frag") if con_actual else _bloque_movil_nuevo(codigo, t, datos)
    v = {
        "aviso": _mover_aviso(raiz, codigo), "inicio": d["ruta"], "nav": _nav(t, codigo), "idiomas": _selector(codigo, datos),
        "codigo": codigo.upper(), "zip": ZIP, "ico_descarga": ICO_DESCARGA, "ico_play": ICO_PLAY, "ico_expandir": ICO_EXPANDIR,
        "idiomas_meta": _txt(idiomas_meta), "seguridad": seguridad, "seguridad_attr": ' hreflang="en"' if seg_ingles else "",
        "marca_seguridad": " (EN)" if seg_ingles else "",
        "descargas": numero_legible(descargas["total"], codigo) if descargas else "",
        "corte": _txt(t["downloadsAsOf"].format(fecha=fecha_legible(descargas["corte"], codigo))) if descargas else "",
        "enlace_mtgo": enlace_marcado(codigo, "mtgo", t["mtgoLink"], flecha=True),
        "tienda": "{{TIENDA:" + codigo + "}}",   # tramo de la tienda de mazos: lo resuelve construir_web.py con contenido.json
        "enlace_draft": enlace_marcado(codigo, "draft", t["draftLink"], flecha=True),
        "img_draft": codigo,
        "sep": sep, "enlace_logs": enlace_marcado(codigo, "logs", t["logs"]),
        "nota_descarga": nota, "bloque_movil": movil, "smartscreen": smart, "codigo_guia": codigo, "html_lang": d["html"],
        "suscripcion_ia": _suscripcion_ia(raiz, codigo, t), "apoyo": apoyo,
        "preguntas": '<div class="preguntas">\n' + _html_preguntas(items) + "</div>\n",
        "enlaces_extra": _actual(raiz, codigo, "enlaces_extra.frag"), "enlaces_empezar": _actual(raiz, codigo, "enlaces_empezar.frag"),
        "contacto": contacto, "pie": _pie(raiz, codigo, t),
    }
    banderas = {"franja": descargas is not None, "apoyo": bool(apoyo), "formulario": bool(contacto)}
    cuerpo = _videos_idioma(raiz, codigo, renderizar(_leer(raiz / CARPETA / "portada.tpl"), t, v, banderas))
    return _head(raiz, codigo, datos, t, items) + cuerpo


def generar(raiz: Path = RAIZ) -> dict[Path, str]:
    """Las nueve .pagina (ruta relativa a la raíz -> texto)."""
    claves = None
    salida = {}
    for c in ORDEN:
        t = textos(raiz, c)
        if claves is None:
            claves = set(t)
        if set(t) != claves:
            raise ValueError(f"{c}.json no tiene las mismas claves que en.json")
        if any(k in t for k in CLAVES_FICTICIAS):
            raise ValueError(f"{c}.json lleva claves de la maqueta que no pueden publicarse")
        salida[ruta_pagina(c)] = construir_pagina(raiz, c)
    return salida


def distintas(raiz: Path = RAIZ) -> list[Path]:
    """Las .pagina del disco que no coinciden con lo generado (o faltan)."""
    malas = []
    for ruta, texto in generar(raiz).items():
        actual = raiz / ruta
        if not actual.is_file() or _leer(actual) != texto:
            malas.append(ruta)
    return malas


def escribir(raiz: Path = RAIZ) -> list[Path]:
    """Escribe las .pagina que cambian y devuelve sus rutas."""
    cambiadas = []
    for ruta, texto in generar(raiz).items():
        destino = raiz / ruta
        if destino.is_file() and _leer(destino) == texto:
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(destino, "w", encoding="utf-8", newline="") as f:
            f.write(texto)
        cambiadas.append(ruta)
    return cambiadas


def principal(argumentos: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Genera las nueve portadas desde plantillas/portada/")
    ap.add_argument("--comprobar", action="store_true", help="no escribe; falla si alguna .pagina no coincide")
    op = ap.parse_args(argumentos)
    if op.comprobar:
        malas = distintas()
        for r in malas:
            print(f"desactualizada: {r.as_posix()}")
        return 1 if malas else 0
    cambiadas = escribir()
    print(f"{len(cambiadas)} portadas escritas de {len(ORDEN)}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
