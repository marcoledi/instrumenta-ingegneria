# -*- coding: utf-8 -*-
"""
campi.py
Definizioni condivise fra interfaccia grafica ed esportazioni: identità
dell'applicazione, percorsi delle risorse (anche dentro l'eseguibile
PyInstaller), elenco dei campi di input, grandezze mostrate nelle schede e
formattazione numerica in stile italiano.
"""
import os
import sys

APP_NAME = "Verifica a punzonamento soletta/platea in c.a. — EC2 2024"
APP_SHORT = "Verifica a punzonamento in c.a."
AUTORE = "Ing. Febbo Marco"
VERSIONE = "1.4"
ESTENSIONE_PROGETTO = ".vpun"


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
# Campi di input: (chiave, etichetta, unità, tipo, opzioni)
#   tipo "num"    -> casella di testo numerica
#   tipo "scelta" -> menu a tendina con le opzioni indicate
# ---------------------------------------------------------------------------
OPZ_TIPO_ELEMENTO = ("Soletta", "Platea")
OPZ_POSIZIONE = ("Interno", "Bordo", "Angolo")
OPZ_SITUAZIONE = ("Permanente", "Accidentale")
OPZ_SEZIONE = ("Quadrato", "Rettangolare", "Circolare", "Manuale")
OPZ_SISTEMA_W = ("Pioli", "Staffe chiuse", "Spilli singoli")
OPZ_DISPOSIZIONE = ("Radiale", "Ortogonale")

INPUT_SECTIONS = [
    ("TIPO DI ELEMENTO E AZIONI DI PROGETTO", [
        ("tipo_elemento", "Tipo elemento", "-", "scelta", OPZ_TIPO_ELEMENTO),
        ("VEd0", "VEd,0 — Forza di punzonamento al centro supporto", "kN", "num", None),
        ("Vfav", "Vfav — Reazioni favorevoli interne a b0,5", "kN", "num", None),
        ("pos_supp", "Posizione del supporto", "-", "scelta", OPZ_POSIZIONE),
    ]),
    ("MATERIALI E COEFFICIENTI", [
        ("fck", "fck — Resistenza caratteristica cls", "MPa", "num", None),
        ("caso_gV", "Situazione di progetto (γV, γC)", "-", "scelta", OPZ_SITUAZIONE),
        ("fyk", "fyk — Resistenza caratteristica acciaio", "MPa", "num", None),
        ("gs", "γs — Coefficiente parziale acciaio", "-", "num", None),
    ]),
    ("GEOMETRIA E PERIMETRI DI CONTROLLO", [
        ("h", "h — Spessore totale", "mm", "num", None),
        ("dvx", "dv,x — Altezza resistente direzione x", "mm", "num", None),
        ("dvy", "dv,y — Altezza resistente direzione y", "mm", "num", None),
        ("tipo_sez", "Sezione della colonna", "-", "scelta", OPZ_SEZIONE),
        ("Dc", "Øc — Diametro colonna", "mm", "num", None),
        ("cx", "cx — Dimensione supporto x", "mm", "num", None),
        ("cy", "cy — Dimensione supporto y", "mm", "num", None),
        ("b0_manuale", "b0 manuale — Perimetro a filo supporto", "mm", "num", None),
        ("b05_lordo_manuale", "b0,5 manuale — Perimetro lordo a 0,5dv", "mm", "num", None),
        ("db", "Δb — Tratto inefficace per fori/inserti", "mm", "num", None),
        ("Dlower", "Dlower — Dimensione aggregato inferiore", "mm", "num", None),
    ]),
    ("ARMATURA FLESSIONALE NELLA LARGHEZZA bs", [
        ("phix", "ϕx — Diametro armatura direzione x", "mm", "num", None),
        ("sx", "sx — Passo armatura direzione x", "mm", "num", None),
        ("phiy", "ϕy — Diametro armatura direzione y", "mm", "num", None),
        ("sy", "sy — Passo armatura direzione y", "mm", "num", None),
    ]),
    ("DISTANZE DAI PUNTI DI CONTROFLESSIONE", [
        ("Lx", "Lx — Campata adiacente di riferimento in x", "mm", "num", None),
        ("Ly", "Ly — Campata adiacente di riferimento in y", "mm", "num", None),
    ]),
    ("AZIONI NORMALI / PRECOMPRESSIONE", [
        ("sigmadx", "σd,x — Tensione normale media in x (+ compr.)", "MPa", "num", None),
        ("sigmady", "σd,y — Tensione normale media in y (+ compr.)", "MPa", "num", None),
    ]),
    ("ARMATURA A PUNZONAMENTO", [
        ("tipo_w", "Sistema di armatura a punzonamento", "-", "scelta", OPZ_SISTEMA_W),
        ("disp_w", "Disposizione in pianta", "-", "scelta", OPZ_DISPOSIZIONE),
        ("phiw", "ϕw — Diametro", "mm", "num", None),
        ("s0", "s0 — Distanza prima fila dalla faccia pilastro", "mm", "num", None),
        ("nper", "nper — Numero di perimetri armati", "-", "num", None),
        ("sr", "sr — Distanza radiale tra le file", "mm", "num", None),
        ("st", "st — Passo lungo la singola fila", "mm", "num", None),
        ("sxw", "sxw — Passo maglia ortogonale in x", "mm", "num", None),
        ("syw", "syw — Passo maglia ortogonale in y", "mm", "num", None),
        ("alphaw", "αw — Inclinazione armatura", "°", "num", None),
        ("dv_out", "dv,out — Altezza resistente esterna", "mm", "num", None),
        ("npermin", "nper,min — Numero minimo di perimetri", "-", "num", None),
    ]),
]

# chiave -> (etichetta, unita, tipo, opzioni)
INPUT_META = {k: (lab, un, tp, op) for _s, lst in INPUT_SECTIONS
              for (k, lab, un, tp, op) in lst}
INPUT_LABELS = {k: (v[0], v[1]) for k, v in INPUT_META.items()}

# Campi visibili solo in certe condizioni: chiave -> (campo di controllo, valori)
CONDIZIONI_VISIBILITA = {
    "Vfav": ("tipo_elemento", ("Platea",)),
    "Dc": ("tipo_sez", ("Circolare",)),
    "b0_manuale": ("pos_supp", ("Bordo", "Angolo")),
    "b05_lordo_manuale": ("pos_supp", ("Bordo", "Angolo")),
    "sr": ("disp_w", ("Radiale",)),
    "st": ("disp_w", ("Radiale",)),
    "sxw": ("disp_w", ("Ortogonale",)),
    "syw": ("disp_w", ("Ortogonale",)),
}

# ---------------------------------------------------------------------------
# Grandezze mostrate nelle schede: (chiave risultato, etichetta, unità, decimali, nota)
# ---------------------------------------------------------------------------
GRANDEZZE_DI_BASE = [
    ("betae", "βe — Concentrazione delle forze di taglio", "-", 2, "EC2 Tab. 8.3"),
    ("gV", "γV — Coefficiente taglio/punzonamento", "-", 2, "EC2 Tab. 4.3, valore raccomandato"),
    ("fcd", "fcd — Resistenza di progetto cls", "MPa", 2, "EC2 (5.3)-(5.4)"),
    ("fyd", "fyd — Resistenza di progetto acciaio", "MPa", 2, ""),
    ("dv", "dv — Altezza resistente media", "mm", 2, "EC2 (8.91)"),
    ("b0", "b0 — Perimetro efficace a filo supporto", "mm", 2, ""),
    ("b05_lordo", "b0,5 lordo — Perimetro a 0,5dv", "mm", 2, ""),
    ("b05", "b0,5 — Perimetro efficace netto", "mm", 2, ""),
    ("ddg", "ddg — Parametro scabrezza", "mm", 2, "EC2 8.2.1(4)"),
    ("bsx", "bs,x — Larghezza per ρl,x", "mm", 2, "EC2 Fig. 8.22"),
    ("bsy", "bs,y — Larghezza per ρl,y", "mm", 2, "EC2 Fig. 8.22"),
    ("Aslx", "Asl,x — Armatura aderente direzione x", "mm²", 2, ""),
    ("Asly", "Asl,y — Armatura aderente direzione y", "mm²", 2, ""),
    ("rhol", "ρl — Rapporto di armatura flessionale", "-", 4, "EC2 (8.95)"),
    ("ap", "ap — Distanza dal punto di controflessione", "mm", 2, "EC2 (8.98)"),
    ("dstar", "d* — Profondità usata nella (8.94)", "mm", 2, "EC2 (8.97)"),
    ("kpp", "kpp — Coeff. per tensione normale", "-", 3, "EC2 (8.99)-(8.102)"),
    ("Asw", "Asw — Area di un ramo", "mm²", 2, ""),
]

SENZA_ARMATURA = [
    ("kpb", "kpb — Gradiente di punzonamento", "-", 3, "EC2 (8.96), 1 ≤ kpb ≤ 2,5"),
    ("VEd", "VEd — Taglio al perimetro b0,5", "kN", 2, ""),
    ("tauEd", "τEd — Tensione di punzonamento", "MPa", 3, "EC2 (8.92)"),
    ("kpb_pp", "kpb·kpp — Coefficiente usato nella (8.94)", "-", 3, "EC2 8.4.3(4)"),
    ("tauRdcmin", "τRd,c,min — Verifica omessa se τEd ≤", "MPa", 3, "EC2 (8.20), (8.87)"),
    ("tauRdc_lim", "0,5·√fck/γV — Limite superiore", "MPa", 3, "EC2 (8.94)"),
    ("tauRdc", "τRd,c — Resistenza senza armatura", "MPa", 3, "EC2 (8.94)"),
    ("URc", "URc = τEd / max(τRd,c; τRd,c,min)", "-", 3, "≤ 1: non serve armatura"),
]

CON_ARMATURA = [
    ("eta_c", "ηc = τRd,c / τEd — Contributo del cls", "-", 3, "EC2 (8.105)"),
    ("etas_base", "ηs,base — Coefficiente base armatura", "-", 3, "EC2 (8.106), ≤ 0,8"),
    ("kalphaw", "kα,w — Fattore di ηs per armatura inclinata", "-", 3, "EC2 8.4.4(2)"),
    ("Asw_eff", "Asw,eff — Area efficace di un ramo", "mm²", 2, "EC2 12.5.1(3)"),
    ("etas", "ηs — Coefficiente efficace armatura", "-", 3, "EC2 8.4.4(2)"),
    ("rhow", "ρw — Rapporto di armatura a punzonamento", "-", 5, "EC2 (8.107), 8.4.4(2)"),
    ("tauRdcs", "τRd,cs — Resistenza con armatura", "MPa", 3, "EC2 (8.104)"),
    ("etasys", "ηsys — Coefficiente del sistema", "-", 3, "EC2 (8.110)-(8.111)"),
    ("tauRdmax", "τRd,max — Resistenza massima", "MPa", 3, "EC2 (8.109)"),
    ("Asw_req", "Asw,req — Area richiesta per ramo", "mm²", 2, "EC2 (8.104)"),
    ("URcs", "URcs — Indice di utilizzo con armatura", "-", 3, "≤ 1 richiesto"),
    ("URmax", "URmax — Indice rispetto a τRd,max", "-", 3, "≤ 1 richiesto"),
]

DETTAGLI_COSTRUTTIVI = [
    ("b05out", "b0,5,out — Perimetro esterno", "mm", 2, "EC2 (8.112)"),
    ("aout", "aout — Ultima fila da b0,5,out", "mm", 2, "< 0: oltre b0,5,out"),
    ("s0min", "s0,min — Distanza minima prima fila", "mm", 2, "Fig. 12.7"),
    ("s0max", "s0,max — Distanza massima prima fila", "mm", 2, "Fig. 12.7"),
    ("aoutmax", "aout,max — Distanza massima", "mm", 2, "EC2 8.4.4(7)"),
    ("nper", "nper — Perimetri armati forniti", "-", 0, ""),
    ("npermin", "nper,min — Perimetri minimi", "-", 0, "EC2 12.5.1(2)"),
    ("srmax", "sr,max — Passo radiale massimo", "mm", 2, "Fig. 12.7"),
    ("stmax", "st,max — Passo tangenz. 1° perimetro", "mm", 2, "EC2 12.5.1(2)"),
    ("phiwmax", "ϕw,max — Diametro massimo efficace", "mm", 2, "EC2 (12.7)-(12.9), d = dv"),
]


# ---------------------------------------------------------------------------
# Formattazione numerica (separatore decimale italiano)
# ---------------------------------------------------------------------------
def fmt(value, decimals=2):
    """Formatta un numero in stile italiano, gestendo None/inf/stringhe."""
    if value is None:
        return "—"
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "SI" if value else "NO"
    if isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
        return "N/A"
    try:
        return f"{value:,.{decimals}f}".replace(",", "␟").replace(".", ",").replace("␟", ".")
    except (ValueError, TypeError):
        return str(value)


def fmt_auto(value, max_dec=2):
    """Come fmt(), ma senza decimali inutili (5 invece di 5,00)."""
    if value is None or isinstance(value, (str, bool)):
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
    if isinstance(value, str):
        return value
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
