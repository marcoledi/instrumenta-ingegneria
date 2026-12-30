"""Dialoghi dei file. 'Salva' scrive nel disco virtuale e il file viene poi scaricato dal
browser; 'Apri' mostra il selettore e, scelto il file, ripete lo stesso comando."""
import os
import re

import tkinter as _t
from js import tkdom


def asksaveasfilename(**o):
    est = str(o.get('defaultextension') or '')
    nome = str(o.get('initialfile') or 'dati')
    nome = re.sub(r'[\\/:*?"<>|]+', '_', nome)
    if est and not os.path.splitext(nome)[1]:
        nome += est if est.startswith('.') else '.' + est
    os.makedirs(_t.SCARICATI, exist_ok=True)
    p = f'{_t.SCARICATI}/{nome}'
    _t._S.salvati[p] = 0
    return p


def askopenfilename(**o):
    if _t._S.pronto:
        p, _t._S.pronto = _t._S.pronto, None
        return p
    est = []
    for voce in o.get('filetypes') or ():
        for m in _t._lista(voce[1]):
            m = str(m).lstrip('*')
            if m.startswith('.') and m != '.*' and m not in est:
                est.append(m)
    tkdom.scegli(','.join(est))
    return ''


def asksaveasfile(mode='w', **o):
    return open(asksaveasfilename(**o), mode)


def askopenfilenames(**o):
    p = askopenfilename(**o)
    return (p,) if p else ()


def askdirectory(**o):
    return _t.SCARICATI
