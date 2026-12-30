"""Ancoraggio EC2 2024 §§11.4.2, 11.4.3, 11.4.4 e 11.4.7."""
import math
from campi import FIELDS,DEFAULTS
class InputError(ValueError):pass
MODES=['Barre diritte','Fasci di barre','Pieghe e uncini','Barre con testa']
def positive(v,key,zero=False):
 if not math.isfinite(v[key]) or (v[key]<0 if zero else v[key]<=0):raise InputError(f'{FIELDS[key]["label"]}: valore non valido')
NUOVI_CAMPI=('fyk','gamma_s','head_layout')  # aggiunti nella 1.3: i progetti precedenti usano DEFAULTS
def anchorage(v,phi,sigma,bent=False):
 cd=min(v['cs']/2,v['cx'],v['cy'],v['cyb'] if bent else 3.75*phi)
 rho=v['nc']*math.pi*v['phi_c']**2/(4*v['nb']*phi*v['sc']) if v['conf']=='SI' else 0
 delta=(70*rho+12*v['pressure']/math.sqrt(v['fck']))*phi if v['conf']=='SI' else 0
 conf=min(6*phi,min(v['cx'],v['cy']+25*v['phi_t']**2/v['st'],v['cs']/2,v['cyb'] if bent else 3.75*phi)+delta) if v['conf']=='SI' else cd
 used=conf if v['conf']=='SI' else cd
 klb=v['klb_a'] if v['situation']=='ACCIDENTALE' else v['klb_p'];kcp={'BUONA':1,'SCARSA':1.2,'BENTONITICA/SIMILE':1.4}[v['bond']]
 raw=klb*kcp*phi*(sigma/435)**v['nsigma']*max(25/v['fck'],.3)**.5*max(phi/20,.6)**(1/3)*(1.5*phi/used)**.5
 # (11.3): il minimo 10ϕ si applica alla lunghezza finale; raw è il valore senza minimo, usato anche nella (11.11)
 return dict(phi_eff=phi,sigma=sigma,cd=cd,rho=rho,delta=delta,cd_conf=conf,cd_used=used,klb=klb,kcp=kcp,raw=raw,base=max(10*phi,raw),minimum=10*phi)
def finished(r,reduction,available):
 r.update(reduction=reduction,required=max(r['minimum'],r['base']-reduction),available=available)
 r['ratio']=r['required']/r['phi_eff'];r['margin']=available-r['required'];r['ok']=available+1e-9>=r['required'];return r

def calculate(data):
 v={}
 for k,meta in FIELDS.items():
  try:
   if k in NUOVI_CAMPI and k not in data:data={**data,k:DEFAULTS[k]}
   if meta['choices']:
    v[k]=data[k]
    if v[k] not in meta['choices']:raise InputError(meta['label']+': selezione non valida')
   else:
    v[k]=float(data[k])
    if not math.isfinite(v[k]):raise InputError(meta['label']+': inserire un valore finito')
  except (KeyError,TypeError,ValueError) as ex:raise InputError(meta['label']+': input incompleto o non valido') from ex
 for k in ['phi','fck','cx','cy','cs','nsigma','klb_p','klb_a','fyk','gamma_s']:positive(v,k)
 for k in ['Nsd','available']:positive(v,k,True)
 if v['conf']=='SI':
  for k in ['st','sc','nb']:positive(v,k)
  for k in ['phi_t','phi_c','nc','pressure']:positive(v,k,True)
  if not v['nb'].is_integer() or not v['nc'].is_integer():raise InputError('nc e nb devono essere interi')
 area=math.pi*v['phi']**2/4;sigma=v['Nsd']*1000/area;fyd=v['fyk']/v['gamma_s']
 straight=finished(anchorage(v,v['phi'],sigma),15*v['phi'] if v['state']=='COMPRESSIONE' and v['end_free']=='SI' else 0,v['available'])
 out={'input':v,'area':area,'sigma':sigma,'fyd':fyd,'results':{'Barre diritte':straight}}
 def branch(name,fn):
  try:out['results'][name]=fn()
  except (InputError,ZeroDivisionError,OverflowError) as ex:out['results'][name]={'error':str(ex),'ok':None}
 def bundle():
  positive(v,'bundle_n')
  if not v['bundle_n'].is_integer():raise InputError('Il numero di barre nel fascio deve essere intero')
  if v['bundle_n']>4:raise InputError('Fascio oltre quattro barre: non ammesso dal §11.2(3)')
  # §11.2(3): al massimo 3 barre a contatto; 4 solo per barre verticali compresse e per le sovrapposizioni
  if v['bundle_n']==4 and v['state']=='TRAZIONE':raise InputError('Fascio di 4 barre in trazione: il §11.2(3) ne ammette al massimo 3')
  avvisi=['Fascio di 4 barre: ammesso dal §11.2(3) solo per barre verticali compresse'] if v['bundle_n']==4 else []
  phi=v['phi'] if v['bundle_mode']=='UNA BARRA' else v['phi']*math.sqrt(v['bundle_n'])
  r=finished(anchorage(v,phi,sigma),15*phi if v['state']=='COMPRESSIONE' and v['end_free']=='SI' else 0,v['available']);r['bundle_area']=v['bundle_n']*area;r['phi_bundle']=v['phi']*math.sqrt(v['bundle_n']);r['avvisi']=avvisi;return r
 def bend():
  positive(v,'cyb');positive(v,'total_available',True)
  compression='compressione' in v['bend_mode'];standard='standard' in v['bend_mode']
  if compression!=(v['state']=='COMPRESSIONE'):raise InputError('Tipo di piega/uncino e stato della barra non coerenti')
  reduction=15*v['phi'] if (standard and v['bend_standard']=='SI') or (compression and v['bend_free']=='SI') else 0
  r=finished(anchorage(v,v['phi'],sigma,True),reduction,v['available'] if standard or compression else v['total_available']);r['standard']=standard;r['compression']=compression;return r
 def head():
  if v['state']!='TRAZIONE':raise InputError('Le barre con testa del §11.4.7 sono verificate solo in trazione')
  for k in ['head_th','ddg','ay','ax','sx','gamma_c','ktc','fck_ref']:positive(v,k)
  positive(v,'head_available',True)
  cap=4*v['head_th']
  if v['head_shape']=='TESTA CIRCOLARE':positive(v,'dh');Ah=math.pi*min(v['dh'],cap)**2/4
  elif v['head_shape']=='TESTA QUADRATA':positive(v,'ah');Ah=min(v['ah'],cap)**2
  else:
   positive(v,'ah_rect');positive(v,'bh_rect');Ah=min(v['ah_rect'],cap)*min(v['bh_rect'],cap)
  if Ah<=area:raise InputError('L’area efficace della testa deve superare l’area della barra')
  phih=math.sqrt(4*Ah/math.pi);kh=(Ah-area)/area;nu=11 if v['cracking']=='NON FESSURATO' else 8
  ay,ax=v['ay'],v['ax']
  if ax<ay:ax,ay=ay,ax
  threshold=2*ay+1.2*phih
  case=v['head_case']
  if case.startswith('SINGOLA/Gruppo'):
   # §11.4.7(2): barra singola ax ≥ 2ay + 1,2ϕh; gruppo lungo bordo sx ≥ 4ay con ax ≥ 2ay
   if v['head_layout']=='BARRA SINGOLA':
    if ax<threshold:raise InputError('Barra singola: ax < 2ay + 1,2ϕh, selezionare il caso vicino all’angolo')
   elif v['sx']<4*ay or ax<2*ay:raise InputError('Gruppo lungo bordo: servono sx ≥ 4ay e ax ≥ 2ay, altrimenti selezionare l’interasse ridotto')
   ad=ay
  elif case=='SINGOLA vicino ad angolo':
   if ax>=threshold:raise InputError('La distanza dall’angolo richiede il caso con distanze sufficienti')
   ad=.5*ay+.25*ax-.3*phih
  else:
   if v['sx']>=4*ay or v['sx']<=phih or 4*ay<=phih:raise InputError('Il caso gruppo richiede ϕh < sx < 4ay e un denominatore positivo')
   if ax<2*ay:raise InputError('Gruppo vicino all’angolo: il modello di bordo selezionato non è applicabile')
   ad=ay*(v['sx']-phih)/(4*ay-phih)+.23*(ay-phih/2)*(4*ay-v['sx'])/(4*ay-phih)*(1-(v['phi']/phih)**2)
  if ad<=0:raise InputError('Distanza nominale ad non positiva')
  eta=min((v['fck_ref']/v['fck'])**(1/3),1);fcd=eta*v['ktc']*v['fck']/v['gamma_c']
  capacity=min(kh*nu*fcd,kh*fcd+nu*math.sqrt(v['fck']/v['gamma_c'])*(ad/v['phi'])*(phih/v['phi'])**(5/6)*(v['ddg']/v['phi'])**(1/3))
  # (11.11) con le lunghezze della (11.3) senza il minimo 10ϕ (rilievo LAN-01)
  residual=max(sigma-capacity,0);length_sigma=anchorage(v,v['phi'],sigma)['raw'];length_head=anchorage(v,v['phi'],min(capacity,sigma))['raw'];required=max(0,1.1*(length_sigma-length_head))
  conditions={'Diametro testa ≥ 3ϕ':phih>=3*v['phi'],'fck ≥ 25 MPa':v['fck']>=25,'ϕ ≤ 25 mm':v['phi']<=25,'ddg ≥ 32 mm':v['ddg']>=32,'Distanza dal bordo':ay>=(3 if nu==11 else 4)*v['phi'],'Distanza dall’angolo':ax>=threshold,'Interasse lungo bordo':v['sx']>=4*ay,'σsd ≤ 435 MPa':sigma<=435+1e-9}
  simplified=v['head_method']=='CALCOLO SEMPLIFICATO';ok=all(conditions.values()) if simplified else v['head_available']+1e-9>=required
  return dict(Ah=Ah,phi_h=phih,kh=kh,nu=nu,ad=ad,eta=eta,fcd=fcd,capacity=capacity,residual=residual,required=0 if simplified else required,additional=required,available=0 if simplified else v['head_available'],sigma=sigma,conditions=conditions,ok=ok,simplified=simplified,length_sigma=length_sigma,length_head=length_head,ax_used=ax,ay_used=ay)
 branch('Fasci di barre',bundle);branch('Pieghe e uncini',bend);branch('Barre con testa',head)
 # LAN-04: la barra non può sviluppare una tensione superiore a fyd
 for name,r in out['results'].items():
  if 'error' in r:continue
  r.setdefault('avvisi',[])
  if sigma>fyd*1.001:  # tolleranza 0,1% per l'arrotondamento fyd = 500/1,15 ≈ 435 MPa del §11.4.2(2)
   r['ok']=False;r['avvisi'].append(f'σsd = {sigma:.1f} MPa > fyd = {fyd:.1f} MPa: la barra non può sviluppare Nsd')
 return out
COMMON_ROWS=[('phi_eff','ϕ adottato','mm'),('sigma','σsd','MPa'),('cd','cd ordinario','mm'),('rho','ρconf','-'),('delta','Δcd','mm'),('cd_conf','cd,conf','mm'),('cd_used','cd adottato','mm'),('klb','klb','-'),('kcp','kcp','-'),('base','lbd base','mm'),('minimum','Lunghezza minima','mm'),('reduction','Riduzione','mm'),('required','Lunghezza richiesta','mm'),('available','Lunghezza disponibile','mm'),('ratio','lbd/ϕ','-'),('margin','Margine disponibile','mm')]
HEAD_ROWS=[('Ah','Area efficace testa','mm²'),('phi_h','ϕh equivalente','mm'),('kh','kh,A','-'),('nu','νpart','-'),('ad','ad','mm'),('eta','ηcc','-'),('fcd','fcd','MPa'),('capacity','σ′sd — Capacità della testa','MPa'),('residual','Tensione residua','MPa'),('additional','Lunghezza integrativa calcolata','mm'),('required','Lunghezza richiesta dal metodo','mm'),('available','Lunghezza disponibile','mm')]
