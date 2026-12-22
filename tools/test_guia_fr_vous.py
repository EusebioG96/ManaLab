#!/usr/bin/env python3
"""La guía francesa trata al lector de «vous», como la portada francesa y la app 4.0 (issue #20 de la app).

Falla si vuelve el tuteo: pronombres y posesivos de «tu», o un imperativo de «tu» de los que usa la guía. Los nombres entre « » son
textos de la app y se copian tal cual: solo se admiten con «tu» los de TEXTOS_DE_LA_APP (así salen en la 3.2.0; la 4.0 los cambia).

Uso:  python3 tools/test_guia_fr_vous.py
"""
import html
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PAGINAS = ("plantillas/paginas/guia/guia_manalab_fr.pagina", "guia/guia_manalab_fr.html", "plantillas/paginas/fr/index.pagina", "fr/index.html")

# Textos de la app 3.2.0 que tutean. Al publicar la 4.0 la guía los cambia y esta lista se queda vacía.
TEXTOS_DE_LA_APP = (
    "Pour toi",
    "Revenir à ce que tu fais d'habitude",
    "De la réserve · touche celles qui entrent",
    "Du deck principal · touche celles qui sortent",
)
PRONOMBRES = re.compile(r"\b(?:tu|te|toi|ton|ta|tes|tien|tiens|tienne|tiennes)\b|\bt['’](?=\w)", re.I)
# Imperativos de «tu». Muchos se escriben igual que la tercera persona («ManaLab ouvre…»), así que solo cuentan donde no hay duda:
_VERBOS = (
    "abonne|active|ajoute|appuie|cherche|choisis|clique|colle|configure|corrige|décompresse|décris|écris|enregistre|ferme|filtre|imprime|"
    "joue|laisse|ouvre|passe|redémarre|remplis|sélectionne|télécharge|trie|utilise|va")
# al empezar una frase o un punto de lista, o seguidos de «-le», «-la», «-toi»… (en tercera persona el verbo lleva sujeto delante).
IMPERATIVOS = re.compile(rf"(?:(?:^|[.!?>]\s*)(?:{_VERBOS})\b(?!-)|\b(?:{_VERBOS})-(?:le|la|les|toi)\b)", re.I | re.M)
# Estas no existen en tercera persona («il choisit», «il écrit») o la guía no las usa así: se vigilan en cualquier sitio.
SOLO_TU = re.compile(r"\b(?:appuie sur|choisis|décris|écris|remplis|redémarre|va dans)\b", re.I)


def texto_visible(codigo: str) -> str:
    """Texto que lee el usuario (etiquetas, alt, title, aria-label y metadatos), con cada bloque en su línea y sin los textos de la app."""
    codigo = re.sub(r"<(script|style)\b.*?</\1>", " ", codigo, flags=re.S)
    atributos = re.findall(r'\b(?:alt|title|aria-label|content)="([^"]*)"', codigo)
    cuerpo = re.sub(r"</?(?:p|li|ol|ul|h\d|section|figure|figcaption|div|title)\b[^>]*>", "\n", codigo)
    texto = html.unescape("\n".join([re.sub(r"<[^>]+>", "", cuerpo), *atributos]))
    for nombre in TEXTOS_DE_LA_APP:
        texto = re.sub(rf"«\s*{re.escape(nombre)}\s*»", "«»", texto)
    return texto


def tuteos(codigo: str) -> list[str]:
    """Trozos de la página que tutean al lector, con algo de contexto; lista vacía si toda va de «vous»."""
    texto = texto_visible(codigo)
    return [texto[max(0, m.start() - 30):m.end() + 30] for patron in (PRONOMBRES, IMPERATIVOS, SOLO_TU) for m in patron.finditer(texto)]


class TestGuiaFrancesaDeVous(unittest.TestCase):
    def test_las_paginas_francesas_no_tutean(self):
        for ruta in PAGINAS:
            with self.subTest(ruta=ruta):
                self.assertEqual(tuteos((RAIZ / ruta).read_text(encoding="utf-8")), [])

    def test_la_guia_habla_de_vous(self):
        texto = texto_visible((RAIZ / PAGINAS[0]).read_text(encoding="utf-8"))
        self.assertGreater(len(re.findall(r"\b(?:vous|votre|vos)\b", texto, re.I)), 200)


class TestDeteccion(unittest.TestCase):
    def test_detecta_el_tuteo_en_texto_y_atributos(self):
        for codigo in ("<p>Si tu veux</p>", "<p>ManaLab t'avertit</p>", "<p>elle t&#x27;avertit</p>", '<img alt="Historique : tes matchs">',
                       "<li>Appuie sur F8</li>", "<p>Ensuite, appuie sur F8</p>", "<p>Télécharge le ZIP</p>", "<p>puis ferme-le</p>",
                       "<p>« Si tu veux »</p>"):
            with self.subTest(codigo=codigo):
                self.assertTrue(tuteos(codigo))

    def test_no_avisa_con_vous_tercera_persona_ni_textos_de_la_app(self):
        for codigo in ("<p>Si vous voulez, appuyez sur F8</p>", "<p>ManaLab télécharge la version et se ferme</p>", "<p>«\u00a0Pour toi\u00a0»</p>",
                       "<p>« Voir le journal » ouvre le journal</p>"):
            with self.subTest(codigo=codigo):
                self.assertEqual(tuteos(codigo), [])


if __name__ == "__main__":
    unittest.main()
