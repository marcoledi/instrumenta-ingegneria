# -*- coding: utf-8 -*-
"""
schema.py
Geometria dello SCHEMA (pianta e sezione del supporto) calcolata a partire dai
risultati di calc_engine.calculate(). Solo funzioni pure: nessuna dipendenza
da Tkinter, quindi testabili senza interfaccia grafica.

Sistema di riferimento: origine nel centro del supporto, x verso destra,
y verso l'alto, unità in mm.

Perimetri di controllo: forma EC2 (rettangolo con angoli arrotondati di raggio
pari alla distanza dal filo pilastro; cerchio per colonna circolare). Il perimetro di un
contorno a distanza a dal filo vale b0 + 2·π·a: per questo b0,5 sta a 0,5·dv
e b0,5,out a (b0,5,out − b0)/(2π).
"""
import math

def bordi_liberi(res):
    """Schema senza sbalzi: bordo sinistro e, all'angolo, bordo inferiore."""
    hx,hy,_=semi_dimensioni_supporto(res)
    return (-hx if res['pos_supp']!='Interno' else None,
            -hy if res['pos_supp']=='Angolo' else None)

def segmenti_interni(poligono,res):
    """Contorno aperto: taglia i segmenti senza aggiungere chiusure sui bordi."""
    xmin,ymin=bordi_liberi(res);out=[]
    for p,q in zip(poligono,poligono[1:]+poligono[:1]):
        x0,y0=p;x1,y1=q;t0,t1=0.,1.
        for a,delta,minimum in ((x0,x1-x0,xmin),(y0,y1-y0,ymin)):
            if minimum is None:continue
            if abs(delta)<1e-12:
                if a<minimum-1e-8:t1=-1;break
            elif delta>0:t0=max(t0,(minimum-a)/delta)
            else:t1=min(t1,(minimum-a)/delta)
        if t0<=t1 and t1>=0 and t0<=1:
            t0=max(0,t0);t1=min(1,t1)
            a=(x0+(x1-x0)*t0,y0+(y1-y0)*t0);b=(x0+(x1-x0)*t1,y0+(y1-y0)*t1)
            # A segment lying on the free edge is not a resisting control perimeter.
            if xmin is not None and abs(a[0]-xmin)<1e-7 and abs(b[0]-xmin)<1e-7:continue
            if ymin is not None and abs(a[1]-ymin)<1e-7 and abs(b[1]-ymin)<1e-7:continue
            if math.dist(a,b)>1e-7:out.append((a,b))
    return out

def punto_interno(pt,res):
    xmin,ymin=bordi_liberi(res)
    return (xmin is None or pt[0]>xmin+1e-7) and (ymin is None or pt[1]>ymin+1e-7)


def semi_dimensioni_supporto(res: dict) -> tuple:
    """(hx, hy, circolare): semidimensioni del supporto e flag colonna circolare."""
    if res["tipo_sez"] == "Circolare":
        r = res["Dc"] / 2.0
        return r, r, True
    return res["cx"] / 2.0, res["cy"] / 2.0, False


def contorno_offset(hx: float, hy: float, circolare: bool, a: float, n_arco: int = 16) -> list:
    """
    Poligono chiuso del contorno a distanza a dal filo del supporto:
    rettangolo con angoli arrotondati (raggio a) oppure cerchio (raggio R + a).
    """
    if circolare:
        r = hx + a
        n = max(24, 4 * n_arco)
        return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))
                for i in range(n)]
    if a <= 1e-9:
        return [(hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy)]
    pts = []
    # quattro angoli, percorsi in senso antiorario a partire dall'angolo in alto a destra
    centri = [(hx, hy, 0.0), (-hx, hy, 90.0), (-hx, -hy, 180.0), (hx, -hy, 270.0)]
    for cx, cy, ang0 in centri:
        for i in range(n_arco + 1):
            t = math.radians(ang0 + 90.0 * i / n_arco)
            pts.append((cx + a * math.cos(t), cy + a * math.sin(t)))
    return pts


def punti_equispaziati(poligono: list, n: int) -> list:
    """n punti equidistanti (in lunghezza d'arco) lungo un poligono chiuso."""
    if n <= 0 or len(poligono) < 2:
        return []
    chiuso = poligono + [poligono[0]]
    lung = [0.0]
    for (x0, y0), (x1, y1) in zip(chiuso[:-1], chiuso[1:]):
        lung.append(lung[-1] + math.hypot(x1 - x0, y1 - y0))
    tot = lung[-1]
    if tot <= 0:
        return []
    out, j = [], 0
    for i in range(n):
        s = tot * i / n
        while j < len(lung) - 2 and lung[j + 1] < s:
            j += 1
        seg = lung[j + 1] - lung[j]
        t = 0.0 if seg <= 0 else (s - lung[j]) / seg
        (x0, y0), (x1, y1) = chiuso[j], chiuso[j + 1]
        out.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0)))
    return out


def passo_file(res: dict) -> tuple:
    """Interasse fra le file (mm) lungo x e y: sr se Radiale, sxw/syw se Ortogonale."""
    if res["disp_w"] == "Radiale":
        return res["sr"], res["sr"]
    return res["sxw"], res["syw"]


def offset_esterno(res: dict):
    """Distanza di b0,5,out dal filo del supporto (None se non e' richiesta armatura)."""
    if res.get("b05out") is None:
        return None
    if res['pos_supp']=='Interno':return max(0.0, (res["b05out"] - res["b0"]) / (2.0 * math.pi))
    # Reconstruct a graphical offset from the length of the open, clipped curve.
    # This does not change b0/b05 or the manual-perimeter calculation.
    hx,hy,circ=semi_dimensioni_supporto(res)
    def length(a):return sum(math.dist(p,q) for p,q in segmenti_interni(contorno_offset(hx,hy,circ,a,48),res))
    target=res['b05out']
    if target<length(0):return None
    lo,hi=0.,max(res['dv'],hx,hy,1.)
    for _ in range(25):
        if length(hi)>=target:break
        hi*=2
    else:return None
    for _ in range(45):
        mid=(lo+hi)/2
        if length(mid)<target:lo=mid
        else:hi=mid
    return (lo+hi)/2


def geometria_pianta(res: dict) -> dict:
    """
    Geometria della pianta:
      supporto            poligono del filo del supporto
      perimetro_b05       contorno a 0,5·dv
      perimetro_out       contorno a b0,5,out (None se non richiesta armatura)
      file                lista di dict(offset, anello=poligono, punti=[(x,y)...])
      estensione          (ex, ey) semi-estensione del riquadro di soletta/platea
    """
    hx, hy, circ = semi_dimensioni_supporto(res)
    dv = res["dv"]
    s0, nper = res["s0"], int(round(res["nper"]))
    sx_, sy_ = passo_file(res)

    supporto = contorno_offset(hx, hy, circ, 0.0)
    b05 = contorno_offset(hx, hy, circ, 0.5 * dv)
    a_out = offset_esterno(res)
    out = contorno_offset(hx, hy, circ, a_out) if a_out is not None else None

    file_ = []
    valide = nper > 0 and ((res["disp_w"] == "Radiale" and res["sr"] > 0 and res["st"] > 0) or
                           (res["disp_w"] == "Ortogonale" and res["sxw"] > 0 and res["syw"] > 0))
    ultimo_off_x = ultimo_off_y = 0.0
    if valide:
        for k in range(min(nper, 12)):
            if res["disp_w"] == "Radiale":
                a = s0 + k * res["sr"]
                anello = contorno_offset(hx, hy, circ, a)
                n = int(min(48, max(4, round((res["b0"] + 2 * math.pi * a) / res["st"]))))
                punti = punti_equispaziati(anello, n)
                ultimo_off_x = ultimo_off_y = a
            else:
                ax = s0 + k * res["sxw"]
                ay = s0 + k * res["syw"]
                Hx, Hy = hx + ax, hy + ay
                anello = [(Hx, Hy), (-Hx, Hy), (-Hx, -Hy), (Hx, -Hy)]
                nx = int(min(25, max(2, int(2 * Hx / res["sxw"]) + 1)))
                ny = int(min(25, max(2, int(2 * Hy / res["syw"]) + 1)))
                punti = []
                for i in range(nx):                       # lati orizzontali (alto e basso)
                    x = -Hx + i * 2 * Hx / (nx - 1)
                    punti += [(x, Hy), (x, -Hy)]
                for j in range(1, ny - 1):                # lati verticali senza gli spigoli
                    y = -Hy + j * 2 * Hy / (ny - 1)
                    punti += [(Hx, y), (-Hx, y)]
                ultimo_off_x, ultimo_off_y = ax, ay
            file_.append(dict(offset=a if res["disp_w"] == "Radiale" else (ax, ay),
                              anello=anello, punti=[p for p in punti if punto_interno(p,res)]))

    # estensione del riquadro: abbraccia perimetri e file, piu' un margine
    a_max = max(0.5 * dv, a_out or 0.0, ultimo_off_x, ultimo_off_y)
    marg = 0.6 * dv
    ex,ey=hx+a_max+marg,hy+a_max+marg
    xmin,ymin=bordi_liberi(res)
    return dict(supporto=supporto, perimetro_b05=b05, perimetro_out=out, file=file_,
                limiti=(xmin if xmin is not None else -ex,ymin if ymin is not None else -ey,ex,ey),
                estensione=(hx + a_max + marg, hy + a_max + marg),
                semi_supporto=(hx, hy, circ), a_out=a_out, valide=valide)


def geometria_sezione(res: dict) -> dict:
    """
    Sezione verticale passante per l'asse del supporto:
      soletta      rettangolo (x da -ex a +ex, y da 0 a h)
      pilastro     rettangolo del pilastro sopra la soletta
      barre        segmenti verticali dell'armatura a punzonamento (a sinistra e a destra)
      quote_b05    ascissa (>0) dei contorni b0,5 e b0,5,out
    Come in Chart Data: le barre partono da y = max(20, h − dv,out) e arrivano
    a h − 20; il pilastro sporge di 0,6·h sopra la soletta.
    """
    hx, hy, circ = semi_dimensioni_supporto(res)
    h, dv = res["h"], res["dv"]
    s0, nper = res["s0"], int(round(res["nper"]))
    a_out = offset_esterno(res)
    sx_, _sy = passo_file(res)

    valide = nper > 0 and (
        (res["disp_w"] == "Radiale" and res["sr"] > 0 and res["st"] > 0) or
        (res["disp_w"] == "Ortogonale" and res["sxw"] > 0 and res["syw"] > 0))
    barre = []
    a_ult = 0.0
    if valide:
        y0 = max(20.0, h - res["dv_out"])
        y1 = h - 20.0
        if res['tipo_elemento']=='Soletta':y0,y1=h-y1,h-y0
        for k in range(min(nper, 12)):
            a = s0 + k * sx_
            a_ult = a
            barre.append((hx + a, y0, y1))                 # lato destro
            if res['pos_supp']=='Interno':barre.append((-(hx + a), y0, y1))
    a_max = max(0.5 * dv, a_out or 0.0, a_ult)
    ex = hx + a_max + 0.6 * dv
    return dict(
        soletta=(-ex if res['pos_supp']=='Interno' else -hx, 0.0, ex, h),
        pilastro=(-hx, h, hx, h + 0.6 * h) if res["tipo_elemento"]=="Platea" else (-hx, -0.6*h, hx, 0.0),
        barre=barre, valide=valide,
        x_b05=hx + 0.5 * dv,
        x_out=(hx + a_out) if a_out is not None else None,
        h=h, dv=dv, semi_supporto=(hx, hy, circ),
    )


if __name__ == "__main__":
    from calc_engine import calculate, DEFAULT_INPUTS
    inp = dict(DEFAULT_INPUTS)
    inp["VEd0"] = 900.0
    res = calculate(inp)
    p = geometria_pianta(res)
    print("estensione:", p["estensione"], " a_out:", p["a_out"])
    print("file:", [(f["offset"], len(f["punti"])) for f in p["file"]])
    s = geometria_sezione(res)
    print("sezione soletta:", s["soletta"], " barre:", len(s["barre"]), " x_b05:", s["x_b05"], " x_out:", s["x_out"])
