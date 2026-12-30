# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
datas=[('assets','assets'),('modello.json','.'),('regressione.json','.')]
a=Analysis(['gui_app.py'],pathex=[],binaries=[],datas=datas,
    hiddenimports=['gui_app','verifica_standard','relazione','docx_writer','schema','campi','calc_engine','formule','funzioni','verifica_programma','verifica_v11','verifica_v12'],
    hookspath=[],hooksconfig={},runtime_hooks=[],excludes=['numpy','pandas','matplotlib','scipy','PIL','openpyxl','pip','setuptools'],noarchive=False,optimize=0)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,a.binaries,a.datas,[],name='VerificaAncoraggi',debug=False,
    bootloader_ignore_signals=False,strip=False,upx=False,console=False,
    disable_windowed_traceback=False,argv_emulation=False,target_arch=None,
    codesign_identity=None,entitlements_file=None,icon='assets/icona.ico',version='version_standard.txt')
