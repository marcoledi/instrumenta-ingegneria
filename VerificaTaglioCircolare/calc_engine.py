"""Taglio di sezioni circolari: percorsi normativi e stime di letteratura."""
import math
from campi import MODEL,DEFAULT_INPUTS,PUBLIC,META,CHOICES,parse_number,input_label
from formule import FORMULE

class InputError(ValueError):pass

def normalize(inputs):
    p=dict(DEFAULT_INPUTS);p.update(inputs or {})
    for k,d in DEFAULT_INPUTS.items():
        try:
            if k in CHOICES:
                if p[k] not in CHOICES[k]:raise ValueError()
            else:p[k]=parse_number(p[k])
        except (TypeError,ValueError):raise InputError(input_label(k)+': valore non valido') from None
    def req(ok,message):
        if not ok:raise InputError(message)
    for k in ('fck','gamma_c','fyk','fywk','gamma_s','gamma_v','D','phi_l','phi_w','s','Ls','L','fcm','fylm','fywm','Es','sx'):
        req(p[k]>0,input_label(k)+' deve essere positivo')
    for k in ('VR_ec2_2004','VEd','c','Dlower','ag','eps_x','eps_corda','MR1','MR2','zman','Asx_mcft'):
        req(p[k]>=0,input_label(k)+' deve essere non negativo')
    req(p['n_l'].is_integer() and 3<=p['n_l']<=300,'Numero barre: intero fra 3 e 300')
    req(1<=p['mu'],'La duttilità totale μΔ deve essere almeno 1')
    req(0<p['x']<p['D'],'Asse neutro: 0 < x < D')
    req(p['D']/2>p['c']+p['phi_w']+p['phi_l']/2,'Armature fuori dalla sezione: controllare diametro e copriferro')
    radius=p['D']/2-p['c']-p['phi_w']-p['phi_l']/2
    req(2*radius*math.sin(math.pi/p['n_l'])>=p['phi_l'],'Le barre longitudinali si sovrappongono')
    req(0<p['nu']<=.5,'ν deve essere positivo e non maggiore di 0,5: il modello deformativo non è implementato')
    req(p['cot']>=1,'cot θ deve essere almeno 1')
    req(p['ktc'] in (.85,1),'ktc: scegliere 0,85 oppure 1 secondo §5.1.6')
    d=p['D']-p['c']-p['phi_w']-p['phi_l']/2
    if p['metodo_z']=='Manuale':req(0<p['zman']<=d,'z manuale deve essere positivo e non maggiore di d')
    return {k:p[k] for k in DEFAULT_INPUTS}

def calculate(inputs=None):
    p=normalize(inputs);equilibrium=None;inscribed=None
    if p['metodo_z']=='Equilibrio N-M':
        from convergenza import solve_verified as solve
        try:equilibrium=solve(p)
        except ValueError as exc:raise InputError(str(exc)) from exc
        p['x']=equilibrium['x'];p['zman']=equilibrium['z']
        from convergenza import fit_verified
        try:inscribed=fit_verified(p,equilibrium)
        except ValueError as exc:raise InputError(str(exc)) from exc
    values=dict(MODEL['constants']);visiting=set()
    for internal,public in PUBLIC.items():values[internal]=p[public]
    def get(key):
        if key in values:return values[key]
        if key in visiting:raise InputError('Dipendenza circolare')
        visiting.add(key)
        try:values[key]=FORMULE[key](get)
        except (ValueError,ZeroDivisionError,OverflowError) as exc:raise InputError('Calcolo non ammissibile: '+META[key]['label']) from exc
        finally:visiting.remove(key)
        return values[key]
    if equilibrium:
        values['s0_B38']=equilibrium['z'];values['s0_B41']=equilibrium['A_tension_effective']
    values['s3_B7']=0.  # The archived external strain cannot drive the iterative path.
    for k in META:
        if not k.startswith('ec8_'):get(k)
    preliminary=p['metodo_z']=='Automatico 0,9d'
    def override(k,text):values[k]=text
    if preliminary:
        for k in ('s1_B10','s1_B17'):
            override(k,'STIMA PRELIMINARE FAVOREVOLE' if 'NON SODDISFATTA' not in get(k) else 'STIMA PRELIMINARE SFAVOREVOLE')
    if p['stato']=='Plasticizzate' and p['MR1']+p['MR2']<=0:
        for k in ('s2_B22','s2_B36','s2_B43'):override(k,'NON DISPONIBILE: MOMENTI DI ESTREMITÀ MANCANTI')
    if p['tipo']=='Assente':override('s2_B36','NON DISPONIBILE SENZA ARMATURA TRASVERSALE')
    elif not 1<=p['cot']<=2.5:override('s2_B36','NON SODDISFATTA: COT θ FUORI CAMPO NTC')
    if preliminary and get('s2_B43') in ('VERIFICA SODDISFATTA','VERIFICA NON SODDISFATTA'):override('s2_B43','STIMA PRELIMINARE FAVOREVOLE' if get('s2_B43')=='VERIFICA SODDISFATTA' else 'STIMA PRELIMINARE SFAVOREVOLE')
    if equilibrium:
        override('s1_B10','DA COMPLETARE: RAMO EC2 SENZA ARMATURA')
        if p['tipo']=='Assente':override('s1_B17','DA COMPLETARE: RAMO EC2 SENZA ARMATURA')
    # Update linked summary cells after changes to status labels.
    for k in ('s2_B49',):
        values.pop(k,None);get(k)
    # These columns are not in the numerical B-column model; GUI summary uses direct results.
    summary=[]
    for name,r,a,u,e in [('Nuovo — EC2','s1_B15','s0_B5','s1_B16','s1_B17'),('Nuovo — NTC18','s1_B28','s0_B5','s1_B29','s1_B30'),('Esistente — edificio','s2_B34','s2_B12','s2_B35','s2_B36'),('Esistente — ponte','s2_B41','s2_B12','s2_B42','s2_B43'),('EC8-3:2005','s2_B20','s2_B12','s2_B21','s2_B22'),('Biskinis–Fardis','s3_B16','s0_B5','s3_B17','s3_B18'),('MCFT semplificata','s3_B31','s0_B5','s3_B32','s3_B33'),('Maddaloni–Cosenza–Pecce','s3_B40','s0_B5','s3_B41','s3_B42')]:
        summary.append({'name':name,'resistance':get(r),'action':get(a),'ratio':get(u),'status':get(e)})
    warnings=[]
    if equilibrium and abs(abs(p['MEd'])-p['VEd']*p['Ls']/1000)>max(1,.05*abs(p['MEd'])):warnings.append('MEd e VEd×Ls differiscono: verificare la definizione della luce di taglio rispetto allo schema statico.')
    if preliminary and not equilibrium:warnings.append('z = 0,9d: percorso EC2 e ponte preliminari; usare z da equilibrio sezionale per il calcolo definitivo.')
    if p['tipo']!='Assente' and p['cot']>get('s0_B58'):warnings.append('cot θ supera il limite EC2 della classe e dello sforzo normale assegnati.')
    if p['tipo']!='Assente' and p['cot']>2.5:warnings.append('cot θ supera il limite NTC18 di 2,5.')
    if get('s0_B62')!='OK':warnings.append('Geometria/inclinazione spirale non ammissibile.')
    if p['tipo']=='Assente':warnings.append('Armatura minima e condizioni per ometterla da verificare per la tipologia strutturale.')
    if p['tipo']!='Assente' and get('s0_B49')!='VERIFICA SODDISFATTA':warnings.append('Armatura minima EC2 o inclinazione della spirale non soddisfatte.')
    if p['stato']=='Plasticizzate':warnings.append('Momenti resistenti assegnati esternamente; per ponti limitarli ai valori di snervamento.')
    geometry={'radius_bar':p['D']/2-p['c']-p['phi_w']-p['phi_l']/2,'d':get('s0_B33'),'Dh':get('s0_B34'),'bw':get('s0_B35'),'z':get('s0_B38')}
    from ec8_2005 import calculate_ec8
    ec8p=dict(p);ec8geometry=dict(geometry);ec8error=None;ec8e=None
    if equilibrium:
        # EC8 primary/secondary material divisors must match those used to
        # obtain x and z. Do not reuse a new-construction or primary N-M state
        # for a secondary existing member with different concrete/steel laws.
        ec8p['costruzione']='Esistente'
        if p['classe_el']=='Secondario':ec8p.update(gamma_c=1.,gamma_s=1.)
        try:
            ec8e=equilibrium if p['costruzione']=='Esistente' and p['classe_el']=='Primario' else solve(ec8p)
            ec8p['x']=ec8e['x'];ec8geometry.update(bw=ec8e['bw'],z=ec8e['z'])
        except ValueError as exc:ec8error=str(exc)
    ec8=calculate_ec8(ec8p,ec8geometry,get('s2_B5'),get('s2_B12'))
    ec8.update(x_used=ec8p['x'],bw_used=ec8geometry['bw'],z_used=ec8geometry['z'],nm_slices=ec8e['slices'] if ec8e else 0)
    if ec8error:
        for key in ('VN','VR_cyclic','VR_diagonal','capacity','utilization','x_used','bw_used','z_used'):ec8[key]=math.nan
        ec8['status']='NON VALUTABILE: EQUILIBRIO N-M CON MATERIALI EC8 — '+ec8error

    values.update({'s2_B16':math.nan,'s2_B17':ec8['VR_cyclic'],'s2_B18':ec8['VW'],'s2_B19':ec8['VR_diagonal'],'s2_B20':ec8['capacity'],'s2_B21':ec8['utilization'],'s2_B22':ec8['status']})
    values['s2_B46']=ec8['capacity']
    for key,value in ec8.items():values['ec8_'+key]=value
    for item in summary:
        if item['name']=='EC8-3:2005':item.update(resistance=ec8['capacity'],ratio=ec8['utilization'],status=ec8['status'])
    from mcft_iterativa import calculate as calculate_mcft
    mcft=calculate_mcft(p,geometry,get('s0_B41'))
    mapping={'s3_B7':'eps_x','s3_B22':'sxe','s3_B23':'beta','s3_B24':'theta','s3_B25':'cot','s3_B26':'Asz','s3_B27':'rho_z','s3_B28':'vc','s3_B29':'vs','s3_B30':'v','s3_B31':'capacity','s3_B32':'utilization','s3_B47':'capacity'}
    for key,field in mapping.items():values[key]=mcft.get(field,math.nan)
    values['s3_B33']=mcft['status']
    values['s3_B34']='NON VALUTABILE: ESITO SMCFT DA COMPLETARE' if 'DA COMPLETARE' in str(mcft.get('status','')) else 'VERIFICA SODDISFATTA' if mcft.get('converged') and mcft.get('tolerance_change',math.inf)<=1e-5 else 'NON VALUTABILE: ITERAZIONE NON COMPLETATA'
    for item in summary:
        if item['name']=='MCFT semplificata':item.update(name='SMCFT iterativa',resistance=mcft['capacity'],ratio=mcft['utilization'],status=mcft['status'])
    if inscribed is not None:
        if inscribed.get('available') and p['costruzione']=='Nuovo':
            for key,val in {'s1_B11':inscribed['V_Rd_s']*1000/(inscribed['bw']*inscribed['z']),'s1_B12':inscribed['V_Rd_s'],'s1_B13':inscribed['V_Rd_max']*1000/(inscribed['bw']*inscribed['z']),'s1_B14':inscribed['V_Rd_max'],'s1_B15':inscribed['capacity'],'s1_B16':inscribed['utilization'],'s1_B17':inscribed['status']}.items():values[key]=val
        elif not inscribed.get('available') and p['tipo']!='Assente':
            values.update(s1_B15=math.nan,s1_B16=math.nan,s1_B17=inscribed['status'])
        for item in summary:
            if item['name']=='Nuovo — EC2':item.update(resistance=values['s1_B15'],ratio=values['s1_B16'],status=values['s1_B17'])
        warnings=[w for w in warnings if not w.startswith(('Equilibrio N-M a fibre','Corda tesa:'))]
        warnings.append('Sezione inscritta EC2: '+inscribed['status']+'. Ambito: resistenza locale con armatura trasversale; dettagli ed ancoraggi esclusi.')
    return {'mcft':mcft,'inscribed':inscribed,'equilibrium':equilibrium,'ec8':ec8,'inputs':p,'values':values,'summary':summary,'warnings':warnings,'status':'CALCOLI AGGIORNATI','geometry':geometry}
