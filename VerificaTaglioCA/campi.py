# -*- coding: utf-8 -*-
"""
campi.py
Definizioni condivise fra interfaccia grafica ed esportazioni:
identità dell'applicazione, percorsi delle risorse (anche dentro
l'eseguibile PyInstaller), elenco dei campi di input, elenco delle
grandezze derivate e formattazione numerica in stile italiano.
"""
import os
import sys

APP_NAME = "Verifica a taglio sezioni in c.a. — Confronto Norme"
AUTORE = "Ing. Febbo Marco"
VERSIONE = "2.7"
ESTENSIONE_PROGETTO = ".vtca"

# ---------------------------------------------------------------------------
# Risorse (icona, immagini delle formule): funzionano sia da script sia da .exe
# ---------------------------------------------------------------------------
def resource_path(*parti) -> str:
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, *parti)


def formula_image(fid: str, hidpi: bool = False) -> str:
    """Percorso del PNG della formula; ricade sulla versione 1x se manca la 2x."""
    nome = f"{fid}@2x.png" if hidpi else f"{fid}.png"
    path = resource_path("assets", "formule", nome)
    if not os.path.isfile(path):
        path = resource_path("assets", "formule", f"{fid}.png")
    return path


# ---------------------------------------------------------------------------
# Campi di input: (chiave interna, etichetta, unità)
# ---------------------------------------------------------------------------
INPUT_SECTIONS = [
    ("AZIONI DI PROGETTO", [
        ("B6", "VEd — Taglio di progetto agente", "kN"),
        ("B7", "MEd — Momento flettente nella sezione", "kNm"),
        ("B8", "NEd — Sforzo normale (+ compressione)", "kN"),
    ]),
    ("MATERIALI E COEFFICIENTI", [
        ("B10", "fck — Resistenza caratteristica cls", "MPa"),
        ("B11", "αcc — coeff. riduttivo calcestruzzo", "-"),
        ("B12", "γc — coeff. parziale calcestruzzo", "-"),
        ("B14", "fyk — Resistenza caratteristica acciaio", "MPa"),
        ("B15", "γs — coeff. parziale acciaio", "-"),
        ("B17", "Es — Modulo elastico acciaio", "MPa"),
    ]),
    ("GEOMETRIA E CONDIZIONI DI CARICO", [
        ("B19", "h — Altezza totale sezione", "mm"),
        ("B20", "bw — Larghezza minima/anima", "mm"),
        ("B22", "c — Copriferro nominale", "mm"),
        ("B24", "dg / Dmax — Diametro massimo aggregato", "mm"),
        ("B25", "av — Distanza carico-appoggio (0 = non vicino)", "mm"),
        ("B26", "MRd — Momento resistente della sezione", "kNm"),
    ]),
    ("ARMATURE LONGITUDINALI E TRASVERSALI", [
        ("B28", "ϕ barre longitudinali", "mm"),
        ("B29", "n barre longitudinali", "-"),
        ("B31", "ϕ staffe", "mm"),
        ("B32", "n bracci efficaci staffa", "-"),
        ("B34", "s — Passo staffe", "mm"),
        ("B35", "α — Inclinazione staffe rispetto asse trave", "°"),
        ("B37", "ctgθ — Inclinazione puntone cls (1 ≤ ctgθ ≤ 2,5)", "-"),
    ]),
    ("COEFFICIENTI DI CONFRONTO NORMATIVO", [
        ("B39", "γV — coefficiente parziale EC2:2023", "-"),
        ("B40", "λ — fattore densità cls CSA", "-"),
    ]),
]

DERIVED_LABELS = [
    ("fcd", "fcd — Resistenza di progetto cls", "MPa"),
    ("fyd", "fyd — Resistenza di progetto acciaio", "MPa"),
    ("Ac", "Ac — Area sezione lorda", "mm²"),
    ("d", "d — Altezza utile", "mm"),
    ("Asl", "Asl — Armatura longitudinale tesa", "mm²"),
    ("Asw", "Asw — Area armatura trasversale per passo s", "mm²"),
    ("theta", "θ — Angolo puntone cls", "°"),
    ("rho_l", "ρl = Asl/(bw·d) ≤ 0,02", "-"),
    ("sigma_cp", "σcp = NEd/Ac ≤ 0,2 fcd", "MPa"),
    ("k", "k = 1+√(200/d) ≤ 2", "-"),
    ("vmin", "vmin", "MPa"),
    ("fattore_riduzione", "Fattore riduzione av/2d", "-"),
    ("VEd_red", "VEd,red — taglio ridotto", "kN"),
    ("ddg", "ddg EC2:2023", "mm"),
    ("epsilon_x", "εx Model Code LoA II", "-"),
    ("epsilon_v", "εv SIA 262", "-"),
    ("alpha_c", "αc NTC per compressione", "-"),
    ("nu", "ν / α = 0,5", "-"),
]

# Etichetta di ogni campo di input, per chiave
INPUT_LABELS = {k: (lbl, unit) for _sec, campi in INPUT_SECTIONS for k, lbl, unit in campi}

COMPARISON_HEADERS = ["Normativa / approccio", "VRd [kN]", "Indice VEd,red/VRd", "Esito"]


# ---------------------------------------------------------------------------
# Formattazione numerica (separatore decimale italiano)
# ---------------------------------------------------------------------------
# Decimali per le grandezze molto piccole (TCA-09)
DECIMALI = {"rho_l": 5, "rho_l_eff": 5, "epsilon_x": 6, "epsilon_v": 6, "kvp": 3}


def fmt(value, decimals=2):
    """Formatta un numero in stile italiano, gestendo None/inf/stringhe."""
    if value is None:
        return "N/A"
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "SI" if value else "NO"
    if isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
        return "N/A"
    try:
        return f"{value:,.{decimals}f}".replace(",", "\u241f").replace(".", ",").replace("\u241f", ".")
    except (ValueError, TypeError):
        return str(value)


def fmt_auto(value, max_dec=2):
    """Come fmt(), ma senza decimali inutili (5 invece di 5,0000)."""
    if value is None or isinstance(value, str) or isinstance(value, bool):
        return fmt(value)
    try:
        v = float(value)
    except (TypeError, ValueError):
        return fmt(value)
    if v != v or v in (float("inf"), float("-inf")):
        return "N/A"
    if v.is_integer():
        return fmt(v, 0)
    testo = fmt(v, max_dec)
    return testo.rstrip("0").rstrip(",") if "," in testo else testo


def fmt_input(value):
    """Rappresentazione compatta di un valore di input nelle caselle di testo."""
    if isinstance(value, int):
        return str(value)
    try:
        if float(value).is_integer():
            return str(int(value))
    except (TypeError, ValueError):
        return str(value)
    return str(value).replace(".", ",")


def parse_number(raw: str) -> float:
    """Converte il testo digitato (virgola o punto decimale) in float."""
    return float(str(raw).strip().replace(" ", "").replace(",", "."))
