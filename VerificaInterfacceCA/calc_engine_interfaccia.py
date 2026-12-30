# -*- coding: utf-8 -*-
"""Motore di verifica dell'interfaccia fra calcestruzzi gettati in tempi diversi.

Riferimento: UNI EN 1992-1-1:2024 §8.2.6 (formule 8.73-8.76, tabella 8.2) e §5.1.6 (5.3)-(5.4).
"""
import math

class InputError(Exception):
    pass

# Tabella 8.2 UNI EN 1992-1-1:2024: cv1, μv, cv2, kv, kdowel
SURFACES = {
    'MOLTO LISCIA': (0.01, 0.5, 0.0, 0.0, 1.5),
    'LISCIA': (0.08, 0.6, 0.0, 0.5, 1.1),
    'RUVIDA': (0.15, 0.7, 0.08, 0.5, 0.9),
    'MOLTO RUVIDA': (0.19, 0.9, 0.15, 0.5, 0.9),
    'DENTATA': (0.37, 0.9, 0.0, 0.0, 0.0),
}
FCK_REF = 40.0  # EC2:2024 §5.1.6(1) Nota: fck,ref = 40 MPa salvo Appendice Nazionale

# ktc (EC2:2024 §5.1.6(1), Nota): 1,00 o 0,85; valore iniziale cautelativo 0,85.
# k_denti = Ai,denti/Ai: quota di superficie efficace dei denti (Tab. 8.2 nota b, Fig. 8.14-8.15c);
# usato solo per la superficie DENTATA, 1,0 = area intera (comportamento delle versioni precedenti).
DEFAULT_COMMON = dict(v_direct=0.0, VEd=200.0, sigma_n=0.0, fck=20.0,
                      ktc=0.85, gamma_c=1.5,
                      fyk=450.0, gamma_s=1.15, surface='LISCIA',
                      phi=16.0, n=6.0, alpha=90.0, k_denti=1.0)
DEFAULT_SURFACE = dict(DEFAULT_COMMON, a=1000.0, b=1610.0, nx=2, ny=3, sx=500.0, sy=500.0)
DEFAULT_BEAM = dict(DEFAULT_COMMON, beta=1.0, bi=1610.0, h=220.0,
                    c_eff=30.0, s=1000.0, z=0.0)  # z = 0: braccio automatico 0,9d (INT-D3)

# Limiti di applicabilità dichiarati in GUI e relazione (rilievo INT-D4)
LIMITI_NON_IMPLEMENTATI = [
    'Formula (8.77) di §8.2.6(7) per armatura non ancorata per fyd (getti di completamento): non implementata; '
    'gli spinotti e i bracci sono assunti ancorati per σsd = fyd.',
    '§8.2.6(8) giunti sigillati fra elementi prefabbricati potenzialmente fessurati (cv1 = 0 o valori ridotti): non implementato.',
    '§8.2.6(9) passi massimi delle barre nelle solette composte (2,5h ≤ 300 mm; 5h ≤ 750 mm) e armatura minima '
    'di bordo (8.78): non controllati.',
    '§8.2.6(10) metodo a gradini: non implementato; la verifica è puntuale con le azioni assegnate.',
]

def _positive(v, name):
    if v <= 0:
        raise InputError(f'{name} deve essere maggiore di zero')

def _ktc(inp):
    """ktc da input; i progetti precedenti senza ktc usano αcc (stesso ruolo di riduzione per carichi di lunga durata)."""
    if 'ktc' in inp: return float(inp['ktc'])
    if 'alpha_cc' in inp: return float(inp['alpha_cc'])
    return DEFAULT_COMMON['ktc']

def calculate(inp, mode):
    avvisi = []
    fck=float(inp['fck']); ktc=_ktc(inp); gamma_c=float(inp['gamma_c'])
    fyk=float(inp['fyk']); gamma_s=float(inp['gamma_s'])
    phi=float(inp['phi']); n=float(inp['n']); alpha=float(inp['alpha'])
    k_denti=float(inp.get('k_denti', 1.0))
    if mode=='surface' and 'nx' in inp:
        nx=float(inp['nx']);ny=float(inp['ny'])
        if not nx.is_integer() or not ny.is_integer() or not 1<=nx<=500 or not 1<=ny<=500:raise InputError('nx e ny devono essere interi da 1 a 500')
        sx=float(inp['sx']);sy=float(inp['sy'])
        _positive(sx,'sx');_positive(sy,'sy')
        if (nx-1)*sx+phi>float(inp['a']) or (ny-1)*sy+phi>float(inp['b']):raise InputError('La griglia di spinotti non rientra nella superficie: ridurre numero o passi')
        n=nx*ny
    if not float(n).is_integer():raise InputError('Il numero di spinotti o bracci deve essere intero')
    VEd=float(inp['VEd']); v_direct=float(inp['v_direct']); sigma_n=float(inp['sigma_n'])
    for v,nm in [(fck,'fck'),(gamma_c,'gamma_c'),(fyk,'fyk'),(gamma_s,'gamma_s'),(phi,'diametro'),(n,'numero elementi')]: _positive(v,nm)
    # INT-04: ktc nell'intervallo (0; 1] (EC2:2024 §5.1.6(1), Nota: 1,00 oppure 0,85)
    if not 0 < ktc <= 1: raise InputError('ktc deve essere compreso fra 0 (escluso) e 1')
    if v_direct < 0: raise InputError('τEdi diretto deve essere ≥ 0 (0 = ricavato da VEd)')
    # INT-01: il verso del taglio non conta per l'interfaccia; si usa |VEd|
    if VEd < 0:
        avvisi.append(f'VEd negativo: verificato con il valore assoluto |VEd| = {abs(VEd):g} kN')
        VEd = abs(VEd)
    # §8.2.6(5): 35° ≤ α ≤ 135°; superficie molto liscia 35° ≤ α ≤ 90° (Fig. 8.15b)
    if not 35 <= alpha <= 135: raise InputError('α deve essere compreso tra 35° e 135°')
    surface=str(inp['surface']).upper()
    if surface not in SURFACES: raise InputError('Classe superficie non valida')
    cv1, mu, cv2, kv, kdowel = SURFACES[surface]
    if surface == 'MOLTO LISCIA' and alpha > 90: raise InputError('Per superficie molto liscia α deve essere ≤ 90°')
    # Tab. 8.2 nota a: con trazione normale all'interfaccia cv1 = 0
    if sigma_n < 0: cv1 = 0.0
    # INT-D2: Tab. 8.2 nota b, coefficienti della superficie dentata applicati all'area dei denti
    if surface == 'DENTATA':
        if not 0 < k_denti <= 1: raise InputError('Ai,denti/Ai deve essere compreso fra 0 (escluso) e 1')
    else:
        k_denti = 1.0
    # INT-D1: EC2:2024 (5.3)-(5.4) fcd = ηcc·ktc·fck/γC, ηcc = (fck,ref/fck)^(1/3) ≤ 1
    eta_cc=min(1.0,(FCK_REF/fck)**(1/3))
    fcd=eta_cc*ktc*fck/gamma_c
    fyd=fyk/gamma_s
    Asi=n*math.pi*phi**2/4
    if mode == 'surface':
        a=float(inp['a']); b=float(inp['b']); _positive(a,'a'); _positive(b,'b')
        Ai_lorda=a*b; d=z=None; beta=1.0; bi=b; s=None
        Ai=k_denti*Ai_lorda
        tau_auto=VEd*1000/Ai                       # (8.74)
    elif mode == 'beam':
        beta=float(inp['beta']); bi=float(inp['bi']); h=float(inp['h']); c_eff=float(inp['c_eff']); s=float(inp['s'])
        for v,nm in [(beta,'β'),(bi,'bi'),(h,'h'),(s,'s')]: _positive(v,nm)
        if c_eff < 0 or c_eff >= h: raise InputError('c_eff deve essere ≥ 0 e < h')
        d=h-c_eff; Ai_lorda=bi*s
        # INT-D3: z della sezione composta (8.75); facoltativo, 0 = approssimazione 0,9d
        z_in=float(inp.get('z',0.0) or 0.0)
        if z_in < 0: raise InputError('z deve essere ≥ 0 (0 = 0,9d)')
        if z_in > d: raise InputError('z non può superare d = h − c_eff')
        z=z_in if z_in>0 else 0.9*d
        Ai=k_denti*Ai_lorda
        tau_auto=beta*VEd*1000/(z*bi*k_denti)      # (8.75), riferita all'area dei denti
    else: raise InputError('Modalità non valida')
    rho=Asi/Ai
    ar=math.radians(alpha)
    cohesion=cv1*math.sqrt(fck)/gamma_c
    friction=mu*max(0.0,min(sigma_n,0.60*fcd))     # §8.2.6(5): σn ≤ 0,60 fcd; trazione: μv·σn = 0
    steel=rho*fyd*(mu*math.sin(ar)+math.cos(ar))
    tau_base=max(0.0,cohesion+friction+steel)      # (8.76) primo membro
    tau_max=max(0.0,0.30*fcd+rho*fyd*math.cos(ar)) # (8.76) limite superiore, non negativo (INT-03)
    tau_R=min(tau_base,tau_max)                    # (8.76)
    tau_E=v_direct if v_direct>0 else tau_auto
    VR=tau_R*Ai/1000 if mode=='surface' else tau_R*bi*k_denti*z/(1000*beta)
    idx=tau_E/tau_R if tau_R>0 else (0.0 if tau_E==0 else float('inf'))   # (8.73)
    # INT-02: armatura richiesta come intervallo ammissibile di ρi per le due condizioni lineari
    #   A + ρ·d1 ≥ τE  (resistenza)   e   B + ρ·d2 ≥ τE  (limite superiore)
    lo, hi = 0.0, float('inf')
    for A_, d_ in ((cohesion+friction, fyd*(mu*math.sin(ar)+math.cos(ar))), (0.30*fcd, fyd*math.cos(ar))):
        if abs(d_) < 1e-12:
            if A_ < tau_E: lo = float('inf')
        elif d_ > 0:
            lo = max(lo, (tau_E-A_)/d_)
        else:
            hi = min(hi, (A_-tau_E)/(-d_))
    lo = max(0.0, lo)
    ottenibile = lo <= hi and math.isfinite(lo)
    Asi_req = lo*Ai if ottenibile else None
    Asi_lim = hi*Ai if ottenibile and math.isfinite(hi) else None
    if not ottenibile:
        avvisi.append('Nessuna armatura con questa inclinazione soddisfa la (8.76): modificare α, superficie o azioni')
    elif Asi_lim is not None:
        avvisi.append(f'Con α > 90° il limite superiore decresce con ρi: Asi non deve superare {Asi_lim:.0f} mm²')
    # INT-06: valore limite diretto, non proporzionale
    if mode=='surface':
        n_req = None if Asi_req is None else math.ceil(Asi_req/(math.pi*phi**2/4)-1e-9)
        s_max = None
    else:
        n_req = None
        # Ai = bi·s e τEdi indipendente da s: ρi,req·bi·k_denti·s ≤ Asi
        s_max = None if (Asi_req is None or Asi_req<=0) else Asi/(lo*bi*k_denti)
    return dict(mode=mode,fcd=fcd,eta_cc=eta_cc,ktc=ktc,fyd=fyd,Ai_lorda=Ai_lorda,k_denti=k_denti,Ai=Ai,d=d,z=z,Asi=Asi,rho=rho,
                cv1=cv1,mu=mu,cv2=cv2,kv=kv,kdowel=kdowel,tau_E=tau_E,cohesion=cohesion,
                friction=friction,steel=steel,tau_base=tau_base,tau_max=tau_max,tau_R=tau_R,
                VR=VR,index=idx,ok=idx<=1,upper_ok=tau_E<=tau_max,Asi_req=Asi_req,Asi_lim=Asi_lim,
                n_req=n_req,s_max=s_max,avvisi=avvisi)
