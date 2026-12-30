"""Selettori amministrativi offline; nessuna geolocalizzazione automatica del punto."""
import json,unicodedata
from pathlib import Path
from tkinter import ttk,StringVar
def norm(s):
 s=''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))
 return s.replace(' di ',' ').replace('/bozen','').replace("valle d'aosta/vallee d'aoste",'aosta')
def dati(base):return json.loads((Path(base)/'comuni_istat.json').read_text(encoding='utf-8'))
def zona_vento(province,data):
 d=data[province];reg=d['region'];sigla=d['sigla']
 if reg=='Sardegna':return None
 if sigla=='TS':return 8
 if sigla=='RC' or reg=='Sicilia':return 4
 if reg=='Liguria':return 7
 if reg=='Emilia-Romagna':return 2
 if reg in ('Piemonte',"Valle d'Aosta/Vallée d'Aoste",'Lombardia','Trentino-Alto Adige/Südtirol','Veneto','Friuli-Venezia Giulia'):return 1
 return 3

def installa_temperatura(app,base):
 data=dati(base);app._geografia=data
 for provkey,comkey in [('bridge_province','bridge_comune'),('province','comune')]:
  app.vars[comkey]=StringVar(value='Non specificato')
  parent=app.widgets[provkey].master.master.master
  app.field(parent,comkey,'Comune territoriale',['Non specificato'])
  # Riposizionamento subito dopo la provincia.
  app.widgets[comkey].master.master.pack_configure(after=app.widgets[provkey].master.master)
  def update(*_,pk=provkey,ck=comkey):
   match=next((k for k in data if norm(k)==norm(app.vars[pk].get())),None)
   values=['Non specificato']+(data[match]['comuni'] if match else [])
   app.widgets[ck].configure(values=values)
   if app.vars[ck].get() not in values:app.vars[ck].set('Non specificato')
  app.vars[provkey].trace_add('write',update);update()

def installa_vento(app,base):
 data=dati(base);t=app.current
 # Un'unica colonna, mantenendo i campi storici e i salvataggi precedenti.
 scroll=app.scrolls[0];fr=ttk.LabelFrame(scroll.inner,text='LOCALIZZAZIONE',padding=5);fr.pack(fill='x',padx=5,pady=(2,10),after=scroll.inner.winfo_children()[0])  # sotto il titolo del gruppo (rilievi 2026)
 pv=StringVar(value='Non specificata');cv=StringVar(value='Non specificato');kind=StringVar(value='Terraferma / isole maggiori')
 app._site_vars={'provincia':pv,'comune':cv,'ambito':kind}
 for label,var,options in [('Provincia',pv,['Non specificata']+sorted(data)),('Comune',cv,['Non specificato']),('Posizione del sito',kind,['Terraferma / isole maggiori','Isola minore / mare aperto','Zona manuale'])]:
  row=ttk.Frame(fr);row.pack(fill='x',pady=2);ttk.Label(row,text=label).pack(side='left');box=ttk.Combobox(row,textvariable=var,values=options,state='readonly',width=28);box.pack(side='right')
  if label=='Comune':cb=box
 msg=ttk.Label(fr,text='Provincia/comune non specificati: zona assegnata manualmente.',wraplength=440);msg.pack(fill='x',pady=5)
 def update(*_):
  province=pv.get();v=['Non specificato']+(data[province]['comuni'] if province in data else []);cb.configure(values=v)
  if cv.get() not in v:cv.set('Non specificato')
  if kind.get()=='Zona manuale' or province not in data:msg.configure(text='Zona assegnata manualmente: verificare il punto esatto del sito.');return
  zone=9 if kind.get()=='Isola minore / mare aperto' else zona_vento(province,data)
  if zone is None:
   app.vars[t]['zone'].set('')
   msg.configure(text='Sardegna: scegliere zona 5/6 in base al punto esatto. Calcolo sospeso finché la zona non è assegnata.');return
  options=next(f['options'] for f in app.MODEL[t]['fields'] if f['key']=='zone') if hasattr(app,'MODEL') else app.widgets[t]['zone'].cget('values')
  app.vars[t]['zone'].set(next(s for s in options if s.startswith(str(zone)+' ')))
  msg.configure(text='Zona proposta dalla localizzazione: confermare l’ambito territoriale dell’opera.')
 for var in (pv,kind):var.trace_add('write',update)
 def zone_edit(event=None):kind.set('Zona manuale')
 app.widgets[t]['zone'].bind('<<ComboboxSelected>>',zone_edit,add='+')
 app._site_update=update
