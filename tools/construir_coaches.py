"""Páginas para los alumnos de cada coach, en /c/<id>/ (ML-555). Solo biblioteca estándar.

Una sola plantilla (``plantillas/coach/coach.tpl``) y una lista (``COACHES``). Para añadir un coach: una línea en ``COACHES``, ejecutar
``python3 tools/construir_web.py`` y hacer commit del .html nuevo. Son páginas para mandar por enlace: llevan ``noindex``, no van en el sitemap y
ninguna otra página las enlaza. Sin logo ni foto del coach hasta que él lo autorice. Las genera ``construir_web.py``, que llama a ``generar``.
"""
import re
from pathlib import Path

CARPETA_PUBLICA = "c"  # manalab.es/c/<id>/
PLANTILLA = Path("plantillas/coach/coach.tpl")
SITIO = "https://manalab.es"
_ID_VALIDO = re.compile(r"[a-z0-9]+")  # sin guiones: el id va dentro del nombre del evento, que se parte por ellos
_MARCA = re.compile(r"\{\{COACH:(\w+)\}\}")

# id (el de la dirección y el de los eventos) -> nombre que ve el alumno e idioma de la página (una clave de TEXTOS)
COACHES = {
    "tcgacademy": {"nombre": "TCG Academy", "idioma": "es"},
    "aggroacademy": {"nombre": "Aggro Academy", "idioma": "en"},
    "palhares": {"nombre": "Palhares Academy", "idioma": "pt"},
}

# Título, frase y pasos: los del encargo, letra por letra. El resto repite lo que ya dicen /coaches/, /es/coaches/ y /pt/coaches/.
# Van como HTML. «Exportar partida» es el nombre de la entrada del menú ⋯ de una partida en la app, en cada idioma.
TEXTOS = {
    "es": {
        "html": "es", "locale": "es_ES", "inicio": "/es/", "logo_alt": "Logo de ManaLab", "pie": "{{> pie_es 2=d}}",
        "imagen_alt": "Panel de ManaLab con la sesión de hoy, la racha de victorias y una partida en curso",
        "titulo": "Antes de tu primera clase en {nombre}",
        "frase": "Manda a tu coach cinco partidas y la primera clase tratará de cómo juegas tú.",
        "paso1": "Instala ManaLab en tu PC. Es gratis y no pide cuenta.",
        "paso2": "Juega cinco partidas en MTG Arena o Magic Online. ManaLab las guarda solo. "
                 'En Arena, activa antes el <a href="/es/registro-detallado/">registro detallado</a>.',
        "paso3": "Abre cada partida, pulsa ⋯ y «Exportar partida». Manda a tu coach los archivos .manalab.",
        "descargar": "Descargar gratis", "requisitos": "Requisitos: Windows 10 u 11. Descomprime el ZIP y abre ManaLab.exe.",
        "seguridad": "/es/seguridad/", "seguridad_texto": "¿Es seguro? Compruébalo tú mismo →",
        "movil_titulo": "ManaLab se usa en el ordenador", "movil_texto": "Envíate el enlace y descárgalo allí.",
        "movil_boton": "Enviarme el enlace", "movil_copiado": "Enlace copiado", "movil_zip": "Descargar el ZIP igualmente",
    },
    "en": {
        "html": "en", "locale": "en_US", "inicio": "/", "logo_alt": "ManaLab logo", "pie": "{{> pie_en}}",
        "imagen_alt": "ManaLab dashboard with today's session, win streak and a match in progress",
        "titulo": "Before your first session with {nombre}",
        "frase": "Send your coach five games, and your first session will be about how you play.",
        "paso1": "Install ManaLab on your PC. It's free and needs no account.",
        "paso2": "Play five games on MTG Arena or Magic Online. ManaLab saves them on its own. "
                 'In Arena, turn on <a href="/detailed-logs/">Detailed Logs</a> first.',
        "paso3": 'Open each game, press ⋯ and "Export game". Send the .manalab files to your coach.',
        "descargar": "Download free", "requisitos": "Requirements: Windows 10 or 11. Unzip the file and open ManaLab.exe.",
        "seguridad": "/safety/", "seguridad_texto": "Is it safe? Check it yourself →",
        "movil_titulo": "ManaLab runs on your computer", "movil_texto": "Send yourself the link and download it there.",
        "movil_boton": "Send me the link", "movil_copiado": "Link copied", "movil_zip": "Download the ZIP anyway",
    },
    "pt": {
        "html": "pt-BR", "locale": "pt_BR", "inicio": "/pt/", "logo_alt": "Logo do ManaLab", "pie": "{{> pie_pt_learn}}",
        "imagen_alt": "Painel do ManaLab com a sessão de hoje, a sequência de vitórias e uma partida em andamento",
        "titulo": "Antes da sua primeira aula na {nombre}",
        "frase": "Mande cinco partidas para o seu coach, e a primeira aula vai ser sobre como você joga.",
        "paso1": "Instale o ManaLab no seu PC. É grátis e não pede conta.",
        # No hay página del registro detallado en portugués: el enlace va al apartado de la guía portuguesa que explica cómo activarlo.
        "paso2": "Jogue cinco partidas no MTG Arena ou no Magic Online. O ManaLab salva tudo sozinho. "
                 'No Arena, ative antes os <a href="/guia/guia_manalab_pt.html#inicio">registros detalhados</a>.',
        "paso3": 'Abra cada partida, clique em ⋯ e em "Exportar partida". Envie os arquivos .manalab para o seu coach.',
        "descargar": "Baixar grátis", "requisitos": "Requisitos: Windows 10 ou 11. Descompacte o arquivo e abra o ManaLab.exe.",
        "seguridad": "/safety/", "seguridad_texto": "É seguro? Confira você mesmo (em inglês) →",
        "movil_titulo": "O ManaLab funciona no computador", "movil_texto": "Envie o link para você e baixe por lá.",
        "movil_boton": "Enviar o link para mim", "movil_copiado": "Link copiado", "movil_zip": "Baixar o ZIP mesmo assim",
    },
}


def ruta_de(ident: str) -> Path:
    """Ruta (relativa a la raíz) del .html de un coach."""
    return Path(CARPETA_PUBLICA) / ident / "index.html"


def coach_de_ruta(relativa: Path) -> str | None:
    """El id del coach si ``relativa`` es una de sus páginas; si no, ``None``."""
    partes = relativa.parts
    return partes[1] if len(partes) == 3 and partes[0] == CARPETA_PUBLICA and partes[1] in COACHES else None


def fuente_de(ident: str, plantilla: str) -> str:
    """La página de un coach con sus textos puestos; quedan las marcas comunes (``{{> …}}``, ``{{EVENTO:…}}``, ``{{VERSION}}``) para construir_web.py.

    Lanza ValueError si el id no sirve para la dirección y los eventos, o si el idioma o un texto no existen.
    """
    coach = COACHES[ident]
    if not _ID_VALIDO.fullmatch(ident):
        raise ValueError(f"id de coach no válido: {ident!r} (solo minúsculas y cifras)")
    if coach["idioma"] not in TEXTOS:
        raise ValueError(f"{ident}: no hay textos en el idioma {coach['idioma']!r} (TEXTOS en construir_coaches.py)")
    textos = TEXTOS[coach["idioma"]]
    valores = {**textos, "titulo": textos["titulo"].replace("{nombre}", coach["nombre"]), "url": f"{SITIO}/{CARPETA_PUBLICA}/{ident}/"}

    def resolver(marca: re.Match) -> str:
        if marca.group(1) not in valores:
            raise ValueError(f"{PLANTILLA}: texto desconocido: {marca.group(1)!r}")
        return valores[marca.group(1)]
    return _MARCA.sub(resolver, plantilla)


def generar(raiz: Path) -> dict[Path, str]:
    """La fuente de la página de cada coach (ruta del .html relativa a la raíz -> texto)."""
    with open(raiz / PLANTILLA, encoding="utf-8", newline="") as f:
        plantilla = f.read()
    return {ruta_de(ident): fuente_de(ident, plantilla) for ident in COACHES}
