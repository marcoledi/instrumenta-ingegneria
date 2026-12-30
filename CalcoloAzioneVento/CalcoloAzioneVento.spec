from pathlib import Path
p=Path(SPECPATH)
a=Analysis([str(p/'gui_app.py')],pathex=[str(p)],binaries=[],datas=[(str(p/'comuni_istat.json'),'.'),(str(p/'assets'),'assets'),(str(p/'modello.json'),'.')],hiddenimports=['gui_app','verifica_standard','relazione','docx_writer','monitor_dpi','schema'],hookspath=[],hooksconfig={},runtime_hooks=[],excludes=[],noarchive=False)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,a.binaries,a.datas,[],name='CalcoloAzioneVento',debug=False,bootloader_ignore_signals=False,strip=False,upx=False,console=False,version='version_standard.txt',icon=str(p/'assets/icona.ico'))
