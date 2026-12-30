# -*- coding: utf-8 -*-
"""
norme.py
Metadati delle formulazioni normative implementate in calc_engine.py:
nome, riferimento di norma, espressione in formato TeX (usata per generare
le immagini in assets/formule/), simboli coinvolti e note di applicabilità.

Questo modulo non esegue calcoli: è la "anagrafica" delle norme, condivisa
fra la GUI (scheda "Confronto normative"), il generatore di immagini
(tools/gen_formule.py) e l'esportazione della relazione di calcolo.
"""

# ---------------------------------------------------------------------------
# Formule NTC 2018 (schede di verifica)
# ---------------------------------------------------------------------------
FORMULE_NTC = [
    {
        "id": "ntc_vrdc",
        "titolo": "VRd,c — elementi senza armatura a taglio",
        "riferimento": "NTC 2018 §4.1.2.3.5.1, eq. [4.1.23] — EC2 §6.2.2",
        "tex": r"V_{Rd,c}=\mathrm{max}\left\{\left[\frac{0{,}18\,k\,(100\,\rho_l\,f_{ck})^{1/3}}"
               r"{\gamma_c}+0{,}15\,\sigma_{cp}\right];\ \left[v_{min}+0{,}15\,\sigma_{cp}\right]\right\}\,b_w\,d",
    },
    {
        "id": "ntc_vrsd",
        "titolo": "VRsd — resistenza lato acciaio",
        "riferimento": "NTC 2018 §4.1.2.3.5.2, eq. [4.1.27]",
        "tex": r"V_{Rsd}=0{,}9\,d\,\frac{A_{sw}}{s}\,f_{yd}\,"
               r"\left(\mathrm{ctg}\,\alpha+\mathrm{ctg}\,\theta\right)\,\mathrm{sen}\,\alpha",
    },
    {
        "id": "ntc_vrcd",
        "titolo": "VRcd — resistenza lato calcestruzzo",
        "riferimento": "NTC 2018 §4.1.2.3.5.2, eq. [4.1.28]",
        "tex": r"V_{Rcd}=0{,}9\,d\,b_w\,\alpha_c\,\nu\,f_{cd}\,"
               r"\frac{\mathrm{ctg}\,\alpha+\mathrm{ctg}\,\theta}{1+\mathrm{ctg}^2\theta}",
    },
    {
        "id": "ntc_vrd",
        "titolo": "VRd — resistenza a taglio della sezione armata",
        "riferimento": "NTC 2018 §4.1.2.3.5.2, eq. [4.1.29]",
        "tex": r"V_{Rd}=\mathrm{min}\left(V_{Rsd};\,V_{Rcd}\right)\ \geq\ V_{Ed,red}"
               r"\qquad 1\leq\mathrm{ctg}\,\theta\leq 2{,}5",
    },
]

# ---------------------------------------------------------------------------
# Grandezze derivate (scheda "Grandezze derivate")
# ---------------------------------------------------------------------------
FORMULE_DERIVATE = [
    {
        "id": "der_materiali",
        "titolo": "Resistenze di progetto",
        "riferimento": "NTC 2018 §4.1.2.1.1 e §11.3.2",
        "tex": r"f_{cd}=\frac{\alpha_{cc}\,f_{ck}}{\gamma_c}\qquad "
               r"f_{yd}=\frac{f_{yk}}{\gamma_s}\qquad d=h-c-\phi_w-\frac{\phi_l}{2}",
    },
    {
        "id": "der_parametri",
        "titolo": "Parametri della verifica senza armatura",
        "riferimento": "NTC 2018 eq. [4.1.23] — EC2 §6.2.2",
        "tex": r"k=1+\sqrt{\frac{200}{d}}\leq 2\qquad \rho_l=\frac{A_{sl}}{b_w\,d}\leq 0{,}02"
               r"\qquad \sigma_{cp}=\frac{N_{Ed}}{A_c}\leq 0{,}2\,f_{cd}",
    },
    {
        "id": "der_vmin",
        "titolo": "Resistenza minima e taglio ridotto",
        "riferimento": "NTC 2018 eq. [4.1.23] (vmin) e §4.1.2.3.5.1",
        "tex": r"v_{min}=0{,}035\,k^{3/2}\,\sqrt{f_{ck}}\qquad "
               r"V_{Ed,red}=V_{Ed}\cdot\frac{a_v}{2d}\quad(d\leq a_v\leq 2d)",
    },
    {
        "id": "der_alphac",
        "titolo": "Coefficiente αc per sforzo normale di compressione",
        "riferimento": "NTC 2018 §4.1.2.3.5.2 — Coefficiente αc in funzione della tensione σcp.",
        "tex": r"\alpha_c=\left\{1;\ 1+\frac{\sigma_{cp}}{f_{cd}};\ 1{,}25;\ "
               r"2{,}5\left(1-\frac{\sigma_{cp}}{f_{cd}}\right)\right\}",
    },
    {
        "id": "der_eps",
        "titolo": "Deformazioni per i Model Code e la SIA 262",
        "riferimento": "fib MC2010/2020 LoA II — SIA 262 §4.3.3",
        "tex": r"\varepsilon_x=\frac{\frac{M_{Ed}}{d}+V_{Ed}+0{,}5\,N_{Ed}}{2\,E_s\,A_{sl}}"
               r"\qquad \varepsilon_v=\frac{f_{yd}}{E_s}\cdot\frac{M_{Ed}}{M_{Rd}}",
    },
    {
        "id": "der_ddg",
        "titolo": "Parametro ddg (ingranamento degli inerti)",
        "riferimento": "EN 1992-1-1:2023 §8.2.1",
        "tex": r"d_{dg}=\mathrm{min}\left(40;\,16+d_g\right)\ \ (f_{ck}\leq 60)\qquad "
               r"d_{dg}=\mathrm{min}\left(40;\,16+d_g\left(\frac{60}{f_{ck}}\right)^{2}\right)",
    },
]

# ---------------------------------------------------------------------------
# Formulazioni messe a confronto (sezioni senza armatura a taglio)
# L'ordine corrisponde a quello restituito da calc_engine.calculate().
# ---------------------------------------------------------------------------
NORME_CONFRONTO = [
    {
        "id": "ec2_2005",
        "nome": "EC2 2005 / NTC 2018",
        "riferimento": "EN 1992-1-1:2005 §6.2.2 (6.2.a) — NTC 2018 eq. [4.1.23]",
        "tex": r"V_{Rd,c}=\mathrm{max}\left\{\left[\frac{0{,}18\,k\,(100\,\rho_l\,f_{ck})^{1/3}}{\gamma_c}"
               r"+0{,}15\,\sigma_{cp}\right];\ \left[v_{min}+0{,}15\,\sigma_{cp}\right]\right\}b_w\,d",
        "simboli": ["k", "rho_l", "fck", "gamma_c", "sigma_cp", "vmin", "bw", "d"],
        "note": "Formulazione semiempirica con effetto scala k e contributo dello sforzo normale. "
                "Base normativa italiana ed europea vigente.",
    },
    {
        "id": "ec2_2023",
        "nome": "EC2 EN 1992-1-1:2023",
        "riferimento": "UNI EN 1992-1-1:2024 §8.2.2, eq. (8.27)-(8.31), minimo (8.20), τEd = VEd/(bw·z) §8.2.1(3)",
        "tex": r"V_{Rd,c}=\mathrm{max}\left\{\frac{0{,}66}{\gamma_V}\left(100\,\rho_l\,f_{ck}\,"
               r"\frac{d_{dg}}{d}\right)^{1/3};\ \frac{11}{\gamma_V}\,\sqrt{\frac{f_{ck}}{f_{yd}}\,"
               r"\frac{d_{dg}}{d}}\right\}b_w\,z\quad d\rightarrow k_{vp}\,a_v,\ a_v=\sqrt{a_{cs}\,d/4}",
        "simboli": ["rho_l", "fck", "ddg", "d", "gammaV", "fyd", "bw"],
        "note": "Nuova generazione di Eurocodice: effetto scala legato a ddg (ingranamento degli "
                "inerti) e coefficiente parziale γV.",
    },
    {
        "id": "dm204",
        "nome": "Linee Guida ponti DM 204 / ANSFISA",
        "riferimento": "Linee Guida ponti esistenti (DM 204/2022) — ANSFISA",
        "tex": r"V_{Rd,c}=\frac{0{,}3\,\sqrt{f_{ck}}\,b_w\,d}{\gamma_c\left(1+0{,}0022\,d\right)}",
        "simboli": ["fck", "bw", "d", "gamma_c"],
        "note": "Espressione semplificata per la valutazione di ponti esistenti; l'effetto scala è "
                "governato dal termine (1+0,0022·d).",
    },
    {
        "id": "aci_momento",
        "nome": "ACI 318-14 (VEd·d/MEd)",
        "riferimento": "ACI 318-14 §22.5.5.1, Table 22.5.5.1 (SI), Vu·d/Mu ≤ 1; φ = 0,75 (§21.2.1)",
        "tex": r"\phi V_c=0{,}75\,\mathrm{min}\left\{\left(0{,}16\sqrt{f_{ck}}+17\,\rho_l\,\frac{V_{Ed}\,d}{M_{Ed}}\leq 1"
               r"\right);\ 0{,}29\sqrt{f_{ck}}\right\}b_w\,d",
        "simboli": ["fck", "rho_l", "VEd", "MEd", "d", "bw"],
        "note": "Richiede MEd > 0: il rapporto VEd·d/MEd misura il gradiente di sollecitazione. "
                "Se MEd = 0 la formulazione non è applicabile.",
    },
    {
        "id": "aci_semplificata",
        "nome": "ACI 318-14 semplificata",
        "riferimento": "ACI 318-14 §22.5.5.1 (espressione semplificata, SI); φ = 0,75 (§21.2.1)",
        "tex": r"\phi V_c=0{,}75\cdot 0{,}17\,\sqrt{f_{ck}}\ b_w\,d",
        "simboli": ["fck", "bw", "d"],
        "note": "Formula speditiva, indipendente da ρl e dall'effetto scala.",
    },
    {
        "id": "mc2010_loa1",
        "nome": "fib Model Code 2010 — LoA I",
        "riferimento": "fib Model Code 2010 §7.3.3.2 (LoA I, edizione definitiva 2013; z = 0,9d, √fck ≤ 8 MPa). Nell'archivio c'è solo la bozza fib Bulletin 56 (eq. 7.3-18: 200/(1000+1,3z)): non verificato",
        "tex": r"V_{Rd,c}=\mathrm{min}\left(\frac{180}{1000+1{,}25\,z};\ 0{,}15\right)"
               r"\frac{\sqrt{f_{ck}}}{\gamma_c}\,b_w\,z\quad\sqrt{f_{ck}}\leq 8",
        "simboli": ["d", "fck", "gamma_c", "bw"],
        "note": "Primo livello di approssimazione della Modified Compression Field Theory: "
                "dipende solo dall'altezza utile.",
    },
    {
        "id": "mc2010_loa2",
        "nome": "fib Model Code 2010 — LoA II",
        "riferimento": "fib Model Code 2010 §7.3.3.2 (εx eq. 7.3-23 del Bulletin 56 con NEd di trazione positivo, MEd ≥ VEd·z, z = 0,9d, √fck ≤ 8 MPa); coefficiente kdg da confermare sull'edizione definitiva",
        "tex": r"V_{Rd,c}=\frac{0{,}4}{1+1500\,\varepsilon_x}\cdot"
               r"\frac{1300}{1000+0{,}7\,k_{dg}\,z}\cdot\frac{\sqrt{f_{ck}}}{\gamma_c}\,b_w\,z"
               r"\qquad k_{dg}=\mathrm{max}\left(\frac{48}{16+d_g};\,1{,}15\right)",
        "simboli": ["epsilon_x", "dg", "d", "fck", "gamma_c", "bw"],
        "note": "Secondo livello: introduce la deformazione longitudinale εx e il diametro massimo "
                "dell'aggregato dg.",
    },
    {
        "id": "mc2020_loa1",
        "nome": "fib Model Code 2020 — LoA I",
        "riferimento": "fib Model Code 2020 (Level of Approximation I)",
        "tex": r"V_{Rd,c}=\frac{0{,}4}{1+750\,\frac{f_{yd}}{E_s}}\cdot"
               r"\frac{1300}{1000+1{,}25\,d}\cdot\frac{\sqrt{f_{ck}}}{\gamma_c}\,b_w\,d",
        "simboli": ["fyd", "Es", "d", "fck", "gamma_c", "bw"],
        "note": "Deformazione stimata a partire dallo snervamento dell'armatura longitudinale.",
    },
    {
        "id": "mc2020_loa2",
        "nome": "fib Model Code 2020 — LoA II",
        "riferimento": "fib Model Code 2020 (Level of Approximation II)",
        "tex": r"V_{Rd,c}=\frac{0{,}4}{1+1500\,\varepsilon_x}\cdot"
               r"\frac{1300}{1000+k_{dg}\,d}\cdot\frac{\sqrt{f_{ck}}}{\gamma_c}\,b_w\,d"
               r"\qquad k_{dg}=\mathrm{max}\left(\frac{32}{16+d_g};\,0{,}75\right)",
        "simboli": ["epsilon_x", "dg", "d", "fck", "gamma_c", "bw"],
        "note": "Aggiornamento del LoA II con nuova calibrazione del termine di ingranamento.",
    },
    {
        "id": "fd_p18_717",
        "nome": "FD P 18-717 — vmin solette",
        "riferimento": "FD P 18-717 (guida francese di applicazione dell'EC2)",
        "tex": r"V_{Rd,c}=\mathrm{max}\left\{\left[\frac{0{,}18\,k\,(100\,\rho_l\,f_{ck})^{1/3}}{\gamma_c}"
               r"+0{,}15\,\sigma_{cp}\right];\ \left[0{,}23\sqrt{f_{ck}}+0{,}15\,\sigma_{cp}\right]"
               r"\right\}b_w\,d",
        "simboli": ["k", "rho_l", "fck", "gamma_c", "sigma_cp", "bw", "d"],
        "note": "Variante EC2 con limite inferiore più favorevole, calibrato sulle solette.",
    },
    {
        "id": "sia_262",
        "nome": "SIA 262",
        "riferimento": "SIA 262:2013 §4.3.3.2",
        "tex": r"V_{Rd,c}=\frac{1}{1+\varepsilon_v\,d\,\frac{48}{16+d_g}}\cdot"
               r"\frac{0{,}3\,\sqrt{f_{ck}}}{\gamma_c}\,b_w\,d",
        "simboli": ["epsilon_v", "d", "dg", "fck", "gamma_c", "bw"],
        "note": "Richiede MRd > 0 per il calcolo di εv. Approccio svizzero basato sulla "
                "deformazione dell'armatura.",
    },
    {
        "id": "csa_a23_3",
        "nome": "CSA A23.3.04",
        "riferimento": "CSA A23.3-04 §11.3.6.2-3 (metodo semplificato, dv = max(0,9d; 0,72h), φc = 0,65)",
        "tex": r"V_c=0{,}65\,\lambda\,\frac{230}{1000+d_v}\,\sqrt{f_{ck}}\ b_w\,d_v",
        "simboli": ["lam_CSA", "d", "fck", "bw"],
        "note": "Metodo semplificato canadese: λ tiene conto della densità del calcestruzzo.",
    },
    {
        "id": "jsce_2007",
        "nome": "JSCE 2007",
        "riferimento": "JSCE Standard Specifications 2007 (Design): f'cd = fck/1,3, γb = 1,3",
        "tex": r"V_c=\mathrm{min}\left[\left(\frac{1000}{d}\right)^{0{,}25};1{,}5\right]\cdot"
               r"\mathrm{min}\left[(100\rho_l)^{1/3};1{,}5\right]\cdot"
               r"\mathrm{min}\left[0{,}2\,(f_{ck}/1{,}3)^{1/3};0{,}72\right]\frac{b_w\,d}{1{,}3}",
        "simboli": ["d", "rho_l", "fck", "bw"],
        "note": "Formulazione giapponese a fattori moltiplicativi, ciascuno con proprio limite "
                "superiore.",
    },
]

# Etichette dei simboli usate nel pannello "formule utilizzate" e nella relazione
SIMBOLI = {
    "k": ("k", "-", "coefficiente di effetto scala"),
    "rho_l": ("ρl", "-", "rapporto geometrico di armatura longitudinale"),
    "fck": ("fck", "MPa", "resistenza caratteristica a compressione del cls"),
    "fcd": ("fcd", "MPa", "resistenza di progetto del cls"),
    "fyd": ("fyd", "MPa", "resistenza di progetto dell'acciaio"),
    "Es": ("Es", "MPa", "modulo elastico dell'acciaio"),
    "gamma_c": ("γc", "-", "coefficiente parziale del calcestruzzo"),
    "gammaV": ("γV", "-", "coefficiente parziale EC2:2023"),
    "sigma_cp": ("σcp", "MPa", "tensione media di compressione"),
    "vmin": ("vmin", "MPa", "resistenza minima a taglio"),
    "bw": ("bw", "mm", "larghezza minima dell'anima"),
    "d": ("d", "mm", "altezza utile della sezione"),
    "dg": ("dg", "mm", "diametro massimo dell'aggregato"),
    "ddg": ("ddg", "mm", "parametro di ingranamento degli inerti"),
    "epsilon_x": ("εx", "-", "deformazione longitudinale media"),
    "epsilon_v": ("εv", "-", "deformazione dell'armatura (SIA 262)"),
    "VEd": ("VEd", "kN", "taglio di progetto"),
    "MEd": ("MEd", "kNm", "momento flettente di progetto"),
    "lam_CSA": ("λ", "-", "fattore di densità del calcestruzzo (CSA)"),
}

# Mappa id -> dizionario, comoda per le ricerche
NORME_BY_ID = {n["id"]: n for n in NORME_CONFRONTO}

TUTTE_LE_FORMULE = FORMULE_NTC + FORMULE_DERIVATE + NORME_CONFRONTO
