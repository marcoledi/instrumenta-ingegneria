"""Tkinter per il browser: stesse chiamate della libreria standard, disegno nel DOM.

Serve a eseguire in Pyodide le interfacce dei programmi desktop SENZA modificarle.
Riproduce solo la parte di Tkinter usata dai programmi del sito: disposizione (pack, grid,
place), widget classici e ttk (vedi ttk.py), Canvas, menu, eventi, variabili, dialoghi.
Non contiene calcoli strutturali: quelli restano nei file originali dei programmi.
"""
import base64
import html as _html
import json
import os
import re
import struct
import sys
import traceback

from js import tkdom

from . import _dati

TkVersion = 8.6
TclVersion = 8.6
wantobjects = 1
READABLE, WRITABLE, EXCEPTION = 2, 4, 8

NO = FALSE = OFF = 0
YES = TRUE = ON = 1
N, S, W, E = 'n', 's', 'w', 'e'
NW, SW, NE, SE, NS, EW, NSEW, CENTER = 'nw', 'sw', 'ne', 'se', 'ns', 'ew', 'nsew', 'center'
NONE, X, Y, BOTH = 'none', 'x', 'y', 'both'
LEFT, TOP, RIGHT, BOTTOM = 'left', 'top', 'right', 'bottom'
RAISED, SUNKEN, FLAT, RIDGE, GROOVE, SOLID = 'raised', 'sunken', 'flat', 'ridge', 'groove', 'solid'
HORIZONTAL, VERTICAL = 'horizontal', 'vertical'
NUMERIC, CHAR, WORD, BASELINE, INSIDE, OUTSIDE = 'numeric', 'char', 'word', 'baseline', 'inside', 'outside'
SEL, SEL_FIRST, SEL_LAST, END, INSERT, CURRENT, ANCHOR, ALL = 'sel', 'sel.first', 'sel.last', 'end', 'insert', 'current', 'anchor', 'all'
NORMAL, DISABLED, ACTIVE, HIDDEN = 'normal', 'disabled', 'active', 'hidden'
CASCADE, CHECKBUTTON, COMMAND, RADIOBUTTON, SEPARATOR = 'cascade', 'checkbutton', 'command', 'radiobutton', 'separator'
SINGLE, BROWSE, MULTIPLE, EXTENDED = 'single', 'browse', 'multiple', 'extended'
DOTBOX, UNDERLINE, PIESLICE, CHORD, ARC = 'dotbox', 'underline', 'pieslice', 'chord', 'arc'
FIRST, LAST, BUTT, PROJECTING, ROUND, BEVEL, MITER = 'first', 'last', 'butt', 'projecting', 'round', 'bevel', 'miter'
MOVETO, SCROLL, UNITS, PAGES = 'moveto', 'scroll', 'units', 'pages'

SCARICATI = '/scaricati'
APERTI = '/aperti'


class TclError(Exception):
    pass


class _Stato:
    """Stato unico dell'applicazione aperta nella pagina."""
    def __init__(self):
        self.root = None
        self.widgets = {}      # percorso -> widget
        self.perid = {}        # numero -> widget
        self.nid = 0
        self.ops = []
        self.sporchi = {}
        self.disponi = False
        self.idle = []
        self.timer = {}
        self.ntimer = 0
        self.previsto = False
        self.prof = 0
        self.legami = {}       # etichetta -> {sequenza: [funzioni]}
        self.scaling = 96 / 72
        self.immagini = {}
        self.predef = []
        self.fuoco = None
        self.scorso = False
        self.comando = None    # ultimo comando dell'utente, per riaprire i file scelti
        self.risposte = []
        self.ripeti = None
        self.pronto = None
        self.salvati = {}
        self.misure = {}
        self.vista = (1280, 800)


_S = _Stato()


def _op(*a):
    _S.ops.append(a)
    _programma()


def _programma():
    if not _S.previsto:
        _S.previsto = True
        tkdom.timer(0, 0)


def _errore():
    testo = traceback.format_exc()
    r = _S.root
    if r is not None and getattr(r, 'report_callback_exception', None):
        try:
            r.report_callback_exception(*sys.exc_info())
            return
        except Exception:
            testo = traceback.format_exc()
    tkdom.errore(testo)


def _chiama(f, *a):
    try:
        return f(*a)
    except SystemExit:
        if _S.root:
            _S.root.destroy()
    except Exception:
        _errore()


def _px(v, base=0):
    """Distanza in pixel: numeri, '12', '3p', '1i', '2c', '5m'."""
    if v is None or v == '':
        return base
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip()
    try:
        return float(s) if '.' in s else int(s)
    except ValueError:
        pass
    k = {'p': 1 / 72, 'i': 1, 'c': 1 / 2.54, 'm': 1 / 25.4}.get(s[-1:])
    if k is None:
        raise TclError(f'bad screen distance "{v}"')
    try:
        return round(float(s[:-1]) * k * 96)
    except ValueError:
        raise TclError(f'bad screen distance "{v}"') from None


def _lista(v):
    if v is None or v == '':
        return ()
    if isinstance(v, (tuple, list)):
        return tuple(v)
    if isinstance(v, str):
        return tuple(a or b for a, b in re.findall(r'\{([^}]*)\}|(\S+)', v))
    return (v,)


def _pad2(v):
    p = [int(_px(x)) for x in _lista(v)] or [0]
    return (p[0], p[1]) if len(p) > 1 else (p[0], p[0])


def _pad4(v):
    p = [int(_px(x)) for x in _lista(v)]
    if not p:
        return (0, 0, 0, 0)
    if len(p) == 1:
        return (p[0],) * 4
    if len(p) == 2:
        return (p[0], p[1], p[0], p[1])
    if len(p) == 3:
        return (p[0], p[1], p[2], p[1])
    return tuple(p[:4])


_SISTEMA = {'systembuttonface': '#f0f0f0', 'systembuttontext': '#000000', 'systemwindow': '#ffffff', 'systemwindowtext': '#000000',
            'systemhighlight': '#0078d7', 'systemhighlighttext': '#ffffff', 'systemdisabledtext': '#6d6d6d',
            'systemwindowframe': '#646464', 'systemmenu': '#f0f0f0', 'systemmenutext': '#000000', 'systemscrollbar': '#c8c8c8'}


def _col(c, vuoto='transparent'):
    if c is None or c == '':
        return vuoto
    c = str(c)
    b = c.lower()
    if b in _SISTEMA:
        return _SISTEMA[b]
    m = re.fullmatch(r'gr[ae]y(\d+)', b)
    if m:
        g = round(int(m[1]) * 2.55)
        return f'rgb({g},{g},{g})'
    return b.replace(' ', '')


def _testo(v):
    if v is None:
        return ''
    if isinstance(v, bool):
        return '1' if v else '0'
    if isinstance(v, (tuple, list)):
        return ' '.join(('{' + str(x) + '}') if (' ' in str(x) or x == '') else str(x) for x in v)
    return str(v)


def _esc(s):
    return _html.escape(str(s), quote=True)


def _vero(v):
    if isinstance(v, str):
        b = v.strip().lower()
        if b in ('1', 'true', 'yes', 'on', 't', 'y'):
            return True
        if b in ('0', 'false', 'no', 'off', 'f', 'n', ''):
            return False
        try:
            return float(b) != 0
        except ValueError:
            raise ValueError('invalid literal for getboolean()') from None
    return bool(v)


# ---------------------------------------------------------------- caratteri
def _fnt(spec):
    from . import font as f
    return f._risolvi(spec)


# ---------------------------------------------------------------- variabili
_nvar = 0


class Variable:
    _iniziale = ''

    def __init__(self, master=None, value=None, name=None):
        global _nvar
        self._name = name or f'PY_VAR{_nvar}'
        _nvar += 1
        self._tracce = []
        self._lettori = []
        self._tk = self._root = _S.root
        _variabili[self._name] = self
        self._valore = self._iniziale if value is None else value

    def __str__(self):
        return self._name

    def set(self, value):
        self._valore = value
        for w in list(self._lettori):
            w._z_variata()
        for modo, nome, f in list(self._tracce):
            if 'write' in modo:
                _chiama(f, self._name, '', 'write')

    initialize = set

    def get(self):
        return self._valore

    def trace_add(self, mode, callback):
        modo = (mode,) if isinstance(mode, str) else tuple(mode)
        nome = f'{id(callback)}{getattr(callback, "__name__", "f")}{len(self._tracce)}'
        self._tracce.append((modo, nome, callback))
        return nome

    def trace_remove(self, mode, cbname):
        self._tracce = [t for t in self._tracce if t[1] != cbname]

    def trace_info(self):
        return [(m, n) for m, n, f in self._tracce]

    def trace_variable(self, mode, callback):
        return self.trace_add({'w': 'write', 'r': 'read', 'u': 'unset'}.get(mode, mode), callback)

    trace = trace_variable

    def trace_vdelete(self, mode, cbname):
        self.trace_remove(mode, cbname)


_variabili = {}


class StringVar(Variable):
    def get(self):
        return _testo(self._valore)


class IntVar(Variable):
    _iniziale = 0

    def get(self):
        v = self._valore
        try:
            return int(v)
        except (TypeError, ValueError):
            try:
                return int(float(v))
            except (TypeError, ValueError):
                raise TclError(f'expected integer but got "{v}"') from None


class DoubleVar(Variable):
    _iniziale = 0.0

    def get(self):
        try:
            return float(self._valore)
        except (TypeError, ValueError):
            raise TclError(f'expected floating-point number but got "{self._valore}"') from None


class BooleanVar(Variable):
    _iniziale = False

    def set(self, value):
        super().set(_vero(value))

    def get(self):
        return _vero(self._valore)


def getint(s):
    return int(s)


def getdouble(s):
    return float(s)


# ---------------------------------------------------------------- immagini
_nimg = 0


class Image:
    pass


class PhotoImage(Image):
    def __init__(self, name=None, cnf={}, master=None, **kw):
        global _nimg
        _nimg += 1
        self.name = name or f'pyimage{_nimg}'
        self._z_b = b''
        self._w = int(kw.get('width', 0) or 0)
        self._z_h = int(kw.get('height', 0) or 0)
        self.tk = _S.root.tk if _S.root else None
        if 'file' in kw and kw['file']:
            try:
                with open(kw['file'], 'rb') as f:
                    self._z_b = f.read()
            except OSError as e:
                raise TclError(f'couldn\'t open "{kw["file"]}": {e.strerror}') from None
        elif kw.get('data'):
            d = kw['data']
            self._z_b = d if isinstance(d, bytes) and d[:4] in (b'\x89PNG', b'GIF8') else base64.b64decode(d)
        if self._z_b:
            if self._z_b[:8] == b'\x89PNG\r\n\x1a\n':
                self._w, self._z_h = struct.unpack('>II', self._z_b[16:24])
                self._z_mime = 'png'
            elif self._z_b[:3] == b'GIF':
                self._w, self._z_h = struct.unpack('<HH', self._z_b[6:10])
                self._z_mime = 'gif'
            else:
                raise TclError('couldn\'t recognize data in image file')
            self._z_url = f'data:image/{self._z_mime};base64,' + base64.b64encode(self._z_b).decode()
        else:
            self._z_url = ''
        _S.immagini[self.name] = self

    def __str__(self):
        return self.name

    def width(self):
        return self._w

    def height(self):
        return self._z_h

    def __getitem__(self, k):
        return self.cget(k)

    def cget(self, k):
        return {'width': self._w, 'height': self._z_h}.get(k, '')

    def configure(self, **kw):
        pass

    config = configure

    def _z_scala(self, fx, fy):
        n = PhotoImage(master=None)
        n._z_b, n._z_url = self._z_b, self._z_url
        n._w, n._z_h = max(1, fx(self._w)), max(1, fy(self._z_h))
        return n

    def zoom(self, x, y=''):
        y = y or x
        return self._z_scala(lambda v: v * x, lambda v: v * y)

    def subsample(self, x, y=''):
        y = y or x
        return self._z_scala(lambda v: -(-v // x), lambda v: -(-v // y))

    def copy(self, **kw):
        return self._z_scala(lambda v: v, lambda v: v)

    def _z_html(self):
        return f'<img src="{self._z_url}" width="{self._w}" height="{self._z_h}" alt="">'


def _img(nome):
    if isinstance(nome, (tuple, list)):
        nome = nome[0] if nome else ''
    if not nome:
        return None
    i = _S.immagini.get(str(nome))
    if i is None:
        raise TclError(f'image "{nome}" doesn\'t exist')
    return i


# ---------------------------------------------------------------- eventi
class EventType(str):
    pass


class Event:
    def __init__(self, tipo, widget, **kw):
        self.type = tipo
        self.widget = widget
        self.x = self.y = self.x_root = self.y_root = 0
        self.width = self.height = 0
        self.char = self.keysym = ''
        self.keycode = self.keysym_num = self.num = self.state = self.delta = self.serial = self.time = 0
        self.__dict__.update(kw)

    def __repr__(self):
        return f'<{self.type} event>'


_MOD = {'Control': 4, 'Shift': 1, 'Alt': 131072, 'Lock': 0, 'B1': 256, 'Button1': 256, 'Double': -2, 'Triple': -3, 'Any': 0, 'Mod1': 131072, 'M1': 131072, 'Command': 4}
_TIPI = {'Button': 'ButtonPress', 'Key': 'KeyPress'}
_NOMI = {'ButtonPress', 'ButtonRelease', 'Motion', 'KeyPress', 'KeyRelease', 'Enter', 'Leave', 'FocusIn', 'FocusOut', 'Configure', 'MouseWheel',
         'Destroy', 'Map', 'Unmap', 'Expose', 'Visibility', 'Activate', 'Deactivate', 'Property'}


def _seq(s):
    """'<Control-Shift-s>' -> (modificatori, tipo, dettaglio)."""
    if s.startswith('<<'):
        return (0, 1, s, None)
    if not s.startswith('<'):
        return (0, 1, 'KeyPress', s)
    parti = s[1:-1].replace(' ', '-').split('-')
    if s[1:-1].endswith('--'):
        parti = s[1:-1][:-2].split('-') + ['minus']
    mod = 0
    clic = 1
    tipo = dett = None
    for p in parti:
        if p == '':
            continue
        if tipo is None and p in _MOD and p not in _NOMI:
            if _MOD[p] < 0:
                clic = -_MOD[p]
            else:
                mod |= _MOD[p]
        elif tipo is None and (_TIPI.get(p, p) in _NOMI):
            tipo = _TIPI.get(p, p)
        else:
            dett = p
    if tipo is None:
        tipo = 'ButtonPress' if dett and dett.isdigit() else 'KeyPress'
    return (mod, clic, tipo, dett)


_TASTI = {'Enter': 'Return', 'ArrowUp': 'Up', 'ArrowDown': 'Down', 'ArrowLeft': 'Left', 'ArrowRight': 'Right', ' ': 'space', 'Backspace': 'BackSpace',
          'PageUp': 'Prior', 'PageDown': 'Next', '+': 'plus', '-': 'minus', '=': 'equal', '.': 'period', ',': 'comma', 'Control': 'Control_L', 'Shift': 'Shift_L', 'Alt': 'Alt_L'}
_CHAR = {'Enter': '\r', 'Tab': '\t', 'Escape': '\x1b', 'Backspace': '\x08', 'Delete': '\x7f'}


def _smista(w, ev, clic=1, dett=None):
    """Applica le associazioni di widget, classe, finestra e 'all'. Restituisce True se una ha dato 'break'."""
    try:
        cima = w.winfo_toplevel()
    except Exception:
        cima = None
    etichette = [str(w), w.winfo_class()]
    if cima is not None and cima is not w:
        etichette.append(str(cima))
    etichette.append('all')
    tipo = str(ev.type)
    for et in etichette:
        tab = _S.legami.get(et)
        if not tab:
            continue
        scelto = None
        for (mod, n, t, d), ff in tab.items():
            if t != tipo or n > clic or (d is not None and d != dett):
                continue
            if mod & ~ev.state:
                continue
            peso = (d is not None, n, bin(mod).count('1'))
            if scelto is None or peso > scelto[0]:
                scelto = (peso, ff)
        if scelto:
            for f in list(scelto[1]):
                if _chiama(f, ev) == 'break':
                    return True
    return False


def _con_legame(w, tipo, dett=None, mod=0):
    et = [str(w), w.winfo_class(), str(w.winfo_toplevel()), 'all']
    return any(t == tipo and d == dett and m == mod for e in et for (m, n, t, d) in _S.legami.get(e, ()))


def _comando(f):
    """Esegue un comando dell'utente ricordandolo: serve ai dialoghi di apertura file."""
    _S.comando = f
    _S.risposte = []
    return _chiama(f)


def _evento(tipo, nid, testo):
    d = json.loads(testo)
    blocca = False
    try:
        if tipo == 'timer':
            if nid == 0:
                _S.previsto = False
            else:
                f = _S.timer.pop(nid, None)
                if f:
                    _chiama(*f)
        elif tipo == 'misura':
            _misura()
        elif tipo == 'file':
            os.makedirs(APERTI, exist_ok=True)
            _S.pronto = APERTI + '/' + os.path.basename(d['n'])
            with open(_S.pronto, 'wb') as f:
                f.write(base64.b64decode(d['b']))
            _S.salvati[_S.pronto] = os.stat(_S.pronto).st_mtime_ns
            _S.ripeti = list(_S.risposte)
            if _S.comando:
                _chiama(_S.comando)
            _S.pronto = _S.ripeti = None
        else:
            w = _S.perid.get(nid)
            if w is not None:
                blocca = _evento_widget(tipo, w, d)
    except Exception:
        _errore()
    _scarica()
    _aggiorna()
    return bool(blocca)


def _evento_widget(tipo, w, d):
    st = d.get('s', 0)
    if tipo in ('giu', 'su', 'muovi', 'entra', 'esce', 'rotella'):
        ev = Event({'giu': 'ButtonPress', 'su': 'ButtonRelease', 'muovi': 'Motion', 'entra': 'Enter', 'esce': 'Leave', 'rotella': 'MouseWheel'}[tipo], w,
                   x=d['x'], y=d['y'], x_root=d['X'], y_root=d['Y'], state=st, num=d.get('n', 0), delta=d.get('d', 0))
        if tipo == 'rotella':
            _S.scorso = False
            b = _smista(w, ev)
            return b or _S.scorso
        if tipo == 'giu':
            ev.state = st & ~256
            if _disabilitato(w):
                return False
            b = _smista(w, ev, max(1, d.get('c', 1)), str(d['n']))
            if not b and w.winfo_exists():
                w._z_premuto(d, ev)
            return b
        return _smista(w, ev, 1, str(d['n']) if tipo == 'su' else None)
    if tipo in ('tasto', 'tastosu'):
        k = d['k']
        if k == 'v' and st & 4 and tipo == 'tasto':
            return False  # gestito dall'evento 'incolla' con gli appunti già letti
        ks = _TASTI.get(k, k)
        ch = k if len(k) == 1 else _CHAR.get(k, '')
        ev = Event('KeyPress' if tipo == 'tasto' else 'KeyRelease', w, state=st, keysym=ks, char=ch, keycode=d.get('c', 0))
        if tipo == 'tasto' and (st & 4 or re.fullmatch(r'F\d+', ks)):
            esito = [False]

            def comando():
                esito[0] = _smista(w, ev, 1, ks)
            c, r = _S.comando, _S.risposte
            _comando(comando)
            legato = any(_con_legame(w, 'KeyPress', ks, m) for m in (st, st & 4))
            if not legato:
                _S.comando, _S.risposte = c, r
            return esito[0] or legato
        b = _smista(w, ev, 1, ks)
        if not b and tipo == 'tasto' and w.winfo_exists():
            b = w._z_digitato(ks, ev)
        return b
    if tipo == 'incollabile':
        return any(_con_legame(w, 'KeyPress', k, 4) for k in 'vV')
    if tipo == 'incolla':
        return _smista(w, Event('KeyPress', w, state=4, keysym='v', char='\x16'), 1, 'v')
    if tipo == 'fuoco':
        _S.fuoco = w
        _smista(w, Event('FocusIn', w))
    elif tipo == 'sfuoco':
        if _S.fuoco is w:
            _S.fuoco = None
        _smista(w, Event('FocusOut', w))
    elif tipo == 'comando':
        w._z_attiva()
    elif tipo == 'chiudi':
        w._z_chiudi()
    elif tipo == 'menu':
        w._z_scelto(int(d['i']))
    elif tipo in ('scritto', 'scelto', 'scorri', 'barra'):
        getattr(w, '_' + tipo + '_dom')(d)
    return False


def _disabilitato(w):
    return str(w._z_opt.get('state', '')) == 'disabled'


def _scarica():
    """Consegna all'utente i file scritti dal programma nei percorsi scelti con 'Salva'."""
    for p, vecchio in list(_S.salvati.items()):
        try:
            t = os.stat(p).st_mtime_ns
        except OSError:
            continue
        if t != vecchio:
            _S.salvati[p] = t
            with open(p, 'rb') as f:
                tkdom.scarica(os.path.basename(p), base64.b64encode(f.read()).decode())


# ---------------------------------------------------------------- disposizione
def _misura():
    r = _S.root
    if r is None:
        return
    nuova = (tkdom.larghezza(), tkdom.altezza())
    if nuova != r._z_dim:
        r._z_dim = nuova
        r._z_inv()


def _assegna(w, x, y, lw, lh, vis=True):
    x, y, lw, lh = int(round(x)), int(round(y)), max(1, int(round(lw))), max(1, int(round(lh)))
    if not vis:
        if w._z_vis:
            w._z_vis = False
            w._z_sporca()
        return
    nuovo = (x, y, lw, lh)
    if nuovo != w._z_geo or not w._z_vis:
        cambia = nuovo != w._z_geo or not w._z_vista_prima
        w._z_geo = nuovo
        w._z_vis = w._z_vista_prima = True
        w._z_sporca()
        if cambia:
            _S.conf.append(w)
        w._z_ld = True
    if w._z_ld:
        w._z_ld = False
        w._z_distribuisci()


_S.conf = []


def _nascondi_fuori(m):
    for c in m._z_figli.values():
        if c._z_gestore is None and not isinstance(c, Toplevel) and c._z_vis:
            c._z_vis = False
            c._z_sporca()


def _espandi(slaves, i, cav, orizz):
    minimo = cav
    n = 0
    for w in slaves[i:]:
        o = w._z_pk
        rw, rh = w._z_richiesta()
        a = (rw + sum(o['padx']) + 2 * o['ipadx']) if orizz else (rh + sum(o['pady']) + 2 * o['ipady'])
        traverso = o['side'] in ((TOP, BOTTOM) if orizz else (LEFT, RIGHT))
        if traverso:
            if n:
                minimo = min(minimo, (cav - a) / n)
        else:
            cav -= a
            if o['expand']:
                n += 1
    if n:
        minimo = min(minimo, cav / n)
    return max(0, int(minimo))


def _barre_prima(ss):
    """Nelle finestre strette un riquadro largo toglierebbe tutto lo spazio alla propria barra,
    che sparirebbe: la barra a destra o in basso viene sistemata prima del riquadro che scorre."""
    out = []
    for w in ss:
        i = len(out)
        if isinstance(w, Scrollbar) and w._z_pk['side'] in (RIGHT, BOTTOM):
            while i and isinstance(out[i - 1], _Scorrevole) and out[i - 1]._z_pk['expand']:
                i -= 1
        out.insert(i, w)
    return out


def _pack(m, X0, Y0, W0, H0):
    x, y, cw, ch = X0, Y0, W0, H0
    ss = _barre_prima(m._z_pack)
    for i, w in enumerate(ss):
        o = w._z_pk
        rw, rh = w._z_richiesta()
        px, py = o['padx'], o['pady']
        rw += 2 * o['ipadx']
        rh += 2 * o['ipady']
        if o['side'] in (TOP, BOTTOM):
            fw = cw
            fh = rh + sum(py)
            if o['expand']:
                fh += _espandi(ss, i, ch, False)
            ch -= fh
            if ch < 0:
                fh += ch
                ch = 0
            fx = x
            if o['side'] == TOP:
                fy = y
                y += fh
            else:
                fy = y + ch
        else:
            fh = ch
            fw = rw + sum(px)
            if o['expand']:
                fw += _espandi(ss, i, cw, True)
            cw -= fw
            if cw < 0:
                fw += cw
                cw = 0
            fy = y
            if o['side'] == LEFT:
                fx = x
                x += fw
            else:
                fx = x + cw
        aw, ah = fw - sum(px), fh - sum(py)
        ww = aw if o['fill'] in (X, BOTH) or rw > aw else rw
        wh = ah if o['fill'] in (Y, BOTH) or rh > ah else rh
        ax, ay = _ancora(o['anchor'], aw - ww, ah - wh)
        _assegna(w, fx + px[0] + ax, fy + py[0] + ay, ww, wh, ww > 0 and wh > 0)


def _ancora(a, dx, dy):
    a = str(a).lower()
    x = 0 if 'w' in a else dx if ('e' in a and a != 'center') else dx / 2
    y = 0 if 'n' in a and a != 'center' else dy if 's' in a else dy / 2
    return x, y


def _pack_req(m):
    mw = mh = w = h = 0
    for s in m._z_pack:
        o = s._z_pk
        rw, rh = s._z_richiesta()
        rw += sum(o['padx']) + 2 * o['ipadx']
        rh += sum(o['pady']) + 2 * o['ipady']
        if o['side'] in (TOP, BOTTOM):
            mw = max(mw, rw + w)
            h += rh
        else:
            mh = max(mh, rh + h)
            w += rw
    return max(mw, w), max(mh, h)


def _asse(voci, conf):
    n = max([i + s for i, s, r in voci] + [i + 1 for i, c in conf.items() if c['minsize'] or c['weight']] + [0])
    sz = [conf.get(i, _C0)['minsize'] for i in range(n)]
    for i, s, r in voci:
        if s == 1:
            sz[i] = max(sz[i], r)
    for i in range(n):
        c = conf.get(i, _C0)
        if sz[i]:
            sz[i] += c['pad']
    gruppi = {}
    for i in range(n):
        u = conf.get(i, _C0)['uniform']
        if u:
            gruppi.setdefault(u, []).append(i)

    def uniforma():
        for g in gruppi.values():
            u = max(-(-sz[i] // max(1, conf[i]['weight'])) for i in g)
            for i in g:
                sz[i] = u * max(1, conf[i]['weight'])
    uniforma()
    for i, s, r in sorted((v for v in voci if v[1] > 1), key=lambda v: v[1]):
        manca = r - sum(sz[i:i + s])
        if manca > 0:
            pesi = [conf.get(k, _C0)['weight'] for k in range(i, i + s)]
            if not sum(pesi):
                pesi = [1] * s
            _riparti(sz, range(i, i + s), pesi, manca)
    uniforma()
    return sz


_C0 = {'weight': 0, 'minsize': 0, 'pad': 0, 'uniform': ''}


def _riparti(sz, idx, pesi, extra):
    tot = sum(pesi)
    fatto = acc = 0
    for k, p in zip(idx, pesi):
        acc += p
        v = int(extra * acc / tot)
        sz[k] += v - fatto
        fatto = v


def _grid_sz(m):
    rr, cc = [], []
    for s in m._z_grid:
        o = s._z_gr
        rw, rh = s._z_richiesta()
        cc.append((o['column'], o['columnspan'], rw + sum(o['padx']) + 2 * o['ipadx']))
        rr.append((o['row'], o['rowspan'], rh + sum(o['pady']) + 2 * o['ipady']))
    return _asse(cc, m._z_cc), _asse(rr, m._z_rc)


def _adatta(sz, conf, disp):
    sz = list(sz)
    extra = disp - sum(sz)
    pesi = [conf.get(i, _C0)['weight'] for i in range(len(sz))]
    if not sum(pesi) or not extra:
        return sz
    if extra > 0:
        _riparti(sz, range(len(sz)), pesi, extra)
        return sz
    minimi = [conf.get(i, _C0)['minsize'] for i in range(len(sz))]
    for _ in range(len(sz)):
        att = [i for i in range(len(sz)) if pesi[i] and sz[i] > minimi[i]]
        if not att or extra >= 0:
            break
        tot = sum(pesi[i] for i in att)
        resto = extra
        for i in att:
            d = max(minimi[i] - sz[i], extra * pesi[i] / tot)
            d = int(d) if d > -1 and d != 0 else int(d)
            sz[i] += d
            resto -= d
        if resto == extra:
            break
        extra = resto
    return sz


def _grid(m, x, y, w, h):
    cs, rs = _grid_sz(m)
    cs = _adatta(cs, m._z_cc, w)
    rs = _adatta(rs, m._z_rc, h)
    ox = [0]
    for v in cs:
        ox.append(ox[-1] + v)
    oy = [0]
    for v in rs:
        oy.append(oy[-1] + v)
    for s in m._z_grid:
        o = s._z_gr
        c, r = o['column'], o['row']
        cx, cy = ox[c] + o['padx'][0], oy[r] + o['pady'][0]
        cw = ox[min(c + o['columnspan'], len(cs))] - ox[c] - sum(o['padx'])
        ch = oy[min(r + o['rowspan'], len(rs))] - oy[r] - sum(o['pady'])
        rw, rh = s._z_richiesta()
        rw += 2 * o['ipadx']
        rh += 2 * o['ipady']
        st = o['sticky']
        ew, ns = 'e' in st and 'w' in st, 'n' in st and 's' in st
        ww = cw if ew or rw > cw else rw
        wh = ch if ns or rh > ch else rh
        dx = 0 if ew or 'w' in st else cw - ww if 'e' in st else (cw - ww) / 2
        dy = 0 if ns or 'n' in st else ch - wh if 's' in st else (ch - wh) / 2
        _assegna(s, x + cx + int(dx), y + cy + int(dy), ww, wh, ww > 0 and wh > 0)


def _aggiorna():
    """Ciclo di aggiornamento: disposizione, eventi Configure, attività in attesa, disegno."""
    if _S.root is None or _S.prof > 3:
        return
    _S.prof += 1
    try:
        for _ in range(25):
            lavoro = False
            if _S.disponi:
                _S.disponi = False
                lavoro = True
                for t in [w for w in list(_S.widgets.values()) if isinstance(w, (Tk, Toplevel))]:
                    t._z_disponi_cima()
            conf, _S.conf = _S.conf, []
            for w in conf:
                if w._z_esiste:
                    lavoro = True
                    _smista(w, Event('Configure', w, x=w._z_geo[0], y=w._z_geo[1], width=w._z_geo[2], height=w._z_geo[3]))
                    if w._z_esiste and w._z_scorre:
                        w._z_avvisa_scorrimento()
            if _S.prof == 1 or not lavoro:
                idle, _S.idle = _S.idle, []
                for n, f, a in idle:
                    lavoro = True
                    _chiama(f, *a)
            if not lavoro:
                break
        for w in list(_S.sporchi.values()):
            if w._z_esiste:
                w._z_disegna()
        _S.sporchi.clear()
        if _S.ops and _S.prof == 1 or len(_S.ops) > 4000:
            ops, _S.ops = _S.ops, []
            tkdom.applica(json.dumps(ops))
    finally:
        _S.prof -= 1
    if _S.root is not None and (_S.disponi or _S.idle or _S.ops or _S.sporchi):
        _programma()


# ---------------------------------------------------------------- base dei widget
class _TkFinto:
    """Le poche chiamate dirette a Tcl usate dai programmi."""
    def call(self, *a):
        a = tuple(str(x) for x in a)
        if a[:2] == ('tk', 'scaling'):
            if len(a) > 2:
                nuovo = float(a[-1])
                if abs(nuovo - _S.scaling) > 1e-9:
                    _S.scaling = nuovo
                    _rifai_font()
                return ''
            return _S.scaling
        if a[:2] == ('tk', 'windowingsystem'):
            return 'win32'
        if a[:2] == ('info', 'patchlevel'):
            return '8.6.15'
        return ''

    def eval(self, s):
        return ''

    def splitlist(self, v):
        return _lista(v)

    def getboolean(self, v):
        return _vero(v)

    def createcommand(self, *a):
        pass


def _rifai_font():
    """Un carattere o uno stile è cambiato: tutte le misure vanno rifatte."""
    _S.misure.clear()
    for w in _S.widgets.values():
        w._z_req = None
        w._z_ld = True
        w._z_sporca()
        if isinstance(w, Canvas):
            w._z_svg = True
    _S.disponi = True
    _programma()


class Misc:
    master = None
    _z_k = ''
    _w = '.'
    _z_scorre = False
    _tipo_dom = 'div'
    _z_alias = {'bd': 'borderwidth', 'bg': 'background', 'fg': 'foreground', 'validatecommand': 'validatecommand', 'vcmd': 'validatecommand', 'invcmd': 'invalidcommand'}

    # --- creazione
    def _z_nasce(self, master, cnf, kw):
        opz = {}
        for o in (cnf or {}, kw):
            opz.update({(k[:-1] if k.endswith('_') else k): v for k, v in o.items() if v is not None})
        nome = opz.pop('name', None)
        opz.pop('class', None) if self._z_k in ('ttk.x',) else None
        self._z_esiste = True
        self._z_figli = {}
        self._z_ult = {}
        self._z_gestore = None
        self._z_pack = []
        self._z_grid = []
        self._z_place = []
        self._z_cc, self._z_rc = {}, {}
        self._z_propaga = True
        self._z_geo = (0, 0, 1, 1)
        self._z_vis = False
        self._z_vista_prima = False
        self._z_req = None
        self._z_ld = True
        self._z_css = self._z_cont = None
        self.master = master
        if master is None:
            self._w = '.'
            self.tk = _TkFinto()
        else:
            if not nome:
                b = type(self).__name__.lower()
                n = master._z_ult.get(b, 0) + 1
                master._z_ult[b] = n
                nome = f'!{b}' + (str(n) if n > 1 else '')
            self._name = nome
            self._w = ('' if master._w == '.' else master._w) + '.' + nome
            self.tk = master.tk
            master._z_figli[nome] = self
        self.widgetName = type(self).__name__.lower()
        self._z_opt = dict(_dati.OPZ[self._z_k])
        if self._z_k.startswith('tk.'):
            for pat, v in _S.predef:
                m = re.fullmatch(r'\*(?:(\w+)[.*])?(\w+)', pat)
                if m and (not m[1] or m[1] == self.winfo_class()) and m[2].lower() in self._z_opt:
                    self._z_opt[m[2].lower()] = v
        _S.nid += 1
        self._z_id = _S.nid
        _S.widgets[self._w] = self
        _S.perid[self._z_id] = self
        if self._tipo_dom:
            _op('crea', self._z_id, self._tipo_dom, master._z_id if master is not None else 0)
        self._z_prepara()
        self._z_imposta(opz)

    def _z_prepara(self):
        pass

    @property
    def children(self):
        return self._z_figli

    def __str__(self):
        return self._w

    def __repr__(self):
        return f'<{type(self).__module__}.{type(self).__qualname__} object {self._w}>'

    # --- opzioni
    def _z_nome_opz(self, k):
        k = self._z_alias.get(k, k)
        if k not in self._z_opt:
            raise TclError(f'unknown option "-{k}"')
        return k

    def _z_imposta(self, opz):
        if not opz:
            return
        for k, v in opz.items():
            k = self._z_nome_opz(k)
            vecchio = self._z_opt.get(k)
            if k in ('textvariable', 'variable'):
                self._z_stacca(vecchio)
                if v not in (None, ''):
                    v = v if isinstance(v, Variable) else _variabili.get(str(v), v)
                    if isinstance(v, Variable):
                        v._lettori.append(self)
                self._z_opt[k] = v
                self._z_variata()
                continue
            if k in ('text', 'label') and not isinstance(v, str):
                v = _testo(v)
            if k == 'font' and v:
                v = _norm_font(v)
            if k == 'image' and v:
                _img(v)
            if k in ('width', 'height', 'wraplength', 'borderwidth', 'padx', 'pady') and isinstance(v, str) and v:
                _px(v)
            self._z_opt[k] = v
        self._z_modificate(opz)
        self._z_inv()
        self._z_sporca()

    def _z_stacca(self, v):
        if isinstance(v, Variable) and self in v._lettori:
            v._lettori.remove(self)

    def _z_modificate(self, opz):
        pass

    def _z_variata(self):
        self._z_inv()
        self._z_sporca()

    def configure(self, cnf=None, **kw):
        if not self._z_esiste:
            raise TclError(f'invalid command name "{self._w}"')
        if isinstance(cnf, str):
            k = self._z_nome_opz(cnf)
            return (k, k, k.capitalize(), '', self.cget(k))
        if cnf is None and not kw:
            return {k: (k, k, k.capitalize(), '', self.cget(k)) for k in self._z_opt}
        o = dict(cnf or {})
        o.update(kw)
        self._z_imposta({(k[:-1] if k.endswith('_') else k): v for k, v in o.items() if v is not None})

    config = configure

    def cget(self, key):
        if not self._z_esiste:
            raise TclError(f'invalid command name "{self._w}"')
        v = self._z_opt[self._z_nome_opz(key)]
        if callable(v) and not isinstance(v, (str, Misc)):
            return str(id(v)) + getattr(v, '__name__', 'f')
        if isinstance(v, (Variable, Image, Misc)):
            return str(v)
        if key == 'font':
            return _testo_font(v)
        if isinstance(v, list):
            return tuple(v)
        return v

    __getitem__ = cget

    def __setitem__(self, k, v):
        self.configure({k: v})

    def keys(self):
        return list(self._z_opt)

    # --- stato grafico
    def _z_sporca(self):
        _S.sporchi[self._z_id] = self
        _programma()

    def _z_inv(self):
        w = self
        while w is not None:
            w._z_req = None
            w._z_ld = True
            w = w.master
        _S.disponi = True
        _programma()

    def _z_bordi(self):
        return (0, 0, 0, 0)

    def _z_propria(self):
        return (int(_px(self._z_opt.get('width', 0) or 0)) or 1, int(_px(self._z_opt.get('height', 0) or 0)) or 1)

    def _z_richiesta(self):
        if self._z_req is None:
            if self._z_propaga and (self._z_pack or self._z_grid):
                a, b = _pack_req(self) if self._z_pack else (0, 0)
                if self._z_grid:
                    cs, rs = _grid_sz(self)
                    a, b = max(a, sum(cs)), max(b, sum(rs))
                l, t, r, u = self._z_bordi()
                self._z_req = (int(a) + l + r, int(b) + t + u)
            else:
                self._z_req = tuple(int(v) for v in self._z_propria())
        return self._z_req

    def _z_distribuisci(self):
        l, t, r, b = self._z_bordi()
        w, h = self._z_geo[2] - l - r, self._z_geo[3] - t - b
        if self._z_pack:
            _pack(self, l, t, w, h)
        if self._z_grid:
            _grid(self, l, t, w, h)
        for s in self._z_place:
            o = s._z_pl
            rw, rh = s._z_richiesta()
            ww = _px(o['width']) if o['width'] not in ('', None) else rw if not o['relwidth'] else 0
            wh = _px(o['height']) if o['height'] not in ('', None) else rh if not o['relheight'] else 0
            ww += float(o['relwidth'] or 0) * self._z_geo[2]
            wh += float(o['relheight'] or 0) * self._z_geo[3]
            x = _px(o['x']) + float(o['relx']) * self._z_geo[2]
            y = _px(o['y']) + float(o['rely']) * self._z_geo[3]
            ax, ay = _ancora(o['anchor'], ww, wh)
            _assegna(s, x - ax, y - ay, ww, wh)
        _nascondi_fuori(self)

    def _z_base_css(self):
        x, y, w, h = self._z_geo
        return f'left:{x}px;top:{y}px;width:{w}px;height:{h}px;' + ('' if self._z_vis else 'display:none;')

    def _z_aspetto(self):
        return '', None

    def _z_disegna(self):
        a, c = self._z_aspetto()
        css = self._z_base_css() + a
        if css != self._z_css:
            self._z_css = css
            _S.ops.append(('css', self._z_id, css))
        if c is not None and c != self._z_cont:
            self._z_cont = c
            _S.ops.append(('html', self._z_id, c))

    def _z_premuto(self, d, ev):
        pass

    def _z_digitato(self, ks, ev):
        return False

    def _z_attiva(self):
        pass

    # --- eventi
    def _z_lega(self, et, seq, func, add):
        k = _seq(seq)
        if k[2] == 'Motion':
            tkdom.moto()
        tab = _S.legami.setdefault(et, {})
        if func is None:
            return tab.get(k, '')
        if func == '':
            tab.pop(k, None)
        elif add:
            tab.setdefault(k, []).append(func)
        else:
            tab[k] = [func]
        return str(id(func))

    def bind(self, sequence=None, func=None, add=None):
        if sequence is None:
            return tuple(_S.legami.get(self._w, ()))
        return self._z_lega(self._w, sequence, func, add)

    def unbind(self, sequence, funcid=None):
        _S.legami.get(self._w, {}).pop(_seq(sequence), None)

    def bind_all(self, sequence=None, func=None, add=None):
        return self._z_lega('all', sequence, func, add)

    def unbind_all(self, sequence):
        _S.legami.get('all', {}).pop(_seq(sequence), None)

    def bind_class(self, className, sequence=None, func=None, add=None):
        return self._z_lega(className, sequence, func, add)

    def unbind_class(self, className, sequence):
        _S.legami.get(className, {}).pop(_seq(sequence), None)

    def bindtags(self, tagList=None):
        return (self._w, self.winfo_class(), str(self.winfo_toplevel()), 'all')

    def event_generate(self, sequence, **kw):
        mod, clic, tipo, dett = _seq(sequence)
        kw.setdefault('state', mod)
        ev = Event(tipo, self, **kw)
        if tipo == 'KeyPress':
            ev.keysym = dett or ''
        _smista(self, ev, clic, dett)

    # --- tempo
    def after(self, ms, func=None, *args):
        if func is None:
            return None
        if ms == 'idle':
            return self.after_idle(func, *args)
        _S.ntimer += 1
        n = _S.ntimer
        _S.timer[n] = (func,) + args
        tkdom.timer(n, max(1, int(ms)))
        return f'after#{n}'

    def after_idle(self, func, *args):
        _S.ntimer += 1
        n = f'after#{_S.ntimer}'
        _S.idle.append((n, func, args))
        _programma()
        return n

    def after_cancel(self, id):
        if not id:
            raise ValueError('id must be a valid identifier returned from after or after_idle')
        try:
            _S.timer.pop(int(str(id).split('#')[1]), None)
        except (IndexError, ValueError):
            pass
        _S.idle = [i for i in _S.idle if i[0] != id]

    def update_idletasks(self):
        _aggiorna()

    update = update_idletasks

    def mainloop(self, n=0):
        _aggiorna()

    def quit(self):
        pass

    def register(self, func, subst=None, needcleanup=1):
        return str(id(func))

    _register = register

    # --- fuoco, appunti e varie
    def focus_set(self):
        prima = _S.fuoco
        _S.fuoco = self
        if prima is not self:
            _S.ops.append(('fuoco', self._z_id))
            _programma()

    focus = focus_force = focus_set

    def focus_get(self):
        return _S.fuoco

    focus_displayof = focus_lastfor = focus_get

    def tk_focusNext(self):
        return self

    tk_focusPrev = tk_focusNext

    def grab_set(self):
        pass

    grab_release = grab_set_global = grab_set

    def bell(self, displayof=0):
        pass

    def option_add(self, pattern, value, priority=None):
        _S.predef.append((pattern, _norm_font(value) if pattern.lower().endswith('font') else value))

    def clipboard_get(self, **kw):
        t = str(tkdom.appunti() or '')
        if not t:
            raise TclError('CLIPBOARD selection doesn\'t exist or form "STRING" not defined')
        return t

    def clipboard_clear(self, **kw):
        pass

    def clipboard_append(self, string, **kw):
        pass

    def getint(self, s):
        return int(s)

    def getboolean(self, s):
        return _vero(s)

    def getvar(self, name='PY_VAR'):
        v = _variabili.get(str(name))
        if v is None:
            raise TclError(f'can\'t read "{name}": no such variable')
        return v._valore

    def setvar(self, name='PY_VAR', value='1'):
        if str(name) in _variabili:
            _variabili[str(name)].set(value)

    def nametowidget(self, name):
        n = str(name)
        if n in _S.widgets:
            return _S.widgets[n]
        if not n.startswith('.'):
            n = ('' if self._w == '.' else self._w) + '.' + n
        return _S.widgets[n]

    def lift(self, aboveThis=None):
        _op('su', self._z_id)

    tkraise = lift

    def lower(self, belowThis=None):
        pass

    def destroy(self):
        if not self._z_esiste:
            return
        for c in list(self._z_figli.values()):
            c.destroy()
        _smista(self, Event('Destroy', self))
        self._z_esiste = False
        self._z_stacca(self._z_opt.get('textvariable'))
        self._z_stacca(self._z_opt.get('variable'))
        self._z_sgancia()
        if self.master is not None:
            self.master._z_figli.pop(self._name, None)
            self.master._z_inv()
        _S.widgets.pop(self._w, None)
        _S.perid.pop(self._z_id, None)
        _S.sporchi.pop(self._z_id, None)
        _S.legami.pop(self._w, None)
        if _S.fuoco is self:
            _S.fuoco = None
        if self._tipo_dom:
            _op('via', self._z_id)

    # --- informazioni
    def winfo_children(self):
        return list(self._z_figli.values())

    def winfo_exists(self):
        return 1 if self._z_esiste else 0

    def winfo_class(self):
        return _dati.CLASSI.get(self._z_k, self._z_k.split('.')[1])

    def winfo_id(self):
        return self._z_id

    def winfo_name(self):
        return getattr(self, '_name', 'tk')

    def winfo_parent(self):
        return str(self.master) if self.master is not None else ''

    def winfo_width(self):
        return self._z_geo[2]

    def winfo_height(self):
        return self._z_geo[3]

    def winfo_reqwidth(self):
        return self._z_richiesta()[0]

    def winfo_reqheight(self):
        return self._z_richiesta()[1]

    def winfo_x(self):
        return self._z_geo[0]

    def winfo_y(self):
        return self._z_geo[1]

    def winfo_geometry(self):
        x, y, w, h = self._z_geo
        return f'{w}x{h}+{x}+{y}'

    def _z_origine(self):
        if isinstance(self, (Tk, Toplevel)):
            return tuple(int(v) for v in str(tkdom.origine(self._z_id)).split(','))
        x, y = self.master._z_origine()
        dx, dy = (self.master._z_sx, self.master._z_sy) if self._z_gestore == 'canvas' else (0, 0)
        return x + self._z_geo[0] - dx, y + self._z_geo[1] - dy

    def winfo_rootx(self):
        return int(self._z_origine()[0])

    def winfo_rooty(self):
        return int(self._z_origine()[1])

    def winfo_manager(self):
        return self._z_gestore or ''

    def winfo_ismapped(self):
        return 1 if self._z_vis else 0

    def winfo_viewable(self):
        w = self
        while w is not None:
            if not w._z_vis:
                return 0
            if isinstance(w, (Tk, Toplevel)):
                return 1
            w = w.master
        return 1

    def winfo_toplevel(self):
        w = self
        while not isinstance(w, (Tk, Toplevel)):
            w = w.master
        return w

    def _root(self):
        return _S.root

    def winfo_containing(self, rootX, rootY, displayof=0):
        return _S.perid.get(int(tkdom.sotto(rootX, rootY)))

    def winfo_screenwidth(self):
        return 1280  # misura fissa: i programmi ne ricavano la scala dei caratteri (1,0); per ingrandire c'è lo zoom del browser

    def winfo_screenheight(self):
        return 900

    winfo_vrootwidth, winfo_vrootheight = winfo_screenwidth, winfo_screenheight

    def winfo_pointerx(self):
        return 0

    winfo_pointery = winfo_vrootx = winfo_vrooty = winfo_pointerx

    def winfo_fpixels(self, number):
        return float(_px(number))

    def winfo_pixels(self, number):
        return int(round(_px(number)))

    def winfo_rgb(self, color):
        c = _col(color).lstrip('#')
        c = c if len(c) == 6 else ''.join(x * 2 for x in c)
        try:
            return tuple(int(c[i:i + 2], 16) * 257 for i in (0, 2, 4))
        except ValueError:
            return (0, 0, 0)

    def winfo_screendepth(self):
        return 24

    winfo_depth = winfo_screendepth

    def image_names(self):
        return tuple(_S.immagini)

    # --- contenitore
    def pack_propagate(self, flag=['_noarg_']):
        if flag == ['_noarg_']:
            return self._z_propaga
        self._z_propaga = _vero(flag)
        self._z_inv()

    propagate = grid_propagate = pack_propagate

    def pack_slaves(self):
        return list(self._z_pack)

    slaves = pack_slaves

    def grid_slaves(self, row=None, column=None):
        return [s for s in reversed(self._z_grid) if (row is None or s._z_gr['row'] <= row < s._z_gr['row'] + s._z_gr['rowspan'])
                and (column is None or s._z_gr['column'] <= column < s._z_gr['column'] + s._z_gr['columnspan'])]

    def place_slaves(self):
        return list(self._z_place)

    def grid_size(self):
        return (max([s._z_gr['column'] + s._z_gr['columnspan'] for s in self._z_grid] + [0]), max([s._z_gr['row'] + s._z_gr['rowspan'] for s in self._z_grid] + [0]))

    def _z_config_asse(self, tab, index, cnf, kw):
        o = dict(cnf)
        o.update(kw)
        for i in (index if isinstance(index, (tuple, list)) else (index,)):
            if i == 'all':
                quali = range(max(self.grid_size()))
            elif isinstance(i, Misc):
                quali = [i._z_gr['column'] if tab is self._z_cc else i._z_gr['row']]
            else:
                quali = [int(i)]
            for q in quali:
                c = tab.setdefault(q, dict(_C0))
                if not o:
                    return dict(c)
                for k, v in o.items():
                    if k not in _C0:
                        raise TclError(f'bad option "-{k}"')
                    c[k] = (v or '') if k == 'uniform' else int(_px(v))
        self._z_inv()

    def grid_columnconfigure(self, index, cnf={}, **kw):
        return self._z_config_asse(self._z_cc, index, cnf, kw)

    def grid_rowconfigure(self, index, cnf={}, **kw):
        return self._z_config_asse(self._z_rc, index, cnf, kw)

    columnconfigure, rowconfigure = grid_columnconfigure, grid_rowconfigure

    def _z_sgancia(self):
        g = self._z_gestore
        m = getattr(self, '_z_in', None)
        if g and m is not None:
            for lista in (m._z_pack, m._z_grid, m._z_place):
                if self in lista:
                    lista.remove(self)
            m._z_inv()
        self._z_gestore = None


class Wm:
    _z_menu = None

    def _z_modificate(self, opz):
        if 'menu' in opz:
            self._z_menu = self.nametowidget(opz['menu']) if opz['menu'] else None
            self.after_idle(self._z_mostra_menu)

    def _z_mostra_menu(self):
        if self._z_esiste and self._z_menu is not None and self._z_menu._z_esiste:
            _op('menu', self._z_id, self._z_menu._voci_dom())

    def title(self, string=None):
        if string is None:
            return self._z_titolo
        self._z_titolo = str(string)
        _op('titolo', self._z_id, self._z_titolo)

    def geometry(self, newGeometry=None):
        if newGeometry is None:
            return self.winfo_geometry()
        m = re.match(r'(\d+)x(\d+)', str(newGeometry))
        if m:
            self._z_voluta = (int(m[1]), int(m[2]))
            self._z_inv()

    def minsize(self, width=None, height=None):
        if width is None:
            return self._z_minima
        self._z_minima = (int(width), int(height))
        self._z_inv()

    def maxsize(self, width=None, height=None):
        return (4000, 3000) if width is None else None

    def _z_niente(self, *a, **kw):
        return ''

    iconbitmap = iconphoto = iconname = attributes = transient = overrideredirect = group = aspect = _z_niente

    def resizable(self, width=None, height=None):
        return (True, True)

    def state(self, newstate=None):
        return 'normal'

    def protocol(self, name=None, func=None):
        if func is not None:
            self._z_prot[name] = func
        return ''

    def _z_chiudi(self):
        f = self._z_prot.get('WM_DELETE_WINDOW')
        _comando(f if callable(f) else self.destroy)

    def withdraw(self):
        self._z_ritirata = True
        self._z_inv()

    iconify = withdraw

    def deiconify(self):
        self._z_ritirata = False
        self._z_inv()

    wm_title, wm_geometry, wm_minsize, wm_maxsize, wm_protocol = title, geometry, minsize, maxsize, protocol
    wm_iconbitmap = wm_iconphoto = wm_attributes = wm_transient = wm_overrideredirect = _z_niente
    wm_state, wm_withdraw, wm_deiconify, wm_resizable, wm_iconify = state, withdraw, deiconify, resizable, iconify


def _norm_font(v):
    from . import font as f
    return f._normalizza(v)


def _testo_font(v):
    from . import font as f
    return f._come_testo(v)


class Pack:
    def pack_configure(self, cnf={}, **kw):
        o = dict(cnf)
        o.update(kw)
        prima = self._z_pk if self._z_gestore == 'pack' else None
        m = o.pop('in_', None) or o.pop('in', None) or (self._z_in if prima else self.master)
        dopo, avanti = o.pop('after', None), o.pop('before', None)
        for rif in (dopo, avanti):
            if rif is not None and (rif if isinstance(rif, Misc) else self.nametowidget(rif))._z_gestore != 'pack':
                raise TclError(f'window "{rif}" isn\'t packed')
        n = dict(prima) if prima else dict(side=TOP, fill=NONE, expand=0, anchor=CENTER, padx=(0, 0), pady=(0, 0), ipadx=0, ipady=0)
        for k, v in o.items():
            if k not in n:
                raise TclError(f'bad option "-{k}"')
            n[k] = _pad2(v) if k in ('padx', 'pady') else int(_px(v)) if k in ('ipadx', 'ipady') else _vero(v) if k == 'expand' else str(v)
        pos = None
        if prima and dopo is None and avanti is None:
            pos = m._z_pack.index(self) if self in m._z_pack else None
        self._z_sgancia()
        self._z_pk = n
        self._z_gestore = 'pack'
        self._z_in = m
        if avanti is not None or dopo is not None:
            rif = avanti if avanti is not None else dopo
            rif = rif if isinstance(rif, Misc) else self.nametowidget(rif)
            pos = m._z_pack.index(rif) + (0 if avanti is not None else 1)
        m._z_pack.insert(len(m._z_pack) if pos is None else pos, self)
        self._z_ld = True
        m._z_inv()

    pack = pack_configure

    def pack_forget(self):
        if self._z_gestore == 'pack':
            self._z_sgancia()

    def pack_info(self):
        if self._z_gestore != 'pack':
            raise TclError(f'window "{self}" isn\'t packed')
        d = {'in': self._z_in, **self._z_pk}
        for k in ('padx', 'pady'):
            if d[k][0] == d[k][1]:
                d[k] = d[k][0]
        d['expand'] = int(d['expand'])
        return d


class Place:
    def place_configure(self, cnf={}, **kw):
        o = dict(cnf)
        o.update(kw)
        m = o.pop('in_', None) or self.master
        n = dict(self._z_pl) if self._z_gestore == 'place' else dict(x=0, y=0, relx=0, rely=0, width='', height='', relwidth='', relheight='', anchor=NW, bordermode=INSIDE)
        n.update(o)
        self._z_sgancia()
        self._z_pl = n
        self._z_gestore = 'place'
        self._z_in = m
        m._z_place.append(self)
        self._z_ld = True
        m._z_inv()

    place = place_configure

    def place_forget(self):
        if self._z_gestore == 'place':
            self._z_sgancia()

    def place_info(self):
        return dict(self._z_pl) if self._z_gestore == 'place' else {}


class Grid:
    def grid_configure(self, cnf={}, **kw):
        o = dict(cnf)
        o.update(kw)
        m = o.pop('in_', None) or o.pop('in', None) or self.master
        vecchio = getattr(self, '_z_gr', None)
        if self._z_gestore == 'grid' or (vecchio and getattr(self, '_z_rimosso', False)):
            n = dict(vecchio)
        else:
            n = dict(row=None, column=0, rowspan=1, columnspan=1, sticky='', padx=(0, 0), pady=(0, 0), ipadx=0, ipady=0)
        for k, v in o.items():
            if k not in n:
                raise TclError(f'bad option "-{k}"')
            n[k] = _pad2(v) if k in ('padx', 'pady') else ''.join(c for c in 'nesw' if c in str(v).lower()) if k == 'sticky' else int(_px(v))
        if n['row'] is None:
            n['row'] = m.grid_size()[1]
        era = m._z_grid.index(self) if self in m._z_grid else None
        self._z_sgancia()
        self._z_rimosso = False
        self._z_gr = n
        self._z_gestore = 'grid'
        self._z_in = m
        m._z_grid.insert(len(m._z_grid) if era is None else era, self)
        self._z_ld = True
        m._z_inv()

    grid = grid_configure

    def grid_remove(self):
        if self._z_gestore == 'grid':
            self._z_sgancia()
            self._z_rimosso = True

    def grid_forget(self):
        if self._z_gestore == 'grid':
            self._z_sgancia()
            self._z_rimosso = False

    def grid_info(self):
        if self._z_gestore != 'grid':
            return {}
        d = {'in': self._z_in, **self._z_gr}
        for k in ('padx', 'pady'):
            if d[k][0] == d[k][1]:
                d[k] = d[k][0]
        return d


class BaseWidget(Misc):
    pass


class Widget(BaseWidget, Pack, Place, Grid):
    def __init__(self, master=None, cnf={}, **kw):
        if master is None:
            master = _S.root or Tk()
        self._z_nasce(master, cnf, kw)

    forget = Pack.pack_forget
    info = Pack.pack_info
    # 'size' e 'bbox' di grid non servono ai programmi


# ---------------------------------------------------------------- finestre
class Tk(Misc, Wm):
    _z_k = 'tk.Tk'
    _tipo_dom = 'root'

    def __init__(self, screenName=None, baseName=None, className='Tk', useTk=True, sync=False, use=None):
        global _default_root
        _S.root = _default_root = self
        self._z_titolo = 'tk'
        self._z_minima = (1, 1)
        self._z_voluta = None
        self._z_prot = {}
        self._z_ritirata = False
        self._z_dim = (tkdom.larghezza(), tkdom.altezza())
        self._z_cornice = None
        self._z_nasce(None, {}, {})

    def loadtk(self):
        pass

    def report_callback_exception(self, exc, val, tb):
        tkdom.errore(''.join(traceback.format_exception(exc, val, tb)))

    def _z_disponi_cima(self):
        w, h = self._z_dim
        # La finestra occupa la pagina. Solo sotto la misura minima compaiono le barre della pagina:
        # lo decide questo calcolo, non il browser, così non si accendono e spengono a vicenda.
        mw, mh, b = min(self._z_minima[0], 1000), min(self._z_minima[1], 580), tkdom.spessore()
        bx, by = w < mw, h < mh
        if bx and not by:
            by = h - b < mh
        if by and not bx:
            bx = w - b < mw
        w, h = max(w - (b if by else 0), mw), max(h - (b if bx else 0), mh)
        if (bx, by) != self._z_cornice:
            self._z_cornice = (bx, by)
            _S.ops.append(('cornice', 0, bx, by))
        _S.vista = self._z_dim
        _assegna(self, 0, 0, w, h, not self._z_ritirata)

    def _z_aspetto(self):
        return f'background:{_col(self._z_opt["background"])};', None

    def destroy(self):
        if self._z_esiste:
            super().destroy()
            _S.timer.clear()
            _S.idle.clear()
            ops, _S.ops = _S.ops, []
            tkdom.applica(json.dumps(ops + [('menu', 0, [])]))
            tkdom.chiuso()


_default_root = None


def NoDefaultRoot():
    pass


def mainloop(n=0):
    _aggiorna()


class Toplevel(BaseWidget, Wm):
    _z_k = 'tk.Toplevel'
    _tipo_dom = 'toplevel'

    def __init__(self, master=None, cnf={}, **kw):
        self._z_titolo = ''
        self._z_minima = (1, 1)
        self._z_voluta = None
        self._z_prot = {}
        self._z_ritirata = False
        self._z_nasce(master or _S.root, cnf, kw)
        self._z_gestore = 'wm'

    def _z_sgancia(self):
        self._z_gestore = None

    def _z_disponi_cima(self):
        w, h = self._z_voluta or self._z_richiesta()
        w, h = max(w, self._z_minima[0]), max(h, self._z_minima[1])
        w, h = min(w, _S.vista[0] - 12), min(h, _S.vista[1] - 66)
        _assegna(self, 0, 0, w, h, not self._z_ritirata)

    def _z_aspetto(self):
        return f'background:{_col(self._z_opt["background"])};', None


# ---------------------------------------------------------------- testo nei riquadri
def _righe(testo, f, wrap=0):
    """Righe di testo mandate a capo alla larghezza indicata."""
    out = []
    for r in str(testo).split('\n'):
        if not wrap or f.measure(r) <= wrap:
            out.append(r)
            continue
        cor = ''
        for parola in re.findall(r'\S+\s*|\s+', r):
            if f.measure((cor + parola).rstrip()) <= wrap:
                cor += parola
                continue
            if cor:
                out.append(cor.rstrip())
            cor = parola
            while f.measure(cor.rstrip()) > wrap and len(cor.rstrip()) > 1:
                k = len(cor)
                while k > 1 and f.measure(cor[:k]) > wrap:
                    k -= 1
                out.append(cor[:k])
                cor = cor[k:]
        out.append(cor.rstrip())
    return out


Tk._z_modificate = Toplevel._z_modificate = Wm._z_modificate


class _ConTesto(Widget):
    """Etichette e pulsanti: testo e immagine con ancoraggio."""
    def _z_t(self):
        v = self._z_opt.get('textvariable')
        if isinstance(v, Variable):
            return _testo(v.get() if not isinstance(v._valore, bool) else v._valore)
        return self._z_opt.get('text', '')

    def _z_carattere(self):
        return _fnt(self._z_opt['font'])

    def _z_interno(self):
        return (3, 3, 3, 3)

    def _z_a_capo(self):
        return int(_px(self._z_opt.get('wraplength', 0) or 0))

    def _z_contenuto(self):
        f = self._z_carattere()
        im = _img(self._z_opt.get('image'))
        comp = str(self._z_opt.get('compound', '') or 'none')
        testo = self._z_t() if (im is None or comp != 'none') else ''
        rr = _righe(testo, f, self._z_a_capo()) if testo or im is None else []
        tw = max([f.measure(r) for r in rr] + [0])
        th = len(rr) * f.metrics('linespace')
        return f, im, comp, rr, tw, th

    def _z_propria(self):
        f, im, comp, rr, tw, th = self._z_contenuto()
        larg = self._z_opt.get('width', '')
        alt = self._z_opt.get('height', '') or 0
        larg = self._z_larg_car(larg)
        if im is None:
            if larg > 0:
                tw = round(larg * f.measure('0'))
            elif larg < 0:
                tw = max(tw, round(-larg * f.measure('0')))
            if alt:
                th = int(_px(alt)) * f.metrics('linespace')
            w, h = tw, th
        else:
            w, h = im.width(), im.height()
            if rr:
                w, h = (w + tw + 4, max(h, th)) if comp in ('left', 'right') else (max(w, tw), h + th)
            w = larg if larg > 0 else w
            h = int(_px(alt)) or h
        l, t, r, b = self._z_interno()
        return w + l + r, h + t + b

    def _z_larg_car(self, v):
        return int(_px(v)) if v not in ('', None) else 0

    def _z_html_testo(self, colore):
        f, im, comp, rr, tw, th = self._z_contenuto()
        l, t, r, b = self._z_interno()
        an = str(self._z_opt.get('anchor', '') or self._z_ancora_base())
        hz = 'flex-start' if 'w' in an else 'flex-end' if 'e' in an and an != 'center' else 'center'
        vt = 'flex-start' if 'n' in an and an != 'center' else 'flex-end' if 's' in an else 'center'
        gi = str(self._z_opt.get('justify', '') or 'left')
        dire = {'top': 'column', 'bottom': 'column-reverse', 'right': 'row-reverse'}.get(comp, 'row')
        if dire.startswith('column'):
            hz, vt = vt, hz
        s = f'<div class="tk-c" style="padding:{t}px {r}px {b}px {l}px;justify-content:{hz};align-items:{vt};flex-direction:{dire}">'
        if im is not None:
            s += im._z_html()
        if rr:
            s += f'<span style="{f._css()}color:{colore};text-align:{gi}">' + _esc('\n'.join(rr)) + '</span>'
        return s + '</div>'

    def _z_ancora_base(self):
        return 'center'


def _rilievo(rel, bd, col='#a0a4aa'):
    if not bd or rel in ('flat', '', None):
        return ''
    return f'inset 0 0 0 {max(1, min(2, int(bd)))}px {col}'


def _ombre(*s):
    s = [x for x in s if x]
    return 'box-shadow:' + ','.join(s) + ';' if s else ''


def _evid(o):
    h = int(_px(o.get('highlightthickness', 0) or 0))
    return f'inset 0 0 0 {h}px {_col(o.get("highlightbackground"))}' if h else ''


class Frame(Widget):
    _z_k = 'tk.Frame'

    def _z_bordi(self):
        o = self._z_opt
        b = int(_px(o['borderwidth'])) + int(_px(o['highlightthickness']))
        x, y = int(_px(o['padx'])) + b, int(_px(o['pady'])) + b
        return (x, y, x, y)

    def _z_aspetto(self):
        o = self._z_opt
        return f'background:{_col(o["background"])};' + _ombre(_rilievo(o['relief'], _px(o['borderwidth'])), _evid(o)), None


class LabelFrame(Frame):
    _z_k = 'tk.LabelFrame'

    def _z_bordi(self):
        l, t, r, b = super()._z_bordi()
        f = _fnt(self._z_opt['font'])
        return (l, t + f.metrics('linespace'), r, b)

    def _z_aspetto(self):
        o = self._z_opt
        f = _fnt(o['font'])
        h = f.metrics('linespace')
        return f'background:{_col(o["background"])};', (f'<div class="tk-riq" style="top:{h // 2}px;border-color:#b6bcc4"></div><span class="tk-tit" style="{f._css()}color:{_col(o["foreground"])};background:{_col(o["background"])}">{_esc(o["text"])}</span>')


class Label(_ConTesto):
    _z_k = 'tk.Label'

    def _z_interno(self):
        o = self._z_opt
        b = int(_px(o['borderwidth'])) + int(_px(o['highlightthickness']))
        x, y = int(_px(o['padx'])) + b, int(_px(o['pady'])) + b
        return (x, y, x, y)

    def _z_aspetto(self):
        o = self._z_opt
        dis = str(o['state']) == 'disabled'
        return (f'background:{_col(o["background"])};' + _ombre(_rilievo(o['relief'], _px(o['borderwidth'])), _evid(o)),
                self._z_html_testo(_col(o['disabledforeground'] if dis else o['foreground'])))


class Message(Label):
    pass


class _Premibile:
    def invoke(self):
        if _disabilitato(self):
            return ''
        f = self._z_opt.get('command')
        return f() if callable(f) else ''

    def _z_attiva(self):
        if not _disabilitato(self):
            _comando(self.invoke)

    def flash(self):
        pass


class Button(_Premibile, _ConTesto):
    _z_k = 'tk.Button'
    _tipo_dom = 'button'

    def _z_interno(self):
        o = self._z_opt
        b = int(_px(o['borderwidth'])) + 2
        x, y = int(_px(o['padx'])) + b, int(_px(o['pady'])) + b
        return (x, y, x, y)

    def _z_aspetto(self):
        o = self._z_opt
        dis = str(o['state']) == 'disabled'
        bordo = '' if o['relief'] == 'flat' else 'inset 0 0 0 1px #aab2bc'
        return f'background:{_col(o["background"])};border-radius:3px;' + _ombre(bordo), self._z_html_testo(_col('#8a929c' if dis else o['foreground']))


class _Spunta(_Premibile):
    """Comportamento comune di caselle e pulsanti d'opzione."""
    _z_tondo = False

    def _z_var(self):
        return self._z_opt.get('variable')

    def _z_acceso(self):
        v = self._z_var()
        if not isinstance(v, Variable):
            return bool(getattr(self, '_z_sel', False))
        on = self._z_opt.get('value' if self._z_tondo else 'onvalue', 1)
        a, b = v._valore, on
        return a == b or _testo(a) == _testo(b)

    def invoke(self):
        if _disabilitato(self):
            return ''
        v = self._z_var()
        if self._z_tondo:
            nuovo = self._z_opt.get('value')
        else:
            nuovo = self._z_opt.get('offvalue' if self._z_acceso() else 'onvalue')
            self._z_sel = not getattr(self, '_z_sel', False)
        if isinstance(v, Variable):
            v.set(nuovo)
        self._z_sporca()
        f = self._z_opt.get('command')
        return f() if callable(f) else ''

    def select(self):
        if not self._z_acceso():
            v = self._z_var()
            v.set(self._z_opt.get('value' if self._z_tondo else 'onvalue'))

    def deselect(self):
        if self._z_acceso():
            self._z_var().set(self._z_opt.get('offvalue'))

    def _z_attiva(self):
        super()._z_attiva()
        _S.ops.append(('spunta', self._z_id, self._z_acceso()))
        _programma()

    def _z_html_spunta(self, colore):
        f, im, comp, rr, tw, th = self._z_contenuto()
        l, t, r, b = self._z_interno()
        dis = ' disabled' if _disabilitato(self) else ''
        return (f'<label class="tk-spunta" style="padding:0 {r}px 0 {max(2, l - 20)}px"><input type="{"radio" if self._z_tondo else "checkbox"}"{dis}>'
                f'<span style="{f._css()}color:{colore}">' + _esc('\n'.join(rr)) + '</span></label>')

    def _z_disegna(self):
        super()._z_disegna()
        _S.ops.append(('spunta', self._z_id, self._z_acceso()))


class Checkbutton(_Spunta, _ConTesto):
    _z_k = 'tk.Checkbutton'
    _tipo_dom = 'check'

    def _z_interno(self):
        return (25, 5, 6, 5)

    def _z_aspetto(self):
        o = self._z_opt
        return f'background:{_col(o["background"])};', self._z_html_spunta(_col(o['disabledforeground'] if _disabilitato(self) else o['foreground']))


class Radiobutton(Checkbutton):
    _z_k = 'tk.Radiobutton'
    _z_tondo = True


# ---------------------------------------------------------------- caselle di testo
class XView:
    def xview(self, *a):
        return self._z_vista('x', a)

    def xview_moveto(self, fraction):
        self._z_vista('x', ('moveto', fraction))

    def xview_scroll(self, number, what):
        self._z_vista('x', ('scroll', number, what))

    def _z_vista(self, asse, a):
        return (0.0, 1.0)


class YView:
    def yview(self, *a):
        return self._z_vista('y', a)

    def yview_moveto(self, fraction):
        self._z_vista('y', ('moveto', fraction))

    def yview_scroll(self, number, what):
        self._z_vista('y', ('scroll', number, what))

    def _z_vista(self, asse, a):
        return (0.0, 1.0)


class Entry(Widget, XView):
    _z_k = 'tk.Entry'
    _tipo_dom = 'entry'

    def _z_prepara(self):
        self._z_val = ''
        self._dom = ''
        self._z_sola = None

    def _z_attuale(self):
        v = self._z_opt.get('textvariable')
        return _testo(v._valore if isinstance(v, StringVar) or not isinstance(v._valore, bool) else v._valore) if isinstance(v, Variable) else self._z_val

    def _z_variata(self):
        self._z_sporca()

    def _z_scrivi(self, s):
        v = self._z_opt.get('textvariable')
        self._z_val = s
        if isinstance(v, Variable):
            v.set(s)
        self._z_sporca()

    def _scritto_dom(self, d):
        self._dom = d['v']
        self._z_scrivi(d['v'])

    def get(self):
        return self._z_attuale()

    def _z_pos(self, i):
        s = self._z_attuale()
        if i in ('end', 'insert'):
            return len(s)
        try:
            return max(0, min(len(s), int(i)))
        except (TypeError, ValueError):
            return 0

    def index(self, i):
        return self._z_pos(i)

    def _z_bloccata(self):
        return str(self._z_opt.get('state')) in ('disabled', 'readonly')

    def insert(self, index, string):
        if self._z_bloccata() and self._z_k == 'tk.Entry':
            return
        s = self._z_attuale()
        p = self._z_pos(index)
        self._z_scrivi(s[:p] + _testo(string) + s[p:])

    def delete(self, first, last=None):
        if self._z_bloccata() and self._z_k == 'tk.Entry':
            return
        s = self._z_attuale()
        a = self._z_pos(first)
        b = self._z_pos(last) if last is not None else a + 1
        self._z_scrivi(s[:a] + s[b:])

    def icursor(self, index):
        p = self._z_pos(index)
        self._z_sporca()
        self.after_idle(lambda: _S.ops.append(('selez', self._z_id, p, p)))

    def selection_range(self, start, end):
        a, b = self._z_pos(start), self._z_pos(end)
        self.after_idle(lambda: self._z_esiste and _S.ops.append(('selez', self._z_id, a, b)))

    select_range = selection_range

    def selection_clear(self):
        pass

    select_clear = selection_clear

    def selection_present(self):
        return False

    def _z_carattere(self):
        return _fnt(self._z_opt['font'])

    def _z_margine(self):
        o = self._z_opt
        b = int(_px(o['borderwidth'])) + int(_px(o['highlightthickness']))
        return b, b

    def _z_propria(self):
        f = self._z_carattere()
        mx, my = self._z_margine()
        return int(self._z_opt.get('width') or 20) * f.measure('0') + 2 * mx, f.metrics('linespace') + 2 * my

    def _z_aspetto(self):
        o = self._z_opt
        st = str(o['state'])
        bg = o['disabledbackground'] if st == 'disabled' else o['readonlybackground'] if st == 'readonly' else o['background']
        fg = o['disabledforeground'] if st == 'disabled' else o['foreground']
        h = int(_px(o['highlightthickness']))
        bordo = f'1px solid {_col(o["highlightbackground"])}' if h else ('1px solid #a6acb4' if o['relief'] != 'flat' and _px(o['borderwidth']) else 'none')
        return (f'background:{_col(bg)};color:{_col(fg)};border:{bordo};' + self._z_carattere()._css() + f'text-align:{o["justify"]};'
                + f'--fuoco:{_col(o["highlightcolor"]) if h else "#1a4d7a"};', None)

    def _z_disegna(self):
        super()._z_disegna()
        v = self._z_attuale()
        if v != self._dom or self._z_sola is None:
            self._dom = v
            _S.ops.append(('val', self._z_id, v))
        mostra = str(self._z_opt.get('state'))
        if mostra != self._z_sola:
            self._z_sola = mostra
            _S.ops.append(('att', self._z_id, 'disabled', mostra == 'disabled'))
            _S.ops.append(('att', self._z_id, 'readOnly', mostra == 'readonly'))


class Spinbox(Entry):
    _z_k = 'tk.Spinbox'


class Text(Widget, XView, YView):
    _z_k = 'tk.Text'
    _tipo_dom = 'text'

    def _z_prepara(self):
        self._z_val = ''
        self._dom = None
        self._z_sola = None

    def _z_pos(self, i):
        s = str(i)
        m = re.match(r'end|insert|\d+\.(?:\d+|end)', s)
        if not m:
            return 0
        b = m[0]
        if b in ('end', 'insert'):
            p = len(self._z_val)
        else:
            r, c = b.split('.')
            rr = self._z_val.split('\n')
            r = max(1, int(r))
            if r > len(rr):
                p = len(self._z_val)
            else:
                p = sum(len(x) + 1 for x in rr[:r - 1]) + (len(rr[r - 1]) if c == 'end' else min(int(c), len(rr[r - 1])))
        return p

    def insert(self, index, chars, *args):
        if str(self._z_opt['state']) == 'disabled':
            return
        t = _testo(chars) + ''.join(_testo(args[k]) for k in range(1, len(args), 2))
        p = self._z_pos(index)
        self._z_val = self._z_val[:p] + t + self._z_val[p:]
        self._z_sporca()

    def delete(self, index1, index2=None):
        if str(self._z_opt['state']) == 'disabled':
            return
        a = self._z_pos(index1)
        b = self._z_pos(index2) if index2 is not None else a + 1
        self._z_val = self._z_val[:a] + self._z_val[b:]
        self._z_sporca()

    def get(self, index1, index2=None):
        a = self._z_pos(index1)
        s = self._z_val + '\n'
        b = len(s) if str(index2) == 'end' else self._z_pos(index2) if index2 is not None else a + 1
        return s[a:b]

    def index(self, i):
        s = self._z_val[:self._z_pos(i)]
        return f'{s.count(chr(10)) + 1}.{len(s) - s.rfind(chr(10)) - 1}'

    def _z_niente(self, *a, **kw):
        return ''

    see = tag_configure = tag_config = tag_add = tag_remove = tag_delete = mark_set = tag_bind = edit_reset = edit_modified = window_create = image_create = _z_niente

    def _scritto_dom(self, d):
        self._dom = self._z_val = d['v']

    def _z_propria(self):
        o = self._z_opt
        f = _fnt(o['font'])
        x, y = int(_px(o['padx'])) + 2, int(_px(o['pady'])) + 2
        return int(o['width']) * f.measure('0') + 2 * x, int(o['height']) * f.metrics('linespace') + 2 * y

    def _z_aspetto(self):
        o = self._z_opt
        bordo = f'{int(_px(o["highlightthickness"]))}px solid {_col(o["highlightbackground"])}' if _px(o['highlightthickness']) else ('none' if o['relief'] == 'flat' else '1px solid #a6acb4')
        return (f'background:{_col(o["background"])};color:{_col(o["foreground"])};border:{bordo};padding:{int(_px(o["pady"]))}px {int(_px(o["padx"]))}px;'
                f'white-space:{"pre" if o["wrap"] == "none" else "pre-wrap"};' + _fnt(o['font'])._css(), None)

    def _z_disegna(self):
        super()._z_disegna()
        if self._z_val != self._dom:
            self._dom = self._z_val
            _S.ops.append(('val', self._z_id, self._z_val))
        st = str(self._z_opt['state'])
        if st != self._z_sola:
            self._z_sola = st
            _S.ops.append(('att', self._z_id, 'readOnly', st == 'disabled'))


# ---------------------------------------------------------------- scorrimento
class Scrollbar(Widget):
    _z_k = 'tk.Scrollbar'
    _tipo_dom = 'scroll'

    def _z_prepara(self):
        self._z_campo = (0.0, 1.0)

    def set(self, first, last):
        c = (max(0.0, min(1.0, float(first))), max(0.0, min(1.0, float(last))))
        if c != self._z_campo:
            self._z_campo = c
            self._z_sporca()

    def get(self):
        return self._z_campo

    def _barra_dom(self, d):
        f = self._z_opt['command']
        if not callable(f):
            return
        if d['op'] == 'vai':
            f('moveto', str(max(0.0, min(1.0, d['f']))))
        else:
            f('scroll', d['n'], 'pages')

    def _z_spess(self):
        return 15

    def _z_propria(self):
        s = self._z_spess()
        return (s, 44) if str(self._z_opt['orient']).startswith('v') else (44, s)

    def _z_aspetto(self):
        return 'background:#e6eaf0;', None

    def _z_disegna(self):
        super()._z_disegna()
        _S.ops.append(('barra', self._z_id, self._z_campo[0], self._z_campo[1], str(self._z_opt['orient']).startswith('v')))


class _Scorrevole(XView, YView):
    """Canvas e tabelle: posizione di scorrimento tenuta in Python e riflessa nel DOM."""
    _z_scorre = True

    def _z_estensione(self):
        """(larghezza totale, altezza totale, larghezza vista, altezza vista)"""
        return (1, 1, 1, 1)

    def _z_unita(self, asse):
        return max(1, (self._z_estensione()[2 if asse == 'x' else 3]) / 10)

    def _z_frazioni(self, asse):
        tw, th, vw, vh = self._z_estensione()
        t, v, p = (tw, vw, self._z_sx) if asse == 'x' else (th, vh, self._z_sy)
        if t <= 0 or t <= v:
            return (0.0, 1.0)
        return (p / t, min(1.0, (p + v) / t))

    def _z_limita(self):
        tw, th, vw, vh = self._z_estensione()
        x, y = max(0, min(self._z_sx, tw - vw)), max(0, min(self._z_sy, th - vh))
        if (x, y) != (self._z_sx, self._z_sy):
            self._z_sx, self._z_sy = x, y
            return True
        return False

    def _z_vista(self, asse, a):
        if not a:
            return self._z_frazioni(asse)
        tw, th, vw, vh = self._z_estensione()
        t, v = (tw, vw) if asse == 'x' else (th, vh)
        p = self._z_sx if asse == 'x' else self._z_sy
        if a[0] == 'moveto':
            p = float(a[1]) * t
        else:
            n = int(float(a[1]))
            p += n * (self._z_unita(asse) if str(a[2]).startswith('u') else 0.9 * v)
        p = max(0, min(p, t - v))
        if asse == 'x':
            mosso, self._z_sx = p != self._z_sx, p
        else:
            mosso, self._z_sy = p != self._z_sy, p
        if mosso:
            _S.scorso = True
            self._z_sporca()
            self._z_mossa = True
        self._z_avvisa_scorrimento()

    def _scorri_dom(self, d):
        self._z_sx, self._z_sy = d['x'], d['y']
        self._z_avvisa_scorrimento()

    def _z_avvisa_scorrimento(self):
        if self._z_limita():
            self._z_mossa = True
            self._z_sporca()
        for asse in 'xy':
            f = self._z_opt.get(asse + 'scrollcommand')
            if callable(f):
                fr = self._z_frazioni(asse)
                if self._z_detto.get(asse) != (fr, id(f)):
                    self._z_detto[asse] = (fr, id(f))
                    _chiama(f, str(fr[0]), str(fr[1]))


# ---------------------------------------------------------------- canvas
def _tratto(d, w):
    if isinstance(d, (tuple, list)):
        return ' '.join(str(x) for x in d)
    s = str(d).strip()
    if not s:
        return ''
    if re.fullmatch(r'[\d ]+', s):
        return s
    k = max(1, float(w))
    out = []
    for c in s:
        n = {'.': 2, ',': 4, '-': 6, '_': 8}.get(c)
        if n:
            out += [n * k, 4 * k]
    return ' '.join(f'{x:g}' for x in out)


class Canvas(_Scorrevole, Widget):
    _z_k = 'tk.Canvas'
    _tipo_dom = 'canvas'

    def _z_prepara(self):
        self._z_el = {}
        self._z_ne = 0
        self._z_sx = self._z_sy = 0
        self._z_svg = True
        self._z_mossa = False
        self._z_detto = {}
        self._z_disegno = None
        self._z_misura_tela = None

    # --- elementi
    def _z_crea(self, tipo, args, kw):
        c = []

        def piatto(v):
            for x in v:
                if isinstance(x, (tuple, list)):
                    piatto(x)
                else:
                    c.append(float(_px(x)))
        piatto(args)
        self._z_ne += 1
        e = {'t': tipo, 'c': c, 'o': dict(_dati.ITEM[tipo]), 'g': ()}
        self._z_el[self._z_ne] = e
        self._z_opz_el(e, kw)
        if tipo == 'window':
            w = e['o']['window']
            if isinstance(w, str) and w:
                w = e['o']['window'] = self.nametowidget(w)
            if isinstance(w, Misc):
                w._z_sgancia()
                w._z_gestore = 'canvas'
                w._z_in = self
                self._z_inv()
        self._z_tocca()
        return self._z_ne

    def _z_opz_el(self, e, kw):
        for k, v in kw.items():
            if v is None:
                continue
            if k == 'tags' or k == 'tag':
                e['g'] = tuple(str(x) for x in _lista(v))
                continue
            if k not in e['o']:
                raise TclError(f'unknown option "-{k}"')
            if k == 'font':
                v = _norm_font(v)
            e['o'][k] = v

    def _z_tocca(self):
        self._z_svg = True
        self._z_sporca()

    def create_line(self, *a, **kw):
        return self._z_crea('line', a, kw)

    def create_rectangle(self, *a, **kw):
        return self._z_crea('rectangle', a, kw)

    def create_oval(self, *a, **kw):
        return self._z_crea('oval', a, kw)

    def create_polygon(self, *a, **kw):
        return self._z_crea('polygon', a, kw)

    def create_text(self, *a, **kw):
        return self._z_crea('text', a, kw)

    def create_arc(self, *a, **kw):
        return self._z_crea('arc', a, kw)

    def create_window(self, *a, **kw):
        return self._z_crea('window', a, kw)

    def create_image(self, *a, **kw):
        return self._z_crea('image', a, kw)

    def _z_trova(self, q):
        if isinstance(q, int):
            return [q] if q in self._z_el else []
        q = str(q)
        if q.isdigit():
            return [int(q)] if int(q) in self._z_el else []
        if q == 'all':
            return list(self._z_el)
        return [i for i, e in self._z_el.items() if q in e['g']]

    def delete(self, *args):
        n = len(self._z_el)
        for q in args:
            for i in self._z_trova(q):
                e = self._z_el.pop(i)
                if e['t'] == 'window' and isinstance(e['o']['window'], Misc):
                    e['o']['window']._z_gestore = None
                    self._z_inv()
        if len(self._z_el) != n:
            self._z_tocca()

    def coords(self, q, *args):
        ii = self._z_trova(q)
        if not args:
            return list(self._z_el[ii[0]]['c']) if ii else []
        for i in ii[:1]:
            e = self._z_el[i]
            e['c'] = [float(x) for a in args for x in (a if isinstance(a, (tuple, list)) else (a,))]
            if e['t'] == 'window':
                self._z_inv()
        self._z_tocca()

    def move(self, q, dx, dy):
        for i in self._z_trova(q):
            c = self._z_el[i]['c']
            self._z_el[i]['c'] = [v + (dy if k % 2 else dx) for k, v in enumerate(c)]
            if self._z_el[i]['t'] == 'window':
                self._z_inv()
        self._z_tocca()

    def scale(self, q, ox, oy, sx, sy):
        for i in self._z_trova(q):
            c = self._z_el[i]['c']
            self._z_el[i]['c'] = [oy + (v - oy) * sy if k % 2 else ox + (v - ox) * sx for k, v in enumerate(c)]
        self._z_tocca()

    def itemconfigure(self, q, cnf=None, **kw):
        o = dict(cnf or {})
        o.update(kw)
        ii = self._z_trova(q)
        if not o:
            return {k: (k, '', '', '', v) for k, v in self._z_el[ii[0]]['o'].items()} if ii else {}
        for i in ii:
            self._z_opz_el(self._z_el[i], o)
            if self._z_el[i]['t'] == 'window':
                self._z_inv()
        self._z_tocca()

    itemconfig = itemconfigure

    def itemcget(self, q, option):
        ii = self._z_trova(q)
        if not ii:
            return ''
        e = self._z_el[ii[0]]
        return ' '.join(e['g']) if option == 'tags' else _testo_font(e['o'][option]) if option == 'font' else _testo(e['o'][option]) if not isinstance(e['o'][option], Misc) else str(e['o'][option])

    def type(self, q):
        ii = self._z_trova(q)
        return self._z_el[ii[0]]['t'] if ii else None

    def gettags(self, q):
        ii = self._z_trova(q)
        return self._z_el[ii[0]]['g'] if ii else ()

    def addtag_withtag(self, newtag, q):
        for i in self._z_trova(q):
            if newtag not in self._z_el[i]['g']:
                self._z_el[i]['g'] += (newtag,)

    def addtag_all(self, newtag):
        self.addtag_withtag(newtag, 'all')

    def dtag(self, q, tag=None):
        for i in self._z_trova(q):
            self._z_el[i]['g'] = tuple(g for g in self._z_el[i]['g'] if g != (tag or q))

    def find_all(self):
        return tuple(self._z_el)

    def find_withtag(self, q):
        return tuple(self._z_trova(q))

    def _z_sposta(self, q, rif, su):
        mossi = self._z_trova(q)
        if not mossi:
            return
        altri = [i for i in self._z_el if i not in mossi]
        if rif is None:
            k = len(altri) if su else 0
        else:
            rr = [altri.index(i) for i in self._z_trova(rif) if i in altri]
            k = (max(rr) + 1 if su else min(rr)) if rr else (len(altri) if su else 0)
        self._z_el = {i: self._z_el[i] for i in altri[:k] + mossi + altri[k:]}
        self._z_tocca()

    def tag_lower(self, q, below=None):
        self._z_sposta(q, below, False)

    def tag_raise(self, q, above=None):
        self._z_sposta(q, above, True)

    lower = tag_lower
    lift = tkraise = tag_raise

    def tag_bind(self, *a, **kw):
        return ''

    tag_unbind = tag_bind

    def _z_blocco(self, e):
        o = e['o']
        f = _fnt(o['font'])
        rr = _righe(o['text'], f, int(_px(o['width'] or 0)))
        w = max(f.measure(r) for r in rr)
        h = len(rr) * f.metrics('linespace')
        ax, ay = _ancora(o['anchor'], w, h)
        x, y = (e['c'] + [0, 0])[:2]
        return f, rr, x - ax, y - ay, w, h

    def _z_riquadro(self, e):
        t, o, c = e['t'], e['o'], e['c']
        if t == 'text':
            f, rr, x, y, w, h = self._z_blocco(e)
            ang = float(o['angle'] or 0)
            if ang:
                import math
                a = math.radians(ang)
                cx, cy = c[0], c[1]
                pp = [(cx + (X - cx) * math.cos(a) + (Y - cy) * math.sin(a), cy - (X - cx) * math.sin(a) + (Y - cy) * math.cos(a))
                      for X in (x, x + w) for Y in (y, y + h)]
                xs, ys = [p[0] for p in pp], [p[1] for p in pp]
                return min(xs), min(ys), max(xs), max(ys)
            return x, y, x + w, y + h
        if t == 'window':
            w = o['window']
            if not isinstance(w, Misc):
                return None
            rw, rh = w._z_richiesta()
            rw, rh = int(_px(o['width'] or 0)) or rw, int(_px(o['height'] or 0)) or rh
            ax, ay = _ancora(o['anchor'], rw, rh)
            return c[0] - ax, c[1] - ay, c[0] - ax + rw, c[1] - ay + rh
        if t == 'image':
            im = _img(o['image'])
            if im is None:
                return None
            ax, ay = _ancora(o['anchor'], im.width(), im.height())
            return c[0] - ax, c[1] - ay, c[0] - ax + im.width(), c[1] - ay + im.height()
        if not c:
            return None
        s = float(_px(o.get('width', 1) or 0))
        s = max(1, s / 2) if (t == 'line' or o.get('outline')) else 0
        return min(c[::2]) - s, min(c[1::2]) - s, max(c[::2]) + s, max(c[1::2]) + s

    def bbox(self, *args):
        rr = [r for q in args for i in self._z_trova(q) for r in (self._z_riquadro(self._z_el[i]),) if r and self._z_el[i]['o'].get('state') != 'hidden']
        if not rr:
            return None
        import math
        return (math.floor(min(r[0] for r in rr)), math.floor(min(r[1] for r in rr)), math.ceil(max(r[2] for r in rr)), math.ceil(max(r[3] for r in rr)))

    def find_overlapping(self, x1, y1, x2, y2):
        return tuple(i for i, e in self._z_el.items() for r in (self._z_riquadro(e),) if r and r[0] <= x2 and r[2] >= x1 and r[1] <= y2 and r[3] >= y1)

    def find_closest(self, x, y, halo=None, start=None):
        def d(r):
            return max(r[0] - x, 0, x - r[2]) + max(r[1] - y, 0, y - r[3])
        v = [(d(r), -i) for i, e in self._z_el.items() for r in (self._z_riquadro(e),) if r]
        return (-min(v)[1],) if v else ()

    # --- vista
    def _z_regione(self):
        r = _lista(self._z_opt.get('scrollregion'))
        return tuple(float(_px(x)) for x in r) if len(r) == 4 else None

    def _z_estensione(self):
        r = self._z_regione()
        v = (self._z_geo[2] - 2 * self._z_bz(), self._z_geo[3] - 2 * self._z_bz())
        return ((r[2] - r[0], r[3] - r[1]) if r else v) + v

    def _z_unita(self, asse):
        i = _px(self._z_opt[asse + 'scrollincrement'] or 0)
        return i or super()._z_unita(asse)

    def canvasx(self, screenx, gridspacing=None):
        r = self._z_regione()
        return float(screenx) + self._z_sx + (r[0] if r else 0) - self._z_bz()

    def canvasy(self, screeny, gridspacing=None):
        r = self._z_regione()
        return float(screeny) + self._z_sy + (r[1] if r else 0) - self._z_bz()

    def _z_bz(self):
        return int(_px(self._z_opt['highlightthickness'])) + int(_px(self._z_opt['borderwidth']))

    def _z_modificate(self, opz):
        if 'scrollregion' in opz or 'yscrollcommand' in opz or 'xscrollcommand' in opz:
            self._z_detto = {}
            self._z_svg = True
            self.after_idle(lambda: self._z_esiste and self._z_avvisa_scorrimento())

    def _z_imposta(self, opz):
        # lo scorrimento non cambia la misura richiesta: si evita una nuova disposizione della pagina
        if opz and set(opz) <= {'scrollregion', 'yscrollcommand', 'xscrollcommand', 'cursor', 'yscrollincrement', 'xscrollincrement'}:
            if any(self._z_opt.get(k) != v for k, v in opz.items()):
                self._z_opt.update(opz)
                self._z_modificate(opz)
                self._z_sporca()
                if 'scrollregion' in opz:
                    self._z_ld = True
                    self._z_inv()
            return
        super()._z_imposta(opz)

    def _z_propria(self):
        b = 2 * self._z_bz()
        return int(_px(self._z_opt['width'])) + b, int(_px(self._z_opt['height'])) + b

    def _z_distribuisci(self):
        r = self._z_regione() or (0, 0, 0, 0)
        for e in self._z_el.values():
            if e['t'] == 'window' and isinstance(e['o']['window'], Misc) and e['o']['window']._z_esiste:
                x0, y0, x1, y1 = self._z_riquadro(e)
                b = self._z_bz()
                _assegna(e['o']['window'], x0 - r[0] + b, y0 - r[1] + b, x1 - x0, y1 - y0, e['o']['state'] != 'hidden')
        super()._z_distribuisci()

    def _z_aspetto(self):
        o = self._z_opt
        x, y = callable(o['xscrollcommand']), callable(o['yscrollcommand'])
        scr = f'{"auto" if x else "hidden"} {"auto" if y else "hidden"}' if x or y or self._z_regione() else 'clip'
        return f'background:{_col(o["background"])};overflow:{scr};cursor:{_CURS.get(str(o["cursor"]), "default")};' + _ombre(_evid(o)), None

    def _z_disegna(self):
        super()._z_disegna()
        tw, th, vw, vh = self._z_estensione()
        r = self._z_regione() or (0, 0, 0, 0)
        b = self._z_bz()
        m = (int(max(tw, vw)) + (2 * b if tw <= vw else b), int(max(th, vh)) + (2 * b if th <= vh else b), r[0] - b - .5, r[1] - b - .5)
        if m != self._z_misura_tela:
            self._z_misura_tela = m
            _S.ops.append(('tela', self._z_id) + m)
            self._z_mossa = True
        if self._z_svg:
            self._z_svg = False
            s = ''.join(self._z_svg_el(e) for e in self._z_el.values() if e['t'] != 'window' and e['o'].get('state') != 'hidden')
            if s != self._z_disegno:
                self._z_disegno = s
                _S.ops.append(('svg', self._z_id, s))
        if self._z_mossa:
            self._z_mossa = False
            _S.ops.append(('scorri', self._z_id, self._z_sx, self._z_sy))

    def _z_svg_el(self, e):
        t, o, c = e['t'], e['o'], e['c']
        if t == 'text':
            f, rr, x, y, w, h = self._z_blocco(e)
            ls, asc = f.metrics('linespace'), f.metrics('ascent')
            gi = {'center': 'middle', 'right': 'end'}.get(str(o['justify']), 'start')
            tx = x + (w / 2 if gi == 'middle' else w if gi == 'end' else 0)
            ang = float(o['angle'] or 0)
            rot = f' transform="rotate({-ang:g} {c[0]:g} {c[1]:g})"' if ang else ''
            sp = ''.join(f'<tspan x="{tx:.1f}" y="{y + asc + k * ls:.1f}">{_esc(r)}</tspan>' for k, r in enumerate(rr) if r)
            return f'<text text-anchor="{gi}" fill="{_col(o["fill"], "none")}" style="{f._css(False)}"{rot}>{sp}</text>'
        if t == 'image':
            im = _img(o['image'])
            if im is None:
                return ''
            x, y, _, _ = self._z_riquadro(e)
            return f'<image href="{im._z_url}" x="{x:g}" y="{y:g}" width="{im.width()}" height="{im.height()}"/>'
        lar = float(_px(o['width'] or 0))
        tr = _tratto(o['dash'], lar)
        stile = f' stroke-width="{lar:g}"' + (f' stroke-dasharray="{tr}"' if tr else '')
        if len(c) < 4:
            return ''
        if t == 'line':
            col = _col(o['fill'], 'none')
            cap = {'round': 'round', 'projecting': 'square'}.get(str(o['capstyle']), 'butt')
            pp = list(zip(c[::2], c[1::2]))
            extra = ''
            if str(o['arrow']) in ('first', 'last', 'both'):
                sh = [float(_px(x)) for x in _lista(o['arrowshape'])]
                if o['arrow'] in ('last', 'both'):
                    pp, s = _freccia(pp, sh, lar, col)
                    extra += s
                if o['arrow'] in ('first', 'both'):
                    pp, s = _freccia(pp[::-1], sh, lar, col)
                    pp = pp[::-1]
                    extra += s
            d = _curva(pp, False) if _liscia(o['smooth']) and len(pp) > 2 else 'M' + 'L'.join(f'{a:.1f} {b:.1f}' for a, b in pp)
            return f'<path d="{d}" fill="none" stroke="{col}" stroke-linecap="{cap}" stroke-linejoin="{o["joinstyle"]}"{stile}/>{extra}'
        op = ''
        if o.get('stipple'):
            m = re.search(r'(\d+)', str(o['stipple']))
            op = f' fill-opacity="{(int(m[1]) if m else 50) / 100:g}"'
        att = f' fill="{_col(o["fill"], "none")}"{op} stroke="{_col(o["outline"], "none")}"{stile}'
        if t == 'polygon':
            pp = list(zip(c[::2], c[1::2]))
            if _liscia(o['smooth']):
                return f'<path d="{_curva(pp, True)}"{att}/>'
            return '<polygon points="' + ' '.join(f'{a:.1f},{b:.1f}' for a, b in pp) + f'" stroke-linejoin="{o["joinstyle"]}"{att}/>'
        x0, y0, x1, y1 = min(c[0], c[2]), min(c[1], c[3]), max(c[0], c[2]), max(c[1], c[3])
        if t == 'rectangle':
            return f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}"{att}/>'
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        if t == 'oval':
            return f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}"{att}/>'
        import math
        a0, ext = float(o['start']), float(o['extent'])
        if abs(ext) >= 360:
            return f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}"{att}/>'
        p = [(cx + rx * math.cos(math.radians(a)), cy - ry * math.sin(math.radians(a))) for a in (a0, a0 + ext)]
        d = f'M{p[0][0]:.2f} {p[0][1]:.2f}A{rx:.2f} {ry:.2f} 0 {int(abs(ext) > 180)} {int(ext < 0)} {p[1][0]:.2f} {p[1][1]:.2f}'
        if o['style'] == 'arc':
            att = f' fill="none" stroke="{_col(o["outline"], "none")}"{stile}'
        elif o['style'] == 'chord':
            d += 'Z'
        else:
            d += f'L{cx:.2f} {cy:.2f}Z'
        return f'<path d="{d}"{att}/>'


_CURS = {'hand2': 'pointer', 'hand1': 'pointer', 'fleur': 'move', 'crosshair': 'crosshair', 'sb_h_double_arrow': 'col-resize', 'sb_v_double_arrow': 'row-resize', 'size_ns': 'ns-resize', 'size_we': 'ew-resize', 'xterm': 'text', 'watch': 'wait'}


def _liscia(v):
    return v not in ('', '0', 0, False, None, 'false')


def _curva(pp, chiusa):
    """Curva di Tk (smooth): archi di parabola fra i punti medi."""
    def m(a, b):
        return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if chiusa:
        if pp[0] == pp[-1]:
            pp = pp[:-1]
        i = m(pp[-1], pp[0])
        s = f'M{i[0]:.1f} {i[1]:.1f}'
        for k, p in enumerate(pp):
            q = m(p, pp[(k + 1) % len(pp)])
            s += f'Q{p[0]:.1f} {p[1]:.1f} {q[0]:.1f} {q[1]:.1f}'
        return s + 'Z'
    s = f'M{pp[0][0]:.1f} {pp[0][1]:.1f}'
    for k in range(1, len(pp) - 1):
        q = pp[-1] if k == len(pp) - 2 else m(pp[k], pp[k + 1])
        s += f'Q{pp[k][0]:.1f} {pp[k][1]:.1f} {q[0]:.1f} {q[1]:.1f}'
    return s


def _freccia(pp, sh, lar, col):
    import math
    a, b, c = (sh + [8, 10, 3])[:3]
    (x0, y0), (x1, y1) = pp[-2], pp[-1]
    L = math.hypot(x1 - x0, y1 - y0)
    if L == 0:
        return pp, ''
    u, v = (x1 - x0) / L, (y1 - y0) / L
    c += lar / 2
    q = [(x1, y1), (x1 - b * u - c * v, y1 - b * v + c * u), (x1 - a * u, y1 - a * v), (x1 - b * u + c * v, y1 - b * v - c * u)]
    s = '<polygon points="' + ' '.join(f'{X:.1f},{Y:.1f}' for X, Y in q) + f'" fill="{col}"/>'
    if L > a:
        pp = pp[:-1] + [(x1 - a * u * .9, y1 - a * v * .9)]
    return pp, s


# ---------------------------------------------------------------- menu
class Menu(Widget):
    _z_k = 'tk.Menu'
    _tipo_dom = None

    def _z_prepara(self):
        self._z_voci = []

    def __init__(self, master=None, cnf={}, **kw):
        super().__init__(master, cnf, **kw)
        if _vero(self._z_opt.get('tearoff', 1)):
            self._z_voci.append({'type': 'tearoff'})

    def _z_sporca(self):
        pass

    def _z_agg(self, tipo, cnf, kw, pos=None):
        o = dict(cnf or {})
        o.update(kw)
        o['type'] = tipo
        o.setdefault('label', '')
        self._z_voci.insert(len(self._z_voci) if pos is None else pos, o)
        self._z_rinfresca()

    def _z_rinfresca(self):
        for r in list(_S.widgets.values()):
            if isinstance(r, Wm) and r._z_menu is not None and not any(i[1] == r._z_mostra_menu for i in _S.idle):
                r.after_idle(r._z_mostra_menu)

    def add(self, itemType, cnf={}, **kw):
        self._z_agg(itemType, cnf, kw)

    def add_command(self, cnf={}, **kw):
        self._z_agg('command', cnf, kw)

    def add_cascade(self, cnf={}, **kw):
        self._z_agg('cascade', cnf, kw)

    def add_separator(self, cnf={}, **kw):
        self._z_agg('separator', cnf, kw)

    def add_checkbutton(self, cnf={}, **kw):
        self._z_agg('checkbutton', cnf, kw)

    def add_radiobutton(self, cnf={}, **kw):
        self._z_agg('radiobutton', cnf, kw)

    def insert(self, index, itemType, cnf={}, **kw):
        self._z_agg(itemType, cnf, kw, self.index(index))

    def insert_command(self, index, cnf={}, **kw):
        self._z_agg('command', cnf, kw, self.index(index))

    def index(self, index):
        if index in ('end', 'last'):
            return len(self._z_voci) - 1 if self._z_voci else None
        if index == 'none':
            return None
        try:
            return int(index)
        except ValueError:
            for i, v in enumerate(self._z_voci):
                if v.get('label') == index:
                    return i
            raise TclError(f'bad menu entry index "{index}"') from None

    def type(self, index):
        i = self.index(index)
        return self._z_voci[i]['type'] if i is not None and i < len(self._z_voci) else None

    def entrycget(self, index, option):
        v = self._z_voci[self.index(index)]
        if v['type'] in ('separator', 'tearoff') and option not in v:
            raise TclError(f'unknown option "-{option}"')
        x = v.get(option, 'normal' if option == 'state' else '')
        return str(x) if isinstance(x, (Misc, Variable)) else x

    def entryconfigure(self, index, cnf=None, **kw):
        o = dict(cnf or {})
        o.update(kw)
        self._z_voci[self.index(index)].update(o)
        self._z_rinfresca()

    entryconfig = entryconfigure

    def delete(self, index1, index2=None):
        a = self.index(index1)
        b = self.index(index2) if index2 is not None else a
        if a is None or b is None:
            return
        del self._z_voci[a:b + 1]
        self._z_rinfresca()

    def invoke(self, index):
        self._z_scelto(self.index(index))

    def _z_scelto(self, i):
        v = self._z_voci[i]
        var = v.get('variable')
        if v['type'] == 'checkbutton' and isinstance(var, Variable):
            var.set(v.get('offvalue', 0) if self._z_acceso(v) else v.get('onvalue', 1))
        elif v['type'] == 'radiobutton' and isinstance(var, Variable):
            var.set(v.get('value', v['label']))
        f = v.get('command')
        if callable(f):
            _comando(f)
        self._z_rinfresca()

    def _z_acceso(self, v):
        var = v.get('variable')
        if not isinstance(var, Variable):
            return False
        return _testo(var._valore) == _testo(v.get('onvalue', 1) if v['type'] == 'checkbutton' else v.get('value', v['label']))

    def _voci_dom(self):
        out = []
        for i, v in enumerate(self._z_voci):
            d = {'t': v['type'], 'l': str(v.get('label', '')), 'a': str(v.get('accelerator', '')), 'd': str(v.get('state', '')) == 'disabled', 'm': self._z_id, 'i': i, 's': self._z_acceso(v)}
            if v['type'] == 'cascade' and v.get('menu'):
                m = v['menu'] if isinstance(v['menu'], Misc) else self.nametowidget(v['menu'])
                d['v'] = m._voci_dom()
            elif v['type'] == 'cascade':
                d['v'] = []
            out.append(d)
        return out

    def tk_popup(self, x, y, entry=''):
        tkdom.popup(json.dumps(self._voci_dom()), int(x), int(y))

    post = tk_popup

    def unpost(self):
        pass


class Menubutton(Button):
    pass


class PanedWindow(Widget):
    _z_k = 'tk.PanedWindow'


class Listbox(Widget, XView, YView):
    _z_k = 'tk.Listbox'


class Scale(Widget):
    _z_k = 'tk.Scale'


def _avvia():
    """Collega il modulo alla pagina."""
    from pyodide.ffi import create_proxy
    os.makedirs(SCARICATI, exist_ok=True)
    tkdom.collega(create_proxy(_evento))


from . import constants, filedialog, font, messagebox, ttk  # noqa: E402,F401
