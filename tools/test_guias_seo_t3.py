#!/usr/bin/env python3
"""SEO T3 fase A: las tres guías nuevas (/mtg-arena-match-history/, /ja/mtg-arena-match-history/, /mtgo-match-history/), /ja/safety/ y
los arreglos que las acompañan: textos del encargo, metadatos, hreflang recíproco (también en el sitemap), JSON-LD, textos vetados, enlaces
desde el pie y las portadas, párrafo de entrada de Learn y fuera la ruta cortada de las capturas. Sin red.

Uso:  python3 -m pytest -q tools/test_guias_seo_t3.py
"""
import html as _html
import json
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
from test_pagina_player_log import Lector, normal  # noqa: E402
import textos_vetados  # noqa: E402

SITIO = "https://manalab.es"
FECHA = "2026-12-01"   # FECHA_GUIAS_T3 de construir_web.py
G1, G1_JA, G2, SAFE_JA = "mtg-arena-match-history", "ja/mtg-arena-match-history", "mtgo-match-history", "ja/safety"
NUEVAS = (G1, G1_JA, G2, SAFE_JA)
IDIOMA = {G1: "en", G1_JA: "ja", G2: "en", SAFE_JA: "ja"}
URL = {r: f"{SITIO}/{r}/" for r in NUEVAS}

# Textos del encargo (sección 3 y 6 de claude/seo_guias_2026-12-01.md), tal cual
DATOS = {
    G1: dict(
        titulo="MTG Arena Match History: How to See Your Past Games",
        desc=("MTG Arena has no match history screen. See what the game keeps, why the log only holds two sessions, "
              "and how to save every match and your win rate."),
        h1="How to see your match history and win rate in MTG Arena",
        sub=("MTG Arena doesn't have a match history. There is no screen with your past matches, and no win rate by deck or by matchup. "
             "To have one, something has to record your matches as you play them: a tracker that reads Arena's log, or a spreadsheet you fill in by hand. "
             "Matches you played before that can't be recovered, except the last two sessions."),
        preguntas={
            "Can I see my old matches from before I installed a tracker?":
                "Only the last two sessions, if Detailed Logs was already on: some trackers, ManaLab included, can import Player.log and Player-prev.log. "
                "Anything older isn't on your PC any more.",
            "Does Wizards show my history somewhere else?": "Not to players. There is no history on the account website either.",
            "Does a tracker get me banned?": "Trackers that only read the log don't change the game. Wizards added the Detailed Logs option precisely so third-party tools can read it.",
            "Does it work on mobile?": "No. The log only exists on the computer version of Arena.",
        },
        actualizado="Updated 1 December 2026 · ManaLab",
        siguiente="Let ManaLab keep your history"),
    G1_JA: dict(
        titulo="MTGアリーナの戦績・勝率の見方｜対戦履歴を残す方法",
        desc="MTGアリーナには対戦履歴も勝率の画面もありません。ゲームで見られること、ログで後から確認できない理由、これから戦績を残す方法をまとめました。",
        h1="MTGアリーナで戦績と勝率を確認する方法",
        sub=("MTGアリーナには対戦履歴がありません。過去の対戦一覧も、デッキ別・マッチアップ別の勝率も表示されません。戦績を見たいなら、プレイしながら対戦を記録する必要があります。"
             "アリーナのログを読むトラッカーを使うか、表計算ソフトに手で記録するかです。記録を始める前の対戦は、直近2回のセッション分を除いて取り戻せません。"),
        preguntas={
            "トラッカーを入れる前の対戦は見られますか？":
                "詳細ログがすでにオンだった場合、直近2回のセッション分だけは見られます。ManaLab など一部のトラッカーは Player.log と Player-prev.log を取り込めます。それより前の対戦は、もうPCに残っていません。",
            "Wizardsのサイトで戦績を見られますか？": "プレイヤー向けには公開されていません。",
            "トラッカーを使うとアカウント停止になりますか？": "ログを読むだけのトラッカーはゲームを変更しません。「詳細ログ（プラグインサポート）」は、外部ツールがログを読むための設定です。",
            "スマホでも使えますか？": "いいえ。ログがあるのはPC版のアリーナだけです。",
        },
        actualizado="更新日 2026年12月1日 · ManaLab",
        siguiente="ManaLabで戦績を残す"),
    G2: dict(
        titulo="Magic Online Match History: Where MTGO Saves Your Games",
        desc=("Magic Online keeps a log and a file for every game on your PC, but no screen with your win rate by matchup. "
              "Where the files are and how to turn them into stats."),
        h1="Where Magic Online saves your games, and how to get your stats from them",
        sub=("Magic Online keeps more than Arena: it writes a log while you play, a file for each game and its own match history file, all on your PC, "
             "with nothing to turn on. What it doesn't give you is a screen with your win rate by deck, by matchup or by play and draw. "
             "For that you need a tool that reads those files, or a spreadsheet."),
        preguntas={
            "Do I need to turn anything on, like in Arena?": "No. Magic Online writes its log with nothing to set up.",
            "How far back does it go?": "As far as the files on your PC. Reinstalling Magic Online or cleaning AppData can delete them, so back up the folder if you care about old games.",
            "Can a tool read my sideboarded list?":
                ("Yes, in Constructed. When a game starts, before you see your hand, the log shows which cards are in your sideboard, and the rest is your "
                 "main deck. ManaLab reads it there and, if part of the log is missing, says so instead of making up a list. In Draft and Sealed it asks "
                 "you, because the log may not show the basic lands you swap between games."),
        },
        actualizado="Updated 1 December 2026 · ManaLab",
        siguiente="Let ManaLab read them for you"),
}
# Frases que van tal cual en cada guía (además de las de DATOS)
FRASES = {
    G1: ("Arena doesn't show who you played, what they were playing, whether you were on the play or the draw, or how often a deck wins.",
         "It only keeps two sessions. Every time you start Arena, the old log is renamed Player-prev.log and the one before is deleted.",
         "A 52% deck can be 70% against one deck and 30% against another.", "At least 20 matches before reading anything into a matchup, and 50 before acting on it. How many matches you need →",
         "The best known are Untapped.gg, 17Lands (focused on Limited), Arena Tutor, MTGA Assistant and ManaLab.",
         "ManaLab saves every match you play in MTG Arena and Magic Online on your PC and shows your win rate by deck, by opponent and by play or draw, "
         "your opening hands and mulligans, and a turn-by-turn replay of each game.", "The app is free. Only the AI analysis is paid."),
    G1_JA: ("見られるのはここまでです。誰と対戦したか、相手が何を使っていたか、先攻か後攻か、どのデッキがどれくらい勝っているかは表示されません。",
            "つまり、ログは戦績の材料にはなりますが、戦績そのものではありません。", "マッチアップの傾向を見るのは20対戦以上から。判断材料にするなら50対戦以上です。必要な試合数の目安 →",
            "ManaLabはMTGアリーナとMagic Onlineの全対戦をPCに保存し、デッキ別・相手別・先攻後攻別の勝率、初手とマリガン、ターンごとのリプレイを表示します。",
            "アプリは無料。有料なのは、追加のAI分析と応援メンバーシップ（どちらも任意）だけです。"),
    G2: ("Magic Online installs into a folder with a generated name inside C:\\Users\\<your user>\\AppData\\Local\\Apps\\2.0\\. The quickest way:",
         "Open File Explorer and paste %localappdata%\\Apps\\2.0 in the address bar.", "AppData is hidden, which is why browsing for it by hand fails.",
         "Options in 2026 include ManaLab, MTGO-Tracker (an open-source analytics tool that imports the logs) and Extra Turn.",
         "Leagues are five matches, so it's easy to fill in after each one.",
         "ManaLab reads Magic Online's files while you play and keeps your opening hands, mulligans, play or draw, the opponent's deck and your sideboard changes, "
         "with a replay of every game.", "The app is free. Only the AI analysis is paid."),
}
TITULOS_H2 = {
    G1: ["What you can see in the game", "Why the log won't give you your history", "Three ways to keep a history from now on",
         "Once you have a history, what's worth checking"],
    G2: ["What Magic Online saves", "Where to find them", "Turning the files into stats", "What's worth checking in Magic Online"],
}
ENLACES_DE_PIE = {  # idioma de la página -> (enlace, texto) del grupo «Guides» / «Guías» / «ガイド»
    "en": [("/mtg-arena-match-history/", "MTG Arena match history"), ("/mtg-arena-draft-tracker/", "MTG Arena draft tracker"), ("/mtgo-match-history/", "Magic Online match history"),
           ("/mtg-arena-play-draw-win-rate/", "Play and draw win rate"), ("/mtg-win-rate-sample-size/", "How many matches you need"),
           ("/player-log/", "Player.log guide"), ("/detailed-logs/", "How to enable detailed logs"), ("/overlay/", "Overlay and deck tracker"), ("/obs/", "Scoreboard for OBS")],
    "es": [("/es/player-log/", "Guía del Player.log"), ("/es/registro-detallado/", "Cómo activar el registro detallado"), ("/es/obs/", "Marcador para OBS")],
    "ja": [("/ja/mtg-arena-match-history/", "MTGアリーナの戦績の見方"), ("/ja/mtg-arena-draft-tracker/", "MTGアリーナのドラフト記録"),
           ("/ja/mtg-arena-play-draw-win-rate/", "先攻・後攻別の勝率"), ("/ja/mtg-win-rate-sample-size/", "必要な試合数の目安"), ("/ja/obs/", "OBS用スコアボード")],
}
ETIQUETA_DE_GRUPO = {"en": "Guides:", "es": "Guías:", "ja": "ガイド："}

def _archivo_de_url(url: str) -> Path:
    """El archivo de una URL del sitio: «/guia/guia_manalab_ja.html» es un archivo; «/ja/safety/», una carpeta con su index.html."""
    ruta = url.strip("/")
    return RAIZ / ruta if ruta.endswith(".html") else RAIZ / ruta / "index.html"

PIE_POR_IDIOMA = {"en": ("index.html", "safety/index.html", "player-log/index.html", "learn/index.html"),
                  "es": ("es/index.html", "es/seguridad/index.html", "es/aprender/index.html"),
                  "ja": ("ja/index.html", "ja/learn/index.html", "ja/safety/index.html", "ja/blog/learn-mtg-arena-guides/index.html")}
EVENTO = {G1: "descarga-mtg-arena-match-history-en", G1_JA: "descarga-mtg-arena-match-history-ja", G2: "descarga-mtgo-match-history-en"}
# Nombres de la app en japonés: salen de idiomas/ja.json (rama integracion/ML-449-3.1 de ManaLab-source), no del texto del encargo
NOMBRES_DE_LA_APP_JA = ("「瞬間を撮る」", "「今すぐアップデート」", "「学ぶ」", "「バグを報告」", "マイテーブルの最後で")
NO_SALEN_EN_JA_SAFETY = ("場面を保存", "今すぐ更新", "データとManaLabについて", "ダッシュボード")
PALABRAS_VETADAS = ("no ads", "ad-free", "sin anuncios", "広告なし", "supported by Metafy", "Ko-fi", "Patreon", "no tracking")


def compacto(texto: str) -> str:
    """Texto sin espacios ni saltos ni entidades (el texto visible parte las líneas en las etiquetas en línea)."""
    return re.sub(r"\s+", "", _html.unescape(texto))


def leer(ruta: str) -> str:
    return (RAIZ / ruta / "index.html").read_text(encoding="utf-8")


def alternates(html: str) -> dict[str, str]:
    """hreflang -> URL de los ``<link rel="alternate" hreflang>`` del <head>."""
    cabeza = html.split("</head>", 1)[0]
    return {m.group(2): m.group(1) for m in re.finditer(r'<link href="([^"]+)" hreflang="([^"]+)" rel="alternate"/>', cabeza)}


def canonica(html: str) -> str:
    return re.search(r'<link href="([^"]+)" rel="canonical"/>', html).group(1)


def sitemap() -> dict[str, dict]:
    """URL -> {lastmod, alternates} del sitemap (se parsea como XML: si no es válido, falla aquí)."""
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}
    raiz = ET.fromstring((RAIZ / "sitemap.xml").read_bytes())
    salida = {}
    for u in raiz.findall("s:url", ns):
        loc = u.find("s:loc", ns).text.strip()
        salida[loc] = {"lastmod": (u.find("s:lastmod", ns).text or "").strip(),
                       "alternates": {a.get("hreflang"): a.get("href") for a in u.findall("x:link", ns)}}
    return salida


def json_ld(html: str) -> list[dict]:
    """Todos los nodos de todos los <script type="application/ld+json"> (cada uno debe ser JSON válido)."""
    nodos = []
    for cuerpo in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        dato = json.loads(cuerpo)
        nodos += dato["@graph"] if "@graph" in dato else [dato]
    return nodos


class TestGuiasNuevas(unittest.TestCase):
    def test_estructura_basica_de_cada_pagina(self):
        for ruta in NUEVAS:
            html = leer(ruta)
            with self.subTest(ruta=ruta):
                self.assertIn(f'<html lang="{IDIOMA[ruta]}">', html)
                self.assertEqual(canonica(html), URL[ruta])
                self.assertNotRegex(html, r'(?i)noindex')
                self.assertEqual(len(re.findall(r"<h1[ >]", html)), 1, "una sola h1")
                self.assertEqual(len(re.findall(r"<main[ >]", html)), 1)
                self.assertEqual(alternates(html)[IDIOMA[ruta]], URL[ruta], "se lista a sí misma en su idioma")

    def test_titulo_descripcion_h1_y_primer_parrafo_tal_cual(self):
        for ruta in (G1, G1_JA, G2):
            d, p = DATOS[ruta], Lector(leer(ruta))
            with self.subTest(ruta=ruta):
                self.assertEqual(p.titulo, d["titulo"])
                self.assertEqual(p.meta["description"], d["desc"])
                self.assertEqual(normal(p.h1), d["h1"])
                self.assertEqual(normal(p.sub), d["sub"])
                for clave in ("og:title", "og:description", "og:url", "og:image"):
                    self.assertTrue(p.meta.get(clave), clave)
                self.assertEqual(p.meta["og:title"], d["titulo"])
                self.assertEqual(p.meta["og:description"], d["desc"])
                self.assertEqual(p.meta["og:url"], URL[ruta])
                self.assertEqual(p.meta["og:locale"], "ja_JP" if IDIOMA[ruta] == "ja" else "en_US")
                self.assertEqual(p.meta["twitter:title"], d["titulo"])

    def test_preguntas_y_respuestas_tal_cual(self):
        for ruta in (G1, G1_JA, G2):
            with self.subTest(ruta=ruta):
                respuestas = {q: normal(a) for q, a in Lector(leer(ruta)).respuestas.items()}
                self.assertEqual(respuestas, DATOS[ruta]["preguntas"])

    def test_frases_del_encargo_y_titulos_de_seccion(self):
        for ruta, frases in FRASES.items():
            texto = compacto(" ".join(Lector(leer(ruta)).texto_main))
            for frase in frases:
                with self.subTest(ruta=ruta, frase=frase[:50]):
                    self.assertIn(compacto(frase), texto)
        for ruta, titulos in TITULOS_H2.items():
            h2 = [_html.unescape(normal(t)) for t in re.findall(r"<h2>(.*?)</h2>", leer(ruta))]
            for titulo in titulos:
                with self.subTest(ruta=ruta, h2=titulo):
                    self.assertIn(titulo, h2)

    def test_actualizado_y_siguiente_paso(self):
        for ruta in (G1, G1_JA, G2):
            html = leer(ruta)
            with self.subTest(ruta=ruta):
                self.assertIn(f'<p class="actualizado">{DATOS[ruta]["actualizado"]}</p>', html)
                self.assertIn(f"<h2>{DATOS[ruta]['siguiente']}</h2>", html)
                self.assertIn('id="siguiente"', html)

    def test_g2_enlaza_a_magic_online_y_las_guias_entre_si(self):
        self.assertIn('<a class="enlace-man" href="/magic-online/">More on Magic Online →</a>', leer(G2))
        self.assertIn('href="/mtgo-match-history/"', leer(G1))
        self.assertIn('href="/mtg-arena-match-history/"', leer(G2))
        self.assertIn('href="/player-log/"', leer(G1))

    def test_el_boton_de_descarga_lleva_su_evento(self):
        for ruta, evento in EVENTO.items():
            html = leer(ruta)
            with self.subTest(ruta=ruta):
                self.assertIn(f'data-goatcounter-click="{evento}" data-goatcounter-title="{evento}"', html)
                self.assertIn(f'data-titulo="{evento.replace("descarga-", "compartir-movil-", 1)}"', html)
                self.assertIn('data-titulo="' + evento.replace("descarga-", "descarga-movil-", 1) + '"', html)

    def test_sin_textos_vetados(self):
        vetadas = list(textos_vetados.FRASES_VETADAS) + [f for f in PALABRAS_VETADAS]
        for ruta in NUEVAS:
            texto = leer(ruta).lower()
            for frase in vetadas:
                with self.subTest(ruta=ruta, frase=frase):
                    self.assertNotRegex(texto, r"(?<![\w])%s(?![\w])" % re.escape(frase.lower()))


class TestHreflangYSitemap(unittest.TestCase):
    GRUPOS = {
        "historial_arena": {"pt-BR": f"{SITIO}/pt/{G1}/", "es": f"{SITIO}/es/{G1}/", "en": f"{SITIO}/{G1}/", "ja": f"{SITIO}/{G1_JA}/", "x-default": f"{SITIO}/{G1}/"},
        "mtgo": {"en": f"{SITIO}/{G2}/", "x-default": f"{SITIO}/{G2}/"},
        "seguridad": {"en": f"{SITIO}/safety/", "es": f"{SITIO}/es/seguridad/", "ja": f"{SITIO}/ja/safety/", "x-default": f"{SITIO}/safety/"},
    }

    def paginas_del_grupo(self, grupo: dict) -> list[str]:
        return [u[len(SITIO) + 1:-1] for h, u in grupo.items() if h != "x-default"]

    def test_hreflang_reciproco_y_con_x_default_en_el_head(self):
        for nombre, grupo in self.GRUPOS.items():
            for ruta in self.paginas_del_grupo(grupo):
                with self.subTest(grupo=nombre, pagina=ruta):
                    self.assertEqual(alternates(leer(ruta)), grupo)

    def test_el_sitemap_repite_el_mismo_bloque_con_lastmod(self):
        mapa = sitemap()
        for nombre, grupo in self.GRUPOS.items():
            for ruta in self.paginas_del_grupo(grupo):
                url = f"{SITIO}/{ruta}/"
                with self.subTest(grupo=nombre, pagina=ruta):
                    self.assertIn(url, mapa)
                    self.assertEqual(mapa[url]["alternates"], grupo)
                    self.assertRegex(mapa[url]["lastmod"], r"^\d{4}-\d{2}-\d{2}$")

    def test_todo_el_sitemap_coincide_con_el_head_de_cada_pagina(self):
        """Para toda URL del sitemap con alternates: son exactamente los del <head> de su página (y recíprocos)."""
        for url, datos in sitemap().items():
            if not datos["alternates"]:
                continue
            ruta = url[len(SITIO) + 1:]
            archivo = RAIZ / ruta / "index.html" if ruta.endswith("/") or not ruta else RAIZ / ruta
            cabeza = alternates(archivo.read_text(encoding="utf-8"))
            if not cabeza:   # las guías de uso (guia/*.html) declaran sus alternativas solo en el sitemap
                continue
            with self.subTest(url=url):
                self.assertEqual({k: v for k, v in cabeza.items()}, datos["alternates"])
                for hreflang, destino in datos["alternates"].items():
                    self.assertIn(destino, sitemap(), f"{destino} (hreflang {hreflang}) debe estar en el sitemap")
                    if hreflang != "x-default":
                        self.assertEqual(sitemap()[destino]["alternates"].get(hreflang), destino, "cada alternativa se lista a sí misma")
                    self.assertIn(url, sitemap()[destino]["alternates"].values(), "recíproco")

    def test_el_sitemap_no_repite_urls(self):
        locs = re.findall(r"<loc>([^<]+)</loc>", (RAIZ / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertEqual(len(locs), len(set(locs)))


class TestDatosEstructurados(unittest.TestCase):
    def test_json_ld_valido_con_migas_y_solo_las_preguntas_de_la_pagina(self):
        for ruta in (G1, G1_JA, G2):
            nodos = json_ld(leer(ruta))
            tipos = [n["@type"] for n in nodos]
            with self.subTest(ruta=ruta):
                self.assertEqual(sorted(tipos), ["Article", "BreadcrumbList", "FAQPage", "Organization"])
                faq = next(n for n in nodos if n["@type"] == "FAQPage")
                visibles = {q: normal(a) for q, a in Lector(leer(ruta)).respuestas.items()}
                en_json = {p["name"]: p["acceptedAnswer"]["text"] for p in faq["mainEntity"]}
                self.assertEqual(en_json, visibles, "el JSON-LD dice exactamente lo que la página enseña")
                migas = next(n for n in nodos if n["@type"] == "BreadcrumbList")["itemListElement"]
                self.assertEqual([m["position"] for m in migas], [1, 2])
                self.assertEqual(migas[-1]["item"], URL[ruta])
                articulo = next(n for n in nodos if n["@type"] == "Article")
                self.assertEqual((articulo["datePublished"], articulo["dateModified"]), (FECHA, FECHA))
                self.assertEqual(articulo["inLanguage"], IDIOMA[ruta])
                self.assertEqual(articulo["headline"], DATOS[ruta]["h1"])

    def test_json_ld_de_ja_safety(self):
        nodos = json_ld(leer(SAFE_JA))
        self.assertEqual({n["@type"] for n in nodos}, {"WebPage", "BreadcrumbList"})
        pagina = next(n for n in nodos if n["@type"] == "WebPage")
        self.assertEqual((pagina["url"], pagina["inLanguage"]), (URL[SAFE_JA], "ja"))


class _Bloques(HTMLParser):
    def __init__(self, texto: str):
        super().__init__(convert_charrefs=True)
        self.codigos, self.items_conexiones, self.ids, self._en_conexiones, self._en_li, self._en_code = [], [], [], False, False, False
        self._li_actual = ""
        self.feed(texto)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "section" and a.get("class") == "tarjeta":
            self.ids.append(a["id"])
            self._en_conexiones = a["id"] == "conexiones"
        if tag == "ol" and self._en_conexiones:
            self._en_li = True
        if tag == "li" and self._en_li:
            self._li_actual = ""
        if tag == "code" and self._en_conexiones:
            self._en_code = True

    def handle_endtag(self, tag):
        if tag == "li" and self._en_li:
            self.items_conexiones.append(self._li_actual)
        if tag == "ol":
            self._en_li = False
        if tag == "code":
            self._en_code = False

    def handle_data(self, data):
        if self._en_li:
            self._li_actual += data
        if self._en_code and self._en_conexiones:
            self.codigos.append(data.strip())


class TestJaSafety(unittest.TestCase):
    def test_misma_estructura_y_las_mismas_conexiones_que_safety(self):
        en, ja = _Bloques(leer("safety")), _Bloques(leer(SAFE_JA))
        self.assertEqual(ja.ids, en.ids, "las mismas seis tarjetas")
        self.assertEqual(len(ja.items_conexiones), len(en.items_conexiones), "ni una conexión de más ni de menos")
        self.assertEqual(len(en.items_conexiones), 11)
        self.assertEqual(sorted(set(ja.codigos)), sorted(set(en.codigos)), "los mismos servidores y archivos en las conexiones")
        for n, (a, b) in enumerate(zip(en.items_conexiones, ja.items_conexiones), 1):
            hosts_en = set(re.findall(r"[\w.-]+\.(?:com|gg|dev|es|io)(?:/[\w./-]*)?", a))
            hosts_ja = set(re.findall(r"[\w.-]+\.(?:com|gg|dev|es|io)(?:/[\w./-]*)?", b))
            self.assertEqual(hosts_ja, hosts_en, f"conexión {n}")

    def test_enlaces_de_la_pagina_como_en_ingles(self):
        en, ja = leer("safety"), leer(SAFE_JA)
        self.assertEqual(ja.count('href="https://github.com/EusebioG96/ManaLab/releases/latest"'), en.count('href="https://github.com/EusebioG96/ManaLab/releases/latest"'))
        self.assertIn(r"Get-FileHash .\ManaLab*.zip -Algorithm SHA256", ja)
        self.assertIn('<p class="firma">— ManaLab</p>', ja)
        self.assertIn("mdn.metafy.gg", ja)
        self.assertEqual(ja.count("workers.dev"), en.count("workers.dev"))

    def test_frases_decididas_por_eusebio(self):
        ja = compacto(" ".join(Lector(leer(SAFE_JA)).texto_main))
        self.assertIn(compacto("証明書の取得を最優先にしていて、Metafyでのご支援はそのために使っています。"), ja)
        self.assertIn(compacto("メールでどうぞ：manalab.app@gmail.com。日本語でも大丈夫です。私が自分で返信します。たいてい数日以内です。"), ja)
        self.assertIn('href="mailto:manalab.app@gmail.com">manalab.app@gmail.com</a>。日本語でも大丈夫です。', leer(SAFE_JA))
        self.assertIn(compacto("署名付きのバージョンを待ちたい場合も、まったく問題ありません。"), ja)
        self.assertIn(compacto("現時点でコードは非公開です。変わる場合は、このページでお知らせします。"), ja)

    def test_nombres_de_botones_y_menus_son_los_de_la_app(self):
        texto = compacto(" ".join(Lector(leer(SAFE_JA)).texto_main))
        for nombre in NOMBRES_DE_LA_APP_JA:
            with self.subTest(nombre=nombre):
                self.assertIn(compacto(nombre), texto)
        cuerpo = leer(SAFE_JA).split("<main", 1)[1].split("</main>", 1)[0]
        for mal in NO_SALEN_EN_JA_SAFETY:
            with self.subTest(mal=mal):
                self.assertNotIn(mal, cuerpo)
        self.assertEqual(cuerpo.count("（英語）"), 1, "solo la política de privacidad, que sigue en inglés")

    def test_las_portadas_y_la_guia_apuntan_a_la_pagina_japonesa(self):
        for ruta in ("ja/index.html", "ja/learn/index.html", "ja/blog/learn-mtg-arena-guides/index.html"):
            html = (RAIZ / ruta).read_text(encoding="utf-8")
            with self.subTest(ruta=ruta):
                self.assertNotIn('href="/safety/"', html)
                self.assertIn('href="/ja/safety/"', html)
        ja_index = (RAIZ / "ja/index.html").read_text(encoding="utf-8")
        self.assertNotRegex(ja_index, r'href="/ja/safety/">[^<]*（英語）')
        self.assertIn('<a href="/ja/safety/">安全性</a>', ja_index[ja_index.index("<footer>"):])
        guia = (RAIZ / "guia/guia_manalab_ja.html").read_text(encoding="utf-8")
        self.assertNotIn('href="/safety/"', guia)   # la guía japonesa no enlazaba /safety/: nada que cambiar

    def test_las_otras_dos_safety_enlazan_su_version_japonesa_en_el_selector_de_idioma(self):
        for ruta in ("safety", "es/seguridad"):
            self.assertEqual(leer(ruta).count('<a class="idioma" href="/ja/safety/" hreflang="ja" lang="ja" title="日本語で見る">日本語</a>'), 2, ruta)


class TestEnlacesInternosNuevos(unittest.TestCase):
    def test_grupo_de_guias_en_el_pie(self):
        for idioma, paginas in PIE_POR_IDIOMA.items():
            esperado = ENLACES_DE_PIE[idioma]
            for ruta in paginas:
                html = (RAIZ / ruta).read_text(encoding="utf-8")
                pie = html[html.index("<footer>"):]
                with self.subTest(ruta=ruta):
                    grupo = re.search(r'<nav class="fila guias" aria-label="[^"]+"><b>%s</b>(.*?)</nav>' % re.escape(ETIQUETA_DE_GRUPO[idioma]), pie)
                    self.assertIsNotNone(grupo, "grupo de guías en el pie")
                    self.assertEqual(re.findall(r'<a href="([^"]+)">([^<]+)</a>', grupo.group(1)), esperado)

    def test_la_guia_japonesa_enlaza_a_la_seguridad_en_japones(self):
        """Canal 2026-12-03_1040: «はじめに» enlaza a /ja/safety/ con el texto de la portada /ja/, sin «（英語）»."""
        inicio = re.search(r'<section id="inicio">(.*?)</section>', (RAIZ / "guia/guia_manalab_ja.html").read_text(encoding="utf-8"), re.S)
        self.assertIsNotNone(inicio)
        self.assertIn('<a href="/ja/safety/">安全ですか？ご自身で確認できます→</a>', inicio.group(1))
        self.assertNotIn("英語", inicio.group(1))

    def test_cada_pagina_nueva_esta_enlazada_desde_dos_paginas_indexadas_y_desde_el_pie(self):
        from test_enlaces_internos import entrantes
        con_enlace = entrantes()
        indexadas = {u[len(SITIO):] for u in sitemap()}
        for ruta in NUEVAS:
            url = f"/{ruta}/"
            with self.subTest(ruta=ruta):
                origenes = con_enlace.get(url, set()) & indexadas
                self.assertGreaterEqual(len(origenes), 2, f"{url} solo la enlazan {sorted(origenes)}")
                pie = [o for o in origenes if url in _pie_de(_archivo_de_url(o).read_text(encoding="utf-8"))]
                self.assertTrue(pie, "enlazada desde el pie")

    def test_enlaces_de_portadas_y_guias(self):
        esperado = {
            "index.html": ("/mtg-arena-match-history/", "/player-log/"), "es/index.html": ("/es/player-log/",), "ja/index.html": ("/ja/mtg-arena-match-history/",),
            "player-log/index.html": ("/mtg-arena-match-history/",), "detailed-logs/index.html": ("/mtg-arena-match-history/",),
            "magic-online/index.html": ("/mtgo-match-history/",), "learn/index.html": ("/blog/learn-mtg-arena-guides/",),
            "es/aprender/index.html": ("/es/blog/learn-mtg-arena-guides/",), "ja/learn/index.html": ("/ja/blog/learn-mtg-arena-guides/",),
        }
        for ruta, destinos in esperado.items():
            html = (RAIZ / ruta).read_text(encoding="utf-8")
            cuerpo = html[html.index("<main"):html.index("</main>")]
            for destino in destinos:
                with self.subTest(ruta=ruta, destino=destino):
                    self.assertIn(f'href="{destino}"', cuerpo, "enlace en el cuerpo, no solo en el pie")


def _pie_de(html: str) -> str:
    return html[html.index("<footer>"):]


class TestLearnYRutaDeCapturas(unittest.TestCase):
    ENTRADA = {
        "es/aprender": "Guías de Magic escritas por los creadores destacados de ManaLab en Metafy, para MTG Arena y Magic Online: mazos de Estándar y Pioneer, "
                       "Limitado, mulligans y banquillo. Cada una se abre en Metafy. Si quieres ver primero en qué fallas, ManaLab guarda "
                       "tus partidas y te enseña tus porcentajes por enfrentamiento; luego eliges qué guía leer.",
        "learn": "Magic guides written by ManaLab's featured creators on Metafy, for MTG Arena and Magic Online: Standard and Pioneer decks, Limited, mulligans and "
                 "sideboarding. Each one opens on Metafy. If you'd rather see first where you're going wrong, ManaLab saves your games "
                 "and shows your win rates by matchup; then you choose which guide to read.",
        "pt/aprender": "Guias de Magic escritos pelos criadores em destaque do ManaLab na Metafy, para MTG Arena e Magic Online: decks de Standard e Pioneer, Limited, "
                       "mulligans e sideboard. Cada um abre na Metafy. Se você prefere ver primeiro onde está errando, o ManaLab salva "
                       "suas partidas e mostra suas porcentagens por confronto; depois você escolhe qual guia ler.",
        "ja/learn": "ManaLabの注目クリエイターがMetafyで公開しているマジックのガイドです。MTGアリーナとMagic Onlineに対応し、スタンダードとパイオニアのデッキ、リミテッド、"
                    "マリガン、サイドボードを扱っています。各ガイドはMetafyで開きます。まず自分がどこで負けているかを知りたいなら、ManaLabが対戦を保存し、"
                    "マッチアップ別の勝率を表示します。そのうえで、読むガイドを選べます。",
    }

    def test_parrafo_de_entrada_encima_de_las_tarjetas(self):
        for ruta, texto in self.ENTRADA.items():
            html = leer(ruta)
            cabecera = re.search(r'<section class="ap-cab">(.*?)</section>', html, re.S).group(1)
            with self.subTest(ruta=ruta):
                self.assertEqual(_html.unescape(normal(re.sub(r"<[^>]+>", " ", re.search(r"<h1>.*?</h1><p>(.*?)</p>", cabecera, re.S).group(1)))), texto)
                self.assertLess(html.index('<section class="ap-cab">'), html.index('class="ap-grid') if 'class="ap-grid' in html else len(html))

    def test_ja_primera_aparicion_de_detailed_logs_con_las_dos_formas(self):
        """Solo la primera vez visible va con el nombre inglés; el JSON-LD (FAQPage) no cambia y sigue igual que lo visible."""
        jp, ingles = "「詳細ログ（プラグインサポート）」", "（Detailed Logs (Plugin Support)）"
        for ruta in (G1_JA, SAFE_JA):
            html = leer(ruta)
            visible = re.sub(r"<script.*?</script>", "", html, flags=re.S)
            with self.subTest(ruta=ruta):
                self.assertIn(jp + ingles, visible)
                self.assertEqual(visible.index(jp + ingles), visible.index(jp), "la primera aparición lleva las dos formas")
                self.assertEqual(visible.count("Detailed Logs (Plugin Support)"), 1, "las demás apariciones, sin el nombre inglés")
                self.assertNotIn("Detailed Logs", "".join(re.findall(r"<script.*?</script>", html, flags=re.S)))

    def test_ninguna_ruta_de_captura_cortada_en_el_html_ni_en_los_scripts(self):
        corta = re.compile(r"img/(?:[a-z]{2}_)(?![a-z])")
        for archivo in list(RAIZ.rglob("*.html")) + list(RAIZ.rglob("*.js")):
            if {".git", "plantillas", "tools", "docs"} & set(archivo.relative_to(RAIZ).parts):
                continue
            with self.subTest(archivo=archivo.relative_to(RAIZ).as_posix()):
                self.assertIsNone(corta.search(archivo.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
