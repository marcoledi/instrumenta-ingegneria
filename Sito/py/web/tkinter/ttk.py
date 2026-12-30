"""Widget ttk per il browser (tema 'clam' con gli stili impostati dai programmi)."""
import tkinter as _t
from tkinter import _col, _dati, _esc, _fnt, _op, _pad4, _px, _S, _testo, Variable

_CLAM = _dati.STILE
_TEMI = ('clam', 'alt', 'default', 'classic', 'winnative', 'vista', 'xpnative')
_conf = {}
_mappe = {}
_tema = ['vista']


def _catena(stile):
    s = str(stile)
    yield s
    while '.' in s and s != '.':
        s = s.split('.', 1)[1]
        if s:
            yield s
    if s == 'Heading' or str(stile).endswith('Treeview.Heading'):
        yield 'Treeview.Heading'
    yield '.'


def _combacia(spec, stati):
    return all((x[1:] not in stati) if x.startswith('!') else x in stati for x in spec)


def _cerca(stile, opz, stati=(), vuoto=''):
    opz = opz.lstrip('-')
    for s in _catena(stile):
        for voce in _mappe.get(s, {}).get(opz, ()):
            voce = tuple(voce)
            spec = [y for x in voce[:-1] for y in str(x).split()]
            if spec and _combacia(spec, stati):
                return voce[-1]
        if s in _conf and opz in _conf[s]:
            return _conf[s][opz]
        for spec, v in _dati.MAPPE.get(s, {}).get(opz, ()):
            if spec and _combacia(spec.split(), stati):
                return v
        if s in _CLAM and opz in _CLAM[s]:
            return _CLAM[s][opz]
    return vuoto


class Style:
    def __init__(self, master=None):
        self.master = master or _S.root
        self.tk = self.master.tk if self.master else None

    def configure(self, style, query_opt=None, **kw):
        if query_opt is not None:
            return _conf.get(style, {}).get(query_opt, '')
        if not kw:
            return dict(_conf.get(style, {})) or None
        c = _conf.setdefault(style, {})
        nuovo = {k.rstrip('_'): (_t._norm_font(v) if k == 'font' else v) for k, v in kw.items()}
        if any(c.get(k) != v for k, v in nuovo.items()):
            c.update(nuovo)
            _t._rifai_font()

    def map(self, style, query_opt=None, **kw):
        if query_opt is not None:
            return list(_mappe.get(style, {}).get(query_opt, []))
        if not kw:
            return dict(_mappe.get(style, {}))
        _mappe.setdefault(style, {}).update(kw)
        _t._rifai_font()

    def lookup(self, style, option, state=None, default=None):
        v = _cerca(style, option, tuple(state or ()))
        if v == '':
            return default if default is not None else ''
        return _t._testo_font(v) if option == 'font' else v

    def layout(self, style, layoutspec=None):
        return []

    def theme_use(self, themename=None):
        if themename is None:
            return _tema[0]
        if themename not in _TEMI:
            raise _t.TclError(f"can't find package ttk::theme::{themename}")
        _tema[0] = themename
        _t._rifai_font()

    def theme_names(self):
        return _TEMI

    def element_create(self, *a, **kw):
        pass

    theme_create = theme_settings = element_create

    def element_names(self):
        return ()

    element_options = element_names


class Widget(_t.Widget):
    def _z_prepara(self):
        self._z_stati = set()

    def _z_stile(self):
        return str(self._z_opt.get('style') or '') or self.winfo_class()

    def _z_st(self, opz, vuoto='', stati=None):
        v = self._z_opt.get(opz, '')
        if v not in ('', None, ()):
            return v
        return _cerca(self._z_stile(), opz, self._z_stati_ora() if stati is None else stati, vuoto)

    def _z_stati_ora(self):
        s = set(self._z_stati)
        o = str(self._z_opt.get('state', ''))
        if o in ('disabled', 'readonly'):
            s.add(o)
        return s

    def state(self, statespec=None):
        if statespec is None:
            return tuple(self._z_stati_ora())
        cambi = []
        for x in ([statespec] if isinstance(statespec, str) else statespec):
            for y in str(x).split():
                via, n = y.startswith('!'), y.lstrip('!')
                if via and n in self._z_stati:
                    self._z_stati.discard(n)
                    cambi.append(n)
                elif not via and n not in self._z_stati:
                    self._z_stati.add(n)
                    cambi.append('!' + n)
                if n in ('disabled', 'readonly') and 'state' in self._z_opt:
                    self._z_opt['state'] = 'normal' if via else n
        self._z_sporca()
        return tuple(cambi)

    def instate(self, statespec, callback=None, *args, **kw):
        r = _combacia([y for x in ([statespec] if isinstance(statespec, str) else statespec) for y in str(x).split()], self._z_stati_ora())
        if callback is not None:
            return callback(*args, **kw) if r else None
        return r

    def identify(self, x, y):
        return ''

    def _z_carattere(self):
        return _fnt(self._z_st('font', 'TkDefaultFont'))

    def _z_sfondo(self):
        return _col(self._z_st('background'))

    def _z_colore(self):
        return _col(self._z_st('foreground', 'black'), '#000')


class Frame(Widget):
    _z_k = 'ttk.Frame'

    def _z_bordi(self):
        b = int(_px(self._z_st('borderwidth', 0) or 0)) if self._z_st('relief') not in ('', 'flat') else 0
        return tuple(v + b for v in _pad4(self._z_st('padding')))

    def _z_aspetto(self):
        return f'background:{self._z_sfondo()};' + _t._ombre(_t._rilievo(str(self._z_st('relief')), _px(self._z_st('borderwidth', 1) or 1))), None


class Label(Widget, _t._ConTesto):
    _z_k = 'ttk.Label'

    def _z_ancora_base(self):
        return self._z_st('anchor') or 'w'

    def _z_a_capo(self):
        return int(_px(self._z_st('wraplength', 0) or 0))

    def _z_interno(self):
        b = 2 if self._z_st('relief') not in ('', 'flat') else 1
        return tuple(v + b for v in _pad4(self._z_st('padding')))

    def _z_aspetto(self):
        r = str(self._z_st('relief'))
        return f'background:{self._z_sfondo()};' + _t._ombre(_t._rilievo(r, 1, '#c3c9d1')), self._z_html_testo(self._z_colore())

    def _z_propria(self):
        w, h = _t._ConTesto._z_propria(self)
        return w, h


class Button(_t._Premibile, Widget, _t._ConTesto):
    _z_k = 'ttk.Button'
    _tipo_dom = 'button'

    def _z_larg_car(self, v):
        v = v if v not in ('', None) else _cerca(self._z_stile(), 'width', (), -11)
        return int(_px(v))

    def _z_interno(self):
        return tuple(v + 3 for v in _pad4(self._z_st('padding', 5)))

    def _z_aspetto(self):
        return f'background:{self._z_sfondo()};border-radius:3px;' + _t._ombre(f'inset 0 0 0 1px {_col(self._z_st("bordercolor", "#9e9a91"))}'), self._z_html_testo(self._z_colore())


class Checkbutton(_t._Spunta, Widget, _t._ConTesto):
    _z_k = 'ttk.Checkbutton'
    _tipo_dom = 'check'

    def _z_interno(self):
        return (22, 4, 5, 3)

    def _z_aspetto(self):
        return f'background:{self._z_sfondo()};', self._z_html_spunta(self._z_colore())


class Radiobutton(Checkbutton):
    _z_k = 'ttk.Radiobutton'
    _z_tondo = True


class Menubutton(Button):
    pass


class Entry(Widget, _t.Entry):
    _z_k = 'ttk.Entry'

    def _z_prepara(self):
        _t.Entry._z_prepara(self)
        self._z_stati = set()

    def _z_carattere(self):
        return _fnt(self._z_opt.get('font') or _cerca(self._z_stile(), 'font', (), 'TkTextFont'))

    def _z_margine(self):
        l, t, r, b = _pad4(_cerca(self._z_stile(), 'padding', (), 1))
        return l + 2, t + 2

    def _z_aspetto(self):
        st = self._z_stati_ora()
        bg = _cerca(self._z_stile(), 'fieldbackground', st, '#ffffff' if 'disabled' not in st else '#dcdad5')
        l, t, r, b = _pad4(_cerca(self._z_stile(), 'padding', (), 1))
        gi = str(self._z_opt.get('justify') or 'left')
        return (f'background-color:{_col(bg)};color:{_col(self._z_st("foreground", "#000"))};border:1px solid {_col(_cerca(self._z_stile(), "bordercolor", (), "#9e9a91"))};'
                f'padding:0 {r + 1}px 0 {l + 1}px;' + self._z_carattere()._css() + f'text-align:{gi};', None)

    def validate(self):
        return True


class Combobox(Entry):
    _z_k = 'ttk.Combobox'

    def _z_prepara(self):
        super()._z_prepara()
        self._z_elenco = None

    def __init__(self, master=None, **kw):
        # le scelte obbligate usano il menu a discesa nativo del browser
        self._tipo_dom = 'select' if str(kw.get('state', '')) == 'readonly' else 'entry'
        super().__init__(master, **kw)

    def _z_valori(self):
        return [_testo(v) for v in _t._lista(self._z_opt.get('values'))]

    def cget(self, key):
        return tuple(self._z_valori()) if key == 'values' else super().cget(key)

    __getitem__ = cget

    def _z_propria(self):
        w, h = super()._z_propria()
        return w + 15, h

    def current(self, newindex=None):
        vv = self._z_valori()
        if newindex is None:
            v = self._z_attuale()
            return vv.index(v) if v in vv else -1
        if newindex == 'end':
            newindex = len(vv) - 1
        if not 0 <= int(newindex) < len(vv):
            raise _t.TclError(f'Index {newindex} out of range')
        self._z_scrivi(vv[int(newindex)])

    def set(self, value):
        self._z_scrivi(_testo(value))

    def _scelto_dom(self, d):
        self._dom = d['v']

        def comando():
            self._z_scrivi(d['v'])
            _t._smista(self, _t.Event('<<ComboboxSelected>>', self), 1, None)
        _t._comando(comando)

    def _z_disegna(self):
        if self._tipo_dom != 'select':
            return super()._z_disegna()
        _t.Misc._z_disegna(self)
        v = self._z_attuale()
        e = (tuple(self._z_valori()), v)
        if e != self._z_elenco or v != self._dom:
            self._z_elenco = e
            self._dom = v
            _S.ops.append(('opz', self._z_id, list(e[0]), v))
        st = str(self._z_opt.get('state')) == 'disabled'
        if st != self._z_sola:
            self._z_sola = st
            _S.ops.append(('att', self._z_id, 'disabled', st))


class Spinbox(Entry):
    _z_k = 'ttk.Spinbox'

    def set(self, value):
        self._z_scrivi(_testo(value))


class Labelframe(Widget):
    _z_k = 'ttk.Labelframe'

    def _z_car_tit(self):
        return _fnt(_cerca(self._z_stile() + '.Label', 'font', (), 'TkDefaultFont'))

    def _z_bordi(self):
        l, t, r, b = _pad4(self._z_st('padding'))
        h = self._z_car_tit().metrics('linespace') + 4 if self._z_opt['text'] else 2
        return l + 2, t + h, r + 2, b + 2

    def _z_richiesta(self):
        if self._z_req is None:
            w, h = super()._z_richiesta()
            self._z_req = (max(w, self._z_car_tit().measure(self._z_opt['text']) + 20), h)
        return self._z_req

    def _z_aspetto(self):
        f = self._z_car_tit()
        st = self._z_stile() + '.Label'
        bg = self._z_sfondo()
        t = self._z_opt['text']
        h = f.metrics('linespace') // 2 + 2 if t else 0
        s = f'<div class="tk-riq" style="top:{h}px;border-color:{_col(_cerca(self._z_stile(), "bordercolor", (), "#9e9a91"))}"></div>'
        if t:
            s += f'<span class="tk-tit" style="{f._css()}color:{_col(_cerca(st, "foreground", (), "black"))};background:{bg}">{_esc(t)}</span>'
        return f'background:{bg};', s


LabelFrame = Labelframe


class Separator(Widget):
    _z_k = 'ttk.Separator'

    def _z_propria(self):
        return (2, 2)

    def _z_aspetto(self):
        return 'background:#c3c9d1;', None


class Progressbar(Widget):
    _z_k = 'ttk.Progressbar'

    def _z_propria(self):
        return (int(_px(self._z_opt.get('length') or 100)), 18)

    def _z_aspetto(self):
        try:
            v = self._z_opt.get('variable')
            f = float(v.get() if isinstance(v, Variable) else self._z_opt.get('value') or 0) / float(self._z_opt.get('maximum') or 100)
        except (TypeError, ValueError):
            f = 0
        return 'background:#e6eaf0;', f'<div style="height:100%;width:{100 * f:.1f}%;background:#1a4d7a"></div>'

    def start(self, interval=None):
        pass

    stop = step = start


class Scrollbar(Widget, _t.Scrollbar):
    _z_k = 'ttk.Scrollbar'

    def _z_prepara(self):
        _t.Scrollbar._z_prepara(self)
        self._z_stati = set()

    def _z_spess(self):
        return max(11, int(_px(_cerca(self._z_stile(), 'arrowsize', (), 14))) + 1)


class Notebook(Widget):
    _z_k = 'ttk.Notebook'

    def _z_prepara(self):
        super()._z_prepara()
        self._z_sch = []
        self._z_sel = None

    def _z_striscia(self):
        f = _fnt(_cerca(self._z_stile() + '.Tab', 'font', (), 'TkDefaultFont'))
        l, t, r, b = _pad4(_cerca(self._z_stile() + '.Tab', 'padding', (), (6, 4, 6, 2)))
        return f, l, r, (f.metrics('linespace') + t + b + 6) if any(s['state'] != 'hidden' for s in self._z_sch) else 0

    def _z_bordi(self):
        l, t, r, b = _pad4(self._z_opt.get('padding'))
        return l + 2, t + self._z_striscia()[3], r + 2, b + 2

    def _z_richiesta(self):
        if self._z_req is None:
            w = int(_px(self._z_opt.get('width') or 0))
            h = int(_px(self._z_opt.get('height') or 0))
            for s in self._z_sch:
                a, b = s['w']._z_richiesta()
                p = _pad4(s['padding'])
                w = max(w, a + p[0] + p[2]) if not self._z_opt.get('width') else w
                h = max(h, b + p[1] + p[3]) if not self._z_opt.get('height') else h
            l, t, r, b = self._z_bordi()
            self._z_req = (w + l + r, h + t + b)
        return self._z_req

    def _z_distribuisci(self):
        l, t, r, b = self._z_bordi()
        for s in self._z_sch:
            p = _pad4(s['padding'])
            _t._assegna(s['w'], l + p[0], t + p[1], self._z_geo[2] - l - r - p[0] - p[2], self._z_geo[3] - t - b - p[1] - p[3], s['w'] is self._z_sel)
        _t._nascondi_fuori(self)

    def _z_aspetto(self):
        f, pl, pr, h = self._z_striscia()
        st = self._z_stile() + '.Tab'
        hb = _cerca(self._z_stile(), 'bordercolor', (), '#9e9a91')
        vis = [(i, s) for i, s in enumerate(self._z_sch) if s['state'] != 'hidden']
        larg = [f.measure(s['text']) + pl + pr + 8 for i, s in vis]
        tot, disp = sum(larg), self._z_geo[2] - 4
        k = min(1, disp / tot) if tot else 1
        x = 2
        out = f'<div class="tk-pag" style="top:{h - 1}px;border-color:{_col(hb)}"></div>'
        for (i, s), w in zip(vis, larg):
            ora = s['w'] is self._z_sel
            stati = ('selected',) if ora else ('disabled',) if s['state'] == 'disabled' else ()
            bg = _col(_cerca(st, 'background', stati, '#dcdad5'))
            if ora and bg == _col('#dcdad5'):
                bg = _col(_cerca('.', 'background', ()))
            y = 0 if ora else 3
            ww = w * k
            out += (f'<div class="tk-sch{" ora" if ora else ""}" role="tab" aria-selected="{str(ora).lower()}" data-i="{i}" title="{_esc(s["text"])}" style="left:{x:.1f}px;top:{y}px;width:{ww:.1f}px;height:{h - y}px;'
                    f'background:{bg};border-color:{_col(hb)};color:{_col(_cerca(st, "foreground", stati, "black"))};{f._css(False)}">{_esc(s["text"])}</div>')
            x += ww
        return f'background:{self._z_sfondo()};', out

    def _z_trova(self, t):
        if isinstance(t, int):
            if 0 <= t < len(self._z_sch):
                return t
        elif t == 'current':
            return next((i for i, s in enumerate(self._z_sch) if s['w'] is self._z_sel), -1)
        else:
            n = str(t)
            for i, s in enumerate(self._z_sch):
                if str(s['w']) == n:
                    return i
            if n.isdigit():
                return self._z_trova(int(n))
        raise _t.TclError(f'Slave index {t} out of bounds' if isinstance(t, int) else f"'{t}' is not managed by {self}")

    def add(self, child, **kw):
        for s in self._z_sch:
            if s['w'] is child:
                s['state'] = 'normal'
                s.update(kw)
                self._z_cambiate()
                return
        self.insert('end', child, **kw)

    def insert(self, pos, child, **kw):
        if not isinstance(child, _t.Misc):
            child = self.nametowidget(child)
        s = next((x for x in self._z_sch if x['w'] is child), None)
        if s:
            self._z_sch.remove(s)
        else:
            s = dict(w=child, text='', state='normal', sticky='nsew', padding=0, image='', compound='', underline=-1)
        s.update(kw)
        self._z_sch.insert(len(self._z_sch) if pos == 'end' else self._z_trova(pos) if not isinstance(pos, int) else min(pos, len(self._z_sch)), s)
        child._z_sgancia()
        child._z_gestore = 'notebook'
        child._z_in = self
        child._z_ld = True
        if self._z_sel is None:
            self._z_sel = child
            self.after_idle(self._z_annuncia)
        self._z_cambiate()

    def _z_cambiate(self):
        self._z_inv()
        self._z_sporca()

    def _z_annuncia(self):
        if self._z_esiste:
            _t._smista(self, _t.Event('<<NotebookTabChanged>>', self))

    def _z_togli(self, child):
        i = next((k for k, s in enumerate(self._z_sch) if s['w'] is child), None)
        if i is None:
            return
        self._z_sch.pop(i)
        child._z_gestore = None
        if self._z_sel is child:
            vv = [s for s in self._z_sch if s['state'] == 'normal']
            self._z_sel = (self._z_sch[i] if i < len(self._z_sch) else vv[-1])['w'] if vv else None
            self.after_idle(self._z_annuncia)
        self._z_cambiate()

    def forget(self, tab_id):
        self._z_togli(self._z_sch[self._z_trova(tab_id)]['w'])

    def hide(self, tab_id):
        s = self._z_sch[self._z_trova(tab_id)]
        s['state'] = 'hidden'
        if self._z_sel is s['w']:
            vv = [x for x in self._z_sch if x['state'] == 'normal']
            self._z_sel = vv[0]['w'] if vv else None
        self._z_cambiate()

    def index(self, tab_id):
        if tab_id == 'end':
            return len(self._z_sch)
        return self._z_trova(tab_id)

    def tabs(self):
        return tuple(str(s['w']) for s in self._z_sch)

    def tab(self, tab_id, option=None, **kw):
        s = self._z_sch[self._z_trova(tab_id)]
        if option is not None:
            return s[option]
        if not kw:
            return {k: v for k, v in s.items() if k != 'w'}
        s.update(kw)
        self._z_cambiate()

    def select(self, tab_id=None):
        if tab_id is None:
            return str(self._z_sel) if self._z_sel is not None else ''
        s = self._z_sch[self._z_trova(tab_id)]
        if s['state'] == 'hidden':
            s['state'] = 'normal'
        if self._z_sel is not s['w']:
            self._z_sel = s['w']
            self._z_cambiate()
            self._z_annuncia()

    def enable_traversal(self):
        pass

    def _z_premuto(self, d, ev):
        if 'i' in d:
            i = int(d['i'])
            if self._z_sch[i]['state'] != 'disabled':
                _t._comando(lambda: self.select(i))


def _sgancia_ttk(self):
    """Un widget passato ad altro gestore esce da schede e riquadri."""
    if self._z_gestore in ('notebook', 'panedwindow') and self._z_in is not None:
        self._z_in._z_togli(self)
    self._z_sgancia_base()


_t.Misc._z_sgancia_base = _t.Misc._z_sgancia
_t.Misc._z_sgancia = _sgancia_ttk


class Panedwindow(Widget, _t.PanedWindow):
    _z_k = 'ttk.Panedwindow'
    SASH = 5

    def __init__(self, master=None, **kw):
        o = str(kw.pop('orient', 'vertical'))
        super().__init__(master, orient=o, **kw)

    def _z_prepara(self):
        super()._z_prepara()
        self._z_ri = []
        self._z_sash = {}
        self._z_mano = None
        self._z_ultima = None

    def _z_oriz(self):
        return str(self._z_opt['orient']).startswith('h')

    def add(self, child, **kw):
        self.insert('end', child, **kw)

    def insert(self, pos, child, **kw):
        r = next((x for x in self._z_ri if x['w'] is child), None)
        if r:
            self._z_ri.remove(r)
        else:
            r = {'w': child, 'weight': 0}
        r.update(kw)
        self._z_ri.insert(len(self._z_ri) if pos == 'end' else int(pos), r)
        child._z_sgancia_base()
        child._z_gestore = 'panedwindow'
        child._z_in = self
        child._z_ld = True
        self._z_ultima = None
        self._z_inv()

    def _z_togli(self, child):
        self._z_ri = [r for r in self._z_ri if r['w'] is not child]
        child._z_gestore = None
        self._z_ultima = None
        self._z_inv()

    def forget(self, pane):
        self._z_togli(self._z_ri[pane]['w'] if isinstance(pane, int) else self.nametowidget(pane))

    remove = forget

    def pane(self, pane, option=None, **kw):
        r = self._z_ri[pane] if isinstance(pane, int) else next(x for x in self._z_ri if str(x['w']) == str(pane))
        if option:
            return r.get(option)
        r.update(kw)
        self._z_inv()

    paneconfigure = pane

    def panes(self):
        return tuple(str(r['w']) for r in self._z_ri)

    def _z_richiesta(self):
        if self._z_req is None:
            rr = [r['w']._z_richiesta() for r in self._z_ri]
            o = self._z_oriz()
            a = sum(x[0 if o else 1] for x in rr) + self.SASH * max(0, len(rr) - 1)
            b = max([x[1 if o else 0] for x in rr] + [1])
            w, h = (a, b) if o else (b, a)
            self._z_req = (int(_px(self._z_opt.get('width') or 0)) or w, int(_px(self._z_opt.get('height') or 0)) or h)
        return self._z_req

    def _z_posizioni(self):
        """Fine di ogni riquadro lungo l'asse."""
        o = self._z_oriz()
        tot = self._z_geo[2 if o else 3]
        n = len(self._z_ri)
        if self._z_ultima is None or len(self._z_ultima) != n:
            mis = [r['w']._z_richiesta()[0 if o else 1] for r in self._z_ri]
        else:
            mis = list(self._z_ultima)
        disp = tot - self.SASH * (n - 1)
        extra = disp - sum(mis)
        pesi = [int(r.get('weight') or 0) for r in self._z_ri]
        if extra and n:
            if sum(pesi):
                _t._riparti(mis, range(n), pesi, extra)
            else:
                mis[-1] += extra
        for i, pos in sorted(self._z_sash.items()):
            if i < n - 1:
                ini = sum(mis[:i]) + i * self.SASH
                nuovo = max(1, min(pos - ini, mis[i] + mis[i + 1] - 1))
                mis[i + 1] += mis[i] - nuovo
                mis[i] = nuovo
        self._z_sash = {}
        mis = [max(1, m) for m in mis]
        self._z_ultima = mis
        return mis

    def _z_distribuisci(self):
        if self._z_geo[2] < 2 or self._z_geo[3] < 2:
            return
        o, p = self._z_oriz(), 0
        for r, m in zip(self._z_ri, self._z_posizioni()):
            _t._assegna(r['w'], *((p, 0, m, self._z_geo[3]) if o else (0, p, self._z_geo[2], m)))
            p += m + self.SASH
        _t._nascondi_fuori(self)

    def sashpos(self, index, newpos=None):
        if newpos is not None:
            self._z_sash[index] = int(newpos)
            self._z_inv()
            self.update_idletasks()
        u = self._z_ultima or [0] * len(self._z_ri)
        return sum(u[:index + 1]) + index * self.SASH

    def _z_aspetto(self):
        return f'background:{self._z_sfondo()};cursor:{"col-resize" if self._z_oriz() else "row-resize"};', None

    def _z_premuto(self, d, ev):
        v, p = (d['x'] if self._z_oriz() else d['y']), 0
        for i, m in enumerate((self._z_ultima or [])[:-1]):
            p += m
            if p - 3 <= v <= p + self.SASH + 3:
                self._z_lega(str(self), '<B1-Motion>', lambda e, i=i: self.sashpos(i, e.x if self._z_oriz() else e.y) and None, None)
                return
            p += self.SASH
        self.unbind('<B1-Motion>')


PanedWindow = Panedwindow


def _intero(x):
    """Come tkinter: le celle che contengono un numero intero vengono lette come int."""
    try:
        return int(x) if isinstance(x, str) else x
    except ValueError:
        return x


class Treeview(_t._Scorrevole, Widget):
    _z_k = 'ttk.Treeview'
    _tipo_dom = 'tree'

    def _z_prepara(self):
        super()._z_prepara()
        self._z_sx = self._z_sy = 0
        self._z_detto = {}
        self._z_mossa = False
        self._z_voci = {'': {'figli': [], 'open': True}}
        self._z_nv = 0
        self._z_col = {'#0': dict(width=200, minwidth=20, stretch=True, anchor='w')}
        self._z_int = {'#0': dict(text='', anchor='center', command='', image='')}
        self._z_tag = {}
        self._z_selez = []
        self._z_fcs = ''
        self._z_ht = self._z_hr = None
        self._z_anc = None

    def _z_modificate(self, opz):
        if 'columns' in opz:
            for c in self._z_colonne():
                self._z_col.setdefault(c, dict(width=200, minwidth=20, stretch=True, anchor='w'))
                self._z_int.setdefault(c, dict(text='', anchor='center', command='', image=''))
        if 'yscrollcommand' in opz or 'xscrollcommand' in opz:
            self._z_detto = {}
            self.after_idle(lambda: self._z_esiste and self._z_avvisa_scorrimento())

    def _z_colonne(self):
        return [str(c) for c in _t._lista(self._z_opt.get('columns'))]

    def _z_mostra(self):
        s = _t._lista(self._z_opt.get('show', ('tree', 'headings')))
        return 'tree' in s, 'headings' in s

    def _z_visibili(self):
        d = _t._lista(self._z_opt.get('displaycolumns') or '#all')
        cc = self._z_colonne()
        if d and str(d[0]) != '#all':
            cc = [str(c) if str(c) in cc else cc[int(c)] for c in d]
        return (['#0'] if self._z_mostra()[0] else []) + cc

    def _z_nome(self, c):
        c = str(c)
        if c in self._z_col:
            return c
        if c.startswith('#') and c[1:].isdigit():
            vv = [x for x in self._z_visibili() if x != '#0']
            return vv[int(c[1:]) - 1]
        if c.isdigit():
            return self._z_colonne()[int(c)]
        raise _t.TclError(f'Invalid column index {c}')

    # --- dimensioni
    def _z_rh(self):
        return max(8, int(_px(_cerca(self._z_stile(), 'rowheight', (), 20))))

    def _z_hh(self):
        if not self._z_mostra()[1]:
            return 0
        f = _fnt(_cerca(self._z_stile() + '.Heading', 'font', (), 'TkHeadingFont'))
        p = _pad4(_cerca(self._z_stile() + '.Heading', 'padding', (), 3))
        return f.metrics('linespace') + p[1] + p[3] + 4

    def _z_propria(self):
        return sum(self._z_col[c]['width'] for c in self._z_visibili()) + 4, int(self._z_opt.get('height') or 10) * self._z_rh() + self._z_hh() + 4

    def _z_larghezze(self):
        cc = self._z_visibili()
        w = {c: max(self._z_col[c]['width'], self._z_col[c]['minwidth']) for c in cc}
        extra = self._z_geo[2] - 2 - sum(w.values())
        el = [c for c in cc if self._z_col[c]['stretch']]
        while extra and el:
            if extra > 0:
                q, r = divmod(extra, len(el))
                for i, c in enumerate(el):
                    w[c] += q + (1 if i < r else 0)
                break
            el = [c for c in el if w[c] > self._z_col[c]['minwidth']]
            if not el:
                break
            q = max(1, -extra // len(el))
            for c in el:
                t = min(q, w[c] - self._z_col[c]['minwidth'], -extra)
                w[c] -= t
                extra += t
        return w

    def _z_righe_vis(self):
        out = []

        def scendi(p, liv):
            for i in self._z_voci[p]['figli']:
                out.append((i, liv))
                if self._z_voci[i]['open'] and self._z_voci[i]['figli']:
                    scendi(i, liv + 1)
        scendi('', 0)
        return out

    def _z_estensione(self):
        return (sum(self._z_larghezze().values()), len(self._z_righe_vis()) * self._z_rh(), self._z_geo[2] - 2, max(1, self._z_geo[3] - 2 - self._z_hh()))

    def _z_unita(self, asse):
        return self._z_rh() if asse == 'y' else 20

    def _z_vista(self, asse, a):
        if a and a[0] == 'moveto' or not a:
            return super()._z_vista(asse, a)
        return super()._z_vista(asse, a)

    # --- disegno
    def _z_disegna(self):
        super()._z_disegna()
        tree, head = self._z_mostra()
        cc, w = self._z_visibili(), self._z_larghezze()
        st = self._z_stile()
        tot = sum(w.values())
        rh = self._z_rh()
        f = _fnt(_cerca(st, 'font', (), 'TkDefaultFont'))
        t = ''
        if head:
            fh = _fnt(_cerca(st + '.Heading', 'font', (), 'TkHeadingFont'))
            hh = self._z_hh()
            sh = f'background:{_col(_cerca(st + ".Heading", "background", (), "#dcdad5"))};color:{_col(_cerca(st + ".Heading", "foreground", (), "black"))};{fh._css(False)}'
            t = f'<div class="tk-r" style="width:{tot}px;height:{hh}px;{sh}">'
            for c in cc:
                a = _ALL.get(str(self._z_int[c]['anchor']), 'center')
                t += f'<span data-i="{_esc(c)}" title="{_esc(self._z_int[c]["text"])}" style="width:{w[c]}px;justify-content:{a}"><b>{_esc(self._z_int[c]["text"])}</b></span>'
            t += '</div>'
        if t != self._z_ht:
            self._z_ht = t
            _S.ops.append(('testa', self._z_id, t))
        bg0, fg0 = _cerca(st, 'fieldbackground', (), _cerca(st, 'background')), _cerca(st, 'foreground', (), 'black')
        bgs, fgs = _cerca(st, 'background', ('selected',)), _cerca(st, 'foreground', ('selected',))
        nomi = [c for c in self._z_colonne()]
        r = f'<div class="tk-rr" style="width:{tot}px;{f._css(False)}line-height:{rh}px;color:{_col(fg0)}" role="grid">'
        ind = int(_px(_cerca(st, 'indent', (), 20)))
        for i, liv in self._z_righe_vis():
            v = self._z_voci[i]
            s = ''
            sel = i in self._z_selez
            tt = {}
            for g in v['tags']:
                for k, x in self._z_tag.get(g, {}).items():
                    tt.setdefault(k, x)
            if sel:
                s = f'background:{_col(bgs)};color:{_col(fgs)};'
            else:
                if tt.get('background'):
                    s += f'background:{_col(tt["background"])};'
                if tt.get('foreground'):
                    s += f'color:{_col(tt["foreground"])};'
            if tt.get('font'):
                s += _fnt(tt['font'])._css(False) + f'line-height:{rh}px;'
            r += f'<div class="tk-r" data-i="{_esc(i)}" style="height:{rh}px;{s}">'
            for c in cc:
                if c == '#0':
                    x = v['text']
                    segno = f'<i class="tk-segno">{"▾" if v["open"] else "▸"}</i>' if v['figli'] else '<i></i>'
                    im = _t._img(v['image'])
                    r += f'<span title="{_esc(x)}" style="width:{w[c]}px;padding-left:{2 + liv * ind}px">{segno}{im._z_html() if im else ""}<b>{_esc(x)}</b></span>'
                else:
                    k = nomi.index(c)
                    x = _testo(v['values'][k]) if k < len(v['values']) else ''
                    a = _ALL.get(str(self._z_col[c]['anchor']), 'flex-start')
                    r += f'<span title="{_esc(x)}" style="width:{w[c]}px;justify-content:{a}"><b>{_esc(x)}</b></span>'
            r += '</div>'
        r += '</div>'
        if r != self._z_hr:
            self._z_hr = r
            _S.ops.append(('righe', self._z_id, r))
            self._z_mossa = True
            self._z_avvisa_scorrimento()
        if self._z_mossa:
            self._z_mossa = False
            _S.ops.append(('scorri', self._z_id, self._z_sx, self._z_sy))

    def _z_aspetto(self):
        st = self._z_stile()
        return (f'background:{_col(_cerca(st, "fieldbackground", (), _cerca(st, "background")))};--testa:{self._z_hh()}px;'
                f'box-shadow:inset 0 0 0 1px {_col(_cerca(st, "bordercolor", (), "#9e9a91"))};'), None

    # --- dati
    def _z_ok(self, i):
        i = str(i)
        if i not in self._z_voci:
            raise _t.TclError(f'Item {i} not found')
        return i

    def insert(self, parent, index, iid=None, **kw):
        parent = self._z_ok(parent)
        if iid is None:
            while True:
                self._z_nv += 1
                iid = f'I{self._z_nv:03X}'
                if iid not in self._z_voci:
                    break
        iid = str(iid)
        if iid in self._z_voci:
            raise _t.TclError(f'Item {iid} already exists')
        v = self._z_voci[iid] = dict(figli=[], text='', values=(), tags=(), open=False, image='', padre=parent)
        self._z_agg(v, kw)
        ff = self._z_voci[parent]['figli']
        ff.insert(len(ff) if index == 'end' else int(index), iid)
        self._z_sporca()
        return iid

    def _z_agg(self, v, kw):
        for k, x in kw.items():
            if k == 'values':
                v[k] = [_testo(y) for y in _t._lista(x)]
            elif k == 'tags':
                v[k] = tuple(str(y) for y in _t._lista(x))
            elif k == 'text':
                v[k] = _testo(x)
            elif k in ('open', 'image'):
                v[k] = _t._vero(x) if k == 'open' else x
            else:
                raise _t.TclError(f'unknown option "-{k}"')

    def item(self, item, option=None, **kw):
        v = self._z_voci[self._z_ok(item)]
        if kw:
            self._z_agg(v, kw)
            self._z_sporca()
            return None
        d = dict(text=v['text'], image=v['image'], values=tuple(_intero(x) for x in v['values']) if v['values'] else '', open=int(v['open']), tags=v['tags'] or '')
        return d[option.lstrip('-')] if option else d

    def set(self, item, column=None, value=None):
        v = self._z_voci[self._z_ok(item)]
        cc = self._z_colonne()
        if column is None:
            return {c: (v['values'][k] if k < len(v['values']) else '') for k, c in enumerate(cc)}
        c = self._z_nome(column)
        k = cc.index(c)
        if value is None:
            return v['values'][k] if k < len(v['values']) else ''
        v['values'] = list(v['values']) + [''] * (k + 1 - len(v['values']))
        v['values'][k] = value if type(value) in (int, float) else _testo(value)  # Tcl conserva il tipo
        self._z_sporca()

    def delete(self, *items):
        def via(i):
            v = self._z_voci.pop(i)
            for f in v['figli']:
                via(f)
            if i in self._z_selez:
                self._z_selez.remove(i)
        cambia = False
        for i in items:
            for x in (i if isinstance(i, (tuple, list)) else (i,)):
                x = self._z_ok(x)
                self._z_voci[self._z_voci[x]['padre']]['figli'].remove(x)
                n = len(self._z_selez)
                via(x)
                cambia = cambia or len(self._z_selez) != n
        self._z_sporca()
        if cambia:
            self._z_annuncia()

    def detach(self, *items):
        for x in items:
            self._z_voci[self._z_voci[x]['padre']]['figli'].remove(x)
        self._z_sporca()

    def move(self, item, parent, index):
        v = self._z_voci[self._z_ok(item)]
        self._z_voci[v['padre']]['figli'].remove(item)
        v['padre'] = parent
        ff = self._z_voci[parent]['figli']
        ff.insert(len(ff) if index == 'end' else int(index), item)
        self._z_sporca()

    reattach = move

    def get_children(self, item=None):
        return tuple(self._z_voci[self._z_ok(item or '')]['figli'])

    def set_children(self, item, *newchildren):
        self._z_voci[item]['figli'] = list(newchildren)
        self._z_sporca()

    def exists(self, item):
        return str(item) in self._z_voci

    def parent(self, item):
        return self._z_voci[self._z_ok(item)].get('padre', '')

    def index(self, item):
        return self._z_voci[self.parent(item)]['figli'].index(str(item))

    def next(self, item):
        ff = self._z_voci[self.parent(item)]['figli']
        k = ff.index(item) + 1
        return ff[k] if k < len(ff) else ''

    def prev(self, item):
        ff = self._z_voci[self.parent(item)]['figli']
        k = ff.index(item)
        return ff[k - 1] if k else ''

    def column(self, column, option=None, **kw):
        c = self._z_col[self._z_nome(column)]
        if option is not None:
            return c[option.lstrip('-')]
        if not kw:
            return dict(c)
        for k, v in kw.items():
            if k not in ('width', 'minwidth', 'stretch', 'anchor', 'id', 'separator'):
                raise _t.TclError(f'unknown option "-{k}"')
            c[k] = int(_px(v)) if k in ('width', 'minwidth') else _t._vero(v) if k == 'stretch' else v
        self._z_inv()
        self._z_sporca()

    def heading(self, column, option=None, **kw):
        c = self._z_int[self._z_nome(column)]
        if option is not None:
            return c[option]
        if not kw:
            return dict(c)
        c.update(kw)
        self._z_sporca()

    def tag_configure(self, tagname, option=None, **kw):
        t = self._z_tag.setdefault(str(tagname), {})
        if option is not None:
            return t.get(option, '')
        if not kw:
            return dict(t)
        t.update({k: (_t._norm_font(v) if k == 'font' else v) for k, v in kw.items()})
        self._z_sporca()

    def tag_has(self, tagname, item=None):
        if item is None:
            return tuple(i for i, v in self._z_voci.items() if i and tagname in v['tags'])
        return tagname in self._z_voci[item]['tags']

    def tag_bind(self, *a, **kw):
        pass

    # --- selezione
    def _z_annuncia(self):
        if not any(x[1] == self._z_dillo for x in _S.idle):
            self.after_idle(self._z_dillo)

    def _z_dillo(self):
        if self._z_esiste:
            _t._smista(self, _t.Event('<<TreeviewSelect>>', self))

    def selection(self):
        ordine = [i for i, l in self._z_righe_vis()]
        return tuple(sorted(self._z_selez, key=lambda i: ordine.index(i) if i in ordine else 10 ** 6))

    def _z_elenco_sel(self, items):
        if len(items) == 1 and isinstance(items[0], (tuple, list)):
            items = items[0]
        return [self._z_ok(i) for i in items]

    def _z_nuova_sel(self, s):
        if s != self._z_selez:
            self._z_selez = s
            self._z_sporca()
            self._z_annuncia()

    def selection_set(self, *items):
        self._z_nuova_sel(self._z_elenco_sel(items))

    def selection_add(self, *items):
        self._z_nuova_sel(self._z_selez + [i for i in self._z_elenco_sel(items) if i not in self._z_selez])

    def selection_remove(self, *items):
        x = self._z_elenco_sel(items)
        self._z_nuova_sel([i for i in self._z_selez if i not in x])

    def selection_toggle(self, *items):
        for i in self._z_elenco_sel(items):
            (self.selection_remove if i in self._z_selez else self.selection_add)(i)

    def focus(self, item=None):
        if item is None:
            return self._z_fcs
        self._z_fcs = item

    def see(self, item):
        p = self.parent(item)
        while p:
            self._z_voci[p]['open'] = True
            p = self.parent(p)
        vis = [i for i, l in self._z_righe_vis()]
        if item in vis:
            y, rh, vh = vis.index(item) * self._z_rh(), self._z_rh(), self._z_estensione()[3]
            if y < self._z_sy:
                self._z_sy = y
            elif y + rh > self._z_sy + vh:
                self._z_sy = y + rh - vh
            self._z_mossa = True
        self._z_sporca()

    def identify_row(self, y):
        k = int((y - 1 - self._z_hh() + self._z_sy) // self._z_rh())
        vis = self._z_righe_vis()
        return vis[k][0] if y > self._z_hh() and 0 <= k < len(vis) else ''

    def identify_column(self, x):
        w = self._z_larghezze()
        p = -self._z_sx
        n = 0 if self._z_mostra()[0] else 1
        for c in self._z_visibili():
            p += w[c]
            if x < p:
                return f'#{n}'
            n += 1
        return ''

    def identify_region(self, x, y):
        return 'heading' if y <= self._z_hh() else ('cell' if self.identify_row(y) else 'nothing')

    def bbox(self, item, column=None):
        vis = [i for i, l in self._z_righe_vis()]
        if item not in vis:
            return ''
        return (1, 1 + self._z_hh() + vis.index(item) * self._z_rh() - self._z_sy, self._z_geo[2] - 2, self._z_rh())

    def _z_premuto(self, d, ev):
        i = d.get('i')
        if i is None:
            return
        if d.get('testa'):
            f = self._z_int[i].get('command')
            if callable(f):
                _t._comando(f)
            return
        self.focus_set()
        if d.get('segno') or (d.get('c') == 2 and self._z_voci[i]['figli']):
            self._z_voci[i]['open'] = not self._z_voci[i]['open']
            self._z_sporca()
            if d.get('segno'):
                return
        modo = str(self._z_opt.get('selectmode'))
        if modo == 'none':
            return
        if modo == 'extended' and ev.state & 4:
            self.selection_toggle(i)
        elif modo == 'extended' and ev.state & 1 and self._z_anc in self._z_voci:
            vis = [x for x, l in self._z_righe_vis()]
            a, b = sorted((vis.index(self._z_anc), vis.index(i)))
            self._z_nuova_sel(vis[a:b + 1])
        else:
            self._z_nuova_sel([i])
            self._z_anc = i
        self._z_fcs = i

    def _z_digitato(self, ks, ev):
        vis = [i for i, l in self._z_righe_vis()]
        if ks not in ('Up', 'Down', 'Left', 'Right') or not vis:
            return False
        if ks in ('Left', 'Right'):
            if self._z_fcs in vis and self._z_voci[self._z_fcs]['figli']:
                self._z_voci[self._z_fcs]['open'] = ks == 'Right'
                self._z_sporca()
            return True
        k = vis.index(self._z_fcs) + (1 if ks == 'Down' else -1) if self._z_fcs in vis else 0
        k = max(0, min(len(vis) - 1, k))
        self._z_fcs = vis[k]
        self._z_nuova_sel([vis[k]])
        self.see(vis[k])
        return True


_ALL = {'w': 'flex-start', 'e': 'flex-end', 'center': 'center', 'nw': 'flex-start', 'sw': 'flex-start', 'ne': 'flex-end', 'se': 'flex-end'}


class Scale(Widget):
    _z_k = 'ttk.Scale'


class Sizegrip(Frame):
    pass


class OptionMenu(Combobox):
    def __init__(self, master, variable, default=None, *values, **kw):
        super().__init__(master, textvariable=variable, values=values, state='readonly')
        if default is not None:
            variable.set(default)
