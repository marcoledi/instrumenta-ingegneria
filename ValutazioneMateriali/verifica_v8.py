"""Controlli numerici e funzionali della versione con cubi da getto."""
import json,math,statistics,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from calc_engine_materiali import cls,steel,FC_MAP,GAMMA_C,fattore_fd
from gui_materiali import App

def run():
    data=json.loads(Path(__file__).with_name('dati_esempio.json').read_text(encoding='utf-8'))
    cube=[dict(L=150,Rc=x) for x in [20,30,40]]
    r=cls(cube,'LC2','OPERATIVITA','Cubi da getto');eq=r['equivalente_cilindrico']
    vals=[20,30,40];logs=[math.log(x) for x in vals];sl=statistics.stdev(logs)
    fk=math.exp(statistics.mean(logs)-sl/math.sqrt(3)-1.64*sl)
    assert math.isclose(r['fk'],fk) and r['mean']==30 and r['sd']==10
    assert math.isclose(r['fd'],min(30/(1.2*1.26),fk/1.2))
    for key in ['mean','min','sd','fk','ramo','fd']:assert math.isclose(eq[key],.83*r[key])
    for key in ['cov','sd_ln']:assert math.isclose(eq[key],r[key])
    assert all('Fd_LG' not in row for row in r['rows'])
    assert all(row['Rc_fc_is_MPa']==v for row,v in zip(r['rows'],vals))
    assert len(cls([dict(L=100,Rc=30)],tipo='Cubi da getto')['warnings'])==2
    for lv in FC_MAP:
        for fn in GAMMA_C:
            s=cls(cube,lv,fn,'Cubi da getto');assert math.isclose(s['ramo'],30/(FC_MAP[lv]*GAMMA_C[fn]))
    for rows in [[],[dict(L=150,Rc=30)],[dict(L=150,Rc=30)]*3]:
        z=cls(rows,tipo='Cubi da getto');assert z['n']==len(rows)
        if len(rows)<2:assert z.get('fk') is None
        if len(rows)==3:assert z['sd']==0 and math.isclose(z['fk'],30)
    for bad in [dict(L=0,Rc=30),dict(L=150,Rc=-1),dict(L=150,Rc=float('nan')),dict(L=float('inf'),Rc=30)]:
        try:cls([bad],tipo='Cubi da getto')
        except ValueError:pass
        else:raise AssertionError(bad)
    app=App();app.update()
    try:
        originals=app.carote.records();carote=app.cr.copy();assert carote['n']>0
        app.ctipo.set('Cubi da getto');app.switch_cls();app.update();assert app.cr['n']==0
        g=app.cg;g.add();g.select_cell(g.t.get_children()[0],1)
        app.clipboard_clear();app.clipboard_append('Cubo A\t150\t20\nCubo B\t150\t30\nCubo C\t150\t40');g.paste();app.update()
        assert app.cr['n']==3 and app.cr['mean']==30 and app.carote.records()==originals
        assert len(g.columns)==6 and g.columns[2][0]=='L' and 'D' not in g.editable
        ids=g.t.get_children();g.select_cell(ids[0],2);g.select_cell(ids[2],2,4)
        for row in (ids[0],ids[2]):
            assert all(g.canvas.itemcget(g.cells[row,c][0],'fill')=='#dbeaf7' for c in range(len(g.columns)))
        assert g.canvas.itemcget(g.cells[ids[1],2][0],'fill')=='white'
        g.select_cell(ids[0],2);g.select_cell(ids[1],2,1);g.select_cell(ids[2],2,1);assert len(g.t.selection())==3
        before=dict(g.cells)
        for fraction in (1,0,.5):g.scroll(g.canvas.yview,'moveto',fraction);app.update();assert g.cells==before
        assert len(g.canvas.find_withtag('grid'))==len(g.columns)+len(ids)+2
        g.select_cell(ids[0],2);g.edit();g.editor.delete(0,'end');g.editor.insert(0,'100');g.move(0,1);app.update()
        assert g.active==(ids[0],3) and g.t.set(ids[0],'L')=='100'
        assert 'L diverso' in app.cn_info.get()
        g.select_cell(ids[0],3);g.edit();g.editor.delete(0,'end');g.editor.insert(0,'25');g.commit();assert app.cr['mean']==statistics.mean([25,30,40])
        g.t.set(ids[0],'Rc','nan');app.recalc();assert app.cr['n']==2 and g.invalid_count==1 and not g.t.set(ids[0],'fc_eq')
        g.t.set(ids[0],'Rc','20');app.recalc()
        saved=app.snapshot();app.data=saved;app.load();app.update();assert app.ctipo.get()=='Cubi da getto' and app.cr['n']==3
        app.ctipo.set('Carote');app.switch_cls();assert app.cg.records()==originals and app.cr['mean']==carote['mean']
        for sheet in (app.carote,app.cubi,app.sg):
            ids=sheet.t.get_children()
            if not ids:continue
            sheet.select_cell(ids[0],1);sheet.select_cell(ids[-1],1,4)
            for row in sheet.t.selection():assert all(sheet.canvas.itemcget(sheet.cells[row,c][0],'fill')=='#dbeaf7' for c in range(len(sheet.columns)))
        with TemporaryDirectory() as tmp:
            for kind in ('Carote','Cubi da getto'):
                app.ctipo.set(kind);app.switch_cls();dest=Path(tmp)/(kind+'.docx');app.write_report(dest)
                with ZipFile(dest) as z:
                    assert z.testzip() is None
                    root=ET.fromstring(z.read('word/document.xml'));text=' '.join(root.itertext())
                    assert 'Excel' not in text and 'PDF' not in text and 'oMath' in z.read('word/document.xml').decode()
                    if kind=='Cubi da getto':assert '0,83' in text and 'Cubo A' in text and 'senza Fd' in text
            with patch('gui_materiali.filedialog.asksaveasfilename',return_value=str(Path(tmp)/'save.json')):app.save_data(True)
            assert json.loads((Path(tmp)/'save.json').read_text(encoding='utf-8'))['cls_cubi'][0]['L']=='100'
        app.data=data;app.load();assert app.ctipo.get()=='Carote' and app.cubi.records()==[]
        print('OK: cubi, conversioni, coefficienti, dati invalidi, selezioni complete, incolla, navigazione, salvataggio e relazioni.')
    finally:app.destroy()

if __name__=='__main__':run()
