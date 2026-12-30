"""Calculation model for bonded post-installed anchors, EN 1992-4:2018.

Loads are design magnitudes supplied by the designer, not distributed by this
program. Cone and combined bond use row 1, as requested for the supplied model.
The concrete edge checked is the upper edge cT. A full fastening design also
requires product ETA applicability, other loaded edges and reinforcement detail.
"""
import math
from campi import MODEL,DEFAULT_INPUTS,PUBLIC,META,CHOICES,parse_number,input_label
from formule import FORMULE

class InputError(ValueError):pass

def normalize(inputs):
    data=dict(DEFAULT_INPUTS);data.update(inputs)
    for key,default in DEFAULT_INPUTS.items():
        try:
            if key in CHOICES:
                if data[key] not in CHOICES[key]:raise ValueError('Scelta non ammessa')
            elif isinstance(default,(int,float)):data[key]=parse_number(data[key])
        except (ValueError,TypeError):raise InputError(f'{input_label(key)}: valore non valido') from None
    def require(condition,message):
        if not condition:raise InputError(message)
    for k in ('NEd_max','NEd_g','VEd_max','VEd_g'):
        require(data[k]>=0,f'{input_label(k)} deve essere ≥ 0')
    for k in ('fck','fuk','fyk','cL','cR','cT','cB','h','hef','gamma_inst'):
        require(data[k]>0,f'{input_label(k)} deve essere > 0')
    if data['staffe_ordinarie']=='SI':require(data['passo_staffe_ordinarie']>=1,'Il passo delle staffe ordinarie deve essere almeno 1 mm')
    total=data['h']+(data['h_esistente'] if data['cordolo_esistente']=='SI' else 0)
    if data['cordolo_esistente']=='SI':
        for key in ('h_esistente','fck_esistente','aderenza_esistente'):require(data[key]>0,f'{key} deve essere positivo')
    require(data['hef']<=total,'La profondità efficace non può superare lo spessore totale del supporto')
    require(data['s3_l1_N']<=total and data['s3_l1_V']<=total,'Le lunghezze efficaci non possono superare lo spessore totale del supporto')
    require(data['fyk']<=data['fuk'],'fyk deve essere ≤ fuk')
    require(1<=data['n1']<=15 and data['n1'].is_integer(),'n1 deve essere intero tra 1 e 15')
    require(0<=data['n2']<=15 and data['n2'].is_integer(),'n2 deve essere intero tra 0 e 15')
    require(data['sx']>0 if max(data['n1'],data['n2'])>1 else data['sx']>=0,'Passo sx non ammissibile')
    require(data['sy']>0 if data['n2']>0 else data['sy']>=0,'Passo sy non ammissibile')
    require(0<=data['alphaV']<=90,'L’angolo del taglio deve essere tra 0° e 90°')
    # The supplied workbook example VEd,g=65 exceeds 3*20.7=62.1. Do not silently
    # change it: this consistency is advisory, while the two magnitudes remain
    # independent for their respective failure modes.
    for internal,public in PUBLIC.items():
        if isinstance(DEFAULT_INPUTS[public],(int,float)) and internal not in ('s0_B33','s0_B34','s0_B35'):
            require(data[public]>=0,f'{input_label(public)} deve essere ≥ 0')
    for k in ('s3_nre_N','s3_nre_V'):
        require(0<=data[k]<=30 and data[k].is_integer(),f'{input_label(k)} deve essere intero tra 0 e 30')
    require(0<data['k11']<=1,'k11 deve essere > 0 e ≤ 1')
    require(data['s1_0sus']<=1 and data['s1_sus']<=1 and data['s4_0sus_re']<=1 and data['s4_sus_re']<=1,'I coefficienti del carico sostenuto devono essere tra 0 e 1')
    require(data['s2_k7'] in (0.8,1),'k7 deve essere 0,8 oppure 1')
    require(data['s5_k10'] in (0.5,1),'k10 deve essere 0,5 oppure 1')
    require(1<=data['s2_M']<=2,'αM deve essere tra 1 e 2')
    if data['s2_Taglio_con_braccio_di_leva']=='SI':
        require(data['s2_la___braccio_di_leva']>0 and data['s2_M0Rk_s']>0,'Con braccio di leva occorrono la e M0Rk,s positivi')
    if data['s2_Correzione_grout__7_36']=='SI':
        # EN 1992-4 §7.2.2.3.1(2): fino a tgrout ≤ d/2 vale la (7.35) senza riduzione.
        # §7.2.2.3.1(3) e §6.2.2.3(2): la (7.36) vale per tgrout ≤ min(40 mm; 5d), con almeno due
        # ancoranti nella direzione del taglio, nessun momento né trazione sulla piastra e passo > 10d.
        d=float(data['barra'][1:])
        require(0<data['s2_tgrout']<=min(40.,5*d),'Lo spessore grout deve essere > 0 e ≤ min(40 mm; 5d), EN 1992-4 §6.2.2.3(2)')
        if data['s2_tgrout']>d/2:
            require(data['n2']>0,'Grout oltre d/2, Formula (7.36): servono almeno due ancoranti nella direzione del taglio (n2 > 0), §6.2.2.3(2)')
            require(data['NEd_max']==0 and data['NEd_g']==0 and data['eV']==0,'Grout oltre d/2, Formula (7.36): non ammessi trazione o momento sulla piastra (NEd = 0, eV = 0), §6.2.2.3(2)')
            require(data['sy']>10*d,'Grout oltre d/2, Formula (7.36): il passo nella direzione del taglio deve superare 10d, §6.2.2.3(2)')
            if data['alphaV']>0 and data['n1']>1:
                require(data['sx']>10*d,'Grout oltre d/2 con taglio inclinato: anche sx deve superare 10d, §6.2.2.3(2)')
    require(data['s3_fbd_re']>0 and data['s1_Rk_ucr']>0,'Le resistenze di aderenza devono essere positive')
    if data['s1_Esenzione_2___armatura_e_fessurazione__7_2_1_7_2_b_2']=='SI':
        # ANC-07, EN 1992-4 §7.2.1.7(2)b)2: l'esenzione dallo splitting richiede cono e sfilamento
        # calcolati per calcestruzzo fessurato, quindi kcr,N e τRk,cr della ETA.
        require(data['kcr_N']>0,'Esenzione 2: kcr,N deve essere positivo (EN 1992-4 §7.2.1.4)')
        require(data['tau_Rk_cr']>0,'Esenzione 2 dello splitting: assegnare τRk,cr della ETA (aderenza in calcestruzzo fessurato), EN 1992-4 §7.2.1.7(2)b)2')
    # Domini di validità: fyk,re ≤ 600 MPa (EN 1992-4 §7.2.1.9.1, §7.2.2.6.2); in calcestruzzo non
    # fessurato ψre,V ≤ 1 (§7.2.2.5(13)); ψre,N ≤ 1, Formula (7.5).
    require(data['fyk_re']<=600,'fyk,re deve essere ≤ 600 MPa (EN 1992-4 §7.2.1.9.1, §7.2.2.6.2)')
    require(data['s2_re_V']<=1,'ψre,V deve essere ≤ 1 in calcestruzzo non fessurato (EN 1992-4 §7.2.2.5(13))')
    for k in ('s1_re_N','s4_re_N_re'):
        require(data[k]<=1,f'{input_label(k)} deve essere ≤ 1 (EN 1992-4 Formula (7.5))')
    data['s5_k10']=0.5 # La rappresentazione adottata usa esclusivamente staffe chiuse.
    return {k:data[k] for k in DEFAULT_INPUTS}

def calculate(inputs=None,reference=False):
    # reference=True is exclusively for the numerical regression fixture.
    p=dict(DEFAULT_INPUTS)
    if reference:p.update(MODEL['defaults'])
    p.update(inputs or {})
    if not reference:p=normalize(p)
    values=dict(MODEL['constants'])
    for internal,public in PUBLIC.items():values[internal]=p[public]
    if p['s3_nre_N']==0:
        values['s4_B48']=0;values['s4_B69']=0
    if p['ccr_sp']>0:values['s1_B56']=p['ccr_sp']
    if p['hmin_sp']>0:values['s1_B57']=p['hmin_sp']
    # Homogeneous conservative support explicitly requested for old + new curb.
    existing=p['cordolo_esistente']=='SI'
    hcalc=p['h']+(p['h_esistente'] if existing else 0)
    fckcalc=min(p['fck'],p['fck_esistente']) if existing else p['fck']
    bond=min(p['s3_fbd_re'],p['aderenza_esistente']) if existing else p['s3_fbd_re']
    tau=min(p['s1_Rk_ucr'],p['aderenza_esistente']) if existing else p['s1_Rk_ucr']
    values['s0_B27']=hcalc;values['s0_B9']=fckcalc
    values['s1_B32']=tau;values['s3_B10']=bond
    # ANC-07: con l'Esenzione 2 dello splitting cono (7.2) con kcr,N e sfilamento (7.13) con τRk,cr
    # (EN 1992-4 §7.2.1.7(2)b)2). scr,Np della (7.15) resta con τRk,ucr come prescrive la norma.
    cracked=p['s1_Esenzione_2___armatura_e_fessurazione__7_2_1_7_2_b_2']=='SI'
    values['s1_B32r']=(min(p['tau_Rk_cr'],p['aderenza_esistente']) if existing else p['tau_Rk_cr']) if cracked else tau
    if cracked:values['s1_B13']=p['kcr_N']
    visiting=set()
    def get(key):
        if key in values:return values[key]
        if key in visiting:raise InputError('Dipendenza circolare nel modello')
        if key not in FORMULE:
            # Extend the reference coordinate series beyond its first 15 bars.
            if key.startswith(('s3_R','s3_S')):
                index=int(key[4:])-2;count=int(p['s3_nre_N']);half=math.ceil(count/2)
                if 0<=index<count and half:
                    if key.startswith('s3_R'):return p['cL']+(p['n1']-1)*p['sx']/2+(index%half-(half-1)/2)*p['sx']
                    return p['cB']+(-1 if index<half else 1)*min(p['hef']/2,p['cB']/2,p['cT']/2)
            return float('nan')
        visiting.add(key)
        try:values[key]=FORMULE[key](get)
        except (ValueError,ZeroDivisionError,OverflowError) as exc:
            raise InputError(f"Calcolo non ammissibile: {META.get(key,{}).get('label','geometria armatura')}") from exc
        finally:visiting.remove(key)
        return values[key]
    for key in META:get(key)
    checks=[('Acciaio a trazione','s1_B7','s0_B4','s1_B8','s1_B9'),('Cono di calcestruzzo','s1_B26','s0_B5','s1_B28','s1_B29'),('Sfilamento combinato','s1_B48','s0_B5','s1_B50','s1_B51'),('Splitting','s1_B66','s0_B5','s1_B68','s1_B69'),('Acciaio a taglio','s2_B17','s0_B6','s2_B18','s2_B19'),('Pry out','s2_B26','s0_B7','s2_B28','s2_B29'),('Bordo del calcestruzzo','s2_B48','s0_B7','s2_B50','s2_B51')]
    summary=[{'name':n,'resistance':get(r),'action':get(a),'ratio':get(u),'status':get(e)} for n,r,a,u,e in checks]
    notes=['Ancoranti chimici ad aderenza in calcestruzzo non fessurato.','Cono e sfilamento: prima fila; splitting: geometria di entrambe le file.','Rottura del bordo: bordo superiore cT; gli altri bordi caricati non sono verificati dal modello.','Azioni del singolo e del gruppo assegnate dall’utilizzatore; ripartizione sulla piastra non calcolata.','Armatura a taglio rappresentata con staffe chiuse: k10 = 0,5; nre,V indica i bracci efficaci, due per staffa completa.','τRk,re è l’aderenza caratteristica della resina per le barre supplementari: nelle Formule (7.33) e (7.53) si usa fbd = τRk,re/γMp.']
    if existing:notes.append('Cordolo nuovo ed esistente modellati come un unico supporto omogeneo cautelativo: h totale = h nuovo + h esistente; fck e aderenze adottati come minimi dei valori assegnati. l1,N e l1,V sono lunghezze efficaci misurate dal bordo superiore. Il collegamento all’interfaccia tra i getti non è verificato da questo modello.')
    notes.append('Staffe ordinarie del cordolo rappresentate separatamente e non conteggiate nella resistenza degli ancoraggi. Le staffe supplementari locali a taglio devono racchiudere i gambi degli ancoranti ed essere prossime alla piastra secondo EC2-4 §7.2.2.2(4).')
    warnings=[]
    if cracked:
        warnings.append(f"Esenzione 2 dello splitting: cono con kcr,N = {str(round(p['kcr_N'],2)).replace('.',',')} e sfilamento con τRk,cr = {str(round(values['s1_B32r'],2)).replace('.',',')} MPa (calcestruzzo fessurato). L’armatura deve limitare l’apertura delle fessure a wk ≤ 0,3 mm (EN 1992-4 §7.2.1.7(2)b)2): verifica non eseguita dal programma.")
    if not p['NEd_max']<=p['NEd_g']<=p['n1']*p['NEd_max']:
        warnings.append('Controllare la coerenza di NEd,max e NEd,g con la prima fila caricata.')
    if p['VEd_g']>(p['n1']+p['n2'])*p['VEd_max']+1e-9:
        warnings.append('VEd,g supera la somma ottenibile da n ancoranti con VEd,max: controllare le azioni assegnate.')
    # lf è limitata direttamente in s2_B35 secondo la Formula (7.43).
    if p['s2_Taglio_con_braccio_di_leva']=='SI':
        dnom=float(p['barra'][1:])
        if get('s2_B31')<max(10*p['hef'],60*dnom):
            warnings.append(f"Taglio con braccio di leva: le regole sulla rottura del bordo valgono per c1 > max(10hef; 60d) = {max(10*p['hef'],60*dnom):.0f} mm (EN 1992-4 §7.2.2.5(1)); con c1 = {get('s2_B31'):.0f} mm l’esito del bordo non è coperto dalla norma.")
    if p['n2']>0 and p['n1']!=p['n2']:
        warnings.append('Rottura del bordo calcolata sulla sola fila 2, la più vicina al bordo cT (ancoranti con gioco foro, §6.2.2.2). La verifica della fila 1 con c1 = cT + sy e l’intero taglio non è eseguita dal programma.')
    if p['s2_Correzione_grout__7_36']=='SI' and p['s2_tgrout']>float(p['barra'][1:])/2:
        warnings.append('Formula (7.36) applicata: verificare che il letto di malta copra l’intera piastra su superficie scabra e abbia resistenza ≥ quella del calcestruzzo e ≥ 30 MPa (§6.2.2.3(2)).')
    # The rectangular area formulas apply to overlapping projected bodies.
    # Reject spaced bodies rather than extending a bounding rectangle across gaps.
    if p['n1']>1 and p['sx']>min(get('s1_B16'),get('s1_B38')):
        raise InputError('Interasse sx oltre la distanza critica: il modello rettangolare richiede aree proiettate sovrapposte')
    if p['n2']>0 and (p['sy']>2*get('s1_B56') or max(p['n1'],p['n2'])>1 and p['sx']>2*get('s1_B56')):
        raise InputError('Interassi oltre la distanza critica per splitting: aree non sovrapposte non comprese nel modello')
    if p['armatura_N']!='NO' and get('s0_B15')=='SI' and p['s3_nre_N']>0:
        if p['s3_re_N']>16 or p['s3_l1_N']<4*p['s3_re_N']:
            raise InputError('Armatura supplementare a trazione: φ ≤ 16 mm e l1 ≥ 4φ secondo EC2-4 §7.2.1.2')
        if p['s3_nre_N']>2 and p['sx']>min(get('s4_B46'),get('s4_B67')):
            raise InputError('Le aree proiettate delle barre supplementari non sono sovrapposte: configurazione non compresa nel modello')
    status=get('s5_B25')
    # Capacità insufficiente è un esito negativo, non un input mancante.
    re_status=[get(k) for k in ('s4_B16','s4_B29','s5_B14')]
    if status=='INPUT MANCANTI / NON AMMISSIBILI' and not any('INPUT MANCANTI' in str(x) for x in re_status) and any(x=='NON SODDISFATTA' for x in re_status):
        status='VERIFICA NON SODDISFATTA'
    # Keep the conservative dual interaction criterion of the reference model.
    interaction={'steel':get('s5_B21'),'concrete':get('s5_B22'),'linear':get('s5_B23'),'etaN':get('s5_B18'),'etaV':get('s5_B19')}
    if bool(get('s0_B15')=='SI') != bool(get('s5_B4')=='SI'):
        if p['k11']<=0:raise InputError('k11 deve essere positivo')
        interaction['concrete']=interaction['etaN']**p['k11']+interaction['etaV']**p['k11']
    # EN 1992-4 Tab. 7.3: per i meccanismi diversi dall'acciaio basta la (7.55) OPPURE la (7.56),
    # con ηN ≤ 1 e ηV ≤ 1. Con armatura per una sola azione vale la (7.57), senza alternativa (§7.2.3.2(2)).
    one_reinf=bool(get('s0_B15')=='SI')!=bool(get('s5_B4')=='SI')
    if one_reinf:
        concrete_ok=interaction['concrete']<=1 and interaction['etaN']<=1 and interaction['etaV']<=1
    else:
        concrete_ok=min(interaction['concrete'],interaction['linear'])<=1 and interaction['etaN']<=1 and interaction['etaV']<=1
    interaction['concrete_ok']=concrete_ok
    if status in ('VERIFICA SODDISFATTA','VERIFICA NON SODDISFATTA'):
        # Con braccio di leva la (7.54) non si applica (nota a, Tab. 7.3), ma restano le verifiche
        # individuali dell'acciaio a trazione e a taglio (Tab. 7.1 e 7.2, Formula (7.37)).
        steel_ok=interaction['steel']<=1 and get('s1_B9')!='NON SODDISFATTA' and get('s2_B19')!='NON SODDISFATTA'
        status='VERIFICA SODDISFATTA' if steel_ok and concrete_ok and all(c['status'] not in ('INPUT MANCANTI',) for c in summary) and get('s4_B17')!='NON SODDISFATTA' and get('s4_B30')!='NON SODDISFATTA' and (get('s5_B4')!='SI' or get('s5_B14')=='SODDISFATTA') else 'VERIFICA NON SODDISFATTA'
    values['s5_B25']=status
    n1,n2=int(p['n1']),int(p['n2'])
    lx=p['cL']+p['cR']+(max(n1,n2)-1)*p['sx'];ly=p['cT']+p['cB']+(p['sy'] if n2 else 0)
    anchors=[(p['cL']+i*p['sx'],p['cB']+row*p['sy'],row+1) for row,n in enumerate((n1,n2)) for i in range(n)]
    reN=[(get(f's3_R{i+2}'),get(f's3_S{i+2}')) for i in range(int(get('s3_B5')))]
    reN=[point for point in reN if all(math.isfinite(x) for x in point)]
    if get('s0_B15')=='SI' and any(not(0<=x<=lx and 0<=y<=ly) for x,y in reN):
        raise InputError('La disposizione automatica dell’armatura a trazione esce dal supporto: ridurre barre o interasse')
    return {'inputs':p,'values':values,'summary':summary,'interaction':interaction,'status':status,'notes':notes,'warnings':warnings,'support':{'existing':existing,'h_new':p['h'],'h_existing':p['h_esistente'] if existing else 0.,'h_total':hcalc,'fck':fckcalc,'bond':bond,'tau':tau},'geometry':{'Lx':lx,'Ly':ly,'anchors':anchors,'reN':reN},'get':get}
