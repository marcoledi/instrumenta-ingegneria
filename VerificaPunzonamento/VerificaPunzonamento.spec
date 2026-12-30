# -*- mode: python ; coding: utf-8 -*-
"""
Spec file per PyInstaller — Verifica a punzonamento soletta/platea in c.a.
Ing. Febbo Marco

Build (su Windows, con Python e PyInstaller installati):
    pip install pyinstaller
    pyinstaller VerificaPunzonamento.spec

Risultato: dist\\VerificaPunzonamento.exe — file unico, senza finestra console,
con icona personalizzata e immagini delle formule incorporate.

Note sulla dimensione del file:
  • 'excludes' rimuove i moduli della libreria standard non utilizzati
    dall'applicazione (rete, XML, e-mail, test, database, ...);
  • optimize=2 compila i moduli senza docstring;
  • se UPX è presente nel PATH l'eseguibile viene ulteriormente compresso
    (scaricabile da https://upx.github.io — opzionale).
"""

datas = [
    ("assets/icona.ico", "assets"),
    ("assets/icona.png", "assets"),
    ("assets/logo64.png", "assets"),
    ("assets/logo32.png", "assets"),
    ("assets/formule", "assets/formule"),
]

# Moduli non usati dall'applicazione: esclusi per ridurre la dimensione
excludes = [
    # librerie scientifiche / di terze parti (usate solo dagli script di sviluppo)
    "matplotlib", "numpy", "PIL", "pandas", "scipy", "setuptools", "pip",
    "pkg_resources", "openpyxl",
    # rete e formati non necessari
    "email", "http", "html", "xml", "xmlrpc", "urllib.request", "urllib.error",
    "urllib.response", "urllib.robotparser", "ssl", "socketserver", "ftplib",
    "imaplib", "poplib", "smtplib", "telnetlib", "webbrowser", "wsgiref",
    # database, concorrenza, strumenti di sviluppo
    "sqlite3", "dbm", "asyncio", "multiprocessing", "concurrent",
    "unittest", "doctest", "pydoc", "pydoc_data", "test", "lib2to3",
    "pdb", "bdb", "profile", "cProfile", "pstats", "timeit", "tracemalloc",
    "curses", "tty", "pty", "turtle", "turtledemo", "idlelib",
    "tkinter.test", "tkinter.dnd", "tkinter.colorchooser", "distutils",
    "bz2", "lzma", "decimal", "statistics", "pickletools", "venv",
    "ensurepip", "zoneinfo",
]

a = Analysis(
    ["gui_app.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=['gui_app','verifica_standard',"relazione", "docx_writer", "schema", "norme", "campi"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=2,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="VerificaPunzonamento",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=["vcruntime140.dll", "python3.dll", "tcl86t.dll", "tk86t.dll"],
    runtime_tmpdir=None,
    console=False,              # applicazione grafica: nessuna finestra console
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/icona.ico",    # icona del programma
    version='version_standard.txt',  # nome prodotto, versione, autore
)
