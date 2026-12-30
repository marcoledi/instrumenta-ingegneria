"""Azioni termiche: NTC 2018 §3.5 ed EN 1991-1-5:2003 §§5–7.

I risultati sono temperature e componenti di azione, non verifiche di resistenza.
Le differenze industriali sono stime limite, prive di modello di parete.
"""
from pathlib import Path
import sys,json,math
BASE=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
PROVINCE=json.loads((BASE/'province.json').read_text(encoding='utf-8'))
DECKS=['Acciaio','Misto acciaio-cls','Cassone in c.a.','Trave/soletta in c.a.']
SURFACES=['Non pavimentato','Impermeabilizzato','50 mm','100 mm','150 mm','Ballast 750 mm']
HEAT=[[.7,.9,.8,.8],[1.6,1.1,1.5,1.5],[1,1,1,1],[.7,1,.7,.7],[.7,1,.5,.5],[.6,.8,.6,.6]]
COOL=[[.9,1,1.1,1.1],[.6,.9,1,1],[1,1,1,1],[1.2,1,1,1],[1.2,1,1,1],[1.4,1.2,1,1]]
ALPHA={'Alluminio':24,'Acciaio':12,'Calcestruzzo strutturale':10,'Calcestruzzo precompresso':10,'Misto acciaio-cls':12,'Calcestruzzo alleggerito':7,'Muratura':'6–10','Legno parallelo fibre':5,'Legno ortogonale fibre':'30–70'}
DEFAULT={'mode':'Ponti','bridge_province':'Pescara','bridge_altitude':246,'bridge_t0':15,'deck':DECKS[0],'surface':'50 mm','member':'Elementi principali','province':'Milano','altitude':100,'t0':15,'orientation':'Sud-Ovest / orizzontale','colour':'Chiara','protected':'No','material':'Calcestruzzo strutturale','tint':20,'process_max':80,'process_min':20,'industrial_type':'Generico','steel_minus3':'No','bearing_increment':20}
# TEM-D1 (esiti 07/12/2026): EN 1991-1-5:2003 fig. 6.1 NOTA 2 (riduzione facoltativa di 3 °C dei massimi del tipo 1,
# travi reticolari e a parete piena in acciaio) e §6.1.3.3(3) NOTA 2 (appoggi e giunti: +20 °C raccomandato, +10 °C se la
# temperatura di posa è specificata). Valori di default = raccomandati EN; annesso nazionale italiano non in archivio.
def fmt(v):
    if v is None:return 'Non applicabile'
    if isinstance(v,int) and not isinstance(v,bool):return str(v)  # TEM-06: interi senza decimali
    if isinstance(v,float):return f'{v:.2f}'.replace('.',',')
    return str(v)
def number(p,key):
    try:v=float(str(p[key]).replace(',','.'))
    except (ValueError,TypeError,KeyError):raise ValueError(f'Valore numerico non valido: {key}')
    if not math.isfinite(v):raise ValueError(f'Valore non finito: {key}')
    return v
def choice(p,key,values):
    if p.get(key) not in values:raise ValueError(f'Selezione non valida: {key}')
    return p[key]
ALT_MAX=4810;ALT_AVVISO=2100
def climate(province,altitude):
    if province not in PROVINCE:raise ValueError('Selezionare una provincia disponibile')
    if altitude<0:raise ValueError('La quota deve essere non negativa')
    # TEM-02: le NTC non fissano un limite di quota; 4810 m è la quota massima del territorio italiano.
    if altitude>ALT_MAX:raise ValueError(f'La quota deve essere al massimo {ALT_MAX} m (quota massima del territorio italiano)')
    z=PROVINCE[province];i=z-1
    tmin=[-15,-8,-8,-2][i]-[4,6,7,9][i]*altitude/1000  # NTC 2018 §3.5.2 [3.5.1], [3.5.3], [3.5.5], [3.5.7]
    tmax=42-[6,2,.3,2][i]*altitude/1000  # NTC 2018 §3.5.2 [3.5.2], [3.5.4], [3.5.6], [3.5.8]
    return z,tmin,tmax
def calculate(p):
    p={'steel_minus3':DEFAULT['steel_minus3'],'bearing_increment':DEFAULT['bearing_increment'],**p}  # progetti precedenti senza i nuovi campi (TEM-D1)
    mode=choice(p,'mode',['Ponti','Edifici','Industriale']);bridge=mode=='Ponti'
    province=p['bridge_province' if bridge else 'province'];a=number(p,'bridge_altitude' if bridge else 'altitude');t0=number(p,'bridge_t0' if bridge else 't0')
    z,tmin,tmax=climate(province,a)
    rows=[]
    def add(key,name,value,unit='°C',status='Calcolato',note='',group='Componenti'):
        rows.append(dict(key=key,name=name,value=value,unit=unit,status='Non applicabile' if value is None else status,note=note,group=group));return value
    add('zona','Zona climatica NTC',z,'—',note='NTC 2018 §3.5.2. Periodo di ritorno 50 anni.',group='Clima e parametri')
    add('Tmin','Temperatura minima aria',tmin,note='NTC 2018 §3.5.2; quota sul livello del mare.',group='Clima e parametri')
    add('Tmax','Temperatura massima aria',tmax,note='NTC 2018 §3.5.2; condizioni climatiche locali particolari da valutare separatamente.',group='Clima e parametri')
    combos=[];notes=[]
    if bridge:
        j=DECKS.index(choice(p,'deck',DECKS));i=SURFACES.index(choice(p,'surface',SURFACES))
        m=choice(p,'member',['Elementi principali','Cavi chiari','Cavi scuri','Non applicabile'])
        alpha=12 if j<2 else 10
        kh,kc=HEAT[i][j],COOL[i][j]
        minus3=choice(p,'steel_minus3',['No','Sì'])=='Sì' and j==0  # fig. 6.1 NOTA 2: solo tipo 1 (acciaio)
        inc=number(p,'bearing_increment')
        if inc<0:raise ValueError('La maggiorazione per appoggi e giunti deve essere non negativa')
        te_max=tmax+[16,4,2,2][j]-(3 if minus3 else 0);te_min=tmin+[-3,4,8,8][j]
        heat=[18,15,10,15][j]*kh;cool=[13,18,5,8][j]*kc
        add('αT','Coefficiente di dilatazione',alpha,'10⁻⁶/°C',note='NTC 2018 tabella 3.5.III.',group='Clima e parametri')  # TEM-04
        for k,n,v,u in [('ωN','Coefficiente componente uniforme',.35,'—'),('ωM','Coefficiente componente differenziale',.75,'—'),('ksur,+','Fattore pavimentazione riscaldamento',kh,'—'),('ksur,−','Fattore pavimentazione raffreddamento',kc,'—')]:add(k,n,v,u,note='EN 1991-1-5:2003 §§6.1.3–6.1.5; tabella 6.2.',group='Clima e parametri')
        add('Te,max','Temperatura efficace massima',te_max,note='EN 1991-1-5:2003 figura 6.1.'+(' Ridotta di 3 °C (NOTA 2, travi reticolari e a parete piena in acciaio).' if minus3 else ''))
        add('Te,min','Temperatura efficace minima',te_min,note='EN 1991-1-5:2003 figura 6.1. Acciaio: Tmin − 3 °C.')
        # TEM-01: componenti assegnate a variabili per tracciarle nel registro formule.
        # TEM-D1: ΔTN,con = T0 − Te,min come nella (6.1), positiva per contrazione; nelle combinazioni entra con segno negativo.
        dtn_exp=te_max-t0;dtn_con=t0-te_min;dtn=te_max-te_min  # EN 1991-1-5 §6.1.3.3 (6.1)-(6.2)
        add('ΔTN,exp','Componente uniforme espansione',dtn_exp,note='Te,max − T0 (6.2): allungamento.')
        add('ΔTN,con','Componente uniforme contrazione',dtn_con,note='T0 − Te,min (6.1): valore della contrazione (accorciamento); nelle combinazioni entra con segno negativo.')
        dtn_exp_bj=dtn_exp+inc;dtn_con_bj=dtn_con+inc  # §6.1.3.3(3) NOTA 2
        ti=f'{inc:g}'.replace('.',',')
        add('ΔTN,exp,app','Espansione per appoggi e giunti',dtn_exp_bj,note=f'ΔTN,exp + {ti} °C, EN 1991-1-5 §6.1.3.3(3) NOTA 2 (raccomandati +20 °C, +10 °C se la temperatura di posa è specificata).')
        add('ΔTN,con,app','Contrazione per appoggi e giunti',dtn_con_bj,note=f'ΔTN,con + {ti} °C, stessa NOTA 2. Solo per il dimensionamento di appoggi e giunti, non per le combinazioni.')
        add('ΔTM,heat','Differenziale riscaldamento',heat,note='Tabella 6.1 × ksur,+; superficie superiore più calda.')
        add('ΔTM,cool','Differenziale raffreddamento in modulo',cool,note='Tabella 6.1 × ksur,−; nelle combinazioni assume segno negativo.')
        dtp={'Elementi principali':15,'Cavi chiari':10,'Cavi scuri':20,'Non applicabile':None}[m]  # TEM-05: non applicabile = nessun valore
        add('ΔTp','Differenza tra elementi o cavi',dtp,note='EN 1991-1-5:2003 §6.1.6. Componente distinta dalle combinazioni uniforme/differenziale.')
        add('ΔTN','Escursione uniforme totale',dtn,note='Te,max − Te,min.')
        for un,uv in [('Espansione',dtn_exp),('Contrazione',-dtn_con)]:
            for gn,gv in [('Riscaldamento',heat),('Raffreddamento',-cool)]:
                case_a=(uv,.75*gv);case_b=(.35*uv,gv)  # EN 1991-1-5 §6.1.5 (6.3)-(6.4), ωM = 0,75 e ωN = 0,35
                combos.extend([(f'{un} / {gn} — A',*case_a),(f'{un} / {gn} — B',*case_b)])
        notes=['Le combinazioni A e B mantengono distinte le componenti uniforme e differenziale: applicare entrambe e ricercare gli effetti più gravosi sulla struttura.','EN 1991-1-5:2003 §6.1.5: A = (ΔTN; 0,75 ΔTM); B = (0,35 ΔTN; ΔTM). Le temperature non vengono sommate in un unico valore.','Il calcolo tratta il profilo lineare equivalente della tabella 6.1. Profili non lineari e discontinuità richiedono valutazioni dedicate. Per appoggi e giunti sono riportati ΔTN,exp,app e ΔTN,con,app (§6.1.3.3(3) NOTA 2); la maggiorazione è un dato di input con default raccomandato EN.']
    else:
        material=choice(p,'material',list(ALPHA));protection=choice(p,'protected',['Sì','No']);ori=choice(p,'orientation',['Nord-Est','Sud-Ovest / orizzontale']);col=choice(p,'colour',['Riflettente','Chiara','Scura'])
        solar=([0,2,4] if ori=='Nord-Est' else [18,30,42])[['Riflettente','Chiara','Scura'].index(col)]
        add('ΔTsol','Incremento solare superficie',solar,note='NTC 2018 §3.5.4, tabella 3.5.I (estate).',group='Clima e parametri')
        add('Ts,max','Temperatura esterna estiva di riferimento',tmax+solar,note='Tmax + incremento solare (NTC 2018 §3.5.4, tabella 3.5.I); non sostituisce la temperatura media strutturale.',group='Clima e parametri')
        add('Ts,min','Temperatura esterna invernale di riferimento',tmin,note='NTC 2018 §3.5.2 (Tmin); in inverno l’incremento solare della tabella 3.5.I (§3.5.4) è 0 °C.',group='Clima e parametri')
        add('αT','Coefficiente di dilatazione',ALPHA[material],'10⁻⁶/°C',note='NTC 2018 tabella 3.5.III. Per muratura e legno ortogonale si conserva l’intervallo.',group='Clima e parametri')
        if mode=='Edifici':
            du=({'Acciaio':(15,25),'Calcestruzzo strutturale':(10,15),'Calcestruzzo precompresso':(10,15)}.get(material) or (None,None))[0 if protection=='Sì' else 1]
            add('ΔTu','Variazione uniforme semplificata in modulo',du,note='NTC 2018 tabella 3.5.II; solo quando l’azione termica non è fondamentale per sicurezza strutturale o funzionale.')
            te_max=None if du is None else t0+du;te_min=None if du is None else t0-du
            notes=['Metodo semplificato NTC 2018 §3.5.5. Se l’azione termica è fondamentale occorre una distribuzione di temperatura giustificata con un modello appropriato.','Per i materiali non presenti nella tabella 3.5.II la componente uniforme è non applicabile: non viene sostituita con zero.','Tint è un dato di contesto informativo. L’incremento solare è mostrato separatamente e non si somma alla variazione uniforme tabellata.']
        else:
            topmax=number(p,'process_max');topmin=number(p,'process_min')
            if topmax<topmin:raise ValueError('La temperatura massima di processo deve essere ≥ alla minima')
            subtype=choice(p,'industrial_type',['Generico','Condotta in calcestruzzo'])
            te_max=max(tmax,topmax);te_min=min(tmin,topmin)
            dproc_p=max(0,topmax-tmin);dproc_m=max(0,tmax-topmin)  # stime limite, nessun modello di parete (EN 1991-1-5 §7)
            add('ΔTproc,+','Differenza limite processo caldo e clima freddo',dproc_p,status='Stima',note='Top,max − Tmin, limitata inferiormente a zero. Nessun modello di trasmissione nella parete.')
            add('ΔTproc,−','Differenza limite clima caldo e processo freddo',dproc_m,status='Stima',note='Tmax − Top,min, limitata inferiormente a zero. Nessun modello di trasmissione nella parete.')
            concrete=material in ['Calcestruzzo strutturale','Calcestruzzo precompresso']
            step=15 if subtype=='Condotta in calcestruzzo' and concrete else None  # EN 1991-1-5 §7.5(4)
            add('ΔTstep','Differenza a gradino tra settori della condotta',step,status='Riferimento',note='EN 1991-1-5:2003 §7.5(4): raccomandazione per condotte in calcestruzzo, tra un quadrante e il resto della circonferenza; non è un gradiente nello spessore.')
            notes=['STIME LIMITE INDUSTRIALI: estremi tra clima e processo, secondo l’impostazione fornita. Non sono temperature medie efficaci ricavate da trasmissione del calore.','EN 1991-1-5:2003 §7: spessori, conducibilità, scambio termico e isolamento possono modificare la distribuzione effettiva. Il modello di parete non è incluso.','L’incremento solare è riportato come dato separato. Il gradino di 15 °C è disponibile soltanto per condotte in calcestruzzo (§7.5), non per ogni opera industriale.']
        state='Stima' if mode=='Industriale' else 'Calcolato'
        add('Te,max','Temperatura massima di riferimento',te_max,status=state)
        add('Te,min','Temperatura minima di riferimento',te_min,status=state)
        add('ΔTN,+','Componente uniforme positiva',None if te_max is None else te_max-t0,status=state)
        add('ΔTN,−','Componente uniforme negativa',None if te_min is None else te_min-t0,status=state)
        add('ΔTN','Escursione uniforme totale',None if te_max is None else te_max-te_min,status=state)
    if a>ALT_AVVISO:notes=notes+[f'Quota del sito {a:.0f} m superiore a quella dei comuni italiani più alti (circa {ALT_AVVISO} m): le espressioni del §3.5.2 non hanno un limite di quota esplicito, confrontare Tmin e Tmax con dati locali.']
    values={r['key']:r['value'] for r in rows}
    return dict(mode=mode,province=province,altitude=a,t0=t0,rows=rows,values=values,combinations=combos,notes=notes)
