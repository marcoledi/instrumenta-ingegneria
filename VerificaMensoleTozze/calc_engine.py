# -*- coding: utf-8 -*-
"""Motore di calcolo delle mensole tozze in c.a. con modello tirante-puntone.

Riferimenti: NTC 2018 §4.1.2.3.7 (elementi tozzi), §4.1.2.3.5.1 [4.1.23] e
§4.1.2.3.5.2 (ν = 0,5); UNI EN 1992-1-1:2005 §6.2.2(6) (6.5)-(6.6N),
§6.5.2 (6.57N), §6.5.4 (6.60)-(6.61), Appendice J.3 e figura J.5.
Unità: mm, MPa, kN, gradi.
"""
import math


class InputError(Exception):
    pass


FORME = ('Rettangolare', 'Rastremata', 'Con smusso')
COEFFICIENTI = ('NTC 2018', 'EC2 raccomandati')
TIPI_STAFFE = ('Automatico', 'Orizzontali', 'Verticali')    # Automatico: criterio di EC2 J.3(2)-(3)

# EC2 §6.5.4(4), valori raccomandati: k1 per nodi compressi (6.60), k2 per nodi
# compressi-tesi con tiranti in una direzione (6.61).
K1_NODO = 1.0
K2_NODO = 0.85
# NTC 2018 §4.1.2.3.5.2: resistenza ridotta del calcestruzzo d'anima ν·fcd con ν = 0,5.
NU_NTC = 0.5
# ν′ adottato con l'opzione NTC: valore dichiarato dell'Appendice nazionale italiana
# all'EC2 (da confermare dal progettista: non presente nell'archivio normativo).
NU1_NTC = 0.83
# EC2 J.3(2) e J.3(3), valori raccomandati.
K1_STAFFE = 0.25
K2_STAFFE = 0.5
# Braccio interno del traliccio assunto pari a 0,8·d (come nell'impostazione di riferimento).
Z_SU_D = 0.8

DEFAULT_INPUTS = dict(
    forma='Rastremata', b=400.0, hc=400.0, hb=200.0, L=250.0, L1=100.0,
    ac=100.0, lc=150.0, bc=350.0, s=20.0, d1=50.0,
    VEd=700.0, HEd=70.0,
    fck=37.35, alpha_cc=0.85, gamma_c=1.5, fyk=450.0, gamma_s=1.15,
    coeff=COEFFICIENTI[0],
    n_t=4.0, phi_t=20.0, n_st=4.0, phi_st=10.0, bracci=2.0, tipo_staffe=TIPI_STAFFE[0])

NUMERICI = [k for k, v in DEFAULT_INPUTS.items() if isinstance(v, float)]


def _positivo(v, nome):
    if not v > 0:
        raise InputError(f'{nome} deve essere maggiore di zero')


def _intero(v, nome):
    if not float(v).is_integer() or v < 1:
        raise InputError(f'{nome} deve essere un numero intero maggiore o uguale a 1')


def altezza(inp, x):
    """Altezza della mensola alla distanza x dal filo del pilastro (mm)."""
    forma = inp['forma']; hc = inp['hc']; hb = inp['hb']; L = inp['L']
    if forma == 'Rettangolare':
        return hc
    x0 = inp['L1'] if forma == 'Con smusso' else 0.0
    if x <= x0:
        return hc
    return hc + (hb - hc) * min(1.0, (x - x0) / (L - x0))


# Classe massima del calcestruzzo: NTC 2018 §4.1, Tab. 4.1.I (classi fino a C90/105) ed EC2 §3.1.2 (fck ≤ 90 MPa).
FCK_MAX = 90.0
# Elementi compressi confrontati con il tirante nella gerarchia delle resistenze (NTC 2018 §4.1.2.3.7).
COMPRESSI = ('nodo2_puntone', 'nodo2_orizz', 'nodo1_piastra', 'nodo1_puntone', 'puntone')


def _gerarchia(raw, As):
    """Gerarchia delle resistenze Rs < (Rn, Rc), NTC 2018 §4.1.2.3.7.

    Le azioni VEd e HEd vengono amplificate dello stesso fattore λ (rapporto HEd/VEd costante)
    fino allo snervamento del tirante (Ft = As·fyd); a quel livello si calcola lo sfruttamento
    massimo di nodi e puntone. La gerarchia è rispettata se resta minore di 1.
    Restituisce (λ allo snervamento, sfruttamento massimo dei compressi) oppure (None, None)
    se il tirante non è teso.
    """
    def stato(lam):
        r = calculate({**raw, 'VEd': raw['VEd'] * lam, 'HEd': raw['HEd'] * lam}, _con_gerarchia=False)
        return r['As_req'] - As, r
    f1, r1 = stato(1.0)
    if r1['Ft'] <= 0:
        return None, None
    lo, hi = 1.0, 1.0
    if f1 < 0:
        while f1 < 0 and hi < 1e4:
            lo = hi; hi *= 2; f1, _ = stato(hi)
    else:
        while f1 >= 0 and lo > 1e-4:
            hi = lo; lo /= 2; f1, _ = stato(lo)
    for _ in range(60):                    # bisezione su λ (Ft cresce con λ)
        mid = (lo + hi) / 2
        if stato(mid)[0] < 0:
            lo = mid
        else:
            hi = mid
    _, ry = stato(hi)
    return hi, max(t['eta'] for t in ry['verifiche'] if t['key'] in COMPRESSI)


def calculate(raw, _con_gerarchia=True):
    inp = dict(DEFAULT_INPUTS)
    inp.update(raw)
    for k in NUMERICI:
        inp[k] = float(inp[k])
        if not math.isfinite(inp[k]):
            raise InputError(f'Valore non finito per {k}')
    forma = inp['forma']
    if forma not in FORME:
        raise InputError('Forma della mensola non valida')
    if inp['coeff'] not in COEFFICIENTI:
        raise InputError('Scelta dei coefficienti ν, ν′ non valida')
    if inp['tipo_staffe'] not in TIPI_STAFFE:
        raise InputError('Tipo di staffe non valido')
    if forma == 'Rettangolare':
        inp['hb'] = inp['hc']
    b = inp['b']; hc = inp['hc']; hb = inp['hb']; L = inp['L']; L1 = inp['L1']
    ac = inp['ac']; lc = inp['lc']; bc = inp['bc']; s = inp['s']; d1 = inp['d1']
    VEd = inp['VEd']; HEd = inp['HEd']
    fck = inp['fck']; alpha_cc = inp['alpha_cc']; gamma_c = inp['gamma_c']
    fyk = inp['fyk']; gamma_s = inp['gamma_s']
    for v, n in [(b, 'b'), (hc, 'hc'), (hb, 'hb'), (L, 'L'), (ac, 'ac'), (lc, 'lc'), (bc, 'bc'),
                 (d1, "d′"), (VEd, 'VEd'), (fck, 'fck'), (alpha_cc, 'αcc'), (gamma_c, 'γc'),
                 (fyk, 'fyk'), (gamma_s, 'γs'), (inp['phi_t'], 'ϕ tirante'), (inp['phi_st'], 'ϕ staffe')]:
        _positivo(v, n)
    if fck > FCK_MAX:
        raise InputError('fck deve essere al massimo 90 MPa (classe C90/105, NTC 2018 §4.1, Tab. 4.1.I)')
    if s < 0:
        raise InputError('s deve essere maggiore o uguale a zero')
    if hb > hc:
        raise InputError('hb non può superare hc')
    if forma == 'Con smusso' and not 0 <= L1 < L:
        raise InputError('Per la mensola con smusso deve essere 0 ≤ L1 < L')
    if d1 >= hc:
        raise InputError("d′ deve essere minore di hc")
    _intero(inp['n_t'], 'n barre del tirante')
    _intero(inp['n_st'], 'n staffe')
    _intero(inp['bracci'], 'n bracci delle staffe')

    # Materiali
    fcd = alpha_cc * fck / gamma_c
    fyd = fyk / gamma_s
    if inp['coeff'] == COEFFICIENTI[0]:
        nu1 = min(NU1_NTC, 1 - fck / 250)  # ν′ per nodi: 0,83 (Appendice nazionale) non oltre la (6.57N) di EC2
        nu = 0.6 * (1 - fck / 250)         # EC2 (6.6N): ν della (6.5); lo 0,5 di NTC §4.1.2.3.5.2 è della [4.1.28]
    else:
        nu1 = 1 - fck / 250                # EC2 (6.57N)
        nu = 0.6 * (1 - fck / 250)         # EC2 (6.6N)
    sigma_rd2 = K1_NODO * nu1 * fcd        # EC2 (6.60) nodo 2 CCC
    sigma_rd1 = K2_NODO * nu1 * fcd        # EC2 (6.61) nodo 1 CCT

    # Geometria del traliccio (EC2 J.3, figura J.5)
    a5 = VEd * 1000 / (b * sigma_rd2)
    a = ac + a5 / 2
    e = (d1 + s) * HEd / VEd
    a_p = a + e
    d = hc - d1
    z = Z_SU_D * d
    a4 = 2 * (d - z)
    if a_p <= 0:
        raise InputError("Il braccio a′ risulta non positivo: controllare HEd, s e d′")
    tan_t = z / a_p
    tan_eff = min(tan_t, 2.5)              # EC2 J.3(1): 1,0 ≤ tanθ ≤ 2,5
    theta = math.atan(tan_eff)
    tozza = tan_t >= 1.0 and ac < z        # EC2 J.3(1): ac < z0 e tanθ ≥ 1

    # Forze
    Fc4 = VEd / tan_eff
    Ft = Fc4 + HEd
    Fc = VEd / math.sin(theta)

    # Nodo 2 (CCC nel pilastro)
    a3 = a5 * math.sin(theta) + a4 * math.cos(theta)
    sc3 = Fc * 1000 / (a3 * b)
    sc4 = Fc4 * 1000 / (a4 * b)
    sc5 = VEd * 1000 / (a5 * b)

    # Nodo 1 (CCT sotto la piastra)
    FEd = math.hypot(VEd, HEd)
    alpha = math.atan(HEd / VEd)
    a1 = lc * math.cos(alpha)
    u = 2 * d1
    num = u - a1 * math.sin(alpha)
    if num <= 0:
        raise InputError("Nodo 1 non definito: u = 2·d′ troppo piccolo rispetto a lc·sinα")
    beta = math.atan(num / (a1 * math.cos(alpha)))
    a2 = num / math.sin(beta)
    a_star = a2 * math.sin(theta + beta)
    b_n1 = min(bc, b)                      # larghezza del nodo 1: la piastra non può superare la mensola
    sc1 = FEd * 1000 / (a1 * b_n1)
    sc2 = Fc * 1000 / (a_star * b_n1)

    # Tirante principale (EC2 §6.5.3)
    As = inp['n_t'] * math.pi * inp['phi_t'] ** 2 / 4
    As_req = max(Ft, 0.0) * 1000 / fyd

    # Taglio del calcestruzzo, NTC [4.1.23]; nullo con HEd di trazione (§4.1.2.3.5.1)
    k = min(1 + math.sqrt(200 / d), 2.0)
    rho1 = min(As / (b * d), 0.02)
    if HEd > 0:
        sigma_cp = 0.0
        VRdc = 0.0
    else:
        sigma_cp = min(-HEd * 1000 / (b * hc), 0.2 * fcd)
        vmin = 0.035 * k ** 1.5 * math.sqrt(fck)
        VRdc = max(0.18 * k * (100 * rho1 * fck) ** (1 / 3) / gamma_c + 0.15 * sigma_cp,
                   vmin + 0.15 * sigma_cp) * b * d / 1000

    # Armature secondarie (EC2 J.3(2)-(3))
    if inp['tipo_staffe'] == TIPI_STAFFE[0]:
        orizzontali = ac <= 0.5 * hc
    else:
        orizzontali = inp['tipo_staffe'] == TIPI_STAFFE[1]
    r = tan_eff
    if orizzontali:
        V1 = (4 - r) / (r + 3) * VEd
        V2 = (2 * r - 1) / (r + 3) * VEd
        Fwd = V2 / r
        Asw_min = K1_STAFFE * As
    else:
        V2 = max(0.0, VEd * (2 / r - 1) / 3)
        V1 = VEd - V2
        Fwd = V2
        Asw_min = K2_STAFFE * VEd * 1000 / fyd if VEd > VRdc else 0.0
    Asw = inp['n_st'] * inp['bracci'] * math.pi * inp['phi_st'] ** 2 / 4
    Asw_req = max(Fwd * 1000 / fyd, Asw_min)

    # Compressione del puntone, EC2 §6.2.2(6) (6.5)
    VRd_max = 0.5 * b * d * nu * fcd / 1000

    verifiche = [
        ('nodo2_puntone', 'Nodo 2 — faccia del puntone σc3', sc3, sigma_rd2, 'MPa'),
        ('nodo2_orizz', 'Nodo 2 — faccia orizzontale σc4', sc4, sigma_rd2, 'MPa'),
        ('nodo1_piastra', 'Nodo 1 — faccia della piastra σc1', sc1, sigma_rd1, 'MPa'),
        ('nodo1_puntone', 'Nodo 1 — faccia del puntone σc2', sc2, sigma_rd1, 'MPa'),
        ('puntone', 'Compressione del puntone VEd', VEd, VRd_max, 'kN'),
        ('tirante', 'Tirante principale As,req', As_req, As, 'mm²'),
        ('staffe', 'Staffe ' + ('orizzontali' if orizzontali else 'verticali') + ' Asw,req', Asw_req, Asw, 'mm²'),
    ]
    tabella = []
    for key, label, dom, cap, unit in verifiche:
        eta = dom / cap if cap > 0 else (0.0 if dom <= 0 else float('inf'))
        tabella.append(dict(key=key, label=label, domanda=dom, capacita=cap, unita=unit, eta=eta, ok=eta <= 1))
    eta_max = max(t['eta'] for t in tabella)
    governa = max(tabella, key=lambda t: t['eta'])['label']

    # Gerarchia delle resistenze, NTC 2018 §4.1.2.3.7: Rs < (Rn, Rc)
    lam_y = eta_gerarchia = None
    if _con_gerarchia:
        lam_y, eta_gerarchia = _gerarchia(inp, As) if Ft > 0 else (None, None)
        if eta_gerarchia is not None:
            tabella.append(dict(key='gerarchia', label='Gerarchia Rs < (Rn, Rc) — compressi allo snervamento del tirante',
                                domanda=eta_gerarchia, capacita=1.0, unita='—', eta=eta_gerarchia,
                                ok=eta_gerarchia < 1))

    avvisi = []
    if Ft <= 0:
        avvisi.append('Ft ≤ 0: il tirante risulta compresso, il nodo 1 non è più compresso-teso (CCT) e il '
                      'modello di EC2 J.3 (figura J.5) non è applicabile.')
    if tan_t > 2.5:
        avvisi.append(('tanθ = %.3f > 2,5: adottato tanθ = 2,5 (EC2 J.3(1)).' % tan_t).replace('.', ',', 1))
    if tan_t < 1:
        avvisi.append('tanθ < 1: la mensola non è tozza, modello di EC2 J.3 non applicabile.')
    if ac >= z:
        avvisi.append('ac ≥ z: carico oltre il braccio interno, mensola non tozza (EC2 J.3(1)).')
    if ac - lc / 2 < 0 or ac + lc / 2 > L:
        avvisi.append('La piastra di carico esce dallo sbalzo della mensola.')
    if bc > b:
        avvisi.append('La larghezza della piastra bc supera la larghezza b della mensola: '
                      'per il nodo 1 si adotta la larghezza b.')
    if altezza(inp, ac) <= d1 + a4:
        avvisi.append("Altezza della mensola sotto il carico insufficiente per il traliccio.")

    return dict(
        inp=inp, fcd=fcd, fyd=fyd, nu=nu, nu1=nu1, k1=K1_NODO, k2=K2_NODO,
        sigma_rd1=sigma_rd1, sigma_rd2=sigma_rd2,
        a5=a5, a=a, e=e, a_p=a_p, d=d, z=z, a4=a4, tan_theta=tan_t, tan_eff=tan_eff,
        theta=math.degrees(theta), tozza=tozza,
        Fc4=Fc4, Ft=Ft, Fc=Fc, a3=a3, sc3=sc3, sc4=sc4, sc5=sc5,
        FEd=FEd, alpha=math.degrees(alpha), a1=a1, u=u, beta=math.degrees(beta), a2=a2,
        a_star=a_star, b_n1=b_n1, sc1=sc1, sc2=sc2, As=As, As_req=As_req,
        lambda_y=lam_y, eta_gerarchia=eta_gerarchia,
        k=k, rho1=rho1, sigma_cp=sigma_cp, VRdc=VRdc,
        orizzontali=orizzontali, V1=V1, V2=V2, Fwd=Fwd, Asw_min=Asw_min, Asw=Asw, Asw_req=Asw_req,
        VRd_max=VRd_max, h_carico=altezza(inp, ac), h_bordo=inp['hb'],
        verifiche=tabella, eta_max=eta_max, governa=governa, avvisi=avvisi,
        ok=tozza and Ft > 0 and all(t['ok'] for t in tabella))
