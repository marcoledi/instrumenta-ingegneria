"""NTC 2018 §3.3. Azioni statiche equivalenti, senza verifica di resistenza.

Calcolo diretto in m/s, m, kg/m³, N/m²; risultati di pressione anche in kN/m².
"""
from pathlib import Path
import math,json,sys
BASE=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
MODEL=json.loads((BASE/'modello.json').read_text(encoding='utf-8'))
TYPES=list(MODEL);DEFAULT={t:{f['key']:f['default'] for f in m['fields']} for t,m in MODEL.items()}
ZONES={
 1:(25,1000,.40,"Valle d’Aosta, Piemonte, Lombardia, Trentino-Alto Adige, Veneto, Friuli-Venezia Giulia esclusa la provincia di Trieste"),
 2:(25,750,.45,'Emilia-Romagna'),
 3:(27,500,.37,'Toscana, Marche, Umbria, Lazio, Abruzzo, Molise, Puglia, Campania, Basilicata, Calabria esclusa la provincia di Reggio Calabria'),
 4:(28,500,.36,'Sicilia e provincia di Reggio Calabria'),
 5:(28,750,.40,'Sardegna a oriente della retta Capo Teulada–Isola di La Maddalena'),
 6:(28,500,.36,'Sardegna a occidente della retta Capo Teulada–Isola di La Maddalena'),
 7:(28,1000,.54,'Liguria'),8:(30,1500,.50,'Provincia di Trieste'),
 9:(31,500,.32,'Isole, escluse Sicilia e Sardegna, e mare aperto')
}
EXPOSURES={'I':(.17,.01,2),'II':(.19,.05,4),'III':(.20,.10,5),'IV':(.22,.30,8),'V':(.23,.70,12)}
ROUGHNESS={
 'A':'Aree urbane: almeno il 15% della superficie coperto da edifici con altezza media oltre 15 m.',
 'B':'Aree urbane non di classe A, suburbane, industriali e boschive.',
 'C':'Aree con ostacoli diffusi (alberi, case, muri, recinzioni) o non riconducibili alle classi A, B, D.',
 'D':'Mare e fascia costiera entro 2 km; laghi di larghezza almeno 1 km e fascia entro 1 km; aree prive di ostacoli o con rari ostacoli isolati.'
}
FORMULAS=[
 'ca = 1 per as ≤ a0; ca = 1 + ks (as/a0 − 1) per a0 < as ≤ 1500 m [3.3.1.b]',
 'vb = vb,0 ca [3.3.1]',
 'cr = 0,75 √{1 − 0,2 ln[−ln(1 − 1/TR)]} per 5 ≤ TR < 50 [3.3.3] = CNR-DT 207 (3.4c); cr = 1 per TR = 50 [§3.3.2]; cr = 0,65 {1 − 0,138 ln[−ln(1 − 1/TR)]} per TR > 50 [CNR-DT 207 R1/2018 (3.4d)]',
 'vr = vb cr [3.3.2]',
 'qr = 0,5 ρ vr² [N/m²] [3.3.6]',
 'z* = max(z; zmin); ce(z) = kr² ct ln(z*/z0) [7 + ct ln(z*/z0)] [3.3.7]',
 'p(z) = qr ce(z) cp cd / 1000 [kN/m²] [3.3.4]',
 'Ponti (CNR-DT 207 R1/2018 §3.3.4 e G.11): z̄ = zc + htot/2; qp = qr ce(z̄); fX = qp l cfX cd; fY = ± qp d cfY cd; mZ = ± qp d² cmZ cd [3.14]',
 'Ponte attivo: cp = cfX · l / htot (pressione equivalente sulla proiezione verticale, scelta del programma); avviso su cd = 1 riferito all’altezza dell’opera (ponti: z + htot)',
 'Impalcato isolato G.11.1: cfX = 1,85/(d/htot) − 0,10 per 2 ≤ d/htot ≤ 5; cfX = 1,35/(d/htot) per d/htot > 5 (G.25a); cfY = ±(0,7 + 0,1 d/htot) per d/htot ≤ 5, ±1,2 oltre (G.25b); cmZ = ±0,2 (G.25c); l = d',
 'Pile e spalle G.10: f(z) = qr ce(z) l cfX,0 ψλ cd, con ψλ = 1 a favore di sicurezza (G.10.8); sezione rettangolare cfX,0 da (G.22), l = b; sezione circolare cfX,0 assegnato da Figura G.53'
]
NOTES=[
 'D.M. 17 gennaio 2018 (NTC 2018), §3.3, formule (3.3.1), (3.3.1.b), (3.3.2), (3.3.3), (3.3.4), (3.3.6), (3.3.7); tabelle 3.3.I, 3.3.II e 3.3.III; figura 3.3.2.',
 'Campo: pressione statica equivalente normale alla superficie o risultante del caso descritto dal cp assegnato. Il programma non calcola resistenze, azioni tangenti, coefficienti di pressione di facciate/coperture, pressioni interne, coefficienti di forza o risposta aeroelastica.',
 'La categoria di esposizione I–V è assegnata dal progettista in funzione di zona, posizione rispetto alla costa, altitudine e rugosità (figura 3.3.2). La classe A–D è descrittiva e non sostituisce la categoria. In caso di dubbio va scelta la classe più sfavorevole. Per le classi A e B si richiede l’estensione del terreno indicata nella nota della tabella 3.3.III: almeno 1 km e comunque 20 volte l’altezza, nei settori di provenienza ampi almeno 30°. Si assume la classe D se la costruzione sorge nelle aree a) o b) della classe D, oppure se entro un raggio di 1 km vi è un settore ampio 30° con il 90% del terreno del tipo c) (nota della tabella 3.3.III).',
 'Il campo del programma è as ≤ 1500 m e 0 ≤ z ≤ 200 m. Altitudini superiori o condizioni locali di crinale e sommità richiedono valutazioni documentate; oltre 200 m non si estrapola la legge di esposizione del §3.3.7. as è l’altitudine sul livello del mare, z l’altezza sul terreno locale.',
 'TR è un input di progetto, non è dedotto dalla vita nominale. Si ammettono 5–500 anni. Per fasi non superiori a tre mesi NTC18 consente TR ≥ 5 anni, per fasi fra tre mesi e un anno TR ≥ 10 anni. La scelta e l’eventuale riduzione restano al progettista.',
 'Coefficiente di ritorno: per TR = 50 anni cr = 1 come indicato dal §3.3.2 NTC; per 5 ≤ TR < 50 anni si applica la (3.3.3) NTC, identica alla (3.4c) CNR-DT 207 R1/2018; per TR > 50 anni si adotta la (3.4d) della CNR-DT 207 R1/2018 (scelta del progettista): è più gravosa della (3.3.3) per TR oltre circa 51,1 anni, mentre fra 50 e 51,1 anni risulta inferiore di meno dello 0,08%. La (3.4d) è letta come 0,65·{1 − 0,138·ln[−ln(1 − 1/TR)]}, unica forma che dà cr(50) ≈ 1: verificarla a vista sul PDF.',
 'cp e cd sono input. Il segno di p segue quello di cp: positivo per pressione, negativo per depressione secondo il caso aerodinamico adottato. Per i singoli elementi occorre la combinazione più gravosa delle azioni sulle due facce (§3.3.3); non si sommano automaticamente pressioni interne o esterne. cp deve essere scelto in modo coerente e documentato (§3.3.8 e Circolare applicabile). Il valore iniziale cp = 1,4 non ha una fonte normativa specifica: è un valore da giustificare. Con il calcolo del ponte attivo cp non è un input: il programma usa cp = cfX · l / htot (CNR-DT 207 G.11.1, o G.10.3 per d/htot < 2), pressione equivalente sulla proiezione verticale dell’impalcato coerente con fX (3.14a); è una scelta del programma da confermare.',
 'Ponti: NTC 2018 §5.1.3.7 (componente principale orizzontale e ortogonale all’asse del ponte, agente sulla proiezione verticale delle superfici investite compresi parapetti e barriere; carichi transitanti come parete continua alta 3 m dal piano stradale) e Circolare C3.3.8 (documenti di comprovata validità). I coefficienti di forza e momento dell’impalcato sono quelli della CNR-DT 207 R1/2018 G.11.1, indicazioni preliminari per impalcati a sezione costante dei tipi di Figura G.56 e ponti non oltre 200 m; sono esclusi ponti ad arco, sospesi, strallati, coperti, mobili, curvi e impalcati affiancati (G.11.2 non implementato). Le espressioni (G.22) e (G.25a-b) sono ricostruite dal testo estratto del PDF e controllate per continuità e con la Figura G.57: verificarle a vista. Il coefficiente cd è applicato anche alle forze per unità di lunghezza, in coerenza con la [3.3.4] NTC.',
 'ct è normalmente pari a 1; sommità di colline o pendii isolati richiedono documentazione specifica. cd = 1 è ammesso cautelativamente per tipologie ricorrenti, quali edifici regolari non oltre 80 m e capannoni industriali (§3.3.9); non è una regola generale per strutture snelle o flessibili. ρ = 1,25 kg/m³ è il valore convenzionale del §3.3.6.',
 'I valori dei grafici e delle tabelle sono calcolati direttamente, senza ricerche approssimate a quote intere o periodi discreti. Grafici e risultati puntuali mantengono il segno di cp. I passi Δz e ΔTR modificano soltanto le tabelle: non alterano p nel punto di progetto. Gli arrotondamenti sono solo di visualizzazione.'
]

def fmt(v):
    if v is None:return '—'
    if isinstance(v,(int,float)):return f'{v:.2f}'.replace('.',',')
    return str(v)

def return_coefficient(tr):
    if not math.isfinite(tr) or tr<=1:raise ValueError('TR deve essere maggiore di 1 anno.')
    if tr==50:return 1.0  # NTC 2018 §3.3.2: per TR = 50 anni cr = 1 (rilievo VEN-02)
    lnl=math.log(-math.log1p(-1/tr))
    if tr>50:return .65*(1-.138*lnl)  # CNR-DT 207 R1/2018 §3.2.2 (3.4d), scelta del progettista (VEN-D1)
    return .75*math.sqrt(1-.2*lnl)  # NTC 2018 (3.3.3) = CNR-DT 207 (3.4c)

def exposure(z,category,ct=1):
    kr,z0,zmin=EXPOSURES[category];log=math.log(max(z,zmin)/z0)
    return kr*kr*ct*log*(7+ct*log)

def rect_cf(ratio):
    """CNR-DT 207 R1/2018 G.10.3 (G.22): cfX,0 di sezioni rettangolari a spigoli vivi, d/b da 0,1 a 50.
    Coefficienti e segni ricostruiti dal testo estratto e verificati per continuità ai limiti degli intervalli."""
    if not .1<=ratio<=50:raise ValueError('Rapporto d/b fuori dal campo 0,1–50 della (G.22).')
    lg=math.log10(ratio)
    if ratio<=.2:return 2.0
    if ratio<=.7:return .73*lg+2.51
    if ratio<=5:return -1.64*lg+2.15
    if ratio<=10:return -.33*lg+1.23
    return .9

def deck_coefficients(ratio):
    """CNR-DT 207 R1/2018 G.11.1 (G.25a-c), impalcato isolato, d/htot ≥ 2."""
    cfx=1.85/ratio-.10 if ratio<=5 else 1.35/ratio
    cfy=.7+.1*ratio if ratio<=5 else 1.2
    return cfx,cfy,.2

TRAFFIC={'Stradale con traffico (sagoma 3 m)':3.0,'Ferroviario con traffico (sagoma 4 m)':4.0,'Senza traffico':0.0}

def bridge_actions(p,qr):
    """Azioni per unità di lunghezza su impalcato e su pila o spalla (CNR-DT 207 R1/2018 §3.3.4, G.10, G.11)."""
    if p.get('bridge','NO')!='SI':return None
    out=dict(rows=[],notes=[],deck={},element={})
    hv=TRAFFIC[p['traffic']]
    # NTC §5.1.3.7 e G.11: con traffico la sagoma dei veicoli (3 m stradale, 4 m ferroviario) sostituisce gli arredi più bassi
    htot=p['deck_h']+max(hv,p['barrier_h']);ratio=p['deck_d']/htot;zref=p['deck_z']+htot/2
    if zref>200:raise ValueError('Ponte: quota di riferimento z̄ = zc + htot/2 oltre 200 m.')
    ce=exposure(zref,p['category'],p['ct']);qp=qr*ce
    if ratio>=2:
        cfx,cfy,cmz=deck_coefficients(ratio);l=p['deck_d'];method='G.11.1 (G.25a-c), l = d'
    else:
        cfx=rect_cf(ratio);cfy=cmz=None;l=htot;method='G.10.3 (G.22) con d/b = d/htot < 2, l = htot'
        out['notes'].append('d/htot < 2: per l’impalcato si usa la sezione rettangolare G.10.3; cfY e cmZ vanno assunti con valori cautelativi dal progettista (non calcolati).')
    fx=qp*l*cfx*p['cd']/1000;fy=None if cfy is None else qp*p['deck_d']*cfy*p['cd']/1000;mz=None if cmz is None else qp*p['deck_d']**2*cmz*p['cd']/1000
    out['deck']=dict(htot=htot,ratio=ratio,zref=zref,ce=ce,qp=qp,cfx=cfx,cfy=cfy,cmz=cmz,l=l,fx=fx,fy=fy,mz=mz,method=method)
    R=out['rows'].append
    for sym,name,val,unit,ref in [('htot','Altezza totale d’ingombro dell’impalcato',htot,'m','G.11.1; NTC §5.1.3.7'),('d/htot','Rapporto larghezza/altezza',ratio,'—','G.11.1'),('z̄','Altezza di riferimento zinf + htot/2',zref,'m','G.11.1'),('ce(z̄)','Coefficiente di esposizione',ce,'—','NTC [3.3.7]'),('qp(z̄)','Pressione cinetica di picco',qp/1000,'kN/m²','CNR §3.2.7; NTC [3.3.4]'),('cfX','Coefficiente di forza orizzontale',cfx,'—',method),('cfY','Coefficiente di forza verticale (±)',cfy,'—','G.25b'),('cmZ','Coefficiente di momento torcente (±)',cmz,'—','G.25c'),('l','Dimensione di riferimento',l,'m',method),('fX','Forza orizzontale per metro di impalcato',fx,'kN/m','(3.14a)'),('fY','Forza verticale per metro (±, verso più gravoso)',fy,'kN/m','(3.14b)'),('mZ','Momento torcente per metro (±)',mz,'kNm/m','(3.14c)')]:
        R(dict(key=sym,name=name,value=val,unit=unit,ref=ref,note='Impalcato'))
    if p['span_L']>200:out['notes'].append('Lunghezza del ponte oltre 200 m: G.11 non è applicabile, servono valutazioni specifiche.')
    if hv>0:out['notes'].append('Vento con traffico: l’azione va combinata con i coefficienti parziali e di combinazione che tengono conto della presenza simultanea del traffico (NTC §5.1.3.7 e §5.1.3.12; CNR G.11).')
    el=p['element']
    if el!='Nessuno':
        try:
            if el=='Pila circolare':cf0=p['cf_circ'];lref=p['el_b'];m2='Figura G.53 (assegnato), l = diametro b'
            else:cf0=rect_cf(p['el_d']/p['el_b']);lref=p['el_b'];m2='G.10.3 (G.22), l = b'
            n=200;H=p['el_H'];hs=H/n
            fz=lambda z:qr*exposure(z,p['category'],p['ct'])*lref*cf0*p['cd']/1000
            w=[1 if i in (0,n) else 4 if i%2 else 2 for i in range(n+1)]
            F=hs/3*sum(wi*fz(i*hs) for i,wi in enumerate(w));M=hs/3*sum(wi*fz(i*hs)*i*hs for i,wi in enumerate(w))
            out['element']=dict(cf0=cf0,l=lref,f_top=fz(H),f_base=fz(0),F=F,M=M,method=m2)
            for sym,name,val,unit,ref in [('cfX,0','Coefficiente di forza dell’elemento',cf0,'—',m2),('f(0)','Forza per metro alla base',fz(0),'kN/m','(3.14a)'),('f(H)','Forza per metro in sommità',fz(H),'kN/m','(3.14a)'),('F','Risultante orizzontale sull’altezza H',F,'kN','∫ f(z) dz'),('M','Momento alla base',M,'kNm','∫ f(z) z dz')]:
                R(dict(key=sym,name=name,value=val,unit=unit,ref=ref,note=el))
            out['notes'].append(el+': ψλ = 1 (snellezza trascurata a favore di sicurezza, G.10.8); l’azione dell’impalcato trasmessa alla pila va sommata separatamente.')
        except ValueError as e:out['notes'].append(el+': '+str(e))
    return out

def grid(start,end,step,extras=()):
    # Integer indexing avoids cumulative floating-point drift.
    points=[start+i*step for i in range(math.floor((end-start)/step+1e-10)+1)]
    points.extend([end]+[v for v in extras if start<=v<=end])
    return sorted(set(round(v,10) for v in points))

def calculate(t,raw):
    if t not in MODEL:raise ValueError('Modulo non disponibile')
    p={}
    for f in MODEL[t]['fields']:
        k=f['key'];v=raw.get(k,'NO' if k=='bridge' else f['default'])  # progetti precedenti senza campi ponte: calcolo ponte disattivato
        if f.get('options'):
            if v not in f['options']:raise ValueError('Selezione non valida: '+f['label'])
        else:
            try:v=float(str(v).strip().replace(',','.'))
            except (ValueError,TypeError):raise ValueError('Numero non valido: '+f['label'])
            if not math.isfinite(v):raise ValueError('Numero non finito: '+f['label'])
        p[k]=v
    limits={'altitude':(0,1500),'period':(5,500),'z':(0,200),'ct':(.01,10),'rho':(.01,10),'cp':(-100,100),'cd':(.01,10),'H_opera':(0,1000),'zmax':(1,200),'dz':(.1,200),'dT':(1,495)}
    for k,(lo,hi) in limits.items():
        if not lo<=p[k]<=hi:raise ValueError(f'{next(f["label"] for f in MODEL[t]["fields"] if f["key"]==k)}: richiesto {lo:g} ≤ valore ≤ {hi:g}.')
    if p['zmax']<p['z']:raise ValueError('zmax dei grafici deve essere almeno pari alla quota z.')
    if p.get('bridge')=='SI':
        for k,(lo,hi) in {'deck_d':(.5,100),'deck_h':(.1,20),'barrier_h':(0,10),'deck_z':(0,200),'span_L':(1,5000),'el_b':(.1,50),'el_d':(.1,50),'el_H':(.1,200),'cf_circ':(.1,3)}.items():
            if not lo<=p[k]<=hi:raise ValueError(f'{next(f["label"] for f in MODEL[t]["fields"] if f["key"]==k)}: richiesto {lo:g} ≤ valore ≤ {hi:g}.')
    zone=int(p['zone'].split(' ')[0]);vb0,a0,ks,description=ZONES[zone];kr,z0,zmin=EXPOSURES[p['category']]
    ca=1 if p['altitude']<=a0 else 1+ks*(p['altitude']/a0-1)
    vb=vb0*ca;cr=return_coefficient(p['period']);vr=vb*cr;qr=.5*p['rho']*vr**2;ce=exposure(p['z'],p['category'],p['ct'])
    bridge=bridge_actions(p,qr)
    p['cp_assegnato']=p['cp'];p['cp_fonte']='Assegnato'
    if bridge:
        # VEN-01 (esiti 07/12/2026, «solo cp per i ponti»): con il ponte attivo cp non è un input ma deriva da G.11.1/G.10.3.
        # Scelta del programma: pressione equivalente sulla proiezione verticale htot (NTC §5.1.3.7), cp = cfX · l / htot,
        # così che p(z̄) · htot = fX per metro (CNR-DT 207 (3.14a)).
        dk=bridge['deck'];p['cp']=dk['cfx']*dk['l']/dk['htot'];p['cp_fonte']='CNR-DT 207 '+dk['method'].split(',')[0]+': cfX · l / htot'
    pressure=qr*ce*p['cp']*p['cd']/1000
    v=dict(zone=zone,vb0=vb0,a0=a0,ks=ks,ca=ca,vb=vb,cr=cr,vr=vr,qr=qr,kr=kr,z0=z0,zmin=zmin,z_used=max(p['z'],zmin),ce=ce,p=pressure,qe=qr*ce/1000,p_abs=abs(pressure))
    derived=[];checks=[]
    def row(dest,key,name,value,unit,ref,note):dest.append(dict(key=key,name=name,value=value,unit=unit,ref=ref,note=note))
    for key,symbol,name,unit,ref,note in [
      ('zone','Zona','Zona geografica del vento','—','Tabella 3.3.I',description),
      ('vb0','vb,0','Velocità base al livello del mare','m/s','Tabella 3.3.I','Parametro della zona geografica.'),
      ('a0','a0','Altitudine di soglia della zona','m','Tabella 3.3.I','Fino a questa quota ca vale 1.'),
      ('ks','ks','Coefficiente di incremento con l’altitudine','—','Tabella 3.3.I','Parametro della zona geografica.'),
      ('ca','ca','Coefficiente di altitudine','—','3.3.1.b','Corregge vb,0 per l’altitudine as del sito.'),
      ('vb','vb','Velocità base di riferimento','m/s','3.3.1','Velocità a periodo nominale di 50 anni, prima di applicare cr.'),
      ('cr','cr','Coefficiente di ritorno','—','3.3.3','Formula diretta, senza arrotondamento preventivo.'),
      ('vr','vr','Velocità riferita al periodo assegnato','m/s','3.3.2','Prodotto vb × cr.'),
      ('kr','kr','Parametro di esposizione','—','Tabella 3.3.II','Associato alla categoria di esposizione assegnata.'),
      ('z0','z0','Lunghezza di rugosità','m','Tabella 3.3.II','Associata alla categoria di esposizione, non direttamente alla classe A–D.'),
      ('zmin','zmin','Altezza minima della legge di esposizione','m','Tabella 3.3.II','Sotto questa quota ce resta costante.'),
      ('z_used','z*','Quota utilizzata nella legge logaritmica','m','3.3.7','Massimo fra quota z del punto e zmin.'),
      ('ce','ce(z)','Coefficiente di esposizione al punto','—','3.3.7','Calcolato direttamente alla quota assegnata, anche se frazionaria.')]:
        row(derived,symbol,name,v[key],unit,ref,note)
    for symbol,name,val,unit,ref,note in [
      ('qr','Pressione cinetica di riferimento',qr,'N/m²','3.3.6','0,5 ρ vr², prima di esposizione e coefficienti aerodinamici.'),
      ('qe(z)','Pressione cinetica esposta',v['qe'],'kN/m²','3.3.4 / 3.3.7','qr ce / 1000: non include cp o cd.'),
      ('ce(z)','Coefficiente di esposizione',ce,'—','3.3.7','Valore nel punto z del sito.'),
      (('cp','Coefficiente di pressione equivalente del ponte',p['cp'],'—','G.11.1; NTC §5.1.3.7','cp = cfX · l / htot: pressione sulla proiezione verticale dell’impalcato, coerente con fX (3.14a). Scelta del programma; il cp assegnato nei dati non è usato.') if bridge else
       ('cp','Coefficiente di pressione assegnato',p['cp'],'—','3.3.8','Valore da giustificare: il programma non determina cp dalla geometria. '+('Il segno negativo rappresenta una depressione.' if p['cp']<0 else 'Il segno è positivo per pressione.'))),
      ('cd','Coefficiente dinamico assegnato',p['cd'],'—','3.3.9','Verificarne l’applicabilità alla tipologia della costruzione.'),
      ('p(z)','Pressione del vento al punto',pressure,'kN/m²','3.3.4','Valore con segno: qr ce cp cd / 1000. È un’azione, non un esito di resistenza.'),
      ('|p(z)|','Modulo della pressione al punto',abs(pressure),'kN/m²','3.3.4','Il modulo non sostituisce il segno dell’azione da applicare al modello.')]:
        row(checks,symbol,symbol+' — '+name,val,unit,ref,note)
    profiles=[(z,exposure(z,p['category'],p['ct']),qr*exposure(z,p['category'],p['ct'])*p['cp']*p['cd']/1000) for z in grid(0,p['zmax'],p['dz'],[zmin,p['z']])]
    returns=[(tr,return_coefficient(tr),vb*return_coefficient(tr)) for tr in grid(5,500,p['dT'],[50,p['period']])]
    notes=NOTES+[f"Zona {zone}: {description}.",f"Rugosità dichiarata {p['roughness']}: {ROUGHNESS[p['roughness']]}"]
    if p['rho']!=1.25:notes+=['La densità assegnata differisce dal valore convenzionale NTC18: documentare la diversa ipotesi.']
    # VEN-01: l'avviso su cd = 1 riguarda l'altezza dell'opera (§3.3.9, C3.3.8), non la quota z del punto.
    if bridge:H=bridge['deck']['zref']+bridge['deck']['htot']/2;Hsrc='quota superiore dell’impalcato z + htot'
    elif p['H_opera']>0:H=p['H_opera'];Hsrc='altezza dell’opera assegnata'
    else:H=p['z'];Hsrc='quota z del punto (altezza dell’opera non assegnata)'
    v['H_opera']=H
    if H>80 and p['cd']==1:notes+=[f'Altezza dell’opera {fmt(H)} m ({Hsrc}) oltre 80 m: cd = 1 non è giustificato dalla sola regola delle costruzioni regolari fino a 80 m (§3.3.9); documentare l’assunzione per il caso analizzato.']
    if bridge:notes+=bridge['notes']
    return dict(inputs=p,values=v,zone_description=description,derived=derived,checks=checks,profiles=profiles,returns=returns,bridge=bridge,ok=True,failed=0,status='AZIONE DEL VENTO CALCOLATA',notes=notes,formulas=FORMULAS)
