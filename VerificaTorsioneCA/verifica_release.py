"""Verifica richieste UI, salvataggi, esportazioni e invarianza numerica."""
import csv,json,tempfile,zipfile
from pathlib import Path
from unittest.mock import patch
from tkinter import ttk
from gui_app import App,enable_dpi
from calc_engine import calculate

def check():
 enable_dpi();a=App();a.update();a.monitor_adapter.stop();a.monitor_adapter.provider=None
 try:
  def descendants(w):
   for child in w.winfo_children():yield child;yield from descendants(child)
  assert not any(isinstance(w,ttk.Button) for w in descendants(a))
  assert not any(w.winfo_class() in ('TPanedwindow','Panedwindow') for w in descendants(a))
  menu=a.nametowidget(a.cget('menu'));filemenu=a.nametowidget(menu.entrycget(0,'menu'))
  commands=[filemenu.entrycget(i,'label') for i in range(filemenu.index('end')+1)]
  assert all(k in commands for k in ('Apri dati','Salva dati','Esporta CSV','Relazione di calcolo'))
  assert a.bind('<Control-o>') and a.bind('<Control-s>') and a.bind('<F5>')
  texts=[c.itemcget(item,'text') for c in a.canvases for item in c.find_all() if c.type(item)=='text']
  assert 'Proiezione longitudinale schematica' not in texts
  before=a.res;a.update();width=a.left.winfo_width()
  a.geometry('1500x900');a.update();assert a.left.winfo_width()==width
  assert a.res is before
  with tempfile.TemporaryDirectory() as temp:
   temp=Path(temp)
   for path in sorted(Path(__file__).parent.glob('Esempio*.vtor')):
    with patch('gui_app.filedialog.askopenfilename',return_value=str(path)):a.open()
    assert a.res==calculate(json.loads(path.read_text(encoding='utf-8-sig'))['input'])
    saved=temp/path.name
    with patch('gui_app.filedialog.asksaveasfilename',return_value=str(saved)):a.save()
    assert calculate(json.loads(saved.read_text())['input'])==a.res
    exported=temp/(path.stem+'.csv')
    with patch('gui_app.filedialog.asksaveasfilename',return_value=str(exported)):a.export_csv()
    rows=list(csv.reader(exported.open(encoding='utf-8-sig'),delimiter=';'))
    assert rows[0]==['Sezione','Grandezza','Valore','Unità'] and rows[-1][2]==a.res['outcome']
    doc=temp/(path.stem+'.docx')
    with patch('gui_app.filedialog.asksaveasfilename',return_value=str(doc)):a.report()
    with zipfile.ZipFile(doc) as z:
     assert z.testzip() is None
     xml=z.read('word/document.xml').decode()
     assert a.res['outcome'] in xml and 'Responsabilità del progettista' in xml
  a.vars['b'].set('');assert not a.recalc(False) and a.res is None
  assert all(label.cget('text')=='—' for label in a.labels.values())
  print('PASS: menu, assenza toolbar/divisore/dicitura, larghezza fissa, scorciatoie, 3 esempi, salvataggi, CSV/Word, risultati invalidati')
 finally:a.destroy()

if __name__=='__main__':check()
