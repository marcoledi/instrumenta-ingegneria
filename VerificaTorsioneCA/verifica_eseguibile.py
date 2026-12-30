"""Diagnostica esplicita dell'EXE: --verify-release CARTELLA_DI_PROVA."""
import csv,json,math,zipfile
from pathlib import Path
from campi import DEFAULTS
from calc_engine import calculate
from relazione import export_report

def verify(app,directory):
 out=Path(directory);out.mkdir(parents=True,exist_ok=True)
 app.update();app.monitor_adapter.stop();app.monitor_adapter.provider=None
 cases=[dict(DEFAULTS),dict(DEFAULTS,TEd=500,fck=20),dict(DEFAULTS,tipo_sezione='Cava',b=1200,h=1000,c=40,t_top=120,t_bottom=160,t_left=140,t_right=180,TEd=80,VEd=20,VRcd=400)]
 for i,inp in enumerate(cases,1):
  app.set_values(inp);app.update();result=app.res
  if i==1:assert math.isclose(result['TRd'],326.8469622261446,rel_tol=1e-12)
  saved=out/f'caso_{i}.vtor';app.save_data(saved);app.defaults();app.load_data(saved)
  assert app.res==result==calculate(inp)
  path=out/f'caso_{i}.csv';app.write_csv(path)
  with path.open(encoding='utf-8-sig') as f:rows=list(csv.reader(f,delimiter=';'))
  assert rows[-1][2]==result['outcome']
  doc=out/f'caso_{i}.docx';export_report(doc,result)
  with zipfile.ZipFile(doc) as z:
   assert z.testzip() is None
   assert result['outcome'] in z.read('word/document.xml').decode()
 report={'status':'PASS','cases':3,'known_numeric_case':True,'save_reload':True,'csv':True,'word_structure':True,'visual_word_review':False,'frozen':bool(__import__('sys').frozen) if hasattr(__import__('sys'),'frozen') else False}
 (out/'esito_eseguibile.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
