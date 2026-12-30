"""Casi indipendenti per le formule di EC2:2024 §8.4.3-§8.4.4 riallineate al testo della norma
(revisione del 05/12/2026, richiesta PR01-R00x). Ogni grandezza è ricalcolata qui a mano,
senza usare calc_engine, e confrontata con il motore.

Uso: py -3 verifica_formule_2024.py   (esce con codice 1 se un controllo fallisce)
"""
import math
import sys

from calc_engine import DEFAULT_INPUTS, calculate

TOL = 1e-6
errori = []


def chk(nome, atteso, ottenuto, tol=TOL):
    ok = abs(atteso - ottenuto) <= tol * max(1.0, abs(atteso))
    print(f"{'PASS' if ok else 'FAIL'}  {nome}: atteso {atteso:.6g}, motore {ottenuto:.6g}")
    if not ok:
        errori.append(nome)


def mano(inp):
    """Ricalcolo indipendente (supporto interno quadrato, armatura ortogonale)."""
    gV, gC = (1.4, 1.5) if inp["caso_gV"] == "Permanente" else (1.15, 1.15)
    fck, fyd = inp["fck"], inp["fyk"] / inp["gs"]
    dv = (inp["dvx"] + inp["dvy"]) / 2
    b0 = 4 * inp["cx"]
    b05 = b0 + math.pi * dv - inp["db"]
    kpb = min(2.5, max(1.0, 3.6 * math.sqrt(1 - b0 / b05)))                         # (8.96)

    def kpp1(s):                                                                     # (8.99)-(8.101)
        if s == 0:
            return 1.0
        kN = math.sqrt(1 + 0.47 / (1 - b0 / b05) * abs(s) / math.sqrt(fck))
        return kN if s > 0 else 1 / kN
    kpp = math.sqrt(kpp1(inp["sigmadx"]) * kpp1(inp["sigmady"]))
    bs = inp["cx"] + 6 * dv                                                          # Fig. 8.22
    rhol = math.sqrt(math.pi * inp["phix"] ** 2 / 4 / inp["sx"] / dv
                     * math.pi * inp["phiy"] ** 2 / 4 / inp["sy"] / dv)              # dvx = dvy
    ddg = min(40.0, 16 + inp["Dlower"])
    ap = max(0.22 * math.sqrt(inp["Lx"] * inp["Ly"]), dv)
    dstar = math.sqrt(ap / 8 * dv) if ap < 8 * dv else dv
    VEd = inp["VEd0"] if inp["tipo_elemento"] == "Soletta" else inp["VEd0"] - inp["Vfav"]
    tauEd = 1.15 * VEd * 1000 / (b05 * dv)                                           # (8.92)
    tauRdc = min(0.6 / gV * kpb * kpp * (100 * rhol * fck * ddg / dstar) ** (1 / 3),
                 0.5 / gV * math.sqrt(fck))                                          # (8.94)
    etac = min(1.0, tauRdc / tauEd)                                                  # (8.105)
    ksys = 0.70 if inp["tipo_w"] == "Pioli" else 0.50
    etasys = max(1.0, ksys + 0.63 * (b0 / dv) ** 0.25)                               # (8.110)-(8.111)
    r = dict(kpb=kpb, kpp=kpp, tauEd=tauEd, tauRdc=tauRdc, eta_c=etac,
             tauRdmax=etasys * tauRdc, URmax=tauEd / (etasys * tauRdc))              # (8.109)
    if inp["dv_out"] > 0 and tauEd > tauRdc:
        r["b05out"] = b05 * (dv / inp["dv_out"] / etac) ** 2                          # (8.112)
    return r


casi = {
    "default": {},
    "VEd0 = 900 kN": {"VEd0": 900.0},
    "Staffe chiuse, VEd0 = 600 kN": {"VEd0": 600.0, "tipo_w": "Staffe chiuse"},
    "VEd0 = 400 kN (b0,5,out)": {"VEd0": 400.0},
    "σd = +2 MPa (compressione)": {"sigmadx": 2.0, "sigmady": 2.0},
    "σd = −2 MPa (trazione)": {"sigmadx": -2.0, "sigmady": -2.0},
    "fck = 90, limite superiore (8.94)": {"fck": 90.0, "phix": 26.0, "sx": 100.0, "phiy": 26.0, "sy": 100.0,
                                          "sigmadx": 10.0, "sigmady": 10.0},
}
for nome, mod in casi.items():
    inp = dict(DEFAULT_INPUTS, **mod)
    att, res = mano(inp), calculate(inp)
    print(f"--- {nome}")
    for k, v in att.items():
        chk(f"{nome} / {k}", v, res[k])

# Valori di controllo fissi (calcolati a mano il 05/12/2026)
res = calculate(dict(DEFAULT_INPUTS))
chk("default / kpb fisso", 2.2476, res["kpb"], 1e-4)
chk("VEd0 900 / URmax fisso", 1.525, calculate(dict(DEFAULT_INPUTS, VEd0=900.0))["URmax"], 1e-3)
chk("σd +2 / kpp fisso", 1.217, calculate(dict(DEFAULT_INPUTS, sigmadx=2.0, sigmady=2.0))["kpp"], 1e-3)
chk("σd −2 / kpp fisso", 0.821, calculate(dict(DEFAULT_INPUTS, sigmadx=-2.0, sigmady=-2.0))["kpp"], 1e-3)

res = calculate(dict(DEFAULT_INPUTS, **casi["fck = 90, limite superiore (8.94)"]))
chk("fck 90 / τRd,c = 0,5√fck/γV (limite attivo)", 0.5 / 1.4 * math.sqrt(90), res["tauRdc"])

# Fig. 12.7: limiti della prima fila e diametro massimo efficace
res = calculate(dict(DEFAULT_INPUTS, tipo_elemento="Platea"))
chk("Platea / s0,max = 0,3dv", 0.3 * 244, res["s0max"])
chk("Soletta / ϕw,max pioli = 16√(dv/200)", 16 * math.sqrt(244 / 200),
    calculate(dict(DEFAULT_INPUTS))["phiwmax"])
res = calculate(dict(DEFAULT_INPUTS, phiw=20.0, tipo_w="Spilli singoli"))
chk("ϕw 20 > ϕw,max: Asw,eff limitata", math.pi * (10 * math.sqrt(244 / 200)) ** 2 / 4, res["Asw_eff"])

print("\nESITO:", "FAIL " + ", ".join(errori) if errori else "PASS")
sys.exit(1 if errori else 0)
