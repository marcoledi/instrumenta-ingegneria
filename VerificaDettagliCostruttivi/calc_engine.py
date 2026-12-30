"""Controlli di dettaglio NTC 2018. Calcolo a piena precisione, SI in mm/N/MPa.

Gli indici hanno verso esplicito: non sono tutti coefficienti di utilizzazione.
Le dichiarazioni richieste sono registrate e restano distinte dai calcoli.
"""
from pathlib import Path
import json,sys,math
BASE=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
MODEL=json.loads((BASE/'modello.json').read_text(encoding='utf-8'))
TYPES=list(MODEL)
DEFAULT={t:{f['key']:f['default'] for f in m['fields']} for t,m in MODEL.items()}
def fmt(v):
    if v is None:return '—'
    if isinstance(v,(int,float)):return f'{v:.2f}'.replace('.',',')
    return str(v)
def ratio(a,b):return a/b if b else None
def area(phi):return math.pi*phi**2/4
def parse(t,raw):
    if t not in MODEL:raise ValueError('Tipologia non disponibile')
    p={}
    integer={'n_sup','n_inf','n_lat','n_long','bracci','n_xs','n_xi','n_ys','n_yi','schema_n_trave','schema_n_pilastro'}
    zeros={'c','ned','theta','interasse','vincolate','ecc','prima','n_lat','n_sup','n_inf','distanza','nsd','amax','capacita','ratio_normale','ratio_momento','ratio_taglio','interferro'}
    for f in MODEL[t]['fields']:
        k=f['key'];v=raw.get(k,f['default'])
        inactive=(t=='Pilastri' and k=='phi_lat' and str(raw.get('n_lat',0)).replace(',','.') in ['0','0.0']) or (t=='Nodi' and k in ['l_prov','l_req','interferro'] and raw.get('sovrapp','No')=='No') or (t=='Fondazioni superficiali' and k=='ampl' and raw.get('metodo')!='Amplificazione') or (t=='Pali' and k in ['l_zona','ratio_taglio','ratio_normale','ratio_momento','posizione'] and raw.get('capacita_non_esclusa','No')=='No')
        if inactive:
            if f.get('options'):
                if v not in f['options']:v=f['default']
            else:
                try:
                    inactive_number=float(str(v).replace(',','.'))
                    if not math.isfinite(inactive_number) or inactive_number<=0:v=f['default']
                except (ValueError,TypeError):v=f['default']
        if f.get('options'):
            if v not in f['options']:raise ValueError(f"Selezione non valida: {f['label']}")
        else:
            try:v=float(str(v).replace(',','.'))
            except (ValueError,TypeError):raise ValueError(f"Valore non valido: {f['label']}")
            if not math.isfinite(v) or v<0 or (v==0 and k not in zeros):raise ValueError(f"Valore fuori campo: {f['label']}")
            if k in integer and (v!=int(v) or v>500):raise ValueError(f"Numero intero tra 0 e 500 richiesto: {f['label']}")
            if k in integer:v=int(v)
        p[k]=v
    if t=='Pilastri' and 'ned_slv' not in raw:p['ned_slv']=p['ned']  # progetti precedenti: stesso NEd
    if p.get('fck',35)>90:raise ValueError('fck superiore a 90 MPa: fuori dal campo implementato')
    if t=='Pilastri' and (p['n_sup']<2 or p['n_inf']<2):raise ValueError('Servono almeno due barre superiori e inferiori per la disposizione rettangolare')
    if t=='Pilastri' and p['mu_phi']<1:raise ValueError('La domanda di duttilità μφ deve essere almeno 1')
    if t=='Pali' and p['n_long']<3:raise ValueError('La disposizione circolare richiede almeno tre barre')
    return p
def rect_layout(p):
    """Barre in ordine lungo il perimetro; indici stabili per legature e bi."""
    b,h,c,st=p['b'],p['h'],p['c'],p['phi_st'];pts=[]
    for side,n,phi in [('top',p['n_sup'],p['phi_sup']),('bottom',p['n_inf'],p['phi_inf'])]:
        off=c+st+phi/2
        if 2*off>=min(b,h):raise ValueError('Copriferro e armature non entrano nella sezione')
        for i in range(n):pts.append((off+(b-2*off)*(i/(n-1) if n>1 else .5),h-off if side=='top' else off,phi,side))
    n=p.get('n_lat',0);phi=p.get('phi_lat',p['phi_sup']);off=c+st+phi/2
    for side in ['left','right']:
        for i in range(n):pts.append((off if side=='left' else b-off,off+(h-2*off)*(i+1)/(n+1),phi,side))
    # Clockwise angle order gives the actual gaps between consecutive held bars.
    ordered=sorted(range(len(pts)),key=lambda i:math.atan2(pts[i][1]-h/2,pts[i][0]-b/2))
    gaps=[math.dist(pts[ordered[i]][:2],pts[ordered[(i+1)%len(ordered)]][:2]) for i in range(len(ordered))] if pts else []
    for i,a in enumerate(pts):
        for bb in pts[i+1:]:
            if math.dist(a[:2],bb[:2]) < (a[2]+bb[2])/2-1e-8:raise ValueError('Le barre longitudinali si sovrappongono: rivedere numero, diametri o sezione')
    ties=set()
    # Every intermediate bar is held by a cross-tie anchored to an opposite bar.
    # Corner bars are held by the closed perimeter hoop.
    for i,pt in enumerate(pts):
        side=pt[3]
        if side in ['top','bottom']:
            indices=[j for j,q in enumerate(pts) if q[3]==side]
            if i in (indices[0],indices[-1]):continue
            opposite='bottom' if side=='top' else 'top';targets=[j for j,q in enumerate(pts) if q[3]==opposite]
            if targets:j=min(targets,key=lambda j:abs(pts[j][0]-pt[0]));ties.add(tuple(sorted((i,j))))
        else:
            opposite='right' if side=='left' else 'left';targets=[j for j,q in enumerate(pts) if q[3]==opposite]
            if targets:j=min(targets,key=lambda j:abs(pts[j][1]-pt[1]));ties.add(tuple(sorted((i,j))))
    return pts,sorted(ties),gaps
class Builder:
    def __init__(self,t,p):self.type=t;self.p=p;self.derived=[];self.checks=[];self.notes=[];self.formulas=[];self.geometry={}
    def val(self,key,name,value,unit='—',note=''):
        self.derived.append(dict(key=key,name=name,value=value,unit=unit,note=note));return value
    def check(self,key,name,value,ok,limit,ref,active=True,declaration=False,note=''):
        status=('Non applicabile' if not active else ('Confermato' if declaration and ok else 'Da confermare' if declaration else 'Soddisfatta' if ok else 'Non soddisfatta'))
        self.checks.append(dict(key=key,name=name,value=value if active else None,unit='—',status=status,ok=bool(ok) if active else None,limit=limit,ref=ref,declaration=declaration,note=note))
    def finish(self):
        failed=[r for r in self.checks if r['ok'] is False]
        return dict(type=self.type,inputs=self.p,derived=self.derived,checks=self.checks,notes=self.notes,formulas=self.formulas,geometry=self.geometry,failed=len(failed),ok=not failed,status='VERIFICHE DI DETTAGLIO SODDISFATTE' if not failed else 'VERIFICHE DI DETTAGLIO NON SODDISFATTE')
def beam(p):
    r=Builder('Travi',p);v=r.val;ck=r.check
    b,h,c,st=p['b'],p['h'],p['c'],p['phi_st'];d=h-c-st-p['phi_inf']/2;d_sup=h-c-st-p['phi_sup']/2
    if min(d,d_sup)<=0 or p['bt']>b:raise ValueError('Altezza utile non positiva oppure bt maggiore di b')
    points,ties,gaps=rect_layout(p);r.geometry=dict(points=points,ties=[],b=b,h=h,c=c,st=st)
    fctm=.3*p['fck']**(2/3) if p['fck']<=50 else 2.12*math.log(1+(p['fck']+8)/10)
    ac=b*h;asup=p['n_sup']*area(p['phi_sup']);ainf=p['n_inf']*area(p['phi_inf']);amin=max(.26*fctm/p['fyk']*p['bt']*d,.0013*p['bt']*d);amin_sup=max(.26*fctm/p['fyk']*p['bt']*d_sup,.0013*p['bt']*d_sup);amax=.04*ac
    rho1,rho2=asup/ac,ainf/ac;ast=p['bracci']*area(st)*1000/p['s'];sgen=min(1000/3,.8*d);seismic=p['classe']!='Non dissipativo';local=seismic and p['zona']=='Sì'
    sd=min(d/4,175 if p['classe']=='CD A' else 225,(6 if p['classe']=='CD A' else 8)*min(p['phi_sup'],p['phi_inf']),24*st)
    for k,n,x,u in [('fyd','Resistenza di progetto acciaio',p['fyk']/p['gamma_s'],'MPa'),('fctm','Resistenza media a trazione',fctm,'MPa'),('d','Altezza utile lembo inferiore',d,'mm'),('d,sup','Altezza utile lembo superiore',d_sup,'mm'),('Ac','Area sezione',ac,'mm²'),('As,sup','Armatura superiore',asup,'mm²'),('As,inf','Armatura inferiore',ainf,'mm²'),('As,min','Armatura minima lembo inferiore teso',amin,'mm²'),('As,min,sup','Armatura minima lembo superiore teso',amin_sup,'mm²'),('As,max','Armatura massima per lembo',amax,'mm²'),('ρsup','Rapporto geometrico superiore',rho1*100,'%'),('ρinf','Rapporto geometrico inferiore',rho2*100,'%'),('Ast/m','Armatura trasversale per metro',ast,'mm²/m'),('Ast,min','Armatura trasversale minima',1.5*b,'mm²/m'),('sgen','Passo limite generale',sgen,'mm'),('sdiss','Passo limite dissipativo',sd if local else None,'mm'),('Lcr','Estensione zona dissipativa',(1.5 if p['classe']=='CD A' else 1)*h if seismic else None,'mm')]:v(k,n,x,u)
    for k,name,a,am in [('sup','superiore',asup,amin_sup),('inf','inferiore',ainf,amin)]:
        ck('min_'+k,'Armatura minima '+name,ratio(a,am),a>=am,'As ≥ As,min','§4.1.6.1.1 [4.1.45]');ck('max_'+k,'Armatura massima '+name,ratio(a,amax),a<=amax,'As ≤ 0,04 Ac','§4.1.6.1.1')
    ck('ast','Staffe minime generali',ast/(1.5*b),ast>=1.5*b,'Ast/m ≥ 1,5 b','§4.1.6.1.1');ck('passo','Passo generale staffe',p['s']/sgen,p['s']<=sgen,'s ≤ min(1000/3; 0,8 d)','§4.1.6.1.1')
    ck('b','Larghezza dissipativa',b/200,b>=200,'b ≥ 200 mm','§7.4.6.1.1',seismic);ck('bh','Rapporto larghezza altezza',b/h,b/h>=.25,'b/h ≥ 0,25','§7.4.6.1.1',seismic)
    ck('continue','Barre continue superiori e inferiori',min(p['n_sup'],p['n_inf']),min(p['n_sup'],p['n_inf'])>=2 and min(p['phi_sup'],p['phi_inf'])>=14,'Almeno 2 barre Ø ≥ 14 mm per lembo','§7.4.6.2.1',seismic,note='Si assume che le barre assegnate siano continue per tutta la trave.')
    ck('rho_min','Rapporto minimo dissipativo',min(rho1,rho2)/(1.4/p['fyk']),min(rho1,rho2)>1.4/p['fyk'],'ρ > 1,4/fyk','§7.4.6.2.1 [7.4.26]',seismic)
    maximum=max(ratio(rho1,rho2+3.5/p['fyk']),ratio(rho2,rho1+3.5/p['fyk']));ck('rho_max','Rapporto massimo dissipativo',maximum,maximum<1,'ρ < ρcomp + 3,5/fyk','§7.4.6.2.1 [7.4.26]',seismic)
    rat=min(ratio(asup,ainf) or 0,ratio(ainf,asup) or 0);req=.5 if local else .25;ck('comp','Armatura compressa',rat,rat>=req,f'ρcomp ≥ {req:g} ρ','§7.4.6.2.1',seismic)
    ck('sdiss','Passo staffe in zona dissipativa',p['s']/sd,p['s']<=sd,'s ≤ sdiss','§7.4.6.2.1',local);ck('prima','Posizione prima staffa',p['prima']/50,p['prima']<=50,'Distanza ≤ 50 mm','§7.4.6.2.1',local)
    ck('ganci','Staffe di contenimento e ganci',st,st>=6 and p['gancio']==135 and p['coda']>=10,'Ø ≥ 6 mm; ganci 135°; code ≥ 10 Ø','§7.4.6.2.1',local)
    r.formulas=['fyd = fyk / γs','fctm = 0,3 fck^(2/3), per fck ≤ 50 MPa; altrimenti 2,12 ln(1 + (fck+8)/10)','d = h − c − Øst − Øinf/2; dsup = h − c − Øst − Øsup/2; Ac = b h','As = n π Ø²/4; As,min = max(0,26 fctm/fyk bt d; 0,0013 bt d), con d del lembo considerato','As,max = 0,04 Ac; ρ = As/Ac','Ast/m = nbracci π Øst²/4 × 1000/s; Ast,min = 1,5 b','sgen = min(1000/3; 0,8 d)','sdiss = min(d/4; 175 [A] o 225 [B]; 6 [A] o 8 [B] Ølong,min; 24 Øst)']
    r.notes=['Geometria rettangolare e armature in singolo strato. bt è la larghezza media della zona tesa assegnata; la verifica non modella una sezione a T.','Le prescrizioni dissipative estese a tutta la trave restano attive fuori dalla zona dissipativa; solo i dettagli locali dipendono dal selettore di zona.','Non sono comprese verifiche di resistenza, duttilità sezionale, ancoraggio e regole delle travi a spessore o con pilastri in falso. Le barre indicate sono assunte continue.','Regole non verificate dal programma (§4.1.6.1.1, §7.4.6.2.1): barre compresse trattenute con passo ≤ 15 Ø; almeno il 50 % dell’armatura a taglio costituita da staffe; almeno il 75 % dell’armatura superiore entro l’anima o la fascia di soletta. Scelte cautelative adottate: passo dissipativo con 6/8 Ø minimo fra tutte le barre longitudinali; As,min controllata su entrambi i lembi.']
    return r.finish()
def column(p):
    r=Builder('Pilastri',p);v=r.val;ck=r.check;pts,ties,gaps=rect_layout(p)
    b,h,c,st=p['b'],p['h'],p['c'],p['phi_st'];ac=b*h;asup=p['n_sup']*area(p['phi_sup']);ainf=p['n_inf']*area(p['phi_inf']);alat=2*p['n_lat']*area(p['phi_lat']);total=asup+ainf+alat
    used=[p['phi_sup'],p['phi_inf']]+([p['phi_lat']] if p['n_lat'] else []);pmin=min(used);pmax=max(used);fyd=p['fyk']/p['gamma_s'];fydst=p['fyk_st']/p['gamma_s'];fcd=p['alpha_cc']*p['fck']/p['gamma_c'];amin=max(.1*p['ned']*1000/fyd,.003*ac);amax=.04*ac;rho=total/ac
    if not (0<p['alpha_cc']<=1):raise ValueError('αcc deve essere compreso tra 0 e 1')
    # NTC defines bc as the smaller gross side and b0 as its corresponding core side.
    b0,h0=sorted((b-2*c-st,h-2*c-st))
    if min(b0,h0)<=0:raise ValueError('Nucleo confinato non positivo')
    length=2*(b0+h0)+sum(math.dist(pts[i][:2],pts[j][:2]) for i,j in ties)
    omega=area(st)*length/(p['s']*b0*h0)*fydst/fcd
    sum_bi2=sum(g*g for g in gaps);an=max(0,1-sum_bi2/(6*b0*h0));ass=max(0,1-p['s']/(2*b0))*max(0,1-p['s']/(2*h0));alpha=an*ass;nu=p['ned_slv']*1000/(ac*fcd);eps=fyd/p['es'];bc=min(b,h);core=min(b0,h0);required=30*p['mu_phi']*nu*eps*bc/core-.035
    seismic=p['classe']!='Non dissipativo';local=seismic and p['zona']=='Sì';primary=p['primario']=='Sì';duct=local and (not primary or p['posizione']=='Spiccato');cda=p['classe']=='CD A'
    sgen=min(12*pmin,250);sd=min(min(b,h)/(3 if cda else 2),125 if cda else 175,(6 if cda else 8)*pmin);dst=max(6,.4*pmax*math.sqrt(p['fyk']/p['fyk_st'])) if cda else 6
    realgap=max(gaps);spacing=max(p['interasse'],realgap);held=max(p['vincolate'],realgap);hc=max(b,h);lcr=max(hc,p['altezza']/6,450,p['altezza'] if p['altezza']<3*hc else 0)  # DET-D1: hc = dimensione maggiore della sezione (§7.4.6.1.2; EC8 §5.4.3.2.2(4))
    r.geometry=dict(points=pts,ties=ties,b=b,h=h,c=c,st=st,b0=b0,h0=h0)
    for k,n,x,u in [('Ac','Area sezione',ac,'mm²'),('As','Armatura totale',total,'mm²'),('As,min','Armatura minima',amin,'mm²'),('As,max','Armatura massima',amax,'mm²'),('ρ','Rapporto geometrico totale',rho*100,'%'),('fyd','Resistenza di progetto barre',fyd,'MPa'),('fcd','Resistenza di progetto calcestruzzo',fcd,'MPa'),('fyd,st','Resistenza di progetto staffe',fydst,'MPa'),('Ømin','Diametro minimo barre attive',pmin,'mm'),('Ømax','Diametro massimo barre attive',pmax,'mm'),('i,geo','Distanza massima geometrica barre',realgap,'mm'),('i,ver','Interasse adottato nei controlli',spacing,'mm'),('sgen','Passo limite generale',sgen,'mm'),('sdiss','Passo limite dissipativo',sd if local else None,'mm'),('Øst,req','Diametro staffa richiesto',dst if local else None,'mm'),('Lcr','Lunghezza zona dissipativa',lcr if seismic else None,'mm'),('b0','Larghezza nucleo a linea media',b0,'mm'),('h0','Altezza nucleo a linea media',h0,'mm'),('Lst','Lunghezza efficace staffa e legature',length,'mm'),('Σbi²','Somma quadrati distanze barre vincolate',sum_bi2,'mm²'),('ωwd','Rapporto meccanico confinamento',omega,'—'),('αn','Efficacia nel piano sezione',an,'—'),('αs','Efficacia lungo il pilastro',ass,'—'),('α','Efficacia complessiva',alpha,'—'),('νd','Sforzo normale adimensionalizzato',nu,'—'),('εsy,d','Deformazione di snervamento',eps,'—'),('αωwd','Confinamento efficace disponibile',alpha*omega,'—'),('RHS','Domanda relazione 7.4.29',required,'—')]:v(k,n,x,u)
    # Show the very small steel strain in per mille, retaining dimensionless eps in calculations.
    for row in r.derived:
        if row['key']=='εsy,d':row.update(value=eps*1000,unit='‰')
    v('Ast','Area sezione barra trasversale',area(st),'mm²');v('nleg','Numero di legature per passo',len(ties),'—')
    ck('diam','Diametro longitudinale minimo',pmin/12,pmin>=12,'Ømin ≥ 12 mm','§4.1.6.1.2');ck('interasse','Interasse generale',spacing/300,spacing<=300,'Interasse ≤ 300 mm','§4.1.6.1.2')
    ck('amin','Armatura minima',total/amin,total>=amin,'As ≥ max(0,1 NEd/fyd; 0,003 Ac)','§4.1.6.1.2 [4.1.46]');ck('amax','Armatura massima',total/amax,total<=amax,'As ≤ 0,04 Ac','§4.1.6.1.2')
    ck('stdiam','Diametro staffe generale',st/max(6,pmax/4),st>=max(6,pmax/4),'Øst ≥ max(6; Ømax/4)','§4.1.6.1.2');ck('sgen','Passo generale',p['s']/sgen,p['s']<=sgen,'s ≤ min(12 Ømin; 250)','§4.1.6.1.2')
    ck('dim','Dimensione minima dissipativa',min(b,h)/250,min(b,h)>=250,'min(b; h) ≥ 250 mm','§7.4.6.1.2',seismic)
    th=p['theta'];treatment=p['secondo_ordine'];ok=th<=.1 or (th<=.2 and treatment in ['Amplificazione 1/(1-θ)','Analisi non lineare','Limite geometrico 1/20']) or (th<=.3 and treatment=='Analisi non lineare')
    ck('theta','Coerenza trattamento secondo ordine',th,ok and th<=.3,'θ ≤ 0,30 e trattamento coerente','§7.3.1; §7.4.6.1.2; C7.4.6.1.2',seismic,declaration=True,note='Si controlla la scelta dichiarata, non si esegue l’analisi globale né l’amplificazione delle sollecitazioni. «Limite geometrico 1/20»: per 0,1 < θ ≤ 0,2 la norma ammette in alternativa il limite di 1/20 sulla distanza fra punto di momento nullo ed estremità (§7.4.6.1.2), da documentare.')
    ck('rho','Percentuale dissipativa',rho*100,.01<=rho<=.04,'1% ≤ ρ ≤ 4%','§7.4.6.2.2 [7.4.28]',seismic);ck('idiss','Interasse dissipativo',spacing/250,spacing<=250,'Interasse ≤ 250 mm','§7.4.6.2.2',seismic)
    ck('dst','Diametro contenimento',st/dst,st>=dst,'Øst ≥ diametro richiesto','§7.4.6.2.2',local);ck('sd','Passo contenimento',p['s']/sd,p['s']<=sd,'s ≤ sdiss','§7.4.6.2.2',local)
    ck('vincoli','Distanza barre vincolate',held/(150 if cda else 200),held<=(150 if cda else 200),'Distanza ≤ 150 [A] o 200 [B] mm','§7.4.6.2.2',local)
    ck('omega08','Confinamento minimo pilastri primari',omega/.08,omega>=.08,'ωwd ≥ 0,08','§7.4.6.2.2',local and primary)
    ck('omega12','Confinamento minimo alternativa CD A',omega/.12,omega>=.12,'ωwd ≥ 0,12','§7.4.6.2.2 [7.4.30]',duct and cda)
    ck('duct','Confinamento per duttilità di curvatura',alpha*omega-required,alpha*omega>=required,'α ωwd ≥ 30 μφ νd εsy,d bc/b0 − 0,035','§7.4.6.2.2 [7.4.29]',duct,note='Il valore riportato è il margine disponibile meno richiesto; deve essere ≥ 0. NEd è quello della combinazione sismica SLV; μφ è la domanda allo SLC.')
    ck('giunzioni','Assenza giunzioni non qualificate',1 if p['giunzioni']=='No' else 0,p['giunzioni']=='No','Nessuna saldatura o giunzione meccanica non qualificata','§7.4.6.2',local,declaration=True)
    r.formulas=['Ac = b h; As = Σ n π Ø²/4','As,min = max(0,1 NEd/fyd; 0,003 Ac), NEd di progetto [4.1.46]; As,max = 0,04 Ac','fyd = fyk/γs; fyd,st = fyk,st/γs; fcd = αcc fck/γc','bc = min(b; h); b0 = bc − 2c − Øst; h0 = max(b; h) − 2c − Øst','Lst = 2(b0 + h0) + Σ lunghezze efficaci delle legature','ωwd = (Ast Lst / (s b0 h0)) (fyd,st/fcd) [7.4.30]','αn = 1 − Σ bi²/(6 b0 h0) [7.4.31a]','αs = (1 − s/(2 b0)) (1 − s/(2 h0)) [7.4.31b]; α = αn αs','νd = NEd,SLV/(Ac fcd); εsy,d = fyd/Es','α ωwd ≥ 30 μφ νd εsy,d bc/b0 − 0,035 [7.4.29]','Lcr = max(hc; Lluce/6; 450 mm), Lcr = Lluce se Lluce < 3 hc; hc = max(b; h) dimensione maggiore della sezione [§7.4.6.1.2; EC8 §5.4.3.2.2(4)]']
    r.notes=['Il modello comprende una staffa perimetrale chiusa e le legature disegnate: tutte le barre perimetrali sono direttamente trattenute. Il numero di legature e le distanze bi sono calcolati dalla stessa geometria dello schema. Ganci e code non sono conteggiati nella lunghezza efficace Lst.','Gli interassi dichiarati non possono ridurre le distanze ricavate geometricamente: il controllo usa il maggiore dei due valori. Diametri di barre laterali assenti sono esclusi da minimo e massimo.','La relazione [7.4.29] si applica allo spiccato dei pilastri primari e alle estremità dei secondari, come alternativa alla verifica diretta di duttilità. Il controllo riguarda la zona selezionata, non certifica tutte le sezioni del pilastro.','La domanda μφ iniziale è dimostrativa: assegnarla dall’analisi allo SLC. La forza NEd deve corrispondere alla combinazione sismica SLV. Non sono incluse irregolarità da tamponature, pilastri corti o verifiche globali del secondo ordine.']
    return r.finish()
def joint(p):
    r=Builder('Nodi',p);v=r.val;ck=r.check;seismic=p['classe']!='Non dissipativo';limit=min(2*min(p['s_inf'],p['s_sup']),150) if p['confinato']=='Sì' else min(p['s_inf'],p['s_sup'])
    for k,n,x,u in [('elim','Eccentricità limite',p['b']/4,'mm'),('sbase','Passo più fitto adiacente',min(p['s_inf'],p['s_sup']),'mm'),('smax','Passo massimo nodo',limit if seismic else None,'mm'),('intmax','Interferro massimo sovrapposizione',4*p['phi_long'],'mm')]:v(k,n,x,u)
    ck('ecc','Eccentricità e armatura dedicata',p['ecc']/(p['b']/4),p['ecc']<=p['b']/4 or p['arm_ecc']=='Sì','e ≤ bc/4 oppure armatura specifica documentata','§7.4.6.1.3',seismic,declaration=p['ecc']>p['b']/4)
    ck('passo','Passo staffe nodo',p['s']/limit,p['s']<=limit,'s ≤ smax nodo','§7.4.6.2.3; C7.4.6.2.3',seismic)
    ck('ganci','Staffa e ganci di contenimento',p['phi_st'],p['phi_st']>=6 and p['gancio']==135 and p['coda']>=10,'Ø ≥ 6 mm; 135°; code ≥ 10 Ø','§7.4.6.2',seismic)
    ck('resistenza','Verifica resistente separata',int(p['resistenza']=='Sì'),p['resistenza']=='Sì','Verifica §7.4.4.3.1 documentata','§7.4.4.3.1',seismic,declaration=True,note='La resistenza del nodo non è calcolata da questo programma.')
    ck('sovrapp','Assenza sovrapposizione nel nodo dissipativo',int(p['sovrapp']=='No'),p['sovrapp']=='No','Assenza sovrapposizioni nella zona dissipativa','§4.1.6.1.4; §7.4.6.2',seismic)
    ck('lunghezza','Lunghezza di sovrapposizione',p['l_prov']/p['l_req'],p['l_prov']>=p['l_req'],'lprov ≥ lreq','§4.1.6.1.4',p['sovrapp']=='Sì');ck('interferro','Interferro di sovrapposizione',p['interferro']/(4*p['phi_long']),p['interferro']<=4*p['phi_long'],'Interferro ≤ 4 Ø','§4.1.6.1.4',p['sovrapp']=='Sì')
    ck('ancoraggio','Ancoraggio a 1,25 fyk',int(p['ancoraggio']=='Sì'),p['ancoraggio']=='Sì','Verifica di ancoraggio separata documentata','§7.4.6.2.1',seismic,declaration=True);ck('contenimento','Contenimento barre ancorate',int(p['contenimento']=='Sì'),p['contenimento']=='Sì','Barre entro le staffe del pilastro','§7.4.6.2.1',seismic,declaration=True)
    r.geometry=dict(b=p['b'],h=p['h'],b_trave=p['b_trave'],h_trave=p['h_trave'],ecc=p['ecc'],s=p['s'],tipo=p['tipo_nodo'])
    r.formulas=['elim = bc/4; sbase = min(sinf; ssup)','smax = min(2 sbase; 150 mm) per nodo interamente confinato; smax = sbase negli altri casi','lprov ≥ lreq; interferro ≤ 4 Ølong']
    r.notes=['Il confronto dei passi assume uguali diametro e numero di bracci delle staffe nel nodo e nelle due zone adiacenti. Se le aree trasversali per staffa sono diverse occorre un confronto separato delle quantità di armatura per unità di lunghezza, non compreso in questo modulo.','La classificazione del nodo interamente confinato è assegnata dal progettista secondo §7.4.4.3. Tipo interno/esterno descrive lo schema ma non sostituisce tale classificazione.','Le voci “Confermato” registrano dichiarazioni progettuali: la resistenza del nodo e la capacità di ancoraggio non sono calcolate dal programma. L’esito complessivo riguarda i dettagli e le dichiarazioni selezionate.','Non è verificato il limite del diametro delle barre ancorate o passanti nel nodo, Ø ≤ αbL·hc [7.4.27] (§7.4.6.2.1): va controllato separatamente.']
    return r.finish()
def shallow(p):
    r=Builder('Fondazioni superficiali',p);v=r.val;ck=r.check;plate=p['tipo_fond']=='Platea';beam=p['tipo_fond']=='Trave di fondazione';ac=1000*p['h'] if plate else p['b']*p['h'];rho=.001 if plate else .002 if beam else 0;minimum=rho*ac
    areas={k:p['n_'+k]*area(p['phi_'+k]) for k in ['xs','xi','ys','yi']};permetre={k:a*1000/(p['b'] if k[0]=='x' else p['lunghezza']) for k,a in areas.items()};coeff={'A':.2,'B':.3,'C':.4,'D':.6,'E→C':.4,'E→D':.6}[p['suolo']];demand=coeff*p['nsd']*p['amax']/9.81;required=1.3 if p['classe']=='CD A' else 1.1
    if 2*p['c']+max(p['phi_'+k] for k in areas)>=min(p['b'],p['lunghezza'],p['h']):raise ValueError('Copriferro e armature non compatibili con la fondazione')
    for k,n,x,u in [('Ac','Area sezione di riferimento',ac,'mm²'),('ρmin','Rapporto minimo per faccia e direzione',rho*100,'%'),('As,min','Armatura minima',minimum,'mm²/m' if plate else 'mm²'),('k','Coefficiente collegamento',coeff,'—'),('Ncol','Domanda assiale ± collegamento',demand,'kN'),('ampl,min','Amplificazione minima',required,'—')]:v(k,n,x,u)
    for k,n in [('xs','X superiore'),('xi','X inferiore'),('ys','Y superiore'),('yi','Y inferiore')]:
        # Plates use area per unit width. Foundation beams use the actual section area.
        supplied=permetre[k] if plate else areas[k];v('As'+k,'Armatura '+n,supplied,'mm²/m' if plate else 'mm²')
        ck('arm_'+k,'Armatura '+n,ratio(supplied,minimum),supplied>=minimum,'As ≥ As,min','§7.2.5',plate or (beam and k[0]=='x'))
    ck('metodo','Metodo per le azioni in fondazione',p['ampl']/required if p['metodo']=='Amplificazione' else None,p['metodo']!='Amplificazione' or p['ampl']>=required,'Amplificazione ≥ 1,30 [A] o 1,10 [B]','§7.2.5',declaration=p['metodo']!='Amplificazione',note='Si controlla la scelta del metodo; le azioni globali non sono generate dal software.')
    ck('spost','Gestione degli spostamenti relativi',int(p['reticolo']=='Sì' or p['spostamenti']=='Sì'),p['reticolo']=='Sì' or p['spostamenti']=='Sì','Collegamento adeguato o valutazione esplicita','§7.2.5',declaration=True)
    ck('dist','Distanza elemento assimilato a collegamento',p['distanza']/1000,p['distanza']<=1000,'Distanza ≤ 1000 mm','§7.2.5',p['reticolo']=='Sì')
    ck('cap','Capacità assiale collegamento',ratio(p['capacita'],demand),p['capacita']>=demand,'Capacità ≥ |Ncol|, trazione e compressione','§7.2.5',p['reticolo']=='Sì',note='La capacità disponibile assegnata deve coprire entrambi i segni e gli eventuali fenomeni di instabilità.')
    ck('copr','Copriferro assegnato',p['c'],p['c']>0,'Valore assegnato da documentare per esposizione','§4.1.6.1.3',declaration=True,note='Non è eseguito il dimensionamento del copriferro da durabilità, incendio o tolleranze.')
    r.geometry=dict(p);r.formulas=['Platea: As,min = 0,001 × 1000 × h per ogni faccia e direzione','Trave: As,min = 0,002 b h per ciascuna faccia; As = n π Ø²/4','Platea: As,X/m = nX π ØX²/4 × 1000/b; As,Y/m = nY π ØY²/4 × 1000/L','Ncol = ± k Nsd amax/g; g = 9,81 m/s²; k = 0,2 [A], 0,3 [B], 0,4 [C], 0,6 [D]']
    r.notes=['La relazione prudenziale dei collegamenti è riportata direttamente in NTC 2018 §7.2.5. Per E occorre assegnare l’assimilazione a C o D in funzione delle condizioni stratigrafiche.','Per travi di fondazione si confrontano aree effettive in mm², senza conversione per metro; per platee si usano fasce unitarie. I plinti non hanno qui un minimo percentuale automatico: occorrono verifiche strutturali dedicate.','Il presente modulo non include portanza, cedimenti, flessione, taglio e punzonamento né dimensionamento del reticolo o del copriferro.']
    return r.finish()
def pile(p):
    r=Builder('Pali',p);v=r.val;ck=r.check;D=p['diametro'];ac=area(D);a=p['n_long']*area(p['phi_long']);active=p['capacita_non_esclusa']=='Sì';lreq=(10 if p['posizione']=='Testa' else 5)*D
    radius=D/2-p['c']-p['phi_st']-p['phi_long']/2
    if radius<=0 or 2*radius*math.sin(math.pi/p['n_long'])<p['phi_long']:raise ValueError('Le barre del palo non entrano nella sezione senza sovrapposizione')
    if active and p['l_zona']>p['lunghezza']:raise ValueError('La zona dissipativa adottata supera la lunghezza del palo')
    for k,n,x,u in [('Ac','Area sezione palo',ac,'mm²'),('As','Armatura longitudinale',a,'mm²'),('ρ','Percentuale longitudinale',a/ac*100,'%'),('As,min','Armatura minima generale',.003*ac,'mm²'),('sgen','Passo massimo generale',8*p['phi_long'],'mm'),('Lreq','Lunghezza minima zona dissipativa',lreq if active else None,'mm'),('As,diss','Armatura minima dissipativa',.01*ac if active else None,'mm²'),('sdiss','Passo massimo dissipativo',6*p['phi_long'] if active else None,'mm')]:v(k,n,x,u)
    ck('As','Armatura longitudinale generale',a/(.003*ac),a>=.003*ac,'As ≥ 0,003 Ac','§7.2.5');ck('phi','Diametro trasversale',p['phi_st']/8,p['phi_st']>=8,'Øst ≥ 8 mm','§7.2.5');ck('sgen','Passo generale',p['s']/(8*p['phi_long']),p['s']<=8*p['phi_long'],'s ≤ 8 Ølong','§7.2.5')
    ck('l','Estensione zona dissipativa',p['l_zona']/lreq,p['l_zona']>=lreq,'Lzona ≥ 10D in testa oppure 5D a cavallo del contatto','§7.2.5',active);ck('asd','Armatura dissipativa',a/(.01*ac),a>=.01*ac,'As ≥ 0,01 Ac','§7.2.5',active);ck('sd','Passo dissipativo',p['s']/(6*p['phi_long']),p['s']<=6*p['phi_long'],'s ≤ 6 Ølong','§7.2.5',active)
    ck('taglio','Capacità a taglio dichiarata',p['ratio_taglio']/1.3,p['ratio_taglio']>=1.3,'VRd/VEd ≥ 1,3','§7.2.5',active,note='Il rapporto è assegnato da una verifica resistente separata.');ck('normale','Tensione normale media dichiarata',p['ratio_normale']/.45,p['ratio_normale']<.45,'σm/fcd < 0,45','§7.2.5',active);ck('momento','Momento elastico dichiarato',p['ratio_momento']/1.5,p['ratio_momento']<1.5,'Mel/MRd < 1,5','§7.2.5',active)
    r.geometry=dict(p);r.formulas=['Ac = π D²/4; As = n π Ølong²/4','As,min = 0,003 Ac; sgen = 8 Ølong; Øst ≥ 8 mm','In zona dissipativa: As ≥ 0,01 Ac; s ≤ 6 Ølong','Lreq = 10 D in testa oppure 5 D a cavallo del contatto','VRd/VEd ≥ 1,3; σm/fcd < 0,45; Mel/MRd < 1,5']
    r.notes=['I rapporti resistenti sono dati da analisi separate; il programma ne controlla le soglie, senza calcolare VRd, fcd o MRd del palo.','Lo schema rappresenta staffe circolari singole. Nelle zone dissipative si adottano staffe singole come prescritto dal §7.2.5. Alla posizione “Profondità” l’estensione indicata è complessiva a cavallo del contatto; la profondità del contatto è illustrativa.','Non sono comprese le verifiche geotecniche, di interazione terreno-struttura o la verifica diretta della duttilità del palo.']
    return r.finish()
def calculate(t,raw):
    p=parse(t,raw)
    if t=='Pareti':
        from pareti import calculate_wall
        return calculate_wall(p,Builder)
    return {'Travi':beam,'Pilastri':column,'Nodi':joint,'Fondazioni superficiali':shallow,'Pali':pile}[t](p)
