#!/usr/bin/env python3
"""Comprueba que la página de seguridad (en: /safety/, es: /es/seguridad/, ja: /ja/safety/) nombra cada host al que se conecta la app
(ML-281, RED-04) y cuenta cada conexión del apartado 3 de la política de privacidad.

Uso:  python3 tools/test_conexiones_listadas.py
"""
import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

RAIZ = Path(__file__).resolve().parent.parent
PAGINAS = {"en": RAIZ / "safety" / "index.html", "es": RAIZ / "es" / "seguridad" / "index.html",
           "ja": RAIZ / "ja" / "safety" / "index.html"}

# Hosts de la app. Salen del inventario de salidas a la red de la app 3.0 (urlopen, fetch, iframe, <img src> de fuera) y hay que
# MANTENERLA: si la app habla con un host nuevo, se añade aquí y a la página de seguridad en inglés, español y japonés (y a privacidad).
HOSTS_DE_LA_APP = (
    "api.github.com",           # versión nueva (manalab_actualizar.URL_ULTIMA)
    "github.com",               # descarga del ZIP al pulsar «Actualizar ahora»
    "raw.githubusercontent.com",  # listas del meta (manalab_ajustes.URL_META)
    "api.scryfall.com",         # nombres de cartas, overlay e imágenes
    "cards.scryfall.io",        # imágenes de las cartas (las direcciones llegan en la respuesta de Scryfall)
    "manalab.es",               # version.json, contenido.json, anuncio/, fotos de los creadores
    "mdn.metafy.gg",            # script del anuncio (lo carga manalab.es/anuncio/ y, desde ML-325, las páginas de la web con hueco de anuncio)
    "metafy.gg",                # portadas de las guías de Aprender
    "workers.dev",              # servidor de la IA y de los reportes (manalab_ajustes.URL_IA)
)


# Hosts de los scripts que cargan las páginas de la web (no la app). Un script de otro host obliga a revisar privacidad y seguridad (ML-325, WEB-09).
HOSTS_DE_SCRIPTS_DE_LA_WEB = {"mdn.metafy.gg", "gc.zgo.at"}   # anuncios de MDN (Metafy) y estadísticas de visitas (GoatCounter)
PRIVACIDAD = RAIZ / "privacy" / "index.html"

# Cada conexión del apartado 3 de la política: su título en español y en inglés (la política no está en japonés) y la frase que la cuenta
# en la página de seguridad de cada idioma. Una conexión nueva en la política obliga a añadirla aquí y en las tres páginas.
CONEXIONES = (
    {"politica": ("Listas de mazos del meta", "Meta deck lists"),
     "es": "Cada 3 días descarga las listas actualizadas del meta de mazos", "en": "Every 3 days it downloads the updated meta deck lists",
     "ja": "3日ごとに、最新のメタデッキリスト"},
    {"politica": ("Metagame", "Metagame"),
     "es": "Al abrir la pantalla Metagame, y como mucho una vez por hora y formato, descarga",
     "en": "When you open the Metagame screen, and at most once an hour per format, it downloads", "ja": "「メタゲーム」画面を開くと"},
    {"politica": ("Nombres de cartas", "Card names"),
     "es": "Consulta Scryfall (", "en": "It queries Scryfall (", "ja": "カード名で Scryfall（"},
    {"politica": ("Aviso de versión nueva", "New version notice"),
     "es": "Una vez al día pregunta a GitHub", "en": "Once a day it asks GitHub", "ja": "1日1回、GitHub（"},
    {"politica": ("Contenido de ManaLab", "ManaLab content"),
     "es": "Al abrir y cada 6 horas descarga un pequeño archivo", "en": "When it opens and every 6 hours it downloads a small content file",
     "ja": "起動時と6時間ごとに"},
    {"politica": ("Banner de Metafy", "Metafy banner"),
     "es": "Al final de Mi mesa carga", "en": "At the end of My table it loads", "ja": "マイテーブルの最後で"},
    {"politica": ("Sección Aprender", "Learn section"),
     "es": "La sección Aprender pide a un servidor de ManaLab su lista de guías",
     "en": "The Learn section asks a ManaLab server for its list of guides", "ja": "「学ぶ」を開くと、ManaLabのサーバーに"},
    {"politica": ("Cifras de los creadores destacados", "Featured creator figures"),
     "es": "La app y la página Aprender envían", "en": "The app and the Learn page send", "ja": "アプリと「学ぶ」ページは"},
    {"politica": ("Cifras anónimas de clics", "Anonymous click figures"),
     "es": "Cuenta cuántos clics reciben el banner de Metafy", "en": "It counts how many clicks the Metafy banner",
     "ja": "「学ぶ」のガイドがクリックされた回数を数え"},
    {"politica": ("Botones de ManaTraders", "ManaTraders buttons"),
     "es": "El botón «Conseguir en ManaTraders»", "en": "The “Get it on ManaTraders” button", "ja": "「ManaTradersで入手」ボタン"},
    {"politica": ("Aviso anónimo de uso", "Anonymous usage notice"),
     "es": "un aviso anónimo de uso: la fecha", "en": "an anonymous usage notice: the date", "ja": "匿名の利用通知をManaLabのサーバー"},
    {"politica": ("Modo equipo", "Team mode"),
     "es": "el modo equipo (una carpeta compartida", "en": "team mode (a shared folder", "ja": "チームモード（あなたが選んだ共有フォルダー"},
    {"politica": ("Análisis con IA", "AI analysis"),
     "es": "Cuando pulsas el botón de análisis con IA", "en": "When you press the AI analysis button", "ja": "AI分析のボタンを押すと"},
    {"politica": ("Estado del código de IA", "AI code status"),
     "es": "Con un código de IA puesto, la app lo envía", "en": "With an AI code in place, the app sends it",
     "ja": "AIコードを設定していると、アプリはそのコードを"},
    {"politica": ("Análisis gratis semanal", "Free weekly analysis"),
     "es": "El análisis gratis semanal solo se conecta", "en": "The free weekly analysis only connects", "ja": "「無料分析」を押したときだけ"},
    {"politica": ("Código de miembro", "Member code"),
     "es": "El código de miembro solo se conecta", "en": "The member code only connects", "ja": "メンバーコードが通信するのは"},
    {"politica": ("Ficha de creator", "Creator profile"),
     "es": "La ficha de creator solo se envía", "en": "The creator profile is sent only", "ja": "Creatorプロフィールが送られるのは"},
    {"politica": ("Packs de análisis", "Analysis packs"),
     "es": "Con un pack de análisis", "en": "With an analysis pack", "ja": "分析パックでも"},
    {"politica": ("Reportar un bug", "Report a bug"),
     "es": "Cuando envías un reporte de bug", "en": "When you send a bug report", "ja": "設定から「バグを報告」で"},
    {"politica": ("Informe semanal («Tu semana»)", "Weekly report (“Your week”)"),
     "es": "El informe semanal solo se conecta", "en": "The weekly report only connects", "ja": "週間ふりかえりが通信するのは"},
)
# Conexiones que van dentro de un punto que ya cuenta otra cosa: el punto de la política donde están (español, inglés) y las frases que las
# cuentan en la política («politica_es», «politica_en») y en la página de seguridad («es», «en», «ja»).
DENTRO_DE_OTRO_PUNTO = {
    "lista de fichas de creator": {
        "punto": ("Sección Aprender", "Learn section"),
        "politica_es": ("la lista de guías y la de fichas de creator a un servidor de ManaLab",),
        "politica_en": ("the list of guides and the list of creator profiles",),
        "es": ("su lista de guías y la de fichas de creator",), "en": ("its list of guides and its list of creator profiles",),
        "ja": ("ガイドの一覧とCreatorプロフィールの一覧を問い合わせます",)},
    "fotos de las fichas de creator": {
        "punto": ("Sección Aprender", "Learn section"),
        "politica_es": ("las fotos de las fichas de creator desde ese servidor de ManaLab (<code>workers.dev</code>)",),
        "politica_en": ("the creator profile photos from that ManaLab server (<code>workers.dev</code>)",),
        "es": ("las fotos de las fichas de creator desde ese servidor de ManaLab (<code>workers.dev</code>)",),
        "en": ("the creator profile photos from that ManaLab server (<code>workers.dev</code>)",),
        "ja": ("Creatorプロフィールの写真は同じManaLabのサーバー（<code>workers.dev</code>）から",)},
    "plan de sideboard con IA": {
        "punto": ("Análisis con IA", "AI analysis"),
        "politica_es": ("Si pulsas «Pedir plan a la IA»", "tu plan guardado con sus notas"),
        "politica_en": ("If you press “Ask the AI for a plan”", "your saved plan with its notes"),
        "es": ("Cuando pulsas «Pedir plan a la IA»", "tu plan guardado con sus notas"),
        "en": ("When you press “Ask the AI for a plan”", "your saved plan with its notes"),
        "ja": ("「AIにプランを依頼」を押すと", "保存したプランとメモ")},
    "textos de cartas para la IA": {
        "punto": ("Nombres de cartas", "Card names"),
        "politica_es": ("la app pide a Scryfall el texto de las cartas",), "politica_en": ("the app asks Scryfall for the text of the cards",),
        "es": ("le pide también, por su nombre, el texto de las cartas",), "en": ("it also asks, by name, for the text of the cards",),
        "ja": ("まだ保存していないもののテキストもカード名で問い合わせます",)},
    "lectura diaria de la ficha de creator": {
        "punto": ("Ficha de creator", "Creator profile"),
        "politica_es": ("la app consulta tu ficha en nuestro servidor con tu código de miembro, como mucho una vez al día",),
        "politica_en": ("the app checks your profile on our server with your member code, at most once a day",),
        "es": ("la app consulta tu ficha en ese servidor con tu código de miembro, como mucho una vez al día",),
        "en": ("the app checks your profile on that server with your member code, at most once a day",),
        "ja": ("メンバーコードを使って最大1日1回、同じサーバーであなたのプロフィールを確認します",)},
}
# El plan de sideboard pide las cartas a Scryfall aunque esa consulta esté desactivada en Ajustes (app 3.2.1): se dice donde se habla del
# interruptor. Si la app lo corrige, se quita de aquí y de las páginas.
EXCEPCION_SCRYFALL = {"es": "el plan de sideboard con IA pide a Scryfall los textos de cartas que necesita aunque",
                      "en": "the AI sideboard plan asks Scryfall for the card texts it needs even if",
                      "ja": "AIのサイドボードプランは、オフにしていても必要なカードのテキストをScryfallに問い合わせます"}
APARTADO_3 = {"es": ('<section lang="es" id="es">', "<h2>3. Conexiones del programa</h2>"),
              "en": ('<section lang="en" id="en">', "<h2>3. Connections made by the program</h2>")}
SIN_INTERRUPTOR = {"en": "The anonymous usage notice has no switch", "es": "El aviso anónimo de uso no tiene interruptor",
                   "ja": "匿名の利用通知にはスイッチがなく"}
# (en la política, en la página de seguridad): el número aleatorio del aviso de uso se cuenta con las mismas palabras.
NUMERO_ALEATORIO = {"en": "new for every notice and not tied to you or your computer, which only keeps a resent notice from being counted twice",
                    "es": "distinto en cada aviso y sin relación contigo ni con tu equipo, que sirve solo para no contar dos veces un aviso reenviado"}


def seccion_conexiones(idioma: str) -> str:
    """El apartado «Todas las conexiones que hace» de la página de seguridad en `idioma`, sin el del marcador de OBS."""
    texto = leer(idioma)
    return texto[texto.index('id="conexiones"'):texto.index('id="marcador"')]


def apartado_3(idioma: str) -> str:
    """El apartado 3 de la política en `idioma`: la lista de conexiones y el párrafo de los interruptores."""
    marca, titulo = APARTADO_3[idioma]
    texto = leer_privacidad()
    inicio = texto.index(titulo, texto.index(marca))
    return texto[inicio:texto.index("<h2>4.", inicio)]


def puntos_de_la_politica(idioma: str) -> list[tuple[str, str]]:
    """(título en negrita, sin el punto ni los dos puntos finales; texto entero) de cada punto del apartado 3 de la política en `idioma`."""
    puntos = re.findall(r"<li\b[^>]*>(.*?)</li>", apartado_3(idioma), re.S)
    titulos = [re.match(r"\s*<strong>(.*?)</strong>", punto, re.S) for punto in puntos]
    return [(t.group(1).rstrip(":.") if t else punto[:60], punto) for t, punto in zip(titulos, puntos)]


def conexiones_de_la_politica(idioma: str) -> list[str]:
    """Los títulos de los puntos del apartado 3 de la política en `idioma`."""
    return [titulo for titulo, _punto in puntos_de_la_politica(idioma)]


def leer(idioma: str) -> str:
    return PAGINAS[idioma].read_text(encoding="utf-8")


def leer_privacidad() -> str:
    return PRIVACIDAD.read_text(encoding="utf-8")


class TestConexionesListadas(unittest.TestCase):
    def test_cada_host_de_la_app_sale_en_seguridad(self):
        for idioma in PAGINAS:
            seccion = leer(idioma)
            seccion = seccion[seccion.index('id="conexiones"'):seccion.index('id="comprobar"')]
            for host in HOSTS_DE_LA_APP:
                with self.subTest(idioma=idioma, host=host):
                    self.assertIn(host, seccion)

    def test_los_scripts_de_fuera_de_la_web_son_solo_los_listados(self):
        vistos = set()
        for ruta in RAIZ.rglob("*.html"):
            if {".git", "docs", "plantillas", "tools"} & set(ruta.relative_to(RAIZ).parts):
                continue
            for fuente in re.findall(r'<script[^>]*\ssrc="((?:https?:)?//[^"]+)"', ruta.read_text(encoding="utf-8")):
                vistos.add(urlparse(fuente if not fuente.startswith("//") else "https:" + fuente).hostname)
        self.assertEqual(vistos, HOSTS_DE_SCRIPTS_DE_LA_WEB)

    def test_el_host_de_mdn_se_nombra_en_privacidad_y_en_seguridad_en_los_dos_idiomas(self):
        self.assertGreaterEqual(leer_privacidad().count("mdn.metafy.gg"), 2)   # una vez por idioma como mínimo; el texto de los anuncios de la web lo escribe Eusebio
        for idioma in PAGINAS:
            self.assertIn("mdn.metafy.gg", leer(idioma))

    def test_las_cifras_de_los_destacados_se_listan_en_seguridad_y_privacidad(self):
        """ML-333: la app y la web envían a workers.dev las cifras de los creadores destacados; lo dicen seguridad (es/en) y privacidad (es/en)."""
        frases = {"en": "send a ManaLab server (<code>workers.dev</code>), at most once an hour, the figures of the featured creators",
                  "es": "a un servidor de ManaLab (<code>workers.dev</code>), como mucho una vez por hora, las cifras de los creadores destacados"}
        for idioma, frase in frases.items():
            seccion = leer(idioma)
            seccion = seccion[seccion.index('id="conexiones"'):seccion.index('id="comprobar"')]
            with self.subTest(idioma=idioma):
                self.assertIn(frase, seccion)
        privacidad = leer_privacidad()
        self.assertIn("<strong>Cifras de los creadores destacados:</strong>", privacidad)
        self.assertIn("<strong>Featured creator figures:</strong>", privacidad)
        self.assertIn("el servidor no guarda tu IP", privacidad)
        self.assertIn("the server does not store your IP", privacidad)

    def test_cada_conexion_de_la_politica_esta_en_la_lista(self):
        for posicion, idioma in enumerate(APARTADO_3):
            with self.subTest(idioma=idioma):
                self.assertEqual(sorted(conexiones_de_la_politica(idioma)), sorted(c["politica"][posicion] for c in CONEXIONES),
                                 "si la política cuenta una conexión nueva, añádela a CONEXIONES y a la página de seguridad en, es y ja")

    def test_cada_conexion_de_la_politica_sale_en_seguridad(self):
        for idioma in PAGINAS:
            seccion = seccion_conexiones(idioma)
            for conexion in CONEXIONES:
                with self.subTest(idioma=idioma, conexion=conexion["politica"][0]):
                    self.assertEqual(seccion.count(conexion[idioma]), 1)

    def test_las_conexiones_dentro_de_otro_punto_salen_en_la_politica(self):
        for posicion, idioma in enumerate(APARTADO_3):
            puntos = dict(puntos_de_la_politica(idioma))
            for nombre, conexion in DENTRO_DE_OTRO_PUNTO.items():
                for frase in conexion[f"politica_{idioma}"]:
                    with self.subTest(idioma=idioma, conexion=nombre, frase=frase):
                        self.assertIn(frase, puntos[conexion["punto"][posicion]])

    def test_las_conexiones_dentro_de_otro_punto_salen_en_seguridad(self):
        for idioma in PAGINAS:
            seccion = seccion_conexiones(idioma)
            for nombre, conexion in DENTRO_DE_OTRO_PUNTO.items():
                for frase in conexion[idioma]:
                    with self.subTest(idioma=idioma, conexion=nombre, frase=frase):
                        self.assertEqual(seccion.count(frase), 1)

    def test_la_excepcion_del_interruptor_de_scryfall_se_dice(self):
        for idioma in PAGINAS:
            with self.subTest(idioma=idioma):
                self.assertIn(EXCEPCION_SCRYFALL[idioma], seccion_conexiones(idioma))
                if idioma in APARTADO_3:
                    self.assertIn(EXCEPCION_SCRYFALL[idioma], apartado_3(idioma))

    def test_el_aviso_de_uso_no_tiene_interruptor_y_lo_dice(self):
        for idioma, frase in SIN_INTERRUPTOR.items():
            with self.subTest(idioma=idioma):
                self.assertIn(frase, seccion_conexiones(idioma))

    def test_el_numero_aleatorio_del_aviso_se_cuenta_como_en_la_politica(self):
        for idioma, frase in NUMERO_ALEATORIO.items():
            with self.subTest(idioma=idioma):
                self.assertIn(frase, leer_privacidad())
                self.assertIn(frase, seccion_conexiones(idioma))
        self.assertIn("番号は通知ごとに異なり", seccion_conexiones("ja"))

    def test_no_se_conecta_a_los_servidores_de_ninguno_de_los_dos_juegos(self):
        """Magic Online lo lleva Daybreak, no Wizards: la página habla de los servidores de los dos juegos."""
        frases = {"en": ("connect to their servers", "Wizards' servers"), "es": ("no se conecta a sus servidores", "servidores de Wizards"),
                  "ja": ("ゲームのサーバーにも接続しません", "Wizardsのサーバー")}
        for idioma, (buena, vieja) in frases.items():
            with self.subTest(idioma=idioma):
                self.assertIn(buena, leer(idioma))
                self.assertNotIn(vieja, leer(idioma))

    def test_no_hay_inicio_de_sesion_con_metafy(self):
        for idioma in PAGINAS:
            seccion = leer(idioma).lower()
            with self.subTest(idioma=idioma):
                self.assertNotIn("iniciar sesión con metafy", seccion)
                self.assertNotIn("sign in with metafy", seccion)
                self.assertNotIn("log in with metafy", seccion)


if __name__ == "__main__":
    unittest.main()
