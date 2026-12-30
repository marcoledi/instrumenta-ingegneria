"""Messaggi e domande con i dialoghi del browser."""
import tkinter as _t
from js import tkdom

ERROR, INFO, QUESTION, WARNING = 'error', 'info', 'question', 'warning'
OK, CANCEL, YES, NO, RETRY, ABORT, IGNORE = 'ok', 'cancel', 'yes', 'no', 'retry', 'abort', 'ignore'


def _testo(titolo, msg, o):
    msg = str(msg or '').replace(_t.SCARICATI + '/', '')
    d = o.get('detail')
    return (f'{titolo}\n\n' if titolo else '') + msg + (f'\n\n{d}' if d else '')


def _mostra(title=None, message=None, **o):
    tkdom.avviso(_testo(title, message, o))
    return 'ok'


showinfo = showwarning = showerror = _mostra


def _chiedi(title, message, o):
    if 'Aprire il documento' in str(message):
        # nel browser il documento viene scaricato: non resta nulla da aprire
        _mostra(title, str(message).split('Aprire il documento')[0].strip() + '\n\nIl file viene scaricato dal browser.')
        return False
    s = _t._S
    if s.ripeti:
        r = s.ripeti.pop(0)  # comando ripetuto dopo la scelta del file: stessa risposta di prima
    else:
        r = bool(tkdom.conferma(_testo(title, message, o)))
    s.risposte.append(r)
    return r


def askyesno(title=None, message=None, **o):
    return _chiedi(title, message, o)


askokcancel = askretrycancel = askyesno


def askyesnocancel(title=None, message=None, **o):
    return True if _chiedi(title, message, o) else None


def askquestion(title=None, message=None, **o):
    return 'yes' if _chiedi(title, message, o) else 'no'
