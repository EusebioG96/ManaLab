#!/usr/bin/env python3
"""Bloque «Lo que dicen los creadores» de las cuatro portadas (MON-16, opción 7). Solo biblioteca estándar.

Fuente única: ``datos/citas.json``. Sin citas válidas para una portada no se escribe ni un byte del bloque (no se oculta con CSS).
Formato (cada cita)::

    {"texto": {"en": "…", "es": "…", "ja": "…", "pt": "…"},   # una portada sin su idioma no muestra la cita
     "autor": "Nombre", "rol": "Canal o cargo", "enlace": "https://…",
     "foto": "img/creadores/nombre.webp",                      # opcional: archivo local de img/, nunca una URL
     "permiso": {"fecha": "AAAA-MM-DD", "medio": "DM en X"}}  # obligatorio: sin él la cita no se publica

Una cita no válida hace fallar la construcción con un mensaje claro. Sin estrellas ni puntuaciones ni JSON-LD de reseñas.
"""
import html
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from textos_vetados import buscar

ARCHIVO_CITAS = "datos/citas.json"  # fuente única de las citas
IDIOMAS_CITA = ("en", "es", "ja", "pt")  # idiomas de portada
PORTADAS = {"index.html": "en", "es/index.html": "es", "ja/index.html": "ja", "pt/index.html": "pt"}
MAX_TEXTO = 400  # tope de caracteres de una cita
MAX_NOMBRE = 80  # tope de autor y rol
MAX_ENLACE = 300  # tope de un enlace
CARPETA_FOTOS = "img/"  # las fotos son archivos locales de aquí
EXTENSIONES_FOTO = (".webp", ".jpg", ".jpeg", ".png")
TITULOS = {
    "en": "What creators say", "es": "Lo que dicen los creadores",
    "ja": "クリエイターの声", "pt": "O que dizem os criadores",
}
_MARCA = re.compile(r"\{\{CITAS_CREADORES\}\}\n?")  # en la plantilla, en una línea propia, antes de la sección de descarga final
# Solo se escribe con citas. Usa las variables y clases del sitio (--panel, --linea, --texto2, .seccion, .envoltura, .cab-sec).
ESTILO = (
    "<style>.citas-creadores{display:grid;gap:18px;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))}"
    ".cita-creador{margin:0;padding:22px;background:var(--panel);border:1px solid var(--linea);border-radius:12px;min-width:0}"
    ".cita-creador blockquote{margin:0;overflow-wrap:anywhere}.cita-creador blockquote p{margin:0;font-size:17px;line-height:1.6}"
    ".cita-creador figcaption{display:flex;align-items:center;gap:12px;margin-top:16px;font-size:14px;color:var(--texto2)}"
    ".cita-creador img{width:44px;height:44px;border-radius:50%;object-fit:cover;flex:none}"
    ".cita-creador cite{font-style:normal;color:var(--texto);overflow-wrap:anywhere}"
    ".cita-creador figcaption span{display:block;overflow-wrap:anywhere}</style>\n"
)


def _error(indice: int, mensaje: str) -> ValueError:
    return ValueError(f"{ARCHIVO_CITAS}: cita {indice + 1}: {mensaje}")


def _texto_valido(indice: int, campo: str, valor: object, maximo: int) -> str:
    """El campo de texto ``valor`` ya limpio; ValueError si no es un texto no vacío, es largo o lleva una frase vetada."""
    if not isinstance(valor, str) or not valor.strip():
        raise _error(indice, f"«{campo}» debe ser un texto no vacío")
    if len(valor) > maximo:
        raise _error(indice, f"«{campo}» supera {maximo} caracteres")
    vetadas = buscar(valor)
    if vetadas:
        raise _error(indice, f"«{campo}» lleva una frase vetada: {vetadas[0]!r}")
    return valor.strip()


def _enlace_valido(indice: int, valor: object) -> str:
    if not isinstance(valor, str) or not valor.startswith("https://") or len(valor) > MAX_ENLACE or any(c in valor for c in ' "<>\r\n'):
        raise _error(indice, "«enlace» debe ser una dirección https válida")
    try:
        partes = urlparse(valor)
        ok = bool(partes.hostname) and partes.username is None and partes.password is None
    except ValueError:
        ok = False
    if not ok:
        raise _error(indice, "«enlace» debe ser una dirección https válida, sin usuario ni contraseña")
    return valor


def _foto_valida(indice: int, valor: object, raiz: Path) -> str:
    """La ruta de la foto (``""`` si no hay). Solo un archivo local bajo img/; nunca una URL externa."""
    if valor in (None, ""):
        return ""
    if not isinstance(valor, str) or "://" in valor or valor.startswith(("//", "/", "data:")) or ".." in valor.split("/") or "\\" in valor:
        raise _error(indice, f"«foto» debe ser un archivo local de {CARPETA_FOTOS}, no una URL: {valor!r}")
    if not valor.startswith(CARPETA_FOTOS) or not valor.lower().endswith(EXTENSIONES_FOTO):
        raise _error(indice, f"«foto» debe estar en {CARPETA_FOTOS} y ser {'/'.join(EXTENSIONES_FOTO)}: {valor!r}")
    if not (raiz / valor).is_file():
        raise _error(indice, f"«foto» no existe: {valor}")
    return valor


def _permiso_valido(indice: int, valor: object) -> None:
    """Exige ``permiso`` con ``fecha`` (AAAA-MM-DD real) y ``medio``; sin él la cita no se publica."""
    if not isinstance(valor, dict):
        raise _error(indice, "falta «permiso» ({\"fecha\": \"AAAA-MM-DD\", \"medio\": \"…\"}): sin permiso no se publica")
    try:
        date.fromisoformat(str(valor.get("fecha", "")))
    except ValueError:
        raise _error(indice, "«permiso.fecha» debe ser una fecha AAAA-MM-DD") from None
    medio = valor.get("medio")
    if not isinstance(medio, str) or not medio.strip():
        raise _error(indice, "«permiso.medio» debe decir por qué medio se dio el permiso")


def _cita_valida(indice: int, cita: object, raiz: Path) -> dict:
    """Valida una cita y devuelve sus datos limpios (``texto`` solo con los idiomas presentes). Lanza ValueError con el motivo."""
    if not isinstance(cita, dict):
        raise _error(indice, "debe ser un objeto")
    _permiso_valido(indice, cita.get("permiso"))
    textos = cita.get("texto")
    if not isinstance(textos, dict) or not textos:
        raise _error(indice, "«texto» debe ser un objeto con textos por idioma (en, es, ja, pt)")
    desconocidos = [i for i in textos if i not in IDIOMAS_CITA]
    if desconocidos:
        raise _error(indice, f"idioma desconocido en «texto»: {desconocidos[0]!r}")
    return {
        "texto": {i: _texto_valido(indice, f"texto.{i}", t, MAX_TEXTO) for i, t in textos.items()},
        "autor": _texto_valido(indice, "autor", cita.get("autor"), MAX_NOMBRE),
        "rol": _texto_valido(indice, "rol", cita.get("rol"), MAX_NOMBRE),
        "enlace": _enlace_valido(indice, cita.get("enlace")),
        "foto": _foto_valida(indice, cita.get("foto"), raiz),
    }


def leer_citas(raiz: Path) -> list[dict]:
    """Las citas válidas de ``datos/citas.json`` de ``raiz``; ``[]`` si no hay archivo o no hay citas. Lanza ValueError si algo no vale."""
    ruta = raiz / ARCHIVO_CITAS
    if not ruta.is_file():
        return []
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"no se puede leer {ruta}: {error}") from error
    if not isinstance(datos, dict) or not isinstance(datos.get("citas"), list):
        raise ValueError(f"{ARCHIVO_CITAS}: debe ser un objeto con la lista «citas»")
    return [_cita_valida(i, c, raiz) for i, c in enumerate(datos["citas"])]


def _tarjeta(cita: dict, idioma: str) -> str:
    """Una cita en ``<blockquote>`` con su ``<cite>``; la foto (si hay) lleva el nombre en el alt."""
    esc = html.escape
    foto = f'<img src="/{esc(cita["foto"], quote=True)}" alt="{esc(cita["autor"], quote=True)}" width="44" height="44" loading="lazy"/>' if cita["foto"] else ""
    autor = f'<cite><a href="{esc(cita["enlace"], quote=True)}" rel="noopener" target="_blank">{esc(cita["autor"])}</a></cite>'
    return (f'<figure class="cita-creador"><blockquote><p>{esc(cita["texto"][idioma])}</p></blockquote>\n'
            f'<figcaption>{foto}<div>{autor}<span>{esc(cita["rol"])}</span></div></figcaption></figure>\n')


def bloque_citas(citas: list[dict], idioma: str) -> str:
    """El HTML del bloque para la portada de ``idioma``, o ``""`` si ninguna cita tiene texto en ese idioma."""
    propias = [c for c in citas if idioma in c["texto"]]
    if not propias:
        return ""
    tarjetas = "".join(_tarjeta(c, idioma) for c in propias)
    return (f'{ESTILO}<section class="seccion" id="creadores">\n<div class="envoltura">\n'
            f'<div class="cab-sec"><h2>{html.escape(TITULOS[idioma])}</h2></div>\n'
            f'<div class="citas-creadores">\n{tarjetas}</div>\n</div>\n</section>\n')


def aplicar_citas_creadores(pagina: str, relativa: Path, citas: list[dict]) -> str:
    """Resuelve la marca ``{{CITAS_CREADORES}}`` de una portada: el bloque con las citas de su idioma o, si no hay, nada (ni el salto de línea)."""
    idioma = PORTADAS.get(relativa.as_posix())
    bloque = bloque_citas(citas, idioma) if idioma else ""
    return _MARCA.sub(lambda _: bloque, pagina)
