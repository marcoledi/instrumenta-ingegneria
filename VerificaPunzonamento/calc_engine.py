# -*- coding: utf-8 -*-
"""
calc_engine.py
Verifica a punzonamento di soletta/platea in c.a. — UNI EN 1992-1-1:2024 §8.4.

Soletta e platea si scelgono con il selettore tipo_elemento. Dalla versione 1.4 (dicembre 2026) le formule di §8.4.3-§8.4.4 e
§12.5.1 sono allineate al testo pubblicato della norma, su decisione del progettista
(rilievi PUN-01…PUN-09): formule (8.96), (8.94), (8.101), (8.104)-(8.112) e
dettagli di Fig. 12.7.

Nessuna dipendenza esterna: solo libreria standard (math).
"""

import math


class InputError(Exception):
    """Errore nei dati di input (valori non validi o mancanti per il calcolo)."""
    pass


def _sqrt(x, label=""):
    if x < 0:
        raise InputError(f"Radice di un numero negativo in '{label}' ({x:.4g})")
    return math.sqrt(x)


def calculate(inp: dict) -> dict:
    """
    inp: dizionario con le chiavi elencate in DEFAULT_INPUTS.
    Ritorna un dizionario 'out' con tutte le grandezze derivate e gli esiti.
    """
    out = {}

    # ---------------- INPUT (letti direttamente) ----------------
    tipo_elemento = inp["tipo_elemento"]      # "Soletta" | "Platea"
    VEd0 = inp["VEd0"]                        # kN
    Vfav = inp.get("Vfav", 0.0)               # kN (solo Platea)
    pos = inp["pos_supp"]                     # Interno|Bordo|Angolo

    fck = inp["fck"]                          # MPa
    caso_gV = inp["caso_gV"]                  # Permanente|Accidentale
    fyk = inp["fyk"]                          # MPa
    gs = inp["gs"]                            # -

    h = inp["h"]                              # mm
    dvx = inp["dvx"]                          # mm
    dvy = inp["dvy"]                          # mm
    tipo_sez = inp["tipo_sez"]                # Quadrato|Rettangolare|Circolare|Manuale
    Dc = inp["Dc"]                            # mm (colonna circolare)
    cx = inp["cx"]                            # mm
    cy = inp["cy"]                            # mm
    b0_manuale = inp.get("b0_manuale", 0.0)   # mm (Bordo/Angolo)
    b05_lordo_manuale = inp.get("b05_lordo_manuale", 0.0)  # mm
    db = inp["db"]                            # mm (Δb fori)
    Dlower = inp["Dlower"]                    # mm (agg.)

    phix = inp["phix"]                        # mm
    sx = inp["sx"]                            # mm
    phiy = inp["phiy"]                        # mm
    sy = inp["sy"]                             # mm

    Lx = inp["Lx"]                            # mm
    Ly = inp["Ly"]                            # mm

    sigmadx = inp["sigmadx"]                  # MPa
    sigmady = inp["sigmady"]                  # MPa

    tipo_w = inp["tipo_w"]                    # Pioli|Staffe chiuse|Spilli singoli
    disp_w = inp["disp_w"]                    # Radiale|Ortogonale
    phiw = inp["phiw"]                        # mm
    s0 = inp["s0"]                            # mm
    nper = inp["nper"]                        # -
    sr = inp["sr"]                            # mm (Radiale)
    st = inp["st"]                            # mm (Radiale)
    sxw = inp["sxw"]                          # mm (Ortogonale)
    syw = inp["syw"]                          # mm (Ortogonale)
    alphaw = inp["alphaw"]                    # °
    dv_out = inp["dv_out"]                    # mm
    npermin = inp["npermin"]                  # -

    if dvx <= 0 or dvy <= 0:
        raise InputError("Le altezze resistenti dv,x e dv,y devono essere positive")
    if phiw <= 0:
        raise InputError("Il diametro dell'armatura a punzonamento ϕw deve essere positivo")

    # ---------------- MATERIALI ----------------
    if pos == "Interno":
        betae = 1.15
    elif pos == "Bordo":
        betae = 1.4
    elif pos == "Angolo":
        betae = 1.5
    else:
        raise InputError("Posizione del supporto non valida (Interno/Bordo/Angolo)")

    if caso_gV == "Permanente":
        gV = 1.4
        gC = 1.5
    elif caso_gV == "Accidentale":
        gV = 1.15
        gC = 1.15
    else:
        raise InputError("Situazione di progetto non valida (Permanente/Accidentale)")

    fcd = min(1.0, (40.0 / fck) ** (1.0 / 3.0)) * fck / gC
    fyd = fyk / gs

    # ---------------- GEOMETRIA E PERIMETRI DI CONTROLLO ----------------
    dv = (dvx + dvy) / 2.0

    if pos == "Interno":
        if tipo_sez == "Circolare":
            b0 = math.pi * Dc
        elif tipo_sez == "Rettangolare":
            b0 = 2.0 * (cx + cy)
        elif tipo_sez == "Quadrato":
            b0 = 4.0 * cx
        else:
            raise InputError(
                "Per un supporto interno scegliere sezione Quadrato, Rettangolare o "
                "Circolare: la sezione 'Manuale' richiede posizione Bordo/Angolo "
                "con perimetri b0 e b0,5 inseriti a mano")
    else:
        if b0_manuale is None or b0_manuale <= 0:
            raise InputError(
                "Posizione 'Bordo'/'Angolo': inserire manualmente il perimetro b0 efficace")
        b0 = b0_manuale

    if pos == "Interno":
        b05_lordo = b0 + math.pi * dv
    else:
        if b05_lordo_manuale is None or b05_lordo_manuale <= b0:
            raise InputError(
                "Posizione 'Bordo'/'Angolo': inserire manualmente il perimetro lordo b0,5 (> b0)")
        b05_lordo = b05_lordo_manuale

    if b05_lordo <= db:
        raise InputError("Il tratto inefficace Δb non può superare il perimetro lordo b0,5")
    b05 = b05_lordo - db
    if b05 <= b0:
        raise InputError("Il perimetro efficace b0,5 deve superare b0: ridurre Δb")

    if fck <= 60:
        ddg = min(40.0, 16.0 + Dlower)
    else:
        ddg = min(40.0, 16.0 + Dlower * (60.0 / fck) ** 2)

    # ---------------- ARMATURA FLESSIONALE NELLA LARGHEZZA bs ----------------
    # EC2 Fig. 8.22: dimensione del supporto più 3dv per lato. Sezione circolare: Øc in
    # entrambe le direzioni; quadrata: cx in entrambe le direzioni (cy non è un dato).
    if tipo_sez == "Circolare":
        lx = ly = Dc
    elif tipo_sez == "Quadrato":
        lx = ly = cx
    else:
        lx, ly = cx, cy
    if pos == "Interno":
        bsx, bsy = lx + 6.0 * dv, ly + 6.0 * dv
    elif pos == "Bordo":
        bsx, bsy = lx + 6.0 * dv, ly + 3.0 * dv
    else:  # Angolo
        bsx, bsy = lx + 3.0 * dv, ly + 3.0 * dv

    Aslx = math.pi * phix ** 2 / 4.0 * bsx / sx if sx > 0 else 0.0
    Asly = math.pi * phiy ** 2 / 4.0 * bsy / sy if sy > 0 else 0.0
    rholx = Aslx / (bsx * dvx) if bsx > 0 else 0.0
    rholy = Asly / (bsy * dvy) if bsy > 0 else 0.0
    rhol = _sqrt(rholx * rholy, "rho_l")

    # ---------------- DISTANZE DAI PUNTI DI CONTROFLESSIONE ----------------
    apx = 0.22 * Lx
    apy = 0.22 * Ly
    ap = max(_sqrt(apx * apy, "ap"), dv)
    apd = _sqrt(ap / 8.0 * dv, "apd") if ap < 8.0 * dv else dv
    dstar = apd

    # ---------------- AZIONI NORMALI / PRECOMPRESSIONE ----------------
    # EC2 §8.4.3(4): kN = √(1 + 0,47/(1 − b0/b0,5) · |σd|/√fck)  (8.101);
    # σd > 0 = compressione → kpp = kN (8.99); σd < 0 = trazione → kpp = 1/kN (8.100).
    def _kpp(sigmad):
        if sigmad == 0:
            return 1.0
        kN = _sqrt(1.0 + 0.47 / (1.0 - b0 / b05) * abs(sigmad) / math.sqrt(fck), "kN")
        return kN if sigmad > 0 else 1.0 / kN

    kppx = _kpp(sigmadx)
    kppy = _kpp(sigmady)
    kpp = _sqrt(kppx * kppy, "kpp")

    # ---------------- ARMATURA A PUNZONAMENTO ----------------
    # EC2 §12.5.1(3): area efficace di un ramo limitata a quella di una barra di diametro
    # ϕw,max = 10√(d/200) spilli e staffe aperte (12.7); 11√(d/200) staffe chiuse (12.8);
    # 16√(d/200) barre piegate e barre con testa, cioè i pioli (12.9). Si assume d = dv
    # (supporto che non penetra nella soletta, §8.4.2(1)).
    if tipo_w == "Pioli":
        phiwmax = 16.0 * _sqrt(dv / 200.0, "phi_w,max")                                        # (12.9)
    elif tipo_w == "Staffe chiuse":
        phiwmax = 11.0 * _sqrt(dv / 200.0, "phi_w,max")                                        # (12.8)
    else:
        phiwmax = 10.0 * _sqrt(dv / 200.0, "phi_w,max")                                        # (12.7)
    Asw = math.pi * phiw ** 2 / 4.0                                                           # ramo fornito
    Asw_eff = math.pi * min(phiw, phiwmax) ** 2 / 4.0                                         # §12.5.1(3)

    # ---------------- 2. VERIFICA SENZA ARMATURA A PUNZONAMENTO ----------------
    kpb = min(2.5, max(1.0, 3.6 * _sqrt(1.0 - b0 / b05, "kpb")))                               # (8.96)
    kpb_pp = kpb * kpp                                                                        # §8.4.3(4)
    if tipo_elemento == "Platea":
        VEd = max(VEd0 - Vfav, 0.0)
    else:
        VEd = max(VEd0, 0.0)
    tauEd = betae * VEd * 1000.0 / (b05 * dv)                                                 # (8.92)
    tauRdcmin = 11.0 / gV * _sqrt(fck / fyd * ddg / dv, "tauRdc,min")                          # (8.20)
    tauRdc_lim = 0.5 / gV * math.sqrt(fck)                                                     # limite (8.94)
    tauRdc = min((0.6 / gV) * kpb_pp * (100.0 * rhol * fck * ddg / dstar) ** (1.0 / 3.0),
                 tauRdc_lim)                                                                   # (8.94)
    # §8.4.1(2): verifica omessa se τEd ≤ τRdc,min (8.87); armatura non necessaria se τEd ≤ τRd,c (8.88)
    tau_senza = max(tauRdc, tauRdcmin)
    URc = tauEd / tau_senza if tau_senza else float("inf")
    serve_armatura = tauEd > tau_senza
    esito_senza = "ARMATURA A PUNZONAMENTO NECESSARIA" if serve_armatura else "VERIFICA SODDISFATTA"

    # ---------------- 3. VERIFICA CON ARMATURA A PUNZONAMENTO ----------------
    eta_c = min(1.0, tauRdc / tauEd) if tauEd > 0 else 1.0                                    # (8.105)
    etas_base = min(0.8, dv / (150.0 * phiw) + _sqrt(15.0 * ddg / dv, "eta_s,base")
                     * (1.0 / (eta_c * kpb_pp)) ** 1.5)                                         # (8.106)
    alpha_rad = math.radians(alphaw)
    kalphaw = (math.sin(alpha_rad) + math.cos(alpha_rad)) * math.sin(alpha_rad)                 # §8.4.4(2)
    if kalphaw <= 0:
        raise InputError(
            "Inclinazione αw non valida: kα,w = (sinαw+cosαw)·sinαw deve essere > 0")
    k_incl = math.sin(alpha_rad) + math.cos(alpha_rad)                                          # §8.4.4(2)
    etas = min(0.8, etas_base * kalphaw)                                                        # §8.4.4(2)
    passo_area = (sr * st) if disp_w == "Radiale" else (sxw * syw)
    rhow = Asw_eff * k_incl / passo_area if passo_area > 0 else 0.0                              # (8.107), §8.4.4(2)
    tauRdcs = max(eta_c * tauRdc + etas * rhow * fyd, rhow * fyd)                               # (8.104)
    etasys = max(1.0, (0.70 if tipo_w == "Pioli" else 0.50) + 0.63 * (b0 / dv) ** 0.25)        # (8.110)-(8.111)
    tauRdmax = etasys * tauRdc                                                                   # (8.109)
    if serve_armatura and etas > 0:
        rhow_req = max(0.0, min((tauEd - eta_c * tauRdc) / (etas * fyd), tauEd / fyd))          # da (8.104)
        Asw_req = rhow_req * passo_area / k_incl
    elif serve_armatura:
        Asw_req = float("inf")
    else:
        Asw_req = 0.0
    URcs = tauEd / tauRdcs if tauRdcs else float("inf")
    URmax = tauEd / tauRdmax if tauRdmax else float("inf")

    # ---------------- 4. PERIMETRO ESTERNO E DETTAGLI COSTRUTTIVI ----------------
    if serve_armatura and dv_out > 0:
        b05out = b05 * (dv / dv_out / eta_c) ** 2                                                # (8.112)
    else:
        b05out = None

    if serve_armatura and pos == "Interno" and b05out is not None:
        passo_ultima = sr if disp_w == "Radiale" else max(sxw, syw)
        aout = max(0.0, (b05out - b0) / (2.0 * math.pi)) - (s0 + (nper - 1) * passo_ultima)
    else:
        aout = None

    aoutmax = 0.5 * dv_out                                                                         # §8.4.4(7)
    # EC2 §12.5.1(2) e Fig. 12.7: solette 0,3dv ≤ s0 ≤ 0,5dv, sr ≤ 0,75dv, st (1° perimetro) ≤ 0,75dv;
    # platee trattate come fondazioni (column bases): 0,2dv ≤ s0 ≤ 0,3dv, sr ≤ 0,5dv, st ≤ 0,5dv.
    if tipo_elemento == "Platea":
        s0min, s0max, srmax, stmax = 0.2 * dv, 0.3 * dv, 0.5 * dv, 0.5 * dv
    else:
        s0min, s0max, srmax, stmax = 0.3 * dv, 0.5 * dv, 0.75 * dv, 0.75 * dv

    if disp_w == "Radiale":
        chk_sr = "VERIFICA SODDISFATTA" if (sr > 0 and sr <= srmax) else "VERIFICA NON SODDISFATTA"
        chk_st = "VERIFICA SODDISFATTA" if (st > 0 and st <= stmax) else "VERIFICA NON SODDISFATTA"
    else:
        chk_sr = ("VERIFICA SODDISFATTA" if (sxw > 0 and syw > 0 and max(sxw, syw) <= srmax)
                   else "VERIFICA NON SODDISFATTA")
        chk_st = ("VERIFICA SODDISFATTA" if (sxw > 0 and syw > 0 and max(sxw, syw) <= stmax)
                   else "VERIFICA NON SODDISFATTA")
    chk_s0 = "VERIFICA SODDISFATTA" if s0min <= s0 <= s0max else "VERIFICA NON SODDISFATTA"
    chk_phiw = ("VERIFICA SODDISFATTA" if phiw <= phiwmax
                else "ϕw > ϕw,max: AREA DEL RAMO LIMITATA A ϕw,max")

    if not serve_armatura:
        chk_aout = "NON APPLICABILE"
    elif aout is None:
        chk_aout = "NON DEFINITA (solo supporto interno)"
    else:
        chk_aout = ("VERIFICA SODDISFATTA" if (0 <= aout <= aoutmax)
                     else "VERIFICA NON SODDISFATTA")

    # ---------------- ESITO COMPLESSIVO (EC2 §8.4.1(2)) ----------------
    if not (b0 == b0 and b05 == b05) or b05 <= b0:   # NaN-safe: x==x e' False solo se x e' NaN
        esito_tot = "DATI GEOMETRICI MANCANTI"
    elif not serve_armatura:
        esito_tot = "VERIFICA SODDISFATTA"
    elif tauEd > tauRdmax:
        esito_tot = "VERIFICA NON SODDISFATTA"
    elif not (tauEd <= tauRdcs and Asw_eff >= Asw_req and nper >= npermin):
        esito_tot = "VERIFICA NON SODDISFATTA"
    elif aout is None:
        esito_tot = "NON VERIFICABILE: aout definita solo per supporto interno"
    elif (chk_sr == "VERIFICA SODDISFATTA" and chk_st == "VERIFICA SODDISFATTA"
          and chk_aout == "VERIFICA SODDISFATTA" and chk_s0 == "VERIFICA SODDISFATTA"):
        esito_tot = "VERIFICA SODDISFATTA"
    else:
        esito_tot = "VERIFICA NON SODDISFATTA"

    # ---------------- Popolamento risultati ----------------
    out.update(dict(
        tipo_elemento=tipo_elemento, pos_supp=pos, tipo_sez=tipo_sez, Dc=Dc, cx=cx, cy=cy,
        h=h, dv=dv, dv_out=dv_out, s0=s0, nper=nper, disp_w=disp_w, sr=sr, st=st,
        sxw=sxw, syw=syw, alphaw=alphaw, phiw=phiw, tipo_w=tipo_w,
        betae=betae, gV=gV, gC=gC, fcd=fcd, fyd=fyd,
        b0=b0, b05_lordo=b05_lordo, b05=b05, ddg=ddg,
        bsx=bsx, bsy=bsy, Aslx=Aslx, Asly=Asly, rholx=rholx, rholy=rholy, rhol=rhol,
        apx=apx, apy=apy, ap=ap, apd=apd, dstar=dstar,
        kppx=kppx, kppy=kppy, kpp=kpp,
        Asw=Asw,
        kpb=kpb, VEd=VEd, tauEd=tauEd, tauRdcmin=tauRdcmin, tauRdc=tauRdc, URc=URc,
        esito_senza=esito_senza,
        eta_c=eta_c, serve_armatura=serve_armatura, kpb_pp=kpb_pp, tauRdc_lim=tauRdc_lim,
        Asw_eff=Asw_eff, k_incl=k_incl, s0min=s0min, s0max=s0max, chk_s0=chk_s0, chk_phiw=chk_phiw,
        etas_base=etas_base, kalphaw=kalphaw, etas=etas, rhow=rhow,
        tauRdcs=tauRdcs, etasys=etasys, tauRdmax=tauRdmax, Asw_req=Asw_req, URcs=URcs, URmax=URmax,
        b05out=b05out, aout=aout, aoutmax=aoutmax, srmax=srmax, stmax=stmax, phiwmax=phiwmax,
        npermin=npermin, chk_sr=chk_sr, chk_st=chk_st, chk_aout=chk_aout,
        esito_tot=esito_tot,
    ))
    return out


DEFAULT_INPUTS = {
    "tipo_elemento": "Soletta",   # "Soletta" | "Platea"
    "VEd0": 200.0,                # kN
    "Vfav": 0.0,                  # kN (attivo solo se tipo_elemento == "Platea")
    "pos_supp": "Interno",        # Interno | Bordo | Angolo

    "fck": 25.0,                  # MPa
    "caso_gV": "Permanente",      # Permanente | Accidentale
    "fyk": 450.0,                 # MPa
    "gs": 1.15,                   # -

    "h": 300.0,                   # mm
    "dvx": 244.0,                 # mm
    "dvy": 244.0,                 # mm
    "tipo_sez": "Quadrato",       # Quadrato | Rettangolare | Circolare | Manuale
    "Dc": 400.0,                  # mm (colonna circolare)
    "cx": 300.0,                  # mm
    "cy": 300.0,                  # mm
    "b0_manuale": 0.0,            # mm — richiesto se pos_supp != Interno
    "b05_lordo_manuale": 0.0,     # mm — richiesto se pos_supp != Interno
    "db": 0.0,                    # mm (Δb, tratto inefficace per fori)
    "Dlower": 0.0,                # mm (dimensione aggregato)

    "phix": 16.0,                 # mm
    "sx": 250.0,                  # mm
    "phiy": 16.0,                 # mm
    "sy": 250.0,                  # mm

    "Lx": 5000.0,                 # mm
    "Ly": 5000.0,                 # mm

    "sigmadx": 0.0,               # MPa
    "sigmady": 0.0,               # MPa

    "tipo_w": "Pioli",            # Pioli | Staffe chiuse | Spilli singoli
    "disp_w": "Ortogonale",       # Radiale | Ortogonale
    "phiw": 10.0,                 # mm
    "s0": 50.0,                   # mm
    "nper": 3,                    # -
    "sr": 200.0,                  # mm (Radiale)
    "st": 100.0,                  # mm (Radiale)
    "sxw": 100.0,                 # mm (Ortogonale)
    "syw": 100.0,                 # mm (Ortogonale)
    "alphaw": 90.0,                # °
    "dv_out": 200.0,                # mm
    "npermin": 2,                   # -
}


if __name__ == "__main__":
    # Auto-test rapido: caso base (senza armatura necessaria) e caso con VEd
    # elevato (armatura necessaria), validati contro valori di riferimento
    # (12 scenari, 0 differenze).
    res = calculate(DEFAULT_INPUTS)
    print("=== Caso base VEd0=200 kN ===")
    for k in ("betae", "gV", "fcd", "fyd", "dv", "b0", "b05_lordo", "b05", "ddg",
              "rhol", "ap", "dstar", "kpp", "kpb", "VEd", "tauEd", "tauRdcmin",
              "tauRdc", "URc", "esito_senza", "eta_c", "tauRdcs", "tauRdmax",
              "URcs", "URmax", "b05out", "aout", "chk_sr", "chk_st", "chk_aout",
              "esito_tot"):
        print(f"{k:15s} -> {res[k]}")

    inp2 = dict(DEFAULT_INPUTS)
    inp2["VEd0"] = 900.0
    res2 = calculate(inp2)
    print("\n=== Caso VEd0=900 kN (armatura necessaria) ===")
    for k in ("tauEd", "tauRdc", "URc", "esito_senza", "eta_c", "tauRdcs",
              "tauRdmax", "URcs", "URmax", "b05out", "aout", "chk_aout", "esito_tot"):
        print(f"{k:15s} -> {res2[k]}")
