import json,os,sys,math

APP_NAME='Verifica a taglio di sezioni circolari in c.a.'
VERSIONE='1.5'
AUTORE='Ing. Febbo Marco'
def resource_path(*parts):
    return os.path.join(getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__))),*parts)
with open(resource_path('modello.json'),encoding='utf-8') as f:MODEL=json.load(f)
DEFAULT_INPUTS=MODEL['defaults']
META=MODEL['meta']
PUBLIC=MODEL['public']
SECTIONS=MODEL['sections']
CHOICES=MODEL['choices']

def parse_number(text):
    value=float(str(text).strip().replace(' ','').replace(',','.'))
    if not math.isfinite(value):raise ValueError('Valore non finito')
    return value
def fmt(value):
    if isinstance(value,float) and not math.isfinite(value):return '—'
    if isinstance(value,(float,int)):
        if abs(value)>=10000:return f'{value:,.0f}'.replace(',',' ')
        return f'{value:.5g}'.replace('.',',')
    return str(value)
def input_label(public):
    return next((META[k]['label'] for k,v in PUBLIC.items() if v==public),{'ccr_sp':'ccr,sp ETA (0 = automatico)','hmin_sp':'hmin,sp ETA (0 = automatico)','k11':'k11 per interazione ETA'}.get(public,public))
