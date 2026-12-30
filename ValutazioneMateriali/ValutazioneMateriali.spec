a=Analysis(['gui_materiali.py'],pathex=[],binaries=[],datas=[('dati_esempio.json','.'),('dati_esempio_cubi.json','.'),('assets/logo32.png','assets'),('assets/logo64.png','assets'),('assets/icona.png','assets')],hiddenimports=[],hookspath=[],hooksconfig={},runtime_hooks=[],excludes=[],noarchive=False,optimize=2)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,a.binaries,a.datas,[],name='ValutazioneMateriali',debug=False,strip=False,upx=True,console=False,icon="assets/icona.ico")
