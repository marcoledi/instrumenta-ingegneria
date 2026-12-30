import json,os,sys,math

APP_NAME='Verifica ancoraggi post installati'
VERSIONE='1.5'
AUTORE='Ing. Febbo Marco'
def resource_path(*parts):
    return os.path.join(getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__))),*parts)
with open(resource_path('modello.json'),encoding='utf-8') as f:MODEL=json.load(f)
DEFAULT_INPUTS=dict(MODEL['defaults'])
DEFAULT_INPUTS['s5_k10']=0.5
DEFAULT_INPUTS.update(staffe_ordinarie='SI',passo_staffe_ordinarie=200.)
DEFAULT_INPUTS.update(cordolo_esistente='NO',h_esistente=200.,fck_esistente=20.,aderenza_esistente=15.)
# ANC-07: valori per calcestruzzo fessurato, usati solo con l'Esenzione 2 dello splitting (EN 1992-4 §7.2.1.7(2)b)2).
# kcr,N = 7,7: valore indicativo per ancoranti post-installati, EN 1992-4 §7.2.1.4(2) NOTA; τRk,cr dalla ETA (0 = non assegnato).
DEFAULT_INPUTS.update(kcr_N=7.7,tau_Rk_cr=0.)
META=MODEL['meta']
PUBLIC=MODEL['public']
SECTIONS=MODEL['sections']
CHOICES={'staffe_ordinarie':['SI','NO'],'cordolo_esistente':['SI','NO'],'situazione':['PERSISTENTE','ACCIDENTALE'],'armatura_N':['AUTO','SI','NO'],'armatura_V':['AUTO','SI','NO'],'barra':[f'M{x}' for x in (8,10,12,14,16,18,20,22,24,27,30,36)]}
for internal,public in PUBLIC.items():
    if DEFAULT_INPUTS[public] in ('SI','NO'):CHOICES[public]=['SI','NO']
def parse_number(text):
    value=float(str(text).strip().replace(' ','').replace(',','.'))
    if not math.isfinite(value):raise ValueError('Valore non finito')
    return value
def fmt(value):
    if isinstance(value,bool):return 'SI' if value else 'NO'
    if isinstance(value,float) and not math.isfinite(value):return '—'
    if isinstance(value,(float,int)):
        return f'{0.0 if abs(value)<0.005 else value:.2f}'.replace('.',',')
    return str(value)

def input_label(public):
    return next((META[k]['label'] for k,v in PUBLIC.items() if v==public),{'ccr_sp':'ccr,sp ETA (0 = automatico)','hmin_sp':'hmin,sp ETA (0 = automatico)','k11':'k11 per interazione ETA','kcr_N':'kcr,N - Coefficiente cono fessurato','tau_Rk_cr':'τRk,cr - Aderenza caratteristica in cls fessurato'}.get(public,public))
