"""Caratteri: nomi, descrizioni e misure lette dal browser."""
import re

import tkinter as _t
from js import tkdom

NORMAL, ROMAN, BOLD, ITALIC = 'normal', 'roman', 'bold', 'italic'
_nomi = {}
_cache = {}
_n = 0


def _scomponi(spec):
    """Descrizione qualsiasi -> dizionario family, size, weight, slant, underline, overstrike."""
    d = dict(family='Segoe UI', size=9, weight='normal', slant='roman', underline=0, overstrike=0)
    if isinstance(spec, Font):
        return dict(spec._d)
    if isinstance(spec, str):
        if spec in _nomi:
            return dict(_nomi[spec]._d)
        if not spec.strip():
            return dict(_nomi['TkDefaultFont']._d)
        spec = _t._lista(spec)
        if len(spec) > 1 and not re.fullmatch(r'-?\d+(\.\d+)?', str(spec[1])):
            # 'Segoe UI 10 bold' senza graffe
            k = next((i for i, x in enumerate(spec) if re.fullmatch(r'-?\d+(\.\d+)?', str(x))), len(spec))
            spec = (' '.join(spec[:k]),) + tuple(spec[k:])
    spec = tuple(spec)
    if spec:
        if str(spec[0]) in _nomi and len(spec) == 1:
            return dict(_nomi[str(spec[0])]._d)
        d['family'] = str(spec[0])
    if len(spec) > 1:
        d['size'] = int(float(spec[1]))
    for x in spec[2:]:
        for s in _t._lista(x):
            if s in ('bold', 'normal'):
                d['weight'] = s
            elif s in ('italic', 'roman'):
                d['slant'] = s
            elif s in ('underline', 'overstrike'):
                d[s] = 1
    return d


def _normalizza(v):
    if isinstance(v, Font) or v in ('', None):
        return v
    if isinstance(v, str):
        return _nomi.get(v, v)
    return tuple(v)


def _come_testo(v):
    return _t._testo(v) if not isinstance(v, Font) else v.name


class _Risolto:
    """Carattere pronto per misura e disegno."""
    def __init__(self, d):
        s = d['size'] or 9
        self.px = max(1, round(s * _t._S.scaling) if s > 0 else -s)
        self.d = d
        fam = d['family']
        semi = 'semibold' in fam.lower()
        fam = re.sub(r'\s*semibold', '', fam, flags=re.I)
        if fam.lower() in ('courier new', 'courier', 'consolas', 'tkfixedfont'):
            fam = f"'{fam}',Consolas,monospace"
        elif 'cambria' in fam.lower() or 'times' in fam.lower():
            fam = f"'{fam}',Cambria,serif"
        else:
            fam = f"'{fam}','Segoe UI',Selawik,'Open Sans',system-ui,sans-serif"
        peso = 700 if d['weight'] == 'bold' else 600 if semi else 400
        self.css1 = f"{'italic ' if d['slant'] == 'italic' else ''}{peso} {self.px}px"
        self.fam = fam
        self.linea = round(self.px * 1.33)
        self.larg = {}

    def measure(self, testo):
        testo = str(testo)
        w = self.larg.get(testo)
        if w is None:
            if len(self.larg) > 20000:
                self.larg.clear()
            w = self.larg[testo] = int(-(-float(tkdom.misura(f'{self.css1} {self.fam}', testo)) // 1)) if testo else 0
        return w

    def metrics(self, k=None, **kw):
        m = {'ascent': round(self.px * 1.08), 'descent': self.linea - round(self.px * 1.08), 'linespace': self.linea, 'fixed': 0}
        return m[k] if k else m

    def _css(self, riga=True):
        s = f'font:{self.css1}' + (f'/{self.linea}px ' if riga else ' ') + self.fam + ';'
        dec = ('underline ' if self.d['underline'] else '') + ('line-through' if self.d['overstrike'] else '')
        return s + (f'text-decoration:{dec};' if dec else '')


def _risolvi(spec):
    d = _scomponi(spec if spec not in ('', None) else 'TkDefaultFont')
    k = (tuple(d.values()), _t._S.scaling)
    r = _cache.get(k)
    if r is None:
        r = _cache[k] = _Risolto(d)
    return r


class Font:
    def __init__(self, root=None, font=None, name=None, exists=False, **options):
        global _n
        if exists:
            if name not in _nomi:
                raise _t.TclError(f'named font {name} does not already exist')
            self._d = _nomi[name]._d
            self.name = name
            return
        d = _scomponi(font) if font else _scomponi('TkDefaultFont') if 'TkDefaultFont' in _nomi else _scomponi(('Segoe UI', 9))
        _n += 1
        self.name = name or f'font{_n}'
        self._d = d
        self._applica(options)
        _nomi[self.name] = self

    def _applica(self, o):
        for k, v in o.items():
            if k not in self._d:
                raise _t.TclError(f'bad option "-{k}"')
            self._d[k] = int(float(v)) if k in ('size', 'underline', 'overstrike') else str(v)

    def __str__(self):
        return self.name

    def __eq__(self, o):
        return isinstance(o, Font) and o.name == self.name

    __hash__ = object.__hash__

    def cget(self, option):
        return self._d[option]

    __getitem__ = cget

    def __setitem__(self, k, v):
        self.configure(**{k: v})

    def configure(self, **options):
        if not options:
            return dict(self._d)
        prima = dict(self._d)
        self._applica(options)
        if self._d != prima:
            _t._rifai_font()

    config = configure

    def actual(self, option=None, displayof=None):
        return self._d[option] if option else dict(self._d)

    def copy(self):
        return Font(font=self)

    def measure(self, text, displayof=None):
        return _risolvi(self).measure(text)

    def metrics(self, *options, **kw):
        r = _risolvi(self)
        return r.metrics(options[0]) if options else r.metrics()


def nametofont(name, root=None):
    n = str(name)
    if n not in _nomi:
        raise _t.TclError(f'named font {n} does not already exist')
    return _nomi[n]


def families(root=None, displayof=None):
    return ('Segoe UI', 'Segoe UI Semibold', 'Arial', 'Cambria', 'Courier New')


def names(root=None):
    return tuple(_nomi)


for _x in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont', 'TkHeadingFont', 'TkCaptionFont', 'TkSmallCaptionFont', 'TkIconFont', 'TkTooltipFont'):
    Font(name=_x, family='Segoe UI', size=9, weight='normal')
Font(name='TkFixedFont', family='Courier New', size=10)
