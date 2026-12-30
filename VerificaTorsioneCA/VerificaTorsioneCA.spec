a=Analysis(['gui_app.py'],pathex=[],binaries=[],datas=[('assets','assets')],hiddenimports=['relazione','docx_writer'],hookspath=[],hooksconfig={},runtime_hooks=[],excludes=['numpy','pandas','matplotlib','scipy','PIL','openpyxl'],noarchive=False,optimize=0)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,a.binaries,a.datas,[],name='VerificaTorsioneCA',debug=False,bootloader_ignore_signals=False,strip=False,upx=False,console=False,icon='assets/icona.ico',version='version_info.txt')
