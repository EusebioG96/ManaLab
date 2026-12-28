#!/usr/bin/env python3
"""Genera las páginas HTML de la web a partir de plantillas (ML-197). Solo biblioteca estándar.

Uso:
    python3 tools/construir_web.py              escribe los .html en la raíz del repositorio
    python3 tools/construir_web.py --comprobar  no escribe; sale con 1 si algún .html no coincide con lo generado
    python3 tools/construir_web.py --salida DIR genera en DIR en vez de en la raíz

Versión: version.json (raíz) es la única fuente de la versión actual. Donde una plantilla o página dice ``{{VERSION}}``
se escribe su campo "version" (p. ej. 2.3.2) al generar. Solo se usa para lo que es «la versión actual / la descarga»;
las menciones a versiones pasadas (historial) se escriben tal cual.

Disposición (todo bajo plantillas/, que no es HTML y por eso no se indexa):
    plantillas/paginas/<ruta>.pagina   contenido de cada página; se publica en <ruta>.html
    plantillas/<nombre>.tpl            plantilla común (cabecera, pie o CSS); una línea ``{{@N}}`` es el hueco N
    plantillas/<nombre>/<N>.<v>.txt    valor v del hueco N (cada línea termina en salto de línea)

En una página, ``{{> nombre N=v N=v}}`` inserta la plantilla ``nombre``. Los huecos no citados
toman la variante ``a``. Una plantilla puede insertar otra con una línea ``{{> otra}}``. Más detalle en tools/README.md.
"""
import argparse
import html
import json
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from actualizar_sitemap import actualizar as actualizar_lastmod  # noqa: E402
from construir_citas import aplicar_citas_creadores, leer_citas  # noqa: E402
from construir_accesibilidad import aplicar_saltar_contenido, aplicar_script_menu  # noqa: E402
import construir_coaches  # noqa: E402
from construir_learn import aplicar_learn  # noqa: E402
from construir_mdn import aplicar_mdn  # noqa: E402
import construir_portada  # noqa: E402
import construir_repeticion  # noqa: E402
from datos_estructurados import aplicar_datos_estructurados  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_PLANTILLAS = "plantillas"
CARPETA_PAGINAS = "paginas"
SUFIJO_PAGINA = ".pagina"
SUFIJO_PLANTILLA = ".tpl"
VARIANTE_POR_DEFECTO = "a"  # la variante que no hace falta citar en la página

# {{> nombre 3=b 7=c }}: inserta una plantilla con las variantes elegidas
_DIRECTIVA = re.compile(r"\{\{> (\w+)((?: \d+=\w+)*)\}\}")
_HUECO = re.compile(r"\{\{@(\d+)\}\}")
MARCA_VERSION = "{{VERSION}}"  # se sustituye por la versión de version.json en cada página generada
ARCHIVO_VERSION = "version.json"  # fuente única de la versión actual (lo escribe generar_version_json.py)
_VERSION_VALIDA = re.compile(r"\d{1,4}\.\d{1,5}\.\d{1,6}")
ARCHIVO_CONTENIDO = "contenido.json"  # fuente única de los enlaces de Metafy (lo lee también la app)
CAMPOS_ENLACE = ("enlace_apoyo_metafy", "enlace_suscripcion_ia")
HOSTS_ENLACE = ("metafy.gg", "manalab.es")  # el propio host o un subdominio, como valida la app
MAX_ENLACE = 300  # tope de caracteres de un enlace
RUTA_LOGO_METAFY = "/img/metafy.svg"  # logotipo de Metafy sin retocar
PARAMETRO_UTM = "utm_source=Manalab"  # ML-374: Metafy atribuye a ManaLab cada clic que sale de la web
_ENLACE_METAFY = re.compile(r'href="(https://(?:[\w-]+\.)*metafy\.gg(?:/[^"#]*)?)(#[^"]*)?"')
# {{SUSCRIPCION_IA clave="valor" ...}} y {{APOYO_METAFY clave="valor" ...}}: bloques que dependen de contenido.json
_BLOQUE_ENLACE = re.compile(r'\{\{(SUSCRIPCION_IA|APOYO_METAFY)((?: \w+="[^"]*")*)\}\}')
_PARAMETRO = re.compile(r'(\w+)="([^"]*)"')

# {{EVENTO:tipo}} o {{EVENTO:tipo:posicion}}: nombre del evento de GoatCounter de un botón (ML-280).
# Esquema único: <tipo>-<pagina>-<idioma>[-<posicion>]; página e idioma salen de la ruta de la página que se genera.
# Las páginas de los coaches (ML-555) no llevan idioma, porque cada una tiene uno solo: <tipo>-coach-<id>.
TIPOS_EVENTO = ("descarga", "descarga-movil", "compartir-movil", "correo-movil", "anuncio-casa", "descarga-repetida", "manatraders")
IDIOMAS_RUTA = ("es", "pt", "ja", "fr", "de", "it", "ko", "zh")  # carpetas de idioma; el resto de rutas son inglés
# {{TIENDA:idioma}}…{{URL_TIENDA}}…{{/TIENDA}}: tramo con el enlace de afiliado de la tienda de mazos (contenido.json, tienda_mazos.enlaces)
_TRAMO_TIENDA = re.compile(r"\{\{TIENDA:([a-z]{2})\}\}(.*?)\{\{/TIENDA\}\}", re.S)
_URL_TIENDA_VALIDA = re.compile(r"https://(?:www\.)?manatraders\.com/[^\s\"<>]*")
_EVENTO = re.compile(r"\{\{EVENTO:([a-z-]+)(?::([a-z0-9]+))?\}\}")
_PAGINA_DE_RUTA = {"": "portada", "detailed-logs": "logs", "registro-detallado": "logs", "aprender": "learn", "replay": "repeticion"}  # lo demás: su carpeta

# Fecha del primer post del blog «Learn» (ML-345). Se cambia el día del lanzamiento de la 3.0, y solo aquí: de ella salen el texto visible
# bajo el H1 (``{{FECHA_BLOG_LEARN:texto}}``, en el idioma de la página) y ``datePublished`` y ``dateModified`` (``{{FECHA_BLOG_LEARN}}``).
FECHA_BLOG_LEARN = "2026-11-20"
# Fecha de las guías de búsqueda de la tanda SEO T3 (/mtg-arena-match-history/, /ja/mtg-arena-match-history/, /mtgo-match-history/): la de su construcción.
# Se escribe con ``{{FECHA_GUIAS_T3}}`` (ISO, para el JSON-LD) y ``{{FECHA_GUIAS_T3:texto}}`` (en el idioma de la página, bajo las preguntas).
FECHA_GUIAS_T3 = "2026-12-01"
# Fecha de la guía de drafts (/mtg-arena-draft-tracker/ y /ja/mtg-arena-draft-tracker/, SEO fase B): la de su redacción. Mismas marcas que la anterior con ``GUIA_DRAFT``.
FECHA_GUIA_DRAFT = "2026-12-04"
# Fecha de las guías de consejos (ML-556: /mtg-arena-play-draw-win-rate/, /mtg-win-rate-sample-size/ y sus /ja/): la del DESPLIEGUE. Si se publica otro
# día, se cambia solo aquí y se regenera: de ella salen «Updated …» / «更新日 …» y el JSON-LD de las cuatro. Marcas: ``{{FECHA_GUIAS_CONSEJOS}}`` y ``:texto``.
FECHA_GUIAS_CONSEJOS = "2026-12-28"
_FECHA_BLOG = re.compile(r"\{\{FECHA_(BLOG_LEARN|GUIAS_T3|GUIAS_CONSEJOS|GUIA_DRAFT)(:texto)?\}\}")
MESES_BLOG = {
    "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"),
    "es": ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"),
    "pt": ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"),
}
FORMATO_FECHA_BLOG = {"en": "{d} {mes} {a}", "es": "{d} de {mes} de {a}", "pt": "{d} de {mes} de {a}", "ja": "{a}年{m}月{d}日"}

# Vídeo del lanzamiento de la 3.0 (ML-281). Cuando existan los dos archivos, las cuatro portadas lo usan en el héroe en lugar del vídeo
# actual (sin tocar plantillas); mientras falte alguno, se queda el de ahora. Para activarlo basta con subir los dos archivos.
VIDEO_LANZAMIENTO = "video/manalab-3.0.mp4"
POSTER_LANZAMIENTO = "video/manalab-3.0-poster.jpg"
PORTADAS_CON_VIDEO = ("index.html", "es/index.html", "pt/index.html", "ja/index.html")
_POSTER_HERO = re.compile(r"((?:\.\./|/)?)video/hero/manalab-hero-\w+-poster\.jpg")
_FUENTE_WEBM_HERO = re.compile(r'<source src="(?:\.\./|/)?video/hero/manalab-hero-\w+\.webm" type="video/webm"/>\n')
# ML-468: capturas de la app por idioma (img/<idioma>_<nombre>.webp|jpg); la inglesa es el respaldo. El prefijo es la ruta tal cual está escrita
# («img/», «../img/», «/img/» o la URL absoluta de los datos estructurados); en las guías, la ruta relativa «img/» es guia/img/, solo en JPEG.
FORMATOS_CAPTURA = ("webp", "jpg")
_CAPTURA_EN = re.compile(r"(?<![\w/.])((?:https://manalab\.es)?(?:\.\./)*/?img/)en_(\w+)\.(webp|jpg)")
_FUENTE_MP4_HERO = re.compile(r"((?:\.\./|/)?)video/hero/manalab-hero-\w+\.mp4")

# ML-503: aviso que aparece tras el primer clic en «Descargar» (ordenador). Plantilla única; solo se inserta en las páginas que llevan el botón de
# descarga de ordenador (``id="enlace-descarga"``), justo antes del script de descarga.js, sin tocar ninguna ``.pagina``.
PLANTILLA_AVISO = "aviso_descarga.tpl"
_MARCA_AVISO = re.compile(r"\{\{AVISO:(\w+)\}\}")
_SCRIPT_DESCARGA = re.compile(r'<script[^>]*src="/descarga\.js"[^>]*></script>')
CLAVES_AVISO = ("titulo", "paso1", "paso2", "paso3", "enlace", "cerrar")
# Los pasos 1 y 2 son los de la portada de cada idioma, letra por letra (el 1 sin el punto final: en la portada sigue con dos puntos); el 3 es la frase final de la
# nota de las páginas interiores (coaches; ja: learn), que dice «un aviso» y no «el aviso» (en la tarjeta no hay otro antes, y «el aviso» sería la propia tarjeta);
# test_aviso_descarga.py lo comprueba contra las portadas. Van como HTML (llevan <b>); el resto, como texto.
# Enlace y texto de cerrar: confirmados por Marketing con OK de Eusebio (15/12/2026).
# El título no afirma que la descarga haya empezado, porque la página no puede saberlo (OK de Eusebio, 28/12/2026).
TEXTOS_AVISO = {
    "en": {"titulo": "Check your downloads", "enlace": "Didn't start? Download again", "cerrar": "Close",
           "paso1": "Before unzipping, right-click the ZIP › Properties › tick <b>Unblock</b> › OK.",
           "paso2": "Unzip the file and open ManaLab.exe.",
           "paso3": "If a warning still appears, click <b>More info › Run anyway</b>."},
    "es": {"titulo": "Mira en tus descargas", "enlace": "¿No ha empezado? Descargar de nuevo", "cerrar": "Cerrar",
           "paso1": "Antes de descomprimir, botón derecho en el ZIP › Propiedades › marca <b>Desbloquear</b> › Aceptar.",
           "paso2": "Descomprime el ZIP y abre ManaLab.exe.",
           "paso3": "Si aun así sale un aviso, pulsa <b>Más información › Ejecutar de todas formas</b>."},
    "pt": {"titulo": "Confira seus downloads", "enlace": "Não começou? Baixar de novo", "cerrar": "Fechar",
           "paso1": "Antes de extrair, clique com o botão direito no ZIP › Propriedades › marque <b>Desbloquear</b> › OK.",
           "paso2": "Extraia o arquivo e abra o ManaLab.exe.",
           "paso3": "Se ainda aparecer um aviso, clique em <b>Mais informações › Executar assim mesmo</b>."},
    "ja": {"titulo": "ダウンロードフォルダをご確認ください", "enlace": "開始されない場合は、こちらから再ダウンロード", "cerrar": "閉じる",
           "paso1": "展開する前に、ZIPを右クリック › プロパティ › <b>ブロックの解除</b>にチェック › OK。",
           "paso2": "ZIPを展開して、ManaLab.exeを開きます。",
           "paso3": "それでも警告が出る場合は、<b>詳細情報 › 実行</b>をクリックしてください。"},
    # PENDIENTE-MARKETING: fr, de, it, ko y zh llegan con la portada V3; los redactó Desarrollo y Marketing no los ha revisado.
    "fr": {"titulo": "Vérifiez vos téléchargements", "enlace": "Il n'a pas commencé ? Télécharger à nouveau", "cerrar": "Fermer",
           "paso1": "Avant de décompresser, clic droit sur le ZIP › Propriétés › cochez <b>Débloquer</b> › OK.",
           "paso2": "Décompressez le ZIP et ouvrez ManaLab.exe.",
           "paso3": "Si un avertissement apparaît quand même, cliquez sur <b>Informations complémentaires › Exécuter quand même</b>."},
    "de": {"titulo": "Schau in deinen Downloads nach", "enlace": "Nicht gestartet? Erneut herunterladen", "cerrar": "Schließen",
           "paso1": "Vor dem Entpacken: Rechtsklick auf die ZIP-Datei › Eigenschaften › <b>Zulassen</b> anhaken › OK.",
           "paso2": "Entpacke die ZIP-Datei und öffne ManaLab.exe.",
           "paso3": "Erscheint trotzdem eine Warnung, klicke auf <b>Weitere Informationen › Trotzdem ausführen</b>."},
    "it": {"titulo": "Controlla i tuoi download", "enlace": "Non è partito? Scarica di nuovo", "cerrar": "Chiudi",
           "paso1": "Prima di estrarre, clic destro sul file ZIP › Proprietà › spunta <b>Annulla blocco</b> › OK.",
           "paso2": "Estrai lo ZIP e apri ManaLab.exe.",
           "paso3": "Se compare comunque un avviso, premi <b>Ulteriori informazioni › Esegui comunque</b>."},
    "ko": {"titulo": "다운로드 폴더를 확인하세요", "enlace": "시작되지 않았나요? 다시 다운로드", "cerrar": "닫기",
           "paso1": "압축을 풀기 전에 ZIP 파일을 마우스 오른쪽 버튼으로 클릭 › 속성 › <b>차단 해제</b> 체크 › 확인을 누르세요.",
           "paso2": "ZIP 압축을 풀고 ManaLab.exe를 실행하세요.",
           "paso3": "그래도 경고가 나오면 <b>추가 정보 › 실행</b>을 누르세요."},
    "zh": {"titulo": "请查看下载内容", "enlace": "没有开始？重新下载", "cerrar": "关闭",
           "paso1": "解压前，右键单击 ZIP 文件 › 属性 › 勾选<b>解除锁定</b> › 确定。",
           "paso2": "解压 ZIP，打开 ManaLab.exe。",
           "paso3": "如果仍然出现提示，请点击<b>更多信息 › 仍要运行</b>。"},
}

# Cita de Luis Salvatto junto al botón de descarga de las portadas en inglés y español (ML-281). Interruptor APAGADO: apagado, la cita
# no existe en el HTML generado (no se oculta con CSS: no se escribe). Para encenderla, ponlo en True y rellena el enlace a su post.
MOSTRAR_CITA_SALVATTO = False
ENLACE_CITA_SALVATTO = ""  # https del post de Luis Salvatto; vacío = la firma sale sin enlace
CITAS_SALVATTO = {
    "en": ("\u201cI already started to use ManaLab and I really like it.\u201d",
           "Luis Salvatto, Pro Tour champion and 2017\u201318 Player of the Year"),
    "es": ("\u00abYa he empezado a usar ManaLab y me gusta mucho.\u00bb",
           "Luis Salvatto, campe\u00f3n de Pro Tour y Jugador del A\u00f1o 2017-18."),
}
_MARCA_CITA = re.compile(r"\{\{CITA_SALVATTO\}\}\n?")  # en la plantilla, en una línea propia

# «Envíame el enlace por correo» en el teléfono (ML-295). El campo lo envía a un servidor propio (Cloudflare Worker, POST /enlace-descarga).
# Mientras la dirección esté vacía NO se pinta el campo y las portadas se quedan con el bloque de siempre. Cuando el servidor esté
# desplegado, se pone aquí (https, p. ej. "https://registro-ia.eusebiog76.workers.dev/enlace-descarga") y se regenera la web.
URL_ENLACE_CORREO = "https://registro-ia.eusebiog76.workers.dev/enlace-descarga"
# Textos del campo por idioma (W5: no se cambian sin OK de Eusebio; pt y ja, traducidos con el mismo tono y pendientes de su revisión).
# «txt» es la línea del formulario cuando va solo (Learn); «txt_portada» es la «línea sobre el campo» de las portadas, que llevan antes el botón
# de compartir (ML-490: el encargo pide cambiar «txt», pero eso movería también las páginas que no son portada, que no deben cambiar).
TEXTOS_CORREO = {
    "en": {"txt": "ManaLab runs on your PC. Email yourself the download link.", "txt_portada": "Or get the link by email:", "boton": "Send", "marcador": "you@example.com",
           "nota": "One email, nothing else. We don't keep your address.", "ok": "Sent! Check your inbox.",
           "correo": "That email address doesn't look right.", "limite": "Too many requests. Try again in a few minutes.",
           "red": "Couldn't send it. Check your connection and try again."},
    "es": {"txt": "ManaLab funciona en tu PC. Envíate el enlace de descarga por correo.", "txt_portada": "O recibe el enlace por correo:", "boton": "Enviar", "marcador": "tu@correo.com",
           "nota": "Un solo correo y nada más. No guardamos tu dirección.", "ok": "¡Enviado! Revisa tu bandeja de entrada.",
           "correo": "Ese correo no parece válido.", "limite": "Demasiados envíos. Inténtalo de nuevo en unos minutos.",
           "red": "No se pudo enviar. Revisa tu conexión e inténtalo de nuevo."},
    "pt": {"txt": "O ManaLab funciona no seu PC. Receba o link de download por e-mail.", "txt_portada": "Ou receba o link por e-mail:", "boton": "Enviar", "marcador": "voce@email.com",
           "nota": "Um único e-mail e nada mais. Não guardamos o seu endereço.", "ok": "Enviado! Confira sua caixa de entrada.",
           "correo": "Esse e-mail não parece válido.", "limite": "Muitos envios. Tente de novo em alguns minutos.",
           "red": "Não foi possível enviar. Verifique sua conexão e tente de novo."},
    "ja": {"txt": "ManaLabはPCで動きます。ダウンロードリンクをメールで送りましょう。", "txt_portada": "または、メールでリンクを受け取る：", "boton": "送信", "marcador": "you@example.com",
           "nota": "メールは1通だけ送ります。アドレスは保存しません。", "ok": "送信しました。受信トレイをご確認ください。",
           "correo": "メールアドレスが正しくないようです。", "limite": "送信回数が多すぎます。数分後にもう一度お試しください。",
           "red": "送信できませんでした。接続を確認して、もう一度お試しください。"},
}
# {{CORREO_MOVIL txt="…"}}: en la plantilla del bloque móvil de las portadas; sin servidor, el párrafo de siempre (txt); con él, el campo.
# La marca y, justo debajo, el botón «Enviarme el enlace» (compartir) de la plantilla: con el campo activo, solo las portadas lo conservan (ML-490).
_BLOQUE_CORREO = re.compile(r'\{\{CORREO_MOVIL((?: \w+="[^"]*")*)\}\}(\n<p><button class="boton prim" data-compartir [^\n]*</button></p>(?:\n<p aria-live="polite" class="movil-estado" role="status"></p>)?)?')


def _leer(ruta: Path) -> str:
    """Lee un archivo de texto UTF-8 sin tocar los saltos de línea."""
    with open(ruta, encoding="utf-8", newline="") as f:
        return f.read()


def _lineas_con_salto(texto: str) -> list[str]:
    """Parte un texto en líneas sin salto; '' son cero líneas (las líneas del archivo terminan en salto)."""
    return texto.split("\n")[:-1] if texto else []


def expandir_plantilla(carpeta: Path, nombre: str, variantes: dict[str, str]) -> str:
    """Devuelve el texto de la plantilla ``nombre`` con sus huecos rellenos.

    ``variantes`` asigna a cada hueco (número como texto) la variante elegida; los que falten usan la ``a``.
    """
    ruta = carpeta / (nombre + SUFIJO_PLANTILLA)
    if not ruta.is_file():
        raise ValueError(f"plantilla inexistente: {nombre}")
    salida: list[str] = []
    for linea in _lineas_con_salto(_leer(ruta)):
        anidada = _DIRECTIVA.fullmatch(linea)
        if anidada is not None:  # una plantilla puede insertar otra en una línea propia (ML-329: css_cabecera)
            salida.append(_expandir_directiva(carpeta, anidada))
            continue
        hueco = _HUECO.fullmatch(linea)
        if hueco is None:
            salida.append(linea)
            continue
        numero = hueco.group(1)
        variante = variantes.get(numero, VARIANTE_POR_DEFECTO)
        valor = carpeta / nombre / f"{numero}.{variante}.txt"
        if not valor.is_file():
            raise ValueError(f"{nombre}: no existe la variante {variante} del hueco {numero}")
        salida.extend(_lineas_con_salto(_leer(valor)))
    return "\n".join(salida)


def _expandir_directiva(carpeta: Path, coincidencia: re.Match) -> str:
    """Resuelve una directiva ``{{> nombre N=v}}`` de una página."""
    variantes = dict(par.split("=") for par in coincidencia.group(2).split())
    return expandir_plantilla(carpeta, coincidencia.group(1), variantes)


def generar_pagina(carpeta: Path, fuente: str) -> str:
    """Devuelve el HTML de una página: su contenido con las plantillas insertadas."""
    return _DIRECTIVA.sub(lambda m: _expandir_directiva(carpeta, m), fuente)


def fuentes_de_pagina(raiz: Path, relativa: Path) -> list[Path]:
    """Archivos fuente que dan el texto de la página ``relativa`` (un .html): su .pagina y las variantes de hueco que cita.

    No incluye las partes fijas de las plantillas (.tpl), porque las comparten otras páginas.
    """
    carpeta = raiz / CARPETA_PLANTILLAS
    pagina = carpeta / CARPETA_PAGINAS / relativa.with_suffix(SUFIJO_PAGINA)
    fuentes = [pagina]
    for directiva in _DIRECTIVA.finditer(_leer(pagina)):
        nombre = directiva.group(1)
        variantes = dict(par.split("=") for par in directiva.group(2).split())
        for linea in _lineas_con_salto(_leer(carpeta / (nombre + SUFIJO_PLANTILLA))):
            hueco = _HUECO.fullmatch(linea)
            if hueco is not None:
                variante = variantes.get(hueco.group(1), VARIANTE_POR_DEFECTO)
                fuentes.append(carpeta / nombre / f"{hueco.group(1)}.{variante}.txt")
    return fuentes


def leer_version(raiz: Path) -> str:
    """Versión actual (p. ej. ``2.3.2``) según version.json de ``raiz``. Lanza ValueError si falta o no es válida."""
    ruta = raiz / ARCHIVO_VERSION
    try:
        version = str(json.loads(_leer(ruta)).get("version", ""))
    except (OSError, ValueError, AttributeError) as error:
        raise ValueError(f"no se puede leer la versión de {ruta}: {error}") from error
    if not _VERSION_VALIDA.fullmatch(version):
        raise ValueError(f"versión no válida en {ruta}: {version!r}")
    return version


def enlace_valido(valor: object) -> bool:
    """Un enlace de contenido.json: vacío, o https a metafy.gg / manalab.es (o subdominio), sin usuario ni puerto, de 300 como mucho."""
    if valor == "":
        return True
    if not isinstance(valor, str) or len(valor) > MAX_ENLACE or not valor.startswith("https://"):
        return False
    try:
        partes = urlparse(valor)
        host = partes.hostname or ""
        return any(host == h or host.endswith("." + h) for h in HOSTS_ENLACE) \
            and partes.username is None and partes.password is None and partes.port is None
    except ValueError:
        return False


def leer_enlaces(raiz: Path) -> dict[str, str]:
    """Los enlaces de Metafy de contenido.json de ``raiz`` (``""`` = sin enlace). Lanza ValueError si falta el archivo o un enlace no vale."""
    ruta = raiz / ARCHIVO_CONTENIDO
    try:
        datos = json.loads(_leer(ruta))
    except (OSError, ValueError) as error:
        raise ValueError(f"no se puede leer {ruta}: {error}") from error
    enlaces = {}
    for campo in CAMPOS_ENLACE:
        valor = datos.get(campo, "") if isinstance(datos, dict) else None
        if not enlace_valido(valor):
            raise ValueError(f"{ruta}: {campo} no es válido: {valor!r}")
        enlaces[campo] = valor
    return enlaces


def _atributos(texto: str) -> dict[str, str]:
    """Los ``clave="valor"`` de un bloque de enlace."""
    return dict(_PARAMETRO.findall(texto))


def _bloque_suscripcion_ia(parametros: dict[str, str], enlace: str) -> str:
    """Botón «Suscribirme en Metafy» con el enlace de suscripción; sin enlace, el texto «muy pronto» (nunca un botón muerto)."""
    if not enlace:
        return f'<span class="pronto">{parametros["pronto"]}</span>'
    estilo = f' style="{parametros["estilo"]}"' if parametros.get("estilo") else ""
    clase = f' class="{parametros["clase"]}"' if parametros.get("clase") else ""
    return (f'<a{clase} href="{html.escape(enlace, quote=True)}" data-goatcounter-click="apoyo" '
            f'data-goatcounter-title="{parametros["medicion"]}" rel="noopener"{estilo} target="_blank"><span>{parametros["texto"]}</span></a>')


def _bloque_apoyo_metafy(parametros: dict[str, str], enlace: str) -> str:
    """Bloque «Apoya el proyecto» con el botón grande «Apoyar en Metafy»; sin enlace no se genera nada."""
    if not enlace:
        return ""
    return ('<div class="apoyo uno" id="apoyo">\n<div>\n'
            f'<div class="eti">{parametros["eti"]}</div>\n<h3>{parametros["titulo"]}</h3>\n<p>{parametros["texto"]}</p>\n'
            f'<div class="acciones" style="margin-top:18px"><a class="b-metafy" data-goatcounter-click="apoyo" '
            f'data-goatcounter-title="{parametros["medicion"]}" href="{html.escape(enlace, quote=True)}" rel="noopener" target="_blank">'
            f'<img src="{RUTA_LOGO_METAFY}" alt="" width="39" height="30"/><span>{parametros["boton"]}</span></a></div>\n'
            '</div>\n</div>')


def aplicar_enlaces(fuente: str, enlaces: dict[str, str]) -> str:
    """Resuelve los bloques ``{{SUSCRIPCION_IA ...}}`` y ``{{APOYO_METAFY ...}}`` de una página con los enlaces de contenido.json."""
    def resolver(coincidencia: re.Match) -> str:
        parametros = _atributos(coincidencia.group(2))
        if coincidencia.group(1) == "SUSCRIPCION_IA":
            return _bloque_suscripcion_ia(parametros, enlaces["enlace_suscripcion_ia"])
        return _bloque_apoyo_metafy(parametros, enlaces["enlace_apoyo_metafy"])
    return _BLOQUE_ENLACE.sub(resolver, fuente)


def leer_tienda(raiz: Path) -> dict[str, str]:
    """Los enlaces de afiliado por idioma de ``tienda_mazos`` en contenido.json (los mismos del botón de la app); ``{}`` si no hay.

    No mira ``activo``: ese interruptor es solo de la app y se cambia sin regenerar la web. Lanza ValueError si un enlace no es de la tienda.
    """
    datos = json.loads(_leer(raiz / ARCHIVO_CONTENIDO)).get("tienda_mazos") or {}
    enlaces = dict(datos.get("enlaces") or {})
    for idioma, url in enlaces.items():
        if not isinstance(url, str) or len(url) > MAX_ENLACE or not _URL_TIENDA_VALIDA.fullmatch(url):
            raise ValueError(f"{ARCHIVO_CONTENIDO}: tienda_mazos.enlaces.{idioma} no es válido: {url!r}")
    if datos.get("respaldo") in enlaces:
        enlaces[""] = enlaces[datos["respaldo"]]
    return enlaces


def aplicar_tienda(fuente: str, enlaces: dict[str, str]) -> str:
    """Resuelve los tramos ``{{TIENDA:idioma}}…{{/TIENDA}}``: dentro, ``{{URL_TIENDA}}`` es el enlace de ese idioma o el de respaldo.

    Sin ninguno de los dos no se genera nada (nunca un enlace muerto), como en los bloques de Metafy.
    """
    def resolver(coincidencia: re.Match) -> str:
        url = enlaces.get(coincidencia.group(1)) or enlaces.get("")
        return coincidencia.group(2).replace("{{URL_TIENDA}}", html.escape(url, quote=True)) if url else ""
    return _TRAMO_TIENDA.sub(resolver, fuente)


def url_con_utm(url: str) -> str:
    """Devuelve ``url`` (sin escapar) con ``utm_source=Manalab``; si ya lo lleva, igual."""
    base, almohadilla, ancla = url.partition("#")
    if "utm_source=" in base:
        return url
    return f"{base}{'&' if '?' in base else '?'}{PARAMETRO_UTM}{almohadilla}{ancla}"


def _con_utm(coincidencia: re.Match) -> str:
    url, ancla = coincidencia.group(1), coincidencia.group(2) or ""
    if "utm_source=" in url:
        return coincidencia.group(0)
    separador = "&amp;" if "?" in url else "?"
    return f'href="{url}{separador}{PARAMETRO_UTM}{ancla}"'


def aplicar_utm_metafy(pagina: str) -> str:
    """Devuelve ``pagina`` con ``utm_source=Manalab`` en cada ``href`` a Metafy que aún no lo lleva."""
    return _ENLACE_METAFY.sub(_con_utm, pagina)


def pagina_e_idioma(relativa: Path) -> tuple[str, str]:
    """(página, idioma) de una ruta generada, p. ej. es/coaches/index.html -> ("coaches", "es"); guia/guia_manalab_ja.html -> ("guia", "ja");
    c/palhares/index.html -> ("coach-palhares", "pt")."""
    coach = construir_coaches.coach_de_ruta(relativa)
    if coach is not None:
        return f"coach-{coach}", construir_coaches.COACHES[coach]["idioma"]
    partes = list(relativa.with_suffix("").parts)
    if partes[0] == "guia" and len(partes) == 2 and partes[1].startswith("guia_manalab_"):
        return "guia", partes[1].removeprefix("guia_manalab_")
    idioma = "en"
    if partes[0] in IDIOMAS_RUTA:
        idioma = partes.pop(0)
    if partes and partes[-1] == "index":
        partes.pop()
    slug = construir_repeticion.slug_de(relativa)
    if slug:   # una partida de ejemplo: «repeticion-<slug>»
        return f"repeticion-{slug}", idioma
    clave = "-".join(partes)
    return _PAGINA_DE_RUTA.get(clave, clave), idioma


def bloque_correo(idioma: str, url: str, texto_actual: str, clave_texto: str = "txt") -> str:
    """El bloque del teléfono para pedir el enlace por correo: sin ``url`` es el párrafo de siempre (``texto_actual``); con ella, el
    formulario con los textos de ``idioma`` (``clave_texto`` elige la línea sobre el campo). Lanza ValueError si la dirección no es https o el idioma no tiene textos."""
    if not url:
        return f'<p class="movil-txt">{texto_actual}</p>'
    if not url.startswith("https://") or len(url) > MAX_ENLACE or any(c in url for c in ' "<>\r\n'):
        raise ValueError(f"URL_ENLACE_CORREO no es una dirección https válida: {url!r}")
    t = {k: html.escape(v, quote=True) for k, v in TEXTOS_CORREO[idioma].items()}
    return (f'<form class="movil-correo" data-correo-url="{html.escape(url, quote=True)}" data-idioma="{idioma}" '
            f'data-evento="{{{{EVENTO:correo-movil}}}}" data-ok="{t["ok"]}" data-e-correo="{t["correo"]}" '
            f'data-e-limite="{t["limite"]}" data-e-red="{t["red"]}" novalidate>\n'
            f'<p class="movil-txt" id="movil-correo-txt">{t[clave_texto]}</p>\n'
            f'<div class="movil-correo-fila"><input aria-labelledby="movil-correo-txt" autocapitalize="off" autocomplete="email" '
            f'inputmode="email" maxlength="120" name="correo" placeholder="{t["marcador"]}" required type="email"/>'
            f'<button class="boton prim" type="submit"><span>{t["boton"]}</span></button></div>\n'
            f'<p class="movil-correo-nota">{t["nota"]}</p>\n'
            '<p aria-live="polite" class="movil-correo-estado" role="status"></p>\n</form>')


def aplicar_correo(fuente: str, relativa: Path, url: str | None = None) -> str:
    """Resuelve los ``{{CORREO_MOVIL txt="…"}}`` de una portada (ver ``bloque_correo``); el idioma sale de la ruta.
    Sin ``url`` se usa ``URL_ENLACE_CORREO`` (leída al llamar, para que los tests puedan cambiarla). Sin dirección queda todo como estaba, el
    botón de compartir incluido. Con ella, las portadas llevan párrafo, botón de compartir, su confirmación y formulario, en ese orden (ML-490); el resto de
    páginas, solo el formulario (ML-296)."""
    pagina, idioma = pagina_e_idioma(relativa)
    url = URL_ENLACE_CORREO if url is None else url

    def resolver(m: re.Match) -> str:
        texto, compartir = _atributos(m.group(1))["txt"], m.group(2) or ""
        if not url:
            return bloque_correo(idioma, url, texto) + compartir
        if pagina != "portada" or not compartir:
            return bloque_correo(idioma, url, texto)
        return bloque_correo(idioma, "", texto) + compartir + "\n" + bloque_correo(idioma, url, texto, "txt_portada")
    return _BLOQUE_CORREO.sub(resolver, fuente)


def aplicar_aviso_descarga(pagina: str, relativa: Path, raiz: Path) -> str:
    """ML-503: inserta la plantilla del aviso de descarga, con los textos del idioma de la ruta, justo antes del script de descarga.js.

    Solo actúa en las páginas con el botón de descarga de ordenador (``id="enlace-descarga"``); las demás quedan igual. Lanza ValueError si el
    idioma no tiene textos, si falta una clave o si la página no carga descarga.js una sola vez (el aviso no tendría quien lo monte).
    """
    if 'id="enlace-descarga"' not in pagina:
        return pagina
    _, idioma = pagina_e_idioma(relativa)
    textos = TEXTOS_AVISO.get(idioma)
    if textos is None or any(not textos.get(clave) for clave in CLAVES_AVISO):
        raise ValueError(f"{relativa.as_posix()}: faltan los textos del aviso de descarga en el idioma {idioma!r} (TEXTOS_AVISO en construir_web.py)")
    etiquetas = _SCRIPT_DESCARGA.findall(pagina)
    if len(etiquetas) != 1:
        raise ValueError(f"{relativa.as_posix()}: tiene el botón de descarga pero carga descarga.js {len(etiquetas)} veces (debe ser 1)")
    plantilla = _leer(raiz / CARPETA_PLANTILLAS / PLANTILLA_AVISO)
    for clave in _MARCA_AVISO.findall(plantilla):
        if clave not in CLAVES_AVISO:
            raise ValueError(f"{PLANTILLA_AVISO}: clave de texto desconocida: {clave!r}")
    aviso = _MARCA_AVISO.sub(lambda m: html.escape(textos[m.group(1)], quote=True) if m.group(1) == "cerrar" else textos[m.group(1)], plantilla)
    return pagina.replace(etiquetas[0], aviso + etiquetas[0], 1)


def aplicar_eventos(fuente: str, relativa: Path) -> str:
    """Resuelve los ``{{EVENTO:tipo[:posicion]}}`` de una página con su nombre de evento (tipo-pagina-idioma[-posicion]; en las de coach, tipo-coach-id)."""
    pagina, idioma = pagina_e_idioma(relativa)
    base = [pagina] if construir_coaches.coach_de_ruta(relativa) else [pagina, idioma]

    def resolver(coincidencia: re.Match) -> str:
        tipo, posicion = coincidencia.group(1), coincidencia.group(2)
        if tipo not in TIPOS_EVENTO:
            raise ValueError(f"{relativa.as_posix()}: tipo de evento desconocido: {tipo!r}")
        return "-".join([tipo, *base] + ([posicion] if posicion else []))
    return _EVENTO.sub(resolver, fuente)


def bloque_cita(idioma: str, encendida: bool, enlace: str) -> str:
    """El HTML de la cita de Luis Salvatto (en o es), o ``""`` si el interruptor está apagado o la página no es en/es."""
    if not encendida or idioma not in CITAS_SALVATTO:
        return ""
    if enlace and not enlace.startswith("https://"):
        raise ValueError(f"el enlace de la cita no es https: {enlace!r}")
    frase, firma = CITAS_SALVATTO[idioma]
    firma = f'<a href="{html.escape(enlace, quote=True)}" rel="noopener" target="_blank">{firma}</a>' if enlace else firma
    return ('<figure class="cita-hero" style="margin:16px 0 0;max-width:46ch">'
            f'<blockquote style="margin:0;font-style:italic;color:var(--texto)">{frase}</blockquote>'
            f'<figcaption style="margin-top:6px;font-size:14px;color:var(--texto2)">{firma}</figcaption></figure>\n')


def fecha_blog_legible(iso: str, idioma: str) -> str:
    """Fecha ISO (AAAA-MM-DD) escrita a la manera de ``idioma`` (en, es, pt o ja): «20 November 2026», «2026年11月20日»…"""
    anio, mes, dia = (int(parte) for parte in iso.split("-"))
    nombre = MESES_BLOG[idioma][mes - 1] if idioma in MESES_BLOG else ""
    return FORMATO_FECHA_BLOG[idioma].format(d=dia, m=mes, a=anio, mes=nombre)


def aplicar_fecha_blog(fuente: str, relativa: Path) -> str:
    """Resuelve ``{{FECHA_BLOG_LEARN}}`` y ``{{FECHA_GUIAS_T3}}`` (ISO) y sus variantes ``:texto`` (en el idioma de la ruta) con ``FECHA_BLOG_LEARN`` y ``FECHA_GUIAS_T3``."""
    _, idioma = pagina_e_idioma(relativa)
    fechas = {"BLOG_LEARN": FECHA_BLOG_LEARN, "GUIAS_T3": FECHA_GUIAS_T3, "GUIA_DRAFT": FECHA_GUIA_DRAFT, "GUIAS_CONSEJOS": FECHA_GUIAS_CONSEJOS}
    return _FECHA_BLOG.sub(lambda m: fecha_blog_legible(fechas[m.group(1)], idioma) if m.group(2) else fechas[m.group(1)], fuente)


def aplicar_cita(fuente: str, relativa: Path) -> str:
    """Resuelve la marca ``{{CITA_SALVATTO}}`` de una portada: la cita si el interruptor está encendido y, si no, nada."""
    _, idioma = pagina_e_idioma(relativa)
    cita = bloque_cita(idioma, MOSTRAR_CITA_SALVATTO, ENLACE_CITA_SALVATTO)
    return _MARCA_CITA.sub(lambda _: cita, fuente)


def hay_video_lanzamiento(raiz: Path) -> bool:
    """¿Están el vídeo del lanzamiento y su póster en ``raiz``?"""
    return (raiz / VIDEO_LANZAMIENTO).is_file() and (raiz / POSTER_LANZAMIENTO).is_file()


def aplicar_video_lanzamiento(pagina: str, relativa: Path, raiz: Path) -> str:
    """En las cuatro portadas, cambia el vídeo y el póster del héroe por los del lanzamiento si existen (y quita la fuente WebM, que
    solo hay del vídeo actual). Conserva el prefijo de ruta de cada página («», «../» o «/»)."""
    if relativa.as_posix() not in PORTADAS_CON_VIDEO or not hay_video_lanzamiento(raiz):
        return pagina
    pagina = _POSTER_HERO.sub(lambda m: m.group(1) + POSTER_LANZAMIENTO, pagina)
    pagina = _FUENTE_WEBM_HERO.sub("", pagina)
    return _FUENTE_MP4_HERO.sub(lambda m: m.group(1) + VIDEO_LANZAMIENTO, pagina)


def aplicar_capturas_idioma(pagina: str, relativa: Path, raiz: Path) -> str:
    """ML-468: en una página que no es inglesa, cada captura ``img/en_<nombre>`` pasa a ``img/<idioma>_<nombre>`` si existen sus dos formatos
    (WebP y JPEG); si falta alguno, se queda la inglesa. En las guías las capturas son ``guia/img/<idioma>_<nombre>.jpg`` y solo cambian las de
    ruta relativa. Las plantillas citan la inglesa, que es el respaldo; así añadir ``img/ja_*`` basta para que /ja/ use las suyas."""
    clase, idioma = pagina_e_idioma(relativa)
    if idioma == "en":
        return pagina
    guia = clase == "guia"
    carpeta, formatos = (raiz / "guia" / "img", ("jpg",)) if guia else (raiz / "img", FORMATOS_CAPTURA)

    def cambiar(m: re.Match) -> str:
        prefijo, nombre, extension = m.groups()
        if guia and prefijo != "img/":
            return m.group(0)
        if all((carpeta / f"{idioma}_{nombre}.{formato}").is_file() for formato in formatos):
            return f"{prefijo}{idioma}_{nombre}.{extension}"
        return m.group(0)
    return _CAPTURA_EN.sub(cambiar, pagina)


def listar_paginas(raiz: Path) -> list[Path]:
    """Rutas (relativas a la raíz) de los .html que se generan, ordenadas."""
    base = raiz / CARPETA_PLANTILLAS / CARPETA_PAGINAS
    en_disco = {p.relative_to(base).with_suffix(".html") for p in base.rglob("*" + SUFIJO_PAGINA)}
    repeticiones = {p.relative_to(construir_repeticion.CARPETA_PAGINAS).with_suffix(".html") for p in construir_repeticion.generar(raiz)}
    coaches = {construir_coaches.ruta_de(ident) for ident in construir_coaches.COACHES}   # ML-555: salen de una lista, no tienen .pagina
    return sorted(en_disco | coaches | set(construir_portada.rutas_portadas()) | repeticiones)   # las generadas cuentan aunque su .pagina aún no esté escrita


def construir(raiz: Path, destino: Path) -> list[Path]:
    """Genera todas las páginas de ``raiz`` en ``destino`` y devuelve las rutas relativas escritas.

    No reescribe un archivo cuyo contenido ya es idéntico (así no cambian las fechas ni se ensucia git).
    """
    carpeta = raiz / CARPETA_PLANTILLAS
    version = leer_version(raiz)
    enlaces = leer_enlaces(raiz)
    tienda = leer_tienda(raiz)
    citas = leer_citas(raiz)   # MON-16: falla aquí, antes de escribir nada, si una cita no vale
    generadas = {**construir_portada.generar(raiz), **construir_repeticion.generar(raiz)}
    coaches = construir_coaches.generar(raiz)
    escritas = []
    for relativa in listar_paginas(raiz):
        # las portadas (tools/construir_portada.py) y las repeticiones (tools/construir_repeticion.py) no salen de lo que haya en disco
        en_memoria = coaches.get(relativa) or generadas.get(Path(CARPETA_PLANTILLAS) / CARPETA_PAGINAS / relativa.with_suffix(SUFIJO_PAGINA))
        fuente = en_memoria if en_memoria is not None else _leer(carpeta / CARPETA_PAGINAS / relativa.with_suffix(SUFIJO_PAGINA))
        expandida = aplicar_learn(generar_pagina(carpeta, fuente), pagina_e_idioma(relativa)[1], raiz)   # ML-324: páginas Learn
        pagina = aplicar_correo(aplicar_tienda(aplicar_enlaces(expandida, enlaces), tienda), relativa)
        pagina = aplicar_aviso_descarga(pagina, relativa, raiz)   # ML-503: antes de los eventos (la plantilla lleva su {{EVENTO:descarga-repetida}})
        pagina = aplicar_fecha_blog(pagina, relativa)   # ML-345: fecha única del blog
        pagina = aplicar_mdn(pagina, relativa, pagina_e_idioma(relativa)[1], raiz)   # ML-325: huecos de anuncio de MDN (antes de los eventos: el anuncio de casa lleva el suyo)
        pagina = aplicar_video_lanzamiento(aplicar_cita(aplicar_eventos(pagina, relativa), relativa), relativa, raiz)
        pagina = aplicar_citas_creadores(pagina, relativa, citas)   # MON-16: bloque de citas de creadores (nada sin citas)
        pagina = aplicar_capturas_idioma(pagina, relativa, raiz)   # ML-468: capturas de la app en el idioma de la página (antes del JSON-LD, que las cita)
        pagina = aplicar_datos_estructurados(pagina, relativa, raiz)   # ML-341: migas y vídeos en JSON-LD (después del vídeo de lanzamiento)
        pagina = aplicar_script_menu(aplicar_saltar_contenido(pagina))   # ML-412: «Saltar al contenido» y menu.js
        pagina = aplicar_utm_metafy(pagina)   # ML-374: al final, para cubrir los enlaces de todas las piezas
        pagina = construir_repeticion.rematar(pagina, relativa)   # ML-553: la CSP lleva la huella de las hojas ya definitivas
        datos = pagina.replace(MARCA_VERSION, version).encode("utf-8")
        salida = destino / relativa
        if salida.is_file() and salida.read_bytes() == datos:
            escritas.append(relativa)
            continue
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_bytes(datos)
        escritas.append(relativa)
    return escritas


def actualizar_sitemap(raiz: Path) -> bool:
    """Pone al día los <lastmod> de sitemap.xml con la fecha del último commit de cada página (ML-412).

    Devuelve True si reescribió el archivo; si no cambia nada no lo toca, así que ejecutarlo dos veces seguidas no deja cambios.
    Sin historial de git (copia superficial) no cambia ninguna fecha.
    """
    ruta = raiz / "sitemap.xml"
    texto = _leer(ruta)
    nuevo, cambios = actualizar_lastmod(construir_repeticion.actualizar_sitemap(texto, raiz), raiz)
    if nuevo == texto:
        return False
    ruta.write_bytes(nuevo.encode("utf-8"))
    for url, antes, despues in cambios:
        print(f"sitemap: {url}: {antes} -> {despues}")
    return True


def paginas_distintas(raiz: Path, generado: Path) -> list[Path]:
    """Páginas de ``generado`` cuyo contenido difiere del .html de ``raiz`` (o que no existen en ella)."""
    distintas = []
    for relativa in listar_paginas(raiz):
        actual = raiz / relativa
        if not actual.is_file() or actual.read_bytes() != (generado / relativa).read_bytes():
            distintas.append(relativa)
    return distintas


def principal(argumentos: list[str] | None = None) -> int:
    """Punto de entrada de la línea de órdenes; devuelve el código de salida."""
    analizador = argparse.ArgumentParser(description="Genera la web desde plantillas")
    analizador.add_argument("--comprobar", action="store_true", help="no escribe; falla si el repositorio no coincide")
    analizador.add_argument("--salida", type=Path, help="carpeta de destino (por defecto, la raíz del repositorio)")
    opciones = analizador.parse_args(argumentos)
    if opciones.comprobar:
        with tempfile.TemporaryDirectory() as temporal:
            construir(RAIZ, Path(temporal))
            distintas = paginas_distintas(RAIZ, Path(temporal))
        for relativa in distintas:
            print(f"desactualizada: {relativa.as_posix()}")
        pendientes = construir_portada.distintas(RAIZ) + construir_repeticion.distintas(RAIZ)
        for ruta in pendientes:
            print(f"desactualizada: {ruta.as_posix()}")
        return 1 if distintas or pendientes else 0
    if opciones.salida is None:
        construir_portada.escribir(RAIZ)   # las .pagina de las nueve portadas salen de plantillas/portada/
        construir_repeticion.escribir(RAIZ)
    escritas = construir(RAIZ, opciones.salida or RAIZ)
    print(f"{len(escritas)} páginas generadas")
    if opciones.salida is None:
        actualizar_sitemap(RAIZ)
    return 0


if __name__ == "__main__":
    sys.exit(principal())
