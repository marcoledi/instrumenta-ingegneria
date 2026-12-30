"""Controllo raffinato EC2:2024 §9.2.3; sezione rettangolare, una faccia, uno strato.

Unità interne mm, N, MPa. σs, x e (ove necessario) xg provengono dall'analisi
sezionale esterna. Le decisioni non usano i valori arrotondati di visualizzazione.
"""
from pathlib import Path
import json,math,sys
BASE=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
MODEL=json.loads((BASE/'modello.json').read_text(encoding='utf-8'))
TYPES=list(MODEL)
DEFAULT={t:{f['key']:f['default'] for f in m['fields']} for t,m in MODEL.items()}
REF='UNI EN 1992-1-1:2024 (EN 1992-1-1:2023)'
FORMULAS=[
 'As = π (n1 φ1² + n2 φ2²) / 4',
 'φeq = (n1 φ1² + n2 φ2²) / (n1 φ1 + n2 φ2) [9.19]',
 'ay = h − d; hc,eff = min(ay + 5φeq; 10φeq; 3,5ay; h − x; h/2) [fig. 9.3, uno strato]',
 'Ac,eff = beff hc,eff; ρp,eff = As/Ac,eff [9.12, senza precompressione]',
 'αe = Es/Ecm; Δε = max((σs − kt fct,eff/ρp,eff (1 + αe ρp,eff))/Es; (1 − kt) σs/Es) [9.11]',
 'k1/r = (h − x)/(d − x) [9.9]; in trazione uniforme k1/r = 1',
 'kfl = (h − hc,eff)/h [9.16, flessione semplice]; kfl = 0,5 (1 + (h − xg − hc,eff)/(h − xg)) [9.17, caso generale]; kfl = 1 [9.20, trazione uniforme]',
 'sr,m,cal = min(1,5c + kfl kb φeq/(7,2ρp,eff); 1,3(h − x)/kw) [9.15]',
 'wk,cal = kw k1/r sr,m,cal Δε ≤ wlim,cal [9.8]'
]
NOTES=[
 REF+' §9.2.3, formule (9.8), (9.9), (9.11), (9.12), (9.15)–(9.20), figura 9.3; proprietà dei materiali §5.1.3 tabella 5.1 e §5.1.4 formula (5.1).',
 'Campo di applicazione: sezione rettangolare in calcestruzzo ordinario, armatura passiva nervata, un solo strato sulla faccia esaminata. I due gruppi di diametri sono complanari e inclusi nell’area efficace. Ogni faccia tesa deve essere verificata separatamente. Non sono implementati precompressione, fasci, armatura minima, tenuta idraulica, fessure diagonali o deformazioni imposte con vincolo prevalente ai bordi.',
 'σs e x sono dati dell’analisi della sezione fessurata nella combinazione di esercizio pertinente. La coordinata x è misurata dal bordo opposto alla faccia verificata: x < 0 indica entrambe le facce tese. Per il caso generale xg è l’asse neutro della sezione NON fessurata; non va sostituito con x. In trazione uniforme si usa k1/r = 1; l’asse neutro è all’infinito e il limite della (9.15) dipendente da x non è attivo.',
 'beff è la somma delle larghezze efficaci associate alle barre della faccia esaminata, entro b, secondo figura 9.3. Se s > 10φeq, le aree di barre isolate vanno assegnate senza includere gli intervalli di calcestruzzo non efficaci. Il disegno colora l’area efficace in modo aggregato; non ricostruisce la disposizione delle singole aree isolate.',
 'n1 e n2 ammettono valori frazionari per fasce di soletta (ad esempio 6,67 barre per metro). Il disegno è rappresentativo: il numero grafico intero non modifica As. c è il ricoprimento netto della barra; per barre d’angolo si considera il massimo ricoprimento. d è misurato dal bordo opposto alla faccia verificata all’asse dello strato teso.',
 'kw = 1,7 è il valore raccomandato in assenza di diversa indicazione dell’Appendice Nazionale. kb = 0,9 per buona aderenza e 1,2 per aderenza scadente. kt = 0,6 per breve durata o fase di formazione; kt = 0,4 per lunga durata o carichi ripetuti con fessurazione stabilizzata.',
 'Il limite wlim,cal è assegnato dal progettista per funzione, esposizione, combinazione e Appendice Nazionale (§9.2.1, tabelle 9.1 e 9.2). Il valore iniziale 0,20 mm riprende il caso di partenza e non costituisce una selezione automatica del limite normativo. Non si eseguono qui le altre verifiche SLE delle tensioni (combinazione caratteristica) o la verifica dell’armatura minima del §9.2.2.',
 'wk,cal è un’apertura nominale di calcolo alla superficie, non la previsione di una misura in opera. I risultati sono validi per una sezione già assunta fessurata. Ecm deriva da kE fcm^(1/3), con kE = 9500 per aggregati quarzitici; Per l’apertura delle fessure il §9.1(3) prevede fct,eff = fctm (scelta "Da fctm"); l’opzione "Assegnata" è mantenuta per la fessurazione precoce (fctm(t), §9.2.2) e produce un avviso. I valori sono confrontati a piena precisione.',
 'Scelta del programma: φeq della (9.19), definito dalla norma per la (9.15), è usato anche nei termini ay + 5φeq e 10φeq di hc,eff (figura 9.3) quando sono presenti due diametri; con un solo diametro φeq = φ e la scelta non ha effetto.',
 'Limite inferiore della (9.11): il testo del PDF riporta (1 − kf)·σs/Es, ma kf non è definito in §9.2.3 (compare solo nell’Appendice E, fatica); il programma usa (1 − kt)·σs/Es, coerente con kt definito nella stessa formula. Lettura da confermare sulla copia stampata.'
]

# Simboli normativi delle grandezze derivate (rilievo FES-05)
SIMBOLI={'As1':'As,1','As2':'As,2','As':'As','phi_eq':'φeq','ay':'ay','hc_eff':'hc,eff','Ac_eff':'Ac,eff','fctm':'fctm','fct_eff':'fct,eff','Ecm':'Ecm','alpha_e':'αe','kt':'kt','kb':'kb','kfl':'kfl','kcurv':'k1/r','sr0':'sr,m,cal (senza limite)','sr_cap':'1,3(h − x)/kw','sr_mean':'sr,m,cal','ρp,eff':'ρp,eff','eps_min':'(1 − kt)·σs/Es','eps_calc':'(εsm − εcm) da (9.11)','eps':'εsm − εcm adottata'}

def n2_zero(v):
    """True se n2 è nullo (anche '0,00', spazi o vuoto): φ2 non è usato (rilievo FES-03)."""
    try:return float(str(v).strip().replace(',','.') or 0)==0
    except ValueError:return False

def fmt(v):
    if v is None:return '—'
    if isinstance(v,(int,float)):return f'{v:.2f}'.replace('.',',')
    return str(v)

def calculate(t,raw):
    if t not in MODEL:raise ValueError('Modulo non disponibile')
    p={}
    for f in MODEL[t]['fields']:
        k=f['key'];v=raw.get(k,f['default'])
        inactive=(k=='xg' and raw.get('type',DEFAULT[t]['type'])!='Flessione con N') or (k=='x' and raw.get('type')=='Trazione uniforme') or (k=='fct_eff' and raw.get('tensile','Da fctm')=='Da fctm') or (k=='phi2' and n2_zero(raw.get('n2','0')))
        if inactive:v=f['default']
        if f.get('options'):
            if v not in f['options']:raise ValueError('Selezione non valida: '+f['label'])
        else:
            try:v=float(str(v).strip().replace(',','.'))
            except (ValueError,TypeError):raise ValueError('Numero non valido: '+f['label'])
            if not math.isfinite(v):raise ValueError('Numero non finito: '+f['label'])
            if k not in ['x','xg'] and (v<0 or (v==0 and k not in ['n2','phi2','sigma','c'])):raise ValueError('Valore fuori campo: '+f['label'])
        p[k]=v
    if not 12<=p['fck']<=90:raise ValueError('fck deve essere compreso tra 12 e 90 MPa.')
    if p['d']>=p['h']:raise ValueError('Occorre 0 < d < h.')
    if p['beff']>p['b']:raise ValueError('beff non può superare b.')
    if p['n1']+p['n2']>10000:raise ValueError('Numero di barre fuori campo (massimo 10000).')
    if p['n2']>0 and p['phi2']<=0:raise ValueError('Con n2 > 0 occorre φ2 > 0.')
    if p['c']+max(p['phi1'],p['phi2'] if p['n2'] else 0)/2>p['h']-p['d']+1e-8:raise ValueError('Lo strato non rispetta il ricoprimento: h − d ≥ c + φmax/2.')
    if p['type']=='Trazione uniforme':p['x']=0
    elif p['x']>=p['d']:raise ValueError('La barra della faccia verificata deve essere tesa: x < d.')
    if p['type']=='Flessione semplice' and p['x']<=0:raise ValueError('In flessione semplice assegnare 0 < x < d dall’analisi fessurata.')
    ay=p['h']-p['d'];As1=math.pi*p['n1']*p['phi1']**2/4;As2=math.pi*p['n2']*p['phi2']**2/4;As=As1+As2
    phi=(p['n1']*p['phi1']**2+p['n2']*p['phi2']**2)/(p['n1']*p['phi1']+p['n2']*p['phi2'])
    hc=min(ay+5*phi,10*phi,3.5*ay,p['h']-p['x'],p['h']/2)
    if p['s']>10*phi and p['beff']>min(p['b'],(p['n1']+p['n2'])*10*phi)+1e-8:raise ValueError('Barre isolate: ridurre beff alle sole aree efficaci (figura 9.3, larghezza per barra ≤ 10φeq).')
    # FES-01: con barre ravvicinate (s ≤ 10φeq) l'area efficace copre almeno la fascia occupata dalle barre
    nbar=p['n1']+p['n2'];bmin=min(p['b'],nbar*p['s'])
    if p['s']<=10*phi and p['beff']<bmin-1e-8:raise ValueError(f'beff troppo piccola: con s ≤ 10φeq deve essere almeno min(b; n·s) = {fmt(bmin)} mm (figura 9.3).')
    if p['type']=='Flessione con N' and p['xg']>=p['h']-hc:raise ValueError('xg deve lasciare tesa l’area efficace della faccia analizzata: xg < h − hc,eff.')
    Ac=p['beff']*hc;rho=As/Ac;fcm=p['fck']+8;fctm=.3*p['fck']**(2/3) if p['fck']<=50 else 1.1*p['fck']**(1/3);Ecm=p['kE']*fcm**(1/3);ae=p['Es']/Ecm
    fct=fctm if p['tensile']=='Da fctm' else p['fct_eff'];kt=.6 if p['duration']=='Breve / istantaneo' or p['stage']=='Formazione' else .4
    lower=(1-kt)*p['sigma']/p['Es'];calc=(p['sigma']-kt*fct/rho*(1+ae*rho))/p['Es'];eps=max(calc,lower)
    kb=.9 if p['bond']=='Buona' else 1.2
    kfl=(p['h']-hc)/p['h'] if p['type']=='Flessione semplice' else 1 if p['type']=='Trazione uniforme' else .5*(1+(p['h']-p['xg']-hc)/(p['h']-p['xg']))
    curvature=1 if p['type']=='Trazione uniforme' else (p['h']-p['x'])/(p['d']-p['x'])
    sr0=1.5*p['c']+kfl*kb*phi/(7.2*rho);cap=None if p['type']=='Trazione uniforme' else 1.3*(p['h']-p['x'])/p['kw'];sr=sr0 if cap is None else min(sr0,cap);wk=p['kw']*curvature*sr*eps
    avvisi=[]
    # FES-D2: §9.1(3) prescrive fct,eff = fctm per l'apertura delle fessure; il valore assegnato vale per la fessurazione precoce (§9.2.2)
    if p['tensile']=='Assegnata':avvisi.append(f'fct,eff assegnata = {fmt(p["fct_eff"])} MPa (fctm = {fmt(fctm)} MPa): per l’apertura delle fessure il §9.1(3) prevede fct,eff = fctm; un valore diverso è giustificato solo per la fessurazione precoce, con fctm(t) all’età di fessurazione (§9.2.2), e resta sotto la responsabilità del progettista.')
    if p['s']>10*phi:avvisi.append('Barre isolate (s > 10φeq): beff è assegnata dal progettista come somma delle aree efficaci delle singole barre; il programma ne controlla solo il massimo.')
    v=dict(As1=As1,As2=As2,As=As,phi_eq=phi,ay=ay,hc_eff=hc,Ac_eff=Ac,rho=rho,fcm=fcm,fctm=fctm,Ecm=Ecm,alpha_e=ae,fct_eff=fct,kt=kt,kb=kb,kfl=kfl,kcurv=curvature,eps_min=lower,eps_calc=calc,eps=eps,sr0=sr0,sr_cap=cap,sr_mean=sr,sr_max=sr,wk=wk,eta=wk/p['wlim'])
    derived=[]
    def row(key,name,value,unit,ref,note=''):
        derived.append(dict(key=key,symbol=SIMBOLI.get(key,key),name=name,value=value,unit=unit,ref=ref,note=note))
    for key,name,unit,ref in [('As1','Area armatura ordinaria','mm²','Geometria'),('As2','Area armatura aggiuntiva','mm²','Geometria'),('As','Area totale entro l’area efficace','mm²','9.12'),('phi_eq','Diametro equivalente','mm','9.19'),('ay','Distanza asse barre dalla faccia tesa','mm','Figura 9.3'),('hc_eff','Altezza efficace tesa','mm','Figura 9.3'),('Ac_eff','Area efficace tesa','mm²','Figura 9.3'),('fctm','Resistenza media a trazione','MPa','Tabella 5.1'),('fct_eff','Resistenza efficace all’età di fessurazione','MPa','9.11'),('Ecm','Modulo elastico medio calcestruzzo','MPa','5.1'),('alpha_e','Coefficiente di omogeneizzazione','—','9.11'),('kt','Coefficiente di durata e fase','—','9.11'),('kb','Coefficiente di aderenza','—','9.18'),('kfl','Coefficiente di distribuzione delle deformazioni','—','9.16 / 9.17 / 9.20'),('kcurv','Amplificazione alla superficie per curvatura','—','9.9'),('sr0','Spaziatura media prima del limite','mm','9.15'),('sr_cap','Limite superiore della spaziatura media','mm','9.15'),('sr_mean','Spaziatura media di calcolo','mm','9.15')]:row(key,name,v[key],unit,ref)
    row('ρp,eff','Rapporto efficace di armatura',100*rho,'%','9.12')
    for key,name in [('eps_min','Differenza di deformazione minima'),('eps_calc','Differenza di deformazione da tension stiffening'),('eps','Differenza di deformazione adottata')]:row(key,name,1000*v[key],'‰','9.11')
    checks=[]
    for key,name,value,unit,limit,ok,ref,note in [('wk,cal','Apertura nominale alla superficie',wk,'mm',f'wk,cal ≤ {fmt(p["wlim"])} mm',wk<=p['wlim'],'9.8','Confronto eseguito prima dell’arrotondamento.'),('ηw','Utilizzazione del limite di apertura',wk/p['wlim'],'—','ηw ≤ 1',wk<=p['wlim'],'9.8','Rapporto tra apertura calcolata e limite assegnato.'),('σs','Assenza di snervamento per la combinazione assegnata',p['sigma'],'MPa',f'σs ≤ fyk = {fmt(p["fyk"])} MPa',p['sigma']<=p['fyk'],'Tabella 9.1','Non sostituisce il controllo separato σs ≤ 0,8 fyk nella combinazione caratteristica.')]:checks.append(dict(key=key,name=key+' — '+name,value=value,unit=unit,limit=limit,status='Soddisfatta' if ok else 'Non soddisfatta',ok=ok,ref=ref,note=note))
    ok=all(c['ok'] for c in checks)
    return dict(inputs=p,values=v,derived=derived,checks=checks,ok=ok,failed=sum(not c['ok'] for c in checks),status='VERIFICA DI APERTURA SODDISFATTA' if ok else 'VERIFICA DI APERTURA NON SODDISFATTA',notes=NOTES,formulas=FORMULAS,avvisi=avvisi)
