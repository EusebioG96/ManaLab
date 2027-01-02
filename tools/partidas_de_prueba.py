"""Archivos .manalab inventados para las pruebas de la página que los abre (ML-553). Ni las partidas ni los nombres son de nadie.

Siguen el formato que exporta ManaLab 3.2.1 (manalab_importar.py de la app): ``documento(arena(), mtgo())`` da el JSON y ``empaquetar`` los bytes.
"""
import copy
import gzip
import json

YO, RIVAL = "Perenganita_77", "_Zutanito-"   # con guiones en los bordes, que se escapan de una búsqueda por palabras
DESPLAZA_MTGO = 5_000_000   # la app guarda así los CatalogID de Magic Online


def _carta(i: int, g: int, n: str, **campos) -> dict:
    return {"n": n, "g": g, "i": i, **campos}


def _fila(partida: int, **campos) -> dict:
    fila = {"fecha": "2026-11-30T20:15:00", "match": "2026-11-30 Mazo de prueba 1", "match_id_arena": "prueba-0001", "evento": "Traditional_Ladder",
            "partida": partida, "oponente": RIVAL, "jugador": YO, "mazo_id": "abc123", "mazo": "Mazo de prueba", "turno": "play", "resultado": "victoria",
            "resultado_match": "", "motivo": "Concede", "mulligans": 1, "mano_inicial": ["3x Forest", "Llanowar Elves"],
            "mano_final": ["2x Forest", "Llanowar Elves", "Omnath, Locus of Creation"], "colores_oponente": "UR", "formato": "Standard"}
    return {**fila, **campos}


def arena(partida: int = 1, **campos) -> dict:
    """Una partida de Arena de dos turnos: mulligan, hechizo con objetivo, ataque, daño, muerte, contadores y ficha."""
    bosque, elfos = _carta(1, 90001, "Forest", tierra=1), _carta(2, 90002, "Llanowar Elves", criatura=1, pt="1/1", col="G")
    omnath = _carta(3, 90003, "Omnath, Locus of Creation", criatura=1, pt="4/4", col="WURG")
    oso, rayo = _carta(20, 90020, "Grizzly Bears", criatura=1, pt="2/2", col="G"), _carta(21, 90021, "Lightning Bolt", col="R")
    linea = ["— Turno 1 (yo) —", "yo juega tierra: Forest", "yo lanza: Llanowar Elves", "— Turno 2 (rival) —", "rival roba: ?",
             "rival lanza: Lightning Bolt", "yo muere por daño: Llanowar Elves", "— Turno 3 (yo) —", "yo ataca con: Omnath, Locus of Creation",
             "yo daño: Omnath, Locus of Creation → rival (4)", "vida rival: 20 → 16", "yo crea ficha: Elemental", "rival bloquea: Grizzly Bears → Omnath, Locus of Creation"]
    eventos = [
        {"l": 0, "f": "up", "d": {"v": {"yo": 20, "rival": 20}, "z": {"yo": {"mano": 3, "biblioteca": 53}, "rival": {"mano": 7, "biblioteca": 53}}, "mano": {"+": [bosque, elfos, omnath]}}},
        {"l": 1, "f": "m1", "i": [1], "d": {"mano": {"-": [1]}, "cy": {"+": [bosque]}, "z": {"yo": {"mano": 2}}}},
        {"l": 2, "f": "m1", "i": [2], "pr": "rival", "d": {"mano": {"-": [2]}, "pila": {"+": [dict(elfos, q="yo")]}, "cy": {"~": {"1": {"girada": 1}}}}},
        {"k": "Resolve", "q": "yo", "c": "Llanowar Elves", "g": 90002, "i": [2], "f": "m1", "d": {"pila": {"-": [2]}, "cy": {"+": [elfos]}}},
        {"k": "contador", "q": "yo", "c": "Llanowar Elves", "g": 90002, "i": [2], "x": 1, "ct": 1, "f": "m1", "d": {"cy": {"~": {"2": {"ctr": {"1": 1}, "pt": "2/2"}}}}},
        {"l": 3, "f": "up", "d": {"cy": {"~": {"1": {"girada": None}}}}},
        {"l": 4, "f": "dr", "d": {"z": {"rival": {"mano": 8, "biblioteca": 52}}}},
        {"l": 5, "f": "m1", "i": [21], "ob": [[1, 2]], "d": {"pila": {"+": [dict(rayo, q="rival")]}, "cr": {"+": [oso]}, "z": {"rival": {"mano": 6}}}},
        {"l": 6, "f": "m1", "i": [2], "d": {"pila": {"-": [21]}, "gr": {"+": [rayo]}, "cy": {"-": [2]}, "gy": {"+": [elfos]}, "z": {"yo": {"cementerio": 1}, "rival": {"cementerio": 1}}}},
        {"k": "fin", "f": "fin"},
        {"l": 7, "f": "up", "d": {"mano": {"-": [3]}, "cy": {"+": [omnath]}, "z": {"yo": {"mano": 0}}}},
        {"l": 8, "f": "da", "i": [3], "d": {"cy": {"~": {"3": {"ataca": 1, "girada": 1}}}}},
        {"l": 12, "f": "db", "i": [20], "d": {"cr": {"~": {"20": {"bloquea": [3]}}}}},
        {"l": 9, "f": "cd", "i": [3]},
        {"l": 10, "f": "cd", "d": {"v": {"rival": 16}}},
        {"l": 11, "f": "m2", "d": {"cy": {"+": [_carta(30, 90030, "Elemental", criatura=1, ficha=1, pt="5/5", col="RG")]}}},
        {"k": "zona", "q": "yo", "c": "Forest", "g": 90001, "i": [1], "a": "exilio", "f": "m2", "d": {"cy": {"-": [1]}, "ey": {"+": [bosque]}, "z": {"yo": {"exilio": 1}}}},
    ]
    detalle = {"version": 2, "resultado": "victoria", "fotos": [], "vidas_finales": {"yo": 20, "rival": 16}, "linea": linea, "truncada": False,
               "eventos": eventos, "eventos_v": 1, "manos": [[[90001, "Forest"], [90001, "Forest"], [90001, "Forest"], [90002, "Llanowar Elves"]],
                                                             [[90001, "Forest"], [90002, "Llanowar Elves"], [90003, "Omnath, Locus of Creation"], [90001, "Forest"]]],
               "al_fondo": [[90001, "Forest"]]}
    return {"fila": _fila(partida, **campos), "detalle": detalle, "notas": None, "coaches": None}


def mtgo(partida: int = 1, **campos) -> dict:
    """Una partida de Magic Online con los nombres de los jugadores dentro de las líneas, como los puede dejar un log raro."""
    tierra, criatura = _carta(1, DESPLAZA_MTGO + 101, "Windswept Heath", tierra=1), _carta(2, DESPLAZA_MTGO + 102, "Endurance", criatura=1, pt="3/4", col="G")
    linea = ["— Turno 1 (yo) —", "yo juega tierra: Windswept Heath", "yo habilidad: Windswept Heath", "yo puts Windswept Heath into their graveyard.",
             "— Turno 2 (rival) —", "yo lanza: Endurance", f"yo apunta: Endurance → {RIVAL}", f"yo daño: Endurance → {RIVAL} (3)",
             f"Endurance deals 3 damage to {RIVAL}.", f"{RIVAL} draws two cards with Quantum Riddler.", f"{YO} puts a stun counter on Endurance.",
             "Endurance blocks Shardless Agent.", f"Couldn't put Triggered Ability from {RIVAL} on the stack.", "vida rival: 20 → 17"]
    eventos = [
        {"l": 0, "f": "up", "fi": 1, "d": {"v": {"yo": 20, "rival": 20}, "z": {"yo": {"mano": 2, "biblioteca": 53}, "rival": {"mano": 7, "biblioteca": 53}}, "mano": {"+": [tierra, criatura]}}},
        {"l": 1, "f": "m1", "fi": 1, "i": [1], "d": {"mano": {"-": [1]}, "cy": {"+": [tierra]}}},
        {"l": 2, "f": "m1", "i": [1]},
        {"l": 3, "f": "m1", "i": [1], "d": {"cy": {"-": [1]}, "gy": {"+": [tierra]}, "z": {"yo": {"cementerio": 1}}}},
        {"l": 4, "f": "up"},
        {"l": 5, "f": "m1", "i": [2], "d": {"mano": {"-": [2]}, "pila": {"+": [dict(criatura, q="yo")]}}},
        {"k": "Resolve", "q": "yo", "c": "Endurance", "g": DESPLAZA_MTGO + 102, "i": [2], "f": "m1", "d": {"pila": {"-": [2]}, "cy": {"+": [criatura]}}},
        *({"l": k, "f": "cd"} for k in range(6, 13)),
        {"l": 13, "f": "cd", "d": {"v": {"rival": 17}}},
    ]
    detalle = {"plataforma": "mtgo", "inferido": {"fases": "deducidas"}, "version": 2, "resultado": "derrota", "fotos": [], "vidas_finales": {"yo": 20, "rival": 17},
               "linea": linea, "truncada": False, "eventos": eventos, "eventos_v": 1, "pila_v": 2, "manos": []}
    fila = _fila(partida, evento="MTGO Modern", plataforma="mtgo", formato="Modern", motivo="", mulligans=0, turno="draw", resultado="derrota", match_id_arena="prueba-0002")
    return {"fila": {**fila, **campos}, "detalle": detalle, "notas": None, "coaches": None}


def sin_eventos(partida: dict) -> dict:
    """La misma partida como la guardaba una versión antigua: sin el tablero de cada evento, con una foto por turno."""
    vieja = copy.deepcopy(partida)
    for clave in ("eventos", "eventos_v", "manos"):
        vieja["detalle"].pop(clave, None)
    foto = {"vidas": {"yo": 20, "rival": 20}, "zonas": {"yo": {"mano": 3}, "rival": {"mano": 7}}, "mano": [{"n": "Forest", "g": 90001}], "campo_yo": [], "campo_rival": []}
    vieja["detalle"]["fotos"] = [dict(foto, turno=1), dict(foto, turno=2, campo_yo=[{"n": "Forest", "g": 90001, "tierra": 1}]),
                                 dict(foto, turno=3, final=True, vidas={"yo": 20, "rival": 16})]
    return vieja


def documento(*partidas: dict, **raiz) -> dict:
    """El JSON de un .manalab con esas partidas; ``raiz`` cambia claves de arriba (version, formato…)."""
    return {"formato": "manalab-partidas", "version": 1, "app": "3.2.1", "exportado": "2026-12-01T10:00:00", "jugador": YO, "partidas": list(partidas), "mazos": {}, **raiz}


def empaquetar(doc: object) -> bytes:
    """Los bytes del archivo, comprimidos como los exporta la app."""
    return gzip.compress(json.dumps(doc, ensure_ascii=False).encode("utf-8"))
