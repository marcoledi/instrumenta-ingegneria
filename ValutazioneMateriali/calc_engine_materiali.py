import math,statistics
FC_MAP={'LC1':1.35,'LC2':1.20,'LC3':1.0};GAMMA_C={'UNITARIO':1.0,'OPERATIVITA':1.26,'TRANSITABILITA':1.26,'ADEGUAMENTO':1.5};GAMMA_S={'UNITARIO':1.0,'OPERATIVITA':1.1,'TRANSITABILITA':1.1,'ADEGUAMENTO':1.15};KN=1.64
def fattore_fd(v):
 # Circolare 2019 §C11.2.6, Tabella C11.2.6.I letta a gradini (MAT-D1, dicembre 2026). Estremo superiore incluso
 # nell'intervallo, come per '> 40' -> 1,00 (40 appartiene a 35÷40). Sotto 10 MPa fuori tabella: 1,10 con avviso (MAT-01).
 v=float(v)
 if v>40:return 1.
 if v>35:return 1.04
 if v>30:return 1.06
 if v>25:return 1.08
 if v>20:return 1.09
 return 1.1
def stat(v,FC,g):
 n=len(v)
 if not n:return {'n':0}
 m=statistics.mean(v);mi=min(v);s=statistics.stdev(v) if n>1 else 0;lv=[math.log(x) for x in v];mu=statistics.mean(lv);sl=statistics.stdev(lv) if n>1 else 0;mu16=mu-sl/math.sqrt(n);fk=math.exp(mu16-KN*sl) if n>1 else None;ramo=m/(FC*g);return dict(n=n,mean=m,min=mi,sd=s,mu_ln=mu,sd_ln=sl,mu16=mu16,fk=fk,cov=s/m if m else 0,ramo=ramo,fd=min(ramo,fk/FC) if fk is not None else None)
CONVERSIONE_CUBO_CILINDRO=0.83
SLN_CLS_CNR=0.15

def _positive(row,keys):
 values={k:float(str(row[k]).replace(',','.')) for k in keys}
 if not all(math.isfinite(x) and x>0 for x in values.values()):
  raise ValueError('Le dimensioni e le resistenze devono essere finite e positive')
 return values

def cls(rows,lv='LC3',fn='OPERATIVITA',tipo='Carote'):
 if tipo not in ('Carote','Cubi da getto'):raise ValueError('Tipologia di provino non valida')
 out=[]
 for r in rows:
  if tipo=='Cubi da getto':
   v=_positive(r,('L','Rc'));Rc=v['Rc']
   out.append(dict(**v,fc_eq=CONVERSIONE_CUBO_CILINDRO*Rc,Rc_fc_is_MPa=Rc,ln_Rc_fc_is=math.log(Rc)))
  else:
   v=_positive(r,('D','h','fc'));f=v['fc'];Fd=fattore_fd(f);Rc=f*Fd
   out.append(dict(**v,Fd_LG=Fd,Rc_fc_is_MPa=Rc,ln_Rc_fc_is=math.log(Rc)))
 z=stat([x['Rc_fc_is_MPa'] for x in out],FC_MAP[lv],GAMMA_C[fn]);z['rows']=out;z['tipo']=tipo
 z['warnings']=[]
 if tipo=='Cubi da getto':
  z['equivalente_cilindrico']=stat([x['fc_eq'] for x in out],FC_MAP[lv],GAMMA_C[fn])
  z['warnings'].append('Cubi da getto: resistenza potenziale; non è una misura diretta della resistenza in opera.')
  if any(abs(r['L']-150)>.01 for r in out):z['warnings'].append('L diverso da 150 mm: nessuna correzione dimensionale automatica; verificare il certificato di prova.')
 elif out:
  types={1 if abs(r['h']/r['D']-1)<=.05 else 2 if abs(r['h']/r['D']-2)<=.05 else 0 for r in out}
  if types not in ({1},{2}):z['warnings'].append('Rapporti h/D eterogenei o intermedi: statistiche numeriche, rendere omogenea la popolazione.')
  if types!={1} or any(abs(r['D']-100)>.01 for r in out):z['warnings'].append('Fd ha geometria di riferimento h/D=1, D=100 mm: verificarne l’applicabilità.')
  if any(r['fc']<10 for r in out):z['warnings'].append('Resistenza di carota inferiore a 10 MPa: fuori dalla Tabella C11.2.6.I; assunto Fd = 1,10 del primo intervallo, da verificare.')
 # MAT-D3 (dicembre 2026): solo avviso, la stima di fk non cambia. CNR-DT 212/2013 §4.1.3.2, Tabella 4.1 (p. 53): σln = 0,15 per fc
 if z.get('n',0)>=2 and z['sd_ln']<SLN_CLS_CNR:z['warnings'].append(f"s_ln = {z['sd_ln']:.3f}".replace('.',',')+" < 0,15 (CNR-DT 212/2013 §4.1.3.2, Tabella 4.1): dispersione del campione inferiore al valore consigliato per il calcestruzzo; valutare se il campione rappresenta la variabilità della struttura.")
 return z
def steel(rows,lv='LC3',fn='UNITARIO'):
 out=[]
 for r in rows:
  v=_positive(r,('fy','ft'));fy,ft=v['fy'],v['ft'];out.append(dict(fy=fy,ft=ft,ln_fy=math.log(fy),fy_valido=fy,ft_valido=ft,ln_ft=math.log(ft)))
 return {'rows':out,'fy':stat([r['fy'] for r in out],FC_MAP[lv],GAMMA_S[fn]),'ft':stat([r['ft'] for r in out],FC_MAP[lv],GAMMA_S[fn])}
def logpdf(x,mu,s):return 0 if x<=0 or s<=0 else math.exp(-.5*((math.log(x)-mu)/s)**2)/(x*s*math.sqrt(2*math.pi))
