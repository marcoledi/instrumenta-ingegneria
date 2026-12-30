"""Costanti di Tkinter (from tkinter.constants import *)."""
import tkinter as _t

for _n in dir(_t):
    if _n.isupper() and not _n.startswith('_'):
        globals()[_n] = getattr(_t, _n)
