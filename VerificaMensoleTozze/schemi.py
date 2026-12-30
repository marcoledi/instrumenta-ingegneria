"""Schemi dinamici: prospetto della mensola con traliccio e sezione al filo del pilastro."""
import math
BLUE = '#1a4d7a'; RED = '#c0392b'; GRAY = '#69798a'; GREEN = '#0a7a2a'; NODE = '#f3d9a4'


def _scale(c):
    return getattr(c.winfo_toplevel(), 'scale', 1.)


def text(c, x, y, t, **kw):
    size = kw.pop('size', 12)
    return c.create_text(x, y, text=t, font=kw.pop('font', ('Segoe UI', -max(9, round(size * _scale(c))))),
                         fill=kw.pop('fill', BLUE), **kw)


def dim(c, x, y, X, Y, label, vertical=False, side=-1):
    c.create_line(x, y, X, Y, arrow='both', fill=GRAY, arrowshape=(5, 6, 2), tags='quota')
    if vertical:
        text(c, x + 11 * side, (y + Y) / 2, label, angle=90)
    else:
        text(c, (x + X) / 2, y + 11 * side, label)


def profilo(v):
    """Contorno della mensola (x dal filo del pilastro, y verso il basso dall'estradosso)."""
    L = v['L']; hc = v['hc']; hb = v['hc'] if v['forma'] == 'Rettangolare' else v['hb']
    pts = [(0, 0), (L, 0), (L, hb)]
    if v['forma'] == 'Con smusso':
        pts.append((v['L1'], hc))
    pts.append((0, hc))
    return pts


def draw_elevation(c, v, r):
    c.delete('all')
    w = max(c.winfo_width(), 260); h = max(c.winfo_height(), 260)
    hc = v['hc']; L = v['L']; d1 = v['d1']
    col = max(r['a5'] * 1.6, 0.45 * hc, 120.)            # larghezza del pilastro rappresentato
    above = 0.45 * hc; below = 0.55 * hc
    lx = col + L; ly = above + hc + below
    k = max(.001, min((w - 150) / lx, (h - 130) / ly))
    ox = (w - lx * k) / 2 + col * k + 15; oy = (h - ly * k) / 2 + above * k + 10

    def P(x, y):
        return ox + x * k, oy + y * k
    # pilastro
    c.create_rectangle(*P(-col, -above), *P(0, hc + below), fill='#d9e0e8', outline='#475569', tags='pilastro')
    # mensola
    c.create_polygon(*[q for x, y in profilo(v) for q in P(x, y)], fill='#eef1f5', outline='#475569', width=1.5, tags='mensola')
    c.create_line(*P(0, 0), *P(0, hc), fill='#eef1f5', width=2)
    # piastra di carico
    pl = v['lc']; ac = v['ac']; tp = max(8 / k, 0.04 * hc)
    c.create_rectangle(*P(ac - pl / 2, -tp), *P(ac + pl / 2, 0), fill='#8892a0', outline='#475569', tags='piastra')
    # nodi
    a5 = r['a5']; a4 = r['a4']; z = r['z']; yb = d1 + z
    c.create_rectangle(*P(-a5, yb - a4 / 2), *P(0, yb + a4 / 2), fill=NODE, outline='#b07d1a', tags='nodo2')
    n1 = 2 * d1
    c.create_rectangle(*P(ac - pl / 2, 0), *P(ac + pl / 2, n1), fill=NODE, outline='#b07d1a', tags='nodo1')
    # staffe secondarie
    ns = int(v['n_st'])
    if r['orizzontali']:
        for i in range(ns):
            yy = d1 + (i + 1) * (yb - d1) / (ns + 1)
            xe = max(0., min(L, _x_bordo(v, yy))) - 25
            c.create_line(*P(-col * .6, yy), *P(xe, yy), fill=GREEN, width=2, tags='staffa')
    else:
        for i in range(ns):
            xx = (i + 1) * min(ac, L) / (ns + 1)
            c.create_line(*P(xx, 25), *P(xx, _y_bordo(v, xx) - 25), fill=GREEN, width=2, tags='staffa')
    # tirante
    c.create_line(*P(-col * .85, d1), *P(min(L - 25, ac + pl / 2 + 20), d1), fill=RED, width=4, tags='tirante')
    # puntone e corrente compresso
    # nodo 1 alla quota del tirante, spostato dell'eccentricità e dovuta a HEd: proiezione orizzontale a′ = a + e
    xn1 = ac + r['e']
    c.create_line(*P(xn1, d1), *P(-a5 / 2, yb), fill=BLUE, width=5, dash=(10, 5), tags='puntone')
    c.create_line(*P(-a5 / 2, yb), *P(-col, yb), fill=BLUE, width=3, dash=(6, 4))
    for (x, y) in [(xn1, d1), (-a5 / 2, yb)]:
        X, Y = P(x, y); c.create_oval(X - 5, Y - 5, X + 5, Y + 5, fill='white', outline=BLUE, width=2)
    X, Y = P(xn1, d1); text(c, X + 12, Y + 12, '1', anchor='w', size=13)
    X, Y = P(-a5 / 2, yb); text(c, X - 12, Y - 12, '2', anchor='e', size=13)
    # carichi
    X, Y = P(ac, -tp)
    ar = 55
    c.create_line(X, Y - ar, X, Y, arrow='last', width=3, fill='#b30000', arrowshape=(10, 12, 4))
    text(c, X + 6, Y - ar, f'VEd = {v["VEd"]:g} kN', anchor='w', fill='#b30000')
    if v['HEd'] != 0:
        Xh, Yh = P(ac, -v['s'])
        sgn = 1 if v['HEd'] > 0 else -1
        c.create_line(Xh, Yh, Xh + sgn * 50, Yh, arrow='last', width=3, fill='#b30000', arrowshape=(10, 12, 4))
        text(c, Xh + sgn * 54, Yh - 12, f'HEd = {v["HEd"]:g} kN', anchor='w' if sgn > 0 else 'e', fill='#b30000')
    # angolo θ
    X, Y = P(-a5 / 2, yb)
    text(c, X + 28, Y - 10, f'θ = {r["theta"]:.1f}°'.replace('.', ','), anchor='w')
    # quote
    x0, y0 = P(0, hc); xL, _ = P(L, 0)
    dim(c, x0, y0 + below * k * .55, xL, y0 + below * k * .55, f'L = {L:g}', side=1)
    xa, _ = P(ac, 0)
    dim(c, x0, y0 + below * k * .2, xa, y0 + below * k * .2, f'ac = {ac:g}', side=1)
    c.create_line(xa, P(0, -tp)[1], xa, y0 + below * k * .2 + 4, fill=GRAY, dash=(2, 3))
    dim(c, xL + 22, oy, xL + 22, oy + r['h_bordo'] * k, f'hb = {r["h_bordo"]:g}', True, 1)
    xc = ox - col * k - 22
    dim(c, xc, oy, xc, oy + hc * k, f'hc = {hc:g}', True)
    dim(c, xc + 40, oy + d1 * k, xc + 40, oy + yb * k, f'z = {z:.0f}', True)
    text(c, w / 2, 16, 'Prospetto — traliccio tirante-puntone (EC2 J.3, figura J.5)')
    text(c, w / 2, h - 8, 'rosso: tirante · blu tratteggiato: puntone · verde: staffe · giallo: nodi 1 e 2',
         size=10, fill=GRAY, width=max(100, w - 20), justify='center', anchor='s')


def _x_bordo(v, y):
    """Ascissa del bordo inferiore/esterno della mensola alla quota y."""
    L = v['L']; hc = v['hc']; hb = v['hc'] if v['forma'] == 'Rettangolare' else v['hb']
    if y <= hb:
        return L
    x0 = v['L1'] if v['forma'] == 'Con smusso' else 0.
    return x0 + (L - x0) * (hc - y) / (hc - hb) if hc > hb else L


def _y_bordo(v, x):
    from calc_engine import altezza
    return altezza(v, x)


def draw_section(c, v, r):
    c.delete('all')
    w = max(c.winfo_width(), 220); h = max(c.winfo_height(), 240)
    b = v['b']; hc = v['hc']; d1 = v['d1']
    k = max(.001, min((w - 120) / b, (h - 130) / hc))
    x = (w - b * k) / 2; y = (h - hc * k) / 2 + 5; X = x + b * k; Y = y + hc * k
    c.create_rectangle(x, y, X, Y, fill='#eef1f5', outline='#475569', width=1.5, tags='sezione')
    cov = max(d1 - v['phi_t'] / 2 - v['phi_st'], 10.)
    c.create_rectangle(x + cov * k, y + cov * k, X - cov * k, Y - cov * k, outline=GREEN, width=2, tags='staffa_sez')
    n = int(v['n_t']); rr = max(3, v['phi_t'] * k / 2)
    span = b - 2 * d1
    for i in range(n):
        xx = x + (d1 + (span * i / (n - 1) if n > 1 else span / 2)) * k
        c.create_oval(xx - rr, y + d1 * k - rr, xx + rr, y + d1 * k + rr, fill=RED, outline=RED, tags='barra')
    dim(c, x, Y + 22, X, Y + 22, f'b = {b:g} mm', side=1)
    dim(c, X + 24, y, X + 24, Y, f'hc = {hc:g} mm', True, 1)
    dim(c, x - 20, y, x - 20, y + d1 * k, "d′", True)
    text(c, w / 2, 16, 'Sezione al filo del pilastro')
    text(c, w / 2, h - 30, f'Tirante {n}ϕ{v["phi_t"]:g} · As = {r["As"]:.0f} mm²'.replace('.', ','))
    text(c, w / 2, h - 12, f'Staffe {"orizzontali" if r["orizzontali"] else "verticali"}: {int(v["n_st"])}ϕ{v["phi_st"]:g} a {int(v["bracci"])} bracci · Asw = {r["Asw"]:.0f} mm²', size=10)
