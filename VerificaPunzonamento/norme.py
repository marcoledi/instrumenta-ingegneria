# -*- coding: utf-8 -*-
"""
norme.py
Formule di riferimento (UNI EN 1992-1-1:2024 §8.4 e §12.5) mostrate come
immagini nelle schede e nella relazione. Le espressioni TeX vengono
trasformate in PNG da tools/gen_formule.py (solo in fase di sviluppo).
"""

FORMULE_SENZA_ARMATURA = [
    {"id": "p_tauEd", "titolo": "Tensione di punzonamento",
     "riferimento": "EC2 (8.92)",
     "tex": r"\tau_{Ed}=\frac{\beta_e\,V_{Ed}}{b_{0,5}\,d_v}"},
    {"id": "p_kpb", "titolo": "Incremento del gradiente di punzonamento",
     "riferimento": "EC2 (8.96), (8.99)-(8.102): kpp = kN compressione, 1/kN trazione",
     "tex": r"1{,}0\leq k_{pb}=3{,}6\sqrt{1-\frac{b_0}{b_{0,5}}}\leq 2{,}5"
            r"\qquad k_N=\sqrt{1+\frac{0{,}47}{1-b_0/b_{0,5}}\,\frac{|\sigma_d|}{\sqrt{f_{ck}}}}"},
    {"id": "p_tauRdc", "titolo": "Resistenza senza armatura a punzonamento",
     "riferimento": "EC2 (8.94)",
     "tex": r"\tau_{Rd,c}=\frac{0{,}6}{\gamma_V}\,k_{pb}\,k_{pp}"
            r"\left(100\,\rho_l\,f_{ck}\,\frac{d_{dg}}{d^{*}}\right)^{1/3}\leq\frac{0{,}5}{\gamma_V}\sqrt{f_{ck}}"},
    {"id": "p_tauRdcmin", "titolo": "Resistenza minima",
     "riferimento": "EC2 (8.20): verifica omessa se τEd ≤ τRd,c,min (8.87)",
     "tex": r"\tau_{Rd,c,min}=\frac{11}{\gamma_V}\sqrt{\frac{f_{ck}}{f_{yd}}\,\frac{d_{dg}}{d_v}}"},
]

FORMULE_CON_ARMATURA = [
    {"id": "p_c", "titolo": "Contributo del calcestruzzo",
     "riferimento": "EC2 (8.105)",
     "tex": r"\eta_c=\frac{\tau_{Rd,c}}{\tau_{Ed}}"},
    {"id": "p_etas", "titolo": "Coefficiente efficace dell'armatura",
     "riferimento": "EC2 (8.106), 8.4.4(2)",
     "tex": r"\eta_s=\mathrm{min}\left\{0{,}8;\ \left[\frac{d_v}{150\,\phi_w}+\sqrt{\frac{15\,d_{dg}}{d_v}}"
            r"\left(\frac{1}{\eta_c\,k_{pb}}\right)^{3/2}\right]k_{\alpha,w}\right\}"
            r"\qquad k_{\alpha,w}=(\sin\alpha_w+\cos\alpha_w)\sin\alpha_w"},
    {"id": "p_tauRdcs", "titolo": "Resistenza con armatura a punzonamento",
     "riferimento": "EC2 (8.104), (8.107), 8.4.4(2); Asw limitata a ϕw,max (12.5.1(3))",
     "tex": r"\tau_{Rd,cs}=\eta_c\,\tau_{Rd,c}+\eta_s\,\rho_w\,f_{yd}\geq\rho_w\,f_{yd}"
            r"\qquad \rho_w=\frac{A_{sw}\,(\sin\alpha_w+\cos\alpha_w)}{s_r\,s_t}"},
    {"id": "p_tauRdmax", "titolo": "Resistenza massima",
     "riferimento": "EC2 (8.109)-(8.111)",
     "tex": r"\tau_{Rd,max}=\eta_{sys}\,\tau_{Rd,c}"
            r"\qquad \eta_{sys}=k_{sys}+0{,}63\left(\frac{b_0}{d_v}\right)^{1/4}\geq 1{,}0"
            r"\quad k_{sys}=0{,}70\ (\mathrm{pioli}),\ 0{,}50\ (\mathrm{staffe,\ spilli})"},
    {"id": "p_Aswreq", "titolo": "Area di armatura richiesta per ramo",
     "riferimento": "EC2 (8.104)",
     "tex": r"A_{sw,req}=\mathrm{min}\left\{\frac{\tau_{Ed}-\eta_c\,\tau_{Rd,c}}{\eta_s\,f_{yd}};"
            r"\ \frac{\tau_{Ed}}{f_{yd}}\right\}\frac{s_r\,s_t}{\sin\alpha_w+\cos\alpha_w}"},
    {"id": "p_b05out", "titolo": "Perimetro esterno oltre il quale non serve armatura",
     "riferimento": "EC2 (8.112), 8.4.4(7)",
     "tex": r"b_{0,5,out}=b_{0,5}\left(\frac{d_v}{d_{v,out}}\,\frac{1}{\eta_c}\right)^{2}"
            r"\qquad a_{out}=\frac{b_{0,5,out}-b_0}{2\pi}-\left[s_0+(n_{per}-1)\,s_r\right]"},
]

TUTTE_LE_FORMULE = FORMULE_SENZA_ARMATURA + FORMULE_CON_ARMATURA
