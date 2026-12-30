from pathlib import Path
import re
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import tkinter as tk
from gui_app import ShearCheckApp,abilita_alta_risoluzione
from calc_engine import calculate,DEFAULT_INPUTS
from relazione import esporta_relazione

def check():
    abilita_alta_risoluzione();app=ShearCheckApp();app.update()
    try:
        def widgets(parent):
            for child in parent.winfo_children():
                yield child
                yield from widgets(child)
        texts=[w.cget('text') for w in widgets(app) if 'text' in w.keys()]
        assert not any('Contorno cls' in text or 'Marcatore e linea' in text for text in texts)
        section=app.canvas_sezione.master
        frames=section.master.pack_slaves()
        values=next(w for w in frames if 'text' in w.keys() and w.cget('text')=='Valori calcolati')
        assert frames.index(section)<frames.index(values)
        assert app.canvas_sezione.find_all() and app.canvas_taglio.find_all()
        result=calculate(DEFAULT_INPUTS)
        path=Path(__file__).parent/'Relazione_esempio.docx'
        esporta_relazione(path,DEFAULT_INPUTS,result)
        with ZipFile(path) as archive:
            assert archive.testzip() is None
            text=' '.join(ET.fromstring(archive.read('word/document.xml')).itertext())
            assert not re.search(r'Excel|cella|celle|\b[BH]\d{1,3}\b',text,re.I)
            assert 'Il sottoscritto Ing. Febbo Marco declina ogni responsabilità' in text
        for scale in (1,1.25,1.5,1.75,2,2.5,3):
            app.scala=scale
            frame=tk.Frame(app)
            import norme
            label=app._immagine_formula(frame,norme.FORMULE_NTC[0]['id'])
            # Use an available formula id for every supported display density.
            assert label is not None and label.winfo_reqwidth()>0
            frame.destroy()
        print('PASS: avvio, grafici, ordine pannelli, testi rimossi, relazione e responsabilità')
    finally:app.destroy()

if __name__=='__main__':check()

