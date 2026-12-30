# -*- coding: utf-8 -*-
"""
calc_engine.py
Verifica a taglio di sezioni in c.a. con confronto fra norme.

Nessuna dipendenza esterna: solo libreria standard (math).
"""

import math


class InputError(Exception):
    """Errore nei dati di input (valori non validi per il calcolo)."""
    pass


def _sqrt(x, label=""):
    if x < 0:
        raise InputError(f"Radice di un numero negativo in '{label}' ({x:.4g})")
    return math.sqrt(x)


def calculate(inp: dict) -> dict:
    """
    inp: dizionario con le chiavi elencate in DEFAULT_INPUTS (vedi sotto).
    Ritorna un dizionario 'out' con tutte le grandezze derivate e gli esiti,
    individuate da nomi interni stabili.
    """
    out = {}

    # ---------------- 1. INPUT GENERALI (letti direttamente) ----------------
    VEd = inp["B6"]        # kN
    MEd = inp["B7"]        # kNm
    NEd = inp["B8"]        # kN

    fck = inp["B10"]       # MPa
    alpha_cc = inp["B11"]  # -
    gamma_c = inp["B12"]   # -
    fyk = inp["B14"]       # MPa
    gamma_s = inp["B15"]   # -
    Es = inp["B17"]        # MPa

    h = inp["B19"]         # mm
    bw = inp["B20"]        # mm
    c = inp["B22"]         # mm
    dg = inp["B24"]        # mm
    av = inp["B25"]        # mm
    MRd = inp["B26"]       # kNm

    phi_l = inp["B28"]     # mm
    n_l = inp["B29"]       # -
    phi_w = inp["B31"]     # mm
    n_branches = inp["B32"]  # -
    s = inp["B34"]         # mm
    alpha_deg = inp["B35"]  # gradi
    ctg_theta = inp["B37"]  # -

    gammaV = inp["B39"]    # -
    lam_CSA = inp["B40"]   # -

    # ---------------- Controllo dei dati (TCA-06) ----------------
    # Convenzione: VEd e MEd in valore assoluto (≥ 0); NEd > 0 compressione, < 0 trazione.
    if VEd < 0 or MEd < 0:
        raise InputError("VEd e MEd vanno inseriti in valore assoluto (≥ 0)")
    for nome, val in (("fck", fck), ("αcc", alpha_cc), ("γc", gamma_c), ("fyk", fyk), ("γs", gamma_s),
                      ("Es", Es), ("h", h), ("bw", bw), ("passo staffe s", s), ("γV", gammaV),
                      ("ϕl", phi_l), ("ϕw", phi_w)):
        if not val > 0:
            raise InputError(f"{nome} deve essere > 0")
    if c < 0 or dg < 0 or av < 0 or MRd < 0 or n_l < 0 or n_branches < 0 or lam_CSA <= 0:
        raise InputError("c, dg, av, MRd, nl e n. bracci devono essere ≥ 0; λ (CSA) > 0")
    avvisi = []

    # ---------------- Materiali derivati ----------------
    fcd = alpha_cc * fck / gamma_c
    fyd = fyk / gamma_s

    # ---------------- Geometria derivata ----------------
    Ac = bw * h
    d = h - c - phi_w - phi_l / 2
    if d <= 0:
        raise InputError("Altezza utile d <= 0: verificare h, copriferro, staffa, barre")

    # ---------------- Armature derivate ----------------
    Asl = n_l * math.pi * phi_l ** 2 / 4
    Asw = n_branches * math.pi * phi_w ** 2 / 4

    if ctg_theta == 0:
        raise InputError("ctg(theta) non puo' essere zero")
    theta = math.degrees(math.atan(1.0 / ctg_theta))

    # ---------------- 2. GRANDEZZE DERIVATE ----------------
    rho_l_eff = Asl / (bw * d)                                   # senza limite (EC2:2023 (8.28))
    rho_l = min(rho_l_eff, 0.02)                                 # NTC [4.1.23]
    sigma_n = NEd * 1000 / Ac                                    # > 0 compressione
    sigma_cp = min(max(sigma_n, 0), 0.2 * fcd)                   # NTC §4.1.2.3.5.1
    k = min(2.0, 1.0 + _sqrt(200.0 / d, "k"))
    vmin = 0.035 * k ** 1.5 * _sqrt(fck, "vmin")

    # Carichi vicini all'appoggio, NTC §4.1.2.3.5.3 / EC2:2004 §6.2.2(6) e §6.2.3(8):
    # per av ≤ 2d il taglio si riduce con β = av/(2d), con av non minore di 0,5d (TCA-05).
    vicino_appoggio = 0 < av <= 2 * d
    if vicino_appoggio:
        fattore_riduzione = max(av, 0.5 * d) / (2 * d)
    else:
        fattore_riduzione = 1.0
    VEd_red = VEd * fattore_riduzione

    if fck <= 60:
        ddg = min(40.0, 16.0 + dg)
    else:
        ddg = min(40.0, 16.0 + dg * (60.0 / fck) ** 2)

    # fib MC2010 (Bulletin 56, eq. 7.3-23): εx = (MEd/z + VEd + NEd·(1/2 ± Δe/z))/(2·Es·As)
    # con z = 0,9d, NEd positivo se di TRAZIONE (qui NEd > 0 è compressione: si usa −NEd)
    # e MEd non minore di VEd·z (TCA-02).
    z = 0.9 * d
    MEd_eps = max(MEd * 1_000_000, VEd * 1000 * z)                     # N·mm
    if Asl > 0:
        epsilon_x = max(0.0, (MEd_eps / z + VEd * 1000 - 0.5 * NEd * 1000)
                         / (2 * Es * Asl))
    else:
        epsilon_x = 0.0

    if MRd > 0:
        epsilon_v = fyd / Es * MEd / MRd
    else:
        epsilon_v = 0.0

    # NTC [4.1.28]: αc con la tensione media di compressione effettiva, SENZA il limite 0,2·fcd
    # di §4.1.2.3.5.1 (decisione del progettista TCA-D1/TCA-07).
    sigma_alpha = max(sigma_n, 0.0)
    if sigma_alpha <= 0:
        alpha_c = 1.0
    elif sigma_alpha < 0.25 * fcd:
        alpha_c = 1.0 + sigma_alpha / fcd
    elif sigma_alpha <= 0.5 * fcd:
        alpha_c = 1.25
    elif sigma_alpha < fcd:
        alpha_c = 2.5 * (1.0 - sigma_alpha / fcd)
    else:
        alpha_c = 0.0
    # alpha_c dipende da sigma_cp, quindi da NEd: formula completa di NTC 2018 §4.1.2.3.5.2.


    nu = 0.5

    # ---------------- 3. NTC 2018 - SENZA ARMATURA TRASVERSALE ----------------
    term1 = (0.18 * k * (100 * rho_l * fck) ** (1.0 / 3.0) / gamma_c + 0.15 * sigma_cp) * bw * d
    term2 = (vmin + 0.15 * sigma_cp) * bw * d
    VRd_c = max(term1, term2) / 1000.0
    # NTC §4.1.2.3.5.1: con sforzi di trazione significativi la resistenza del cls è nulla (TCA-03).
    # Il programma considera nulla la resistenza per qualunque trazione (NEd < 0).
    trazione = NEd < 0
    if trazione:
        VRd_c = 0.0
        avvisi.append("NEd di trazione: resistenza a taglio del calcestruzzo assunta nulla "
                      "(NTC 2018 §4.1.2.3.5.1); serve armatura a taglio.")
    idx_57 = VEd_red / VRd_c if VRd_c != 0 else float("inf")
    esito_59 = idx_57 <= 1

    # ---------------- 4. NTC 2018 - CON ARMATURA TRASVERSALE ----------------
    alpha_rad = math.radians(alpha_deg)
    tan_alpha = math.tan(alpha_rad)
    if abs(tan_alpha) < 1e-12:
        raise InputError("Angolo staffe alpha non valido (tan(alpha) ~ 0)")
    ctg_alpha = 1.0 / tan_alpha
    VRsd = 0.9 * d * (Asw / s) * fyd * (ctg_alpha + ctg_theta) * math.sin(alpha_rad) / 1000.0
    VRcd = 0.9 * d * bw * alpha_c * nu * fcd * (ctg_alpha + ctg_theta) / (1 + ctg_theta ** 2) / 1000.0
    VRd = min(VRsd, VRcd)
    ctg_ok = 1 <= ctg_theta <= 2.5
    # NTC [4.1.33] / EC2:2004 (6.5): VEd (non ridotto) ≤ 0,5·bw·d·ν·fcd
    limite_appoggio = VEd / (0.5 * bw * d * nu * fcd / 1000.0) if fcd != 0 else float("inf")
    if vicino_appoggio:
        # NTC [4.1.32] / EC2:2004 (6.19): VEd,red ≤ As·fyd·sinα, con As = staffe nel tratto
        # centrale 0,75·av; VRcd con il taglio NON ridotto (TCA-05).
        Asw_av = Asw * 0.75 * av / s
        VR_432 = Asw_av * fyd * math.sin(alpha_rad) / 1000.0
        idx_432 = VEd_red / VR_432 if VR_432 > 0 else float("inf")
        idx_65 = max(VEd / VRcd if VRcd else float("inf"), idx_432)
    else:
        Asw_av = VR_432 = idx_432 = None
        idx_65 = VEd_red / VRd if VRd != 0 else float("inf")
    esito_67 = (idx_65 <= 1) and ctg_ok and (limite_appoggio <= 1 or not vicino_appoggio)

    # ---------------- 5. CONFRONTO NORMATIVO (sezioni SENZA armatura a taglio) ----------------
    # Ogni voce e' una tupla (nome, VRd, indice, esito, applicabile); l'ordine
    # coincide con quello di norme.NORME_CONFRONTO e con gli id in _ORDINE_ID.
    confronto = []

    # EC2 2005 / NTC 2018
    b72 = VRd_c
    c72 = VEd_red / b72 if b72 else float("inf")
    confronto.append(("EC2 2005 / NTC 2018", b72, c72, c72 <= 1, True))

    # EC2 EN 1992-1-1:2023 (UNI EN 1992-1-1:2024 §8.2.2): τRd,c (8.27) con ρl senza limite (8.28),
    # d sostituita da av (8.29) se acs < 4d, acs = |MEd/VEd| ≥ d (8.30), moltiplicata per kvp (8.31)
    # con NEd positivo se di trazione; minimo τRd,c,min (8.20); resistenza = τ·bw·z, z = 0,9d (8.18).
    acs = max(MEd * 1000.0 / VEd, d) if VEd > 0 else 4 * d
    d_ec2 = math.sqrt(acs / 4.0 * d) if acs < 4 * d else d                       # (8.29)
    kvp = max(0.1, 1.0 + (-NEd / VEd if VEd > 0 else 0.0) * d / (3.0 * acs))      # (8.31)
    d_ec2 *= kvp
    tau_ec2 = (0.66 / gammaV) * (100 * rho_l_eff * fck * ddg / d_ec2) ** (1.0 / 3.0)   # (8.27)
    tau_ec2_min = (11.0 / gammaV) * _sqrt((fck / fyd) * (ddg / d), "EC2:2023")         # (8.20)
    part1 = tau_ec2 * bw * z / 1000.0
    part2 = tau_ec2_min * bw * z / 1000.0
    b73 = max(part1, part2)
    c73 = VEd_red / b73 if b73 else float("inf")
    confronto.append(("EC2 EN 1992-1-1:2023", b73, c73, c73 <= 1, True))

    # Linee guida ponti DM 204 / ANSFISA
    b74 = (0.3 * _sqrt(fck, "DM204") * bw * d) / (gamma_c * (1 + 0.0022 * d)) / 1000.0
    c74 = VEd_red / b74 if b74 else float("inf")
    confronto.append(("Linee Guida ponti DM 204 / ANSFISA", b74, c74, c74 <= 1, True))

    # ACI 318-14 con VEd*d/MEd
    # Formulazioni estere con il fattore di sicurezza della propria norma (TCA-D3):
    # ACI φ = 0,75 (ACI 318 §21.2.1); CSA φc = 0,65 (A23.3 §8.4.2); JSCE γb = 1,3 e γc = 1,3.
    # Valori NON verificati sui testi originali (non presenti nell'archivio normativo).
    phi_aci, phi_csa, gb_jsce, gc_jsce = 0.75, 0.65, 1.3, 1.3
    if MEd > 0:
        # ACI 318 eq. (11-5) / Tab. 22.5.5.1: Vu·d/Mu ≤ 1,0 (TCA-04)
        rapp_aci = min(1.0, VEd * d / (MEd * 1000))
        b75 = phi_aci * min((0.16 * _sqrt(fck, "ACI") + 17 * rho_l * rapp_aci) * bw * d,
                   0.29 * _sqrt(fck, "ACI") * bw * d) / 1000.0
        c75 = VEd_red / b75 if b75 else float("inf")
        ok75 = c75 <= 1
        valid75 = True
    else:
        b75 = None
        c75 = None
        ok75 = None
        valid75 = False
    confronto.append(("ACI 318-14 (VEd*d/MEd)", b75, c75, ok75, valid75))

    # ACI 318-14 semplificata
    b76 = phi_aci * 0.17 * _sqrt(fck, "ACI semplif.") * bw * d / 1000.0
    c76 = VEd_red / b76 if b76 else float("inf")
    confronto.append(("ACI 318-14 semplificata", b76, c76, c76 <= 1, True))

    # fib Model Code 2010 LoA I
    # fib MC2010 §7.3.3.2: VRd,c = kv·√fck/γc·z·bw, con √fck ≤ 8 MPa e z = 0,9d (TCA-02)
    sqfck_mc = min(_sqrt(fck, "MC2010"), 8.0)
    b77 = min(180.0 / (1000 + 1.25 * z), 0.15) * sqfck_mc / gamma_c * bw * z / 1000.0
    c77 = VEd_red / b77 if b77 else float("inf")
    confronto.append(("fib Model Code 2010 - LoA I", b77, c77, c77 <= 1, True))

    # fib Model Code 2010 LoA II
    b78 = (0.4 / (1 + 1500 * epsilon_x)) * 1300.0 / (
        1000 + 0.7 * max(48.0 / (16 + dg), 1.15) * z) * sqfck_mc / gamma_c * bw * z / 1000.0
    c78 = VEd_red / b78 if b78 else float("inf")
    confronto.append(("fib Model Code 2010 - LoA II", b78, c78, c78 <= 1, True))

    # fib Model Code 2020 LoA I
    b79 = (0.4 / (1 + 750 * fyd / Es)) * 1300.0 / (1000 + 1.25 * d) * _sqrt(fck, "MC2020 LoA I") / gamma_c * bw * d / 1000.0
    c79 = VEd_red / b79 if b79 else float("inf")
    confronto.append(("fib Model Code 2020 - LoA I", b79, c79, c79 <= 1, True))

    # fib Model Code 2020 LoA II
    b80 = (0.4 / (1 + 1500 * epsilon_x)) * 1300.0 / (
        1000 + max(32.0 / (16 + dg), 0.75) * d) * _sqrt(fck, "MC2020 LoA II") / gamma_c * bw * d / 1000.0
    c80 = VEd_red / b80 if b80 else float("inf")
    confronto.append(("fib Model Code 2020 - LoA II", b80, c80, c80 <= 1, True))

    # FD P 18-717 - vmin solette
    t1_81 = (0.18 * k * (100 * rho_l * fck) ** (1.0 / 3.0) / gamma_c + 0.15 * sigma_cp) * bw * d
    t2_81 = (0.23 * _sqrt(fck, "FD P18-717") + 0.15 * sigma_cp) * bw * d
    b81 = max(t1_81, t2_81) / 1000.0
    c81 = VEd_red / b81 if b81 else float("inf")
    confronto.append(("FD P 18-717 - vmin solette", b81, c81, c81 <= 1, True))

    # SIA 262
    if MRd > 0:
        b82 = (1.0 / (1 + epsilon_v * d * (48.0 / (16 + dg)))) * (0.3 * _sqrt(fck, "SIA262") / gamma_c) * bw * d / 1000.0
        c82 = VEd_red / b82 if b82 else float("inf")
        ok82 = c82 <= 1
        valid82 = True
    else:
        b82 = None
        c82 = None
        ok82 = None
        valid82 = False
    confronto.append(("SIA 262", b82, c82, ok82, valid82))

    # CSA A23.3.04
    # CSA A23.3 §11.3.6.2-§11.3.6.3: dv = max(0,9d; 0,72h) al posto di d (TCA-D4)
    dv_csa = max(0.9 * d, 0.72 * h)
    b83 = phi_csa * lam_CSA * (230.0 / (1000 + dv_csa)) * _sqrt(fck, "CSA") * bw * dv_csa / 1000.0
    c83 = VEd_red / b83 if b83 else float("inf")
    confronto.append(("CSA A23.3.04", b83, c83, c83 <= 1, True))

    # JSCE 2007
    b84 = (min((1000.0 / d) ** 0.25, 1.5) * min((100 * rho_l) ** (1.0 / 3.0), 1.5)
           * min(0.2 * (fck / gc_jsce) ** (1.0 / 3.0), 0.72) * bw * d / 1000.0) / gb_jsce
    c84 = VEd_red / b84 if b84 else float("inf")
    confronto.append(("JSCE 2007", b84, c84, c84 <= 1, True))

    # ---------------- Popolamento risultati ----------------
    # Valori di input riportati in uscita (utili per relazione e formule)
    out.update(dict(
        VEd=VEd, MEd=MEd, NEd=NEd, fck=fck, alpha_cc=alpha_cc, gamma_c=gamma_c,
        fyk=fyk, gamma_s=gamma_s, Es=Es, h=h, bw=bw, c=c, dg=dg, av=av, MRd=MRd,
        phi_l=phi_l, n_l=n_l, phi_w=phi_w, n_branches=n_branches, s=s,
        alpha_deg=alpha_deg, ctg_theta=ctg_theta, gammaV=gammaV, lam_CSA=lam_CSA,
    ))
    out.update(dict(
        fcd=fcd, fyd=fyd, Ac=Ac, d=d, Asl=Asl, Asw=Asw, theta=theta,
        rho_l=rho_l, sigma_cp=sigma_cp, k=k, vmin=vmin,
        fattore_riduzione=fattore_riduzione, VEd_red=VEd_red, ddg=ddg,
        epsilon_x=epsilon_x, epsilon_v=epsilon_v, alpha_c=alpha_c, nu=nu,
        VRd_c=VRd_c, idx_57=idx_57, esito_59=esito_59,
        VRsd=VRsd, VRcd=VRcd, VRd=VRd, idx_65=idx_65, ctg_ok=ctg_ok,
        esito_67=esito_67, limite_appoggio=limite_appoggio,
        confronto=confronto,
        rho_l_eff=rho_l_eff, sigma_n=sigma_n, z=z, acs=acs, kvp=kvp, d_ec2=d_ec2,
        dv_csa=dv_csa, sqfck_mc=sqfck_mc, vicino_appoggio=vicino_appoggio, Asw_av=Asw_av,
        VR_432=VR_432, idx_432=idx_432, trazione=trazione, avvisi=avvisi,
    ))
    # Versione "con id" del confronto, usata dalla GUI per collegare ogni riga
    # alla relativa formula/scheda di norma (modulo norme.py)
    out["confronto_id"] = [
        dict(id=_ORDINE_ID[i], nome=nome, VRd=vrd, indice=idx, ok=ok, valido=valid)
        for i, (nome, vrd, idx, ok, valid) in enumerate(confronto)
    ]
    return out


# Identificativi delle formulazioni nello stesso ordine in cui compaiono
# nella lista 'confronto' (vedi norme.NORME_CONFRONTO).
_ORDINE_ID = [
    "ec2_2005",
    "ec2_2023",
    "dm204",
    "aci_momento",
    "aci_semplificata",
    "mc2010_loa1",
    "mc2010_loa2",
    "mc2020_loa1",
    "mc2020_loa2",
    "fd_p18_717",
    "sia_262",
    "csa_a23_3",
    "jsce_2007",
]


def punti_sezione(res: dict) -> dict:
    """
    Geometria della sezione trasversale per il disegno schematico:
    calcestruzzo, staffa, barre tese e armatura superiore.

    Sistema di riferimento: origine in basso a sinistra, x verso destra
    (0..bw), y verso l'alto (0..h).

    Semplificazione: l'armatura superiore viene disegnata
    con lo stesso numero di barre e lo stesso diametro di quella tesa
    (n_l, phi_l), semplicemente specchiata rispetto alla mezzeria della
    sezione: non sono previsti input separati per l'armatura
    superiore.
    """
    bw = res["bw"]
    h = res["h"]
    c = res["c"]
    phi_w = res["phi_w"]
    phi_l = res["phi_l"]
    n_l = int(round(res["n_l"]))

    cls = [(0.0, 0.0), (bw, 0.0), (bw, h), (0.0, h), (0.0, 0.0)]              # [N:O 2:6]
    staffa = [(c, c), (bw - c, c), (bw - c, h - c), (c, h - c), (c, c)]        # [P:Q 2:6]

    y_tese = c + phi_w + phi_l / 2.0                                           # [S]
    y_sup = h - (c + phi_w + phi_l / 2.0)                                      # [U]
    barre_tese = []
    barre_superiori = []
    if n_l >= 1:
        for i in range(n_l):
            if n_l == 1:
                x = bw / 2.0
            else:
                x = (c + phi_w + phi_l / 2.0) + i * (
                    bw - 2.0 * (c + phi_w + phi_l / 2.0)) / (n_l - 1)          # [R/T]
            barre_tese.append((x, y_tese))
            barre_superiori.append((x, y_sup))

    return dict(
        bw=bw, h=h, c=c, phi_w=phi_w, phi_l=phi_l, n_l=n_l,
        cls=cls, staffa=staffa,
        barre_tese=barre_tese, barre_superiori=barre_superiori,
    )


def curva_taglio_cottheta(res: dict, cot_min: float = 1.0, cot_max: float = 2.5,
                           n_punti: int = 31) -> dict:
    """
    Andamento di VRsd, VRcd e VRd al variare di ctgθ, a parità delle altre
    grandezze (resistenze in kN), con marcatore sul ctgθ scelto in input.
    """
    d = res["d"]
    bw = res["bw"]
    Asw = res["Asw"]
    s = res["s"]
    fyd = res["fyd"]
    alpha_c = res["alpha_c"]
    nu = res["nu"]
    fcd = res["fcd"]
    alpha_rad = math.radians(res["alpha_deg"])
    tan_alpha = math.tan(alpha_rad)
    ctg_alpha = 1.0 / tan_alpha if abs(tan_alpha) > 1e-12 else 0.0
    sin_alpha = math.sin(alpha_rad)

    cot_values, vrsd_values, vrcd_values, vrd_values = [], [], [], []
    for i in range(n_punti):
        cot = cot_min + i * (cot_max - cot_min) / (n_punti - 1)
        vrsd = 0.9 * d * (Asw / s) * fyd * (ctg_alpha + cot) * sin_alpha / 1000.0   # [W]
        vrcd = 0.9 * d * bw * alpha_c * nu * fcd * (ctg_alpha + cot) / (1 + cot ** 2) / 1000.0  # [X]
        cot_values.append(cot)
        vrsd_values.append(vrsd)
        vrcd_values.append(vrcd)
        vrd_values.append(min(vrsd, vrcd))                                          # [Y]

    return dict(
        cot_values=cot_values, vrsd_values=vrsd_values,
        vrcd_values=vrcd_values, vrd_values=vrd_values,
        cot_scelto=res["ctg_theta"], VRd_scelto=res["VRd"],           # [Z/AB, AC]
        VEd_red=res["VEd_red"],
    )


DEFAULT_INPUTS = {
    # NOTA: le chiavi "B6", "B7", ... sono identificatori interni,
    # usati solo come id stabili tra calc_engine.py, campi.py e gui_app.py: cambiarle
    # richiederebbe di aggiornare tutti e tre i file in modo coordinato.
    "B6": 60.0,     # VEd (kN)
    "B7": 0.0,      # MEd (kNm)
    "B8": 50.0,     # NEd (kN)
    "B10": 30.0,    # fck (MPa)
    "B11": 0.85,    # alpha_cc
    "B12": 1.5,     # gamma_c
    "B14": 450.0,   # fyk (MPa)
    "B15": 1.15,    # gamma_s
    "B17": 210000.0,  # Es (MPa)
    "B19": 300.0,   # h (mm)
    "B20": 1000.0,  # bw (mm)
    "B22": 40.0,    # c (mm)
    "B24": 16.0,    # dg (mm) - dimensione massima dell'aggregato (dal 2.7, era 0)
    "B25": 0.0,     # av (mm) - 0 = nessun carico vicino all'appoggio (dal 2.7, era 100)
    "B26": 200.0,   # MRd (kNm)
    "B28": 16.0,    # phi_l (mm)
    "B29": 4,       # n_l
    "B31": 8.0,     # phi_w (mm)
    "B32": 2,       # n_branches
    "B34": 100.0,   # s (mm)
    "B35": 90.0,    # alpha_deg
    "B37": 2.5,     # ctg_theta
    "B39": 1.4,     # gammaV
    "B40": 1.0,     # lambda_CSA
}


if __name__ == "__main__":
    # Auto-test rapido contro i valori di riferimento
    # (fck=30 MPa, h=300 mm, NEd=50 kN, n_l=4; riferimenti ricalcolati dopo
    # la correzione delle radici quadrate di fck nelle formule fib Model
    # Code 2010/2020 LoA I/II e la correzione di alpha_c)
    res = calculate(DEFAULT_INPUTS)
    checks = {
        "fcd (att. 17)": res["fcd"],
        "fyd (att. 391.304)": res["fyd"],
        "d (att. 244)": res["d"],
        "Asl (att. 804.2477)": res["Asl"],
        "Asw (att. 100.531)": res["Asw"],
        "rho_l (att. 0.00329610)": res["rho_l"],
        "sigma_cp (att. 0.166667)": res["sigma_cp"],
        "k (att. 1.905357)": res["k"],
        "vmin (att. 0.504189)": res["vmin"],
        "VEd_red (att. 60)": res["VEd_red"],
        "alpha_c (att. 1.009804)": res["alpha_c"],
        "VRd_c (att. 129.1221)": res["VRd_c"],
        "idx_57 (att. 0.464676)": res["idx_57"],
        "VRsd (att. 215.9667)": res["VRsd"],
        "VRcd (att. 649.9655)": res["VRcd"],
        "VRd (att. 215.9667)": res["VRd"],
        "idx_65 (att. 0.277821)": res["idx_65"],
        "limite_appoggio (att. 0.0578592)": res["limite_appoggio"],
    }
    for label, val in checks.items():
        print(f"{label:35s} -> {val}")
    print()
    for nome, vrd, idx, ok, valid in res["confronto"]:
        print(f"{nome:40s} VRd={vrd}  idx={idx}  ok={ok}  valid={valid}")
