"""NTC 2018 §4.1.2.3.6; unità mm, MPa, kN e kNm."""
import math
from campi import DEFAULTS
class InputError(ValueError): pass
DERIVED=[('cot','ctg θ','-'),('As','As — Area staffa','mm²'),('As_s','As/s','mm²/mm'),('Al','ΣAl — Armatura longitudinale','mm²'),('Ac','Ac — Area netta calcestruzzo','mm²'),('u','u — Perimetro esterno','mm'),('t0','t0 — Spessore di riferimento','mm'),('two_c','2c — Spessore minimo','mm'),('t','t — Spessore resistente','mm'),('A','A — Area alla fibra media','mm²'),('um','um — Perimetro medio','mm'),('b_inner','bi — Larghezza foro','mm'),('h_inner','hi — Altezza foro','mm'),('bm','bm — Larghezza linea media','mm'),('hm','hm — Altezza linea media','mm'),('fcd','fcd','MPa'),('fcd_red','f′cd','MPa'),('fyd','fyd','MPa')]
RESISTANCES=[('TRcd','TRcd — Bielle compresse','kNm'),('TRsd','TRsd — Staffe','kNm'),('TRld','TRld — Barre longitudinali','kNm'),('TRd','TRd — Resistenza governante','kNm'),('index','TEd/TRd','-'),('governing','Meccanismo governante','-')]
INTERACTION=[('ratio_T','TEd/TRcd','-'),('ratio_V','VEd/VRcd','-'),('interaction','Indice interazione','-')]
def calculate(inp):
 merged=dict(DEFAULTS);merged.update(inp)
 kind=merged.get('tipo_sezione','Piena')
 if kind not in ('Piena','Cava'):raise InputError('Scegliere sezione Piena o Cava')
 try: v={k:float(merged[k]) for k in DEFAULTS if k!='tipo_sezione'}
 except (KeyError,TypeError,ValueError) as ex: raise InputError('Compilare tutti gli input numerici') from ex
 for key,x in v.items():
  if not math.isfinite(x): raise InputError(f'{key}: inserire un numero finito')
  if x<0: raise InputError(f'{key}: il valore non può essere negativo')
 for key in ['b','h','c','fck','fyk','gamma_c','gamma_s','alpha_cc','phi_s','n_s','s','VRcd']:
  if v[key]<=0: raise InputError(f'{key}: il valore deve essere positivo')
 for key in ['n_s','n_top','n_bottom','n_side']:
  if not v[key].is_integer(): raise InputError(f'{key}: inserire un numero intero')
 for suffix in ['top','bottom','side']:
  if v['n_'+suffix]>0 and v['phi_'+suffix]<=0: raise InputError(f'Diametro barre {suffix} deve essere positivo')
 if not 0<v['theta']<90: raise InputError('θ deve essere compreso tra 0° e 90°')
 if 2*v['c']>=min(v['b'],v['h']): raise InputError('c è incompatibile con le dimensioni della sezione')
 active=[v['phi_'+k] for k in ['top','bottom','side'] if v['n_'+k]>0]
 phi=max(active,default=0)
 if v['c']-phi/2-v['phi_s']<=0: raise InputError('La staffa deve essere contenuta nel calcestruzzo: aumentare c o ridurre i diametri')
 r={}; r['cot']=1/math.tan(math.radians(v['theta']))
 r['As']=v['n_s']*math.pi*v['phi_s']**2/4; r['As_s']=r['As']/v['s']
 r['Al']=math.pi/4*sum(v['n_'+k]*v['phi_'+k]**2 for k in ['top','bottom','side'])
 r['two_c']=2*v['c'];r['u']=2*(v['b']+v['h']);r['b_inner']=r['h_inner']=0.;r['avvisi']=[]
 if kind=='Cava':
  for wall in ('t_top','t_bottom','t_left','t_right'):
   # TOR-D1: pareti < 2c accettate con avviso, t = spessore minimo reale; la parete deve contenere la barra longitudinale
   if v[wall]<=v['c']+phi/2:raise InputError(wall+': la parete deve contenere le barre longitudinali (spessore > c + ϕ/2)')
   if v[wall]<2*v['c']:r['avvisi'].append(f"{wall} = {v[wall]:g} mm < 2c = {2*v['c']:g} mm: spessore minimo di NTC §4.1.2.3.6 non rispettato; si adotta t = spessore minimo reale della parete. Valutare l'efficacia della parete sottile.")
  r['b_inner']=v['b']-v['t_left']-v['t_right'];r['h_inner']=v['h']-v['t_top']-v['t_bottom']
  if min(r['b_inner'],r['h_inner'])<=0:raise InputError('Foro non ammissibile: somma degli spessori opposti minore della dimensione esterna')
  r['Ac']=v['b']*v['h']-r['b_inner']*r['h_inner'];r['t0']=r['t']=min(v[k] for k in ('t_top','t_bottom','t_left','t_right'))
  r['bm']=v['b']-(v['t_left']+v['t_right'])/2;r['hm']=v['h']-(v['t_top']+v['t_bottom'])/2
 else:
  r['Ac']=v['b']*v['h'];r['t0']=r['Ac']/r['u'];r['t']=max(r['t0'],r['two_c'])
  r['bm']=v['b']-r['t'];r['hm']=v['h']-r['t']
 if r['t']>=min(v['b'],v['h']): raise InputError('Il nucleo resistente ha dimensioni non positive')
 r['A']=r['bm']*r['hm']; r['um']=2*(r['bm']+r['hm'])
 r['fcd']=v['alpha_cc']*v['fck']/v['gamma_c']; r['fcd_red']=.5*r['fcd']; r['fyd']=v['fyk']/v['gamma_s']
 r['TRcd']=2*r['A']*r['t']*r['fcd_red']*r['cot']/(1+r['cot']**2)/1e6
 r['TRsd']=2*r['A']*r['As_s']*r['fyd']*r['cot']/1e6
 r['TRld']=2*r['A']*r['Al']*r['fyd']/r['um']/r['cot']/1e6
 r['governing']=min(['TRcd','TRsd','TRld'],key=lambda k:r[k]); r['TRd']=r[r['governing']]
 r['index']=v['TEd']/r['TRd'] if r['TRd']>0 else (0 if v['TEd']==0 else math.inf)
 r['ratio_T']=v['TEd']/r['TRcd']; r['ratio_V']=v['VEd']/v['VRcd']; r['interaction']=r['ratio_T']+r['ratio_V']
 r['angle_ok']=1-1e-12<=r['cot']<=2.5+1e-12; r['corners_ok']=v['n_top']>=2 and v['n_bottom']>=2
 r['torsion_ok']=r['index']<=1+1e-12; r['interaction_ok']=r['interaction']<=1+1e-12
 r['ok']=all(r[k] for k in ['angle_ok','corners_ok','torsion_ok','interaction_ok'])
 v['tipo_sezione']=kind
 r['outcome']='VERIFICA SODDISFATTA' if r['ok'] else 'VERIFICA NON SODDISFATTA'; r['input']=v
 return r
