"""Relazione Word autonoma: dati, equazioni NTC18 e pressioni con segno."""
from datetime import datetime
from calc_engine import calculate,MODEL,NOTES,fmt,ROUGHNESS

def fv(x):
    """Come fmt, ma senza decimali per i valori interi (TR, quote, numeri di input)."""
    if isinstance(x,(int,float)) and not isinstance(x,bool) and abs(x-round(x))<1e-9:return str(int(round(x)))
    return fmt(x)
from docx_writer import DocxWriter

def create_report(path,t,parameters):
    r=calculate(t,parameters);p=r['inputs'];v=r['values'];d=DocxWriter('Azione del vento','Ing. Marco Febbo')
    d.title('Azione del vento')
    d.paragraph(f"NTC 2018 §3.3. Relazione del {datetime.now():%d/%m/%Y}.",bold=True)
    d.paragraph(f"Alla quota z = {fv(p['z'])} m sul terreno locale, la pressione statica equivalente è p = {fmt(v['p'])} kN/m². La velocità riferita a TR = {fv(p['period'])} anni è vr = {fmt(v['vr'])} m/s. Il segno dell’azione segue quello del coefficiente cp "+('equivalente del ponte (CNR-DT 207 G.11).' if r.get('bridge') else 'assegnato.'))
    d.paragraph('Il documento calcola un’azione da applicare al modello strutturale. Non esprime un esito di resistenza o di sicurezza della costruzione. Categoria di esposizione, coefficienti aerodinamici e dinamici sono assegnati dal progettista.')
    if parameters.get('site_location'):d.paragraph('Localizzazione dichiarata: '+', '.join(str(v) for v in parameters['site_location'].values()))
    d.heading('Dati di ingresso')
    d.table([['Parametro','Valore','Unità']]+[[f['label'],fv(p[f['key']]),f['unit']] for f in MODEL[t]['fields'] if f.get('group')!='Ponte' or p.get('bridge')=='SI' or f['key']=='bridge'],larghezze=[4800,3000,1300],allineamenti=['left','right','center'])
    d.paragraph(f"Zona {v['zone']}: {r['zone_description']}.")
    d.paragraph(f"Classe di rugosità dichiarata {p['roughness']}: {ROUGHNESS[p['roughness']]} La categoria {p['category']} è assegnata separatamente secondo figura 3.3.2.")
    d.heading('Velocità di riferimento')
    d.paragraph('D.M. 17 gennaio 2018, §3.3.1, tabella 3.3.I e formule (3.3.1), (3.3.1.b): fino alla quota a0 il coefficiente ca vale 1; oltre a0 e fino a 1500 m si applica l’incremento seguente.')
    d.equation('c_a = 1 + k_s (a_s / a_0 − 1)')
    d.equation('v_b = v_b,0 c_a')
    d.paragraph('Il §3.3.2 definisce la velocità riferita al periodo TR tramite il coefficiente cr, pari a 1 per TR = 50 anni. Per 5 ≤ TR < 50 anni si applica la (3.3.3) NTC, coincidente con la (3.4c) della CNR-DT 207 R1/2018. Per TR > 50 anni si adotta la (3.4d) della CNR-DT 207 R1/2018 (Circolare C3.3.8: documenti di comprovata validità): è più gravosa della (3.3.3) per TR oltre circa 51,1 anni, mentre fra 50 e 51,1 anni risulta inferiore di meno dello 0,08%. Il termine logaritmico è il logaritmo naturale.')
    d.equation('c_r = 0,75 √(1 − 0,2 ln(−ln(1 − 1/T_R)))')
    d.equation('c_r = 0,65 (1 − 0,138 ln(−ln(1 − 1/T_R)))')
    d.equation('v_r = v_b c_r')
    cr_text=f"{v['cr']:.6f}".replace('.',',')
    d.paragraph(f"Risultati: vb,0 = {fmt(v['vb0'])} m/s; a0 = {fmt(v['a0'])} m; ks = {fmt(v['ks'])}; ca = {fmt(v['ca'])}; vb = {fmt(v['vb'])} m/s. cr = {cr_text}; vr = {fmt(v['vr'])} m/s.")
    d.paragraph('La prima espressione vale per TR < 50 anni, la seconda per TR > 50 anni; per TR = 50 anni cr = 1. La (3.4d) è riportata nella forma ricostruita dal testo della CNR-DT 207, l’unica che restituisce cr(50) ≈ 1: va controllata a vista sul documento originale. Per fasi costruttive non superiori a tre mesi TR deve essere almeno 5 anni; per fasi fra tre mesi e un anno almeno 10 anni. Il programma non stabilisce automaticamente il periodo di progetto.')
    d.heading('Esposizione e pressione del vento')
    d.paragraph('Il §3.3.6 definisce la pressione cinetica qr. Con densità in kg/m³ e velocità in m/s il risultato è in N/m². Per ottenere kN/m² si divide per 1000.')
    d.equation('q_r = 0,5 ρ v_r²')
    d.paragraph('Il §3.3.7 e la tabella 3.3.II definiscono la legge di esposizione fino a 200 m sul suolo. Si usa z* = max(z; zmin), mantenendo ce costante al di sotto di zmin. ct è generalmente pari a 1; condizioni locali di sommità richiedono valutazioni documentate.')
    d.equation('c_e(z) = k_r² c_t ln(z* / z_0) (7 + c_t ln(z* / z_0))')
    d.paragraph(f"Categoria {p['category']}: kr = {fmt(v['kr'])}; z0 = {fmt(v['z0'])} m; zmin = {fmt(v['zmin'])} m. Al punto considerato z* = {fmt(v['z_used'])} m e ce = {fmt(v['ce'])}.")
    d.paragraph('La pressione normale statica equivalente si determina con la (3.3.4). cp è il coefficiente di pressione assegnato per il caso considerato (§3.3.8); cd è il coefficiente dinamico (§3.3.9). Le azioni sulle due facce dell’elemento devono essere combinate nel modo più gravoso secondo §3.3.3. Tale combinazione non viene costruita automaticamente dal software.')
    d.equation('p(z) = q_r c_e(z) c_p c_d / 1000')
    if r.get('bridge'):
        dk=r['bridge']['deck']
        d.paragraph(f"Ponte: cp non è un dato assegnato. Il programma assume la pressione equivalente sulla proiezione verticale dell’impalcato (NTC §5.1.3.7), con cp = cfX · l / htot = {fmt(dk['cfx'])} · {fmt(dk['l'])} / {fmt(dk['htot'])} = {fmt(p['cp'])} (CNR-DT 207 R1/2018 {dk['method']}), in modo che p(z̄) · htot coincida con fX della (3.14a). È una scelta del programma, confermata dal progettista il 07/12/2026; il valore cp = {fmt(p['cp_assegnato'])} dei dati non è usato.")
        d.equation('c_p = c_fX · l / h_tot')
    d.paragraph(f"Coefficiente dinamico: l’applicabilità di cd = 1 si valuta sull’altezza dell’opera (§3.3.9; Circolare C3.3.8), qui {fmt(v['H_opera'])} m"+(' (quota superiore dell’impalcato z + htot).' if r.get('bridge') else ' (altezza dell’opera assegnata).' if p.get('H_opera',0)>0 else ' (altezza non assegnata: si usa la quota z del punto).'))
    d.heading('Risultati nel punto assegnato')
    d.table([['Grandezza','Valore','Unità']]+[[x['name'],fmt(x['value']),x['unit']] for x in r['checks']],larghezze=[6400,1500,1200],allineamenti=['left','right','center'])
    d.heading('Profilo con l’altezza')
    d.paragraph('Tabella sintetica dei profili: include gli estremi, le quote intermedie, zmin e la quota del punto assegnato. L’esportazione CSV contiene tutti i punti con il passo selezionato. I valori sotto zmin sono costanti.')
    from calc_engine import exposure,grid
    zs=grid(0,p['zmax'],p['zmax']/10,[v['zmin'],p['z']])
    rows=[['z [m]','ce(z)','p(z) [kN/m²]']]
    for z in zs:
        ce=exposure(z,p['category'],p['ct']);rows.append([fmt(z),fmt(ce),fmt(v['qr']*ce*p['cp']*p['cd']/1000)])
    d.table(rows,larghezze=[2700,3000,3400],allineamenti=['right','right','right'])
    bridge_section(d,r)
    d.heading('Ipotesi e campo di applicazione')
    for i in [1,2,3,5,6,8]:d.paragraph(r['notes'][i])
    if r.get('bridge'):d.paragraph(r['notes'][7])
    for note in r['notes'][len(NOTES)+2:]:d.paragraph(note)
    d.paragraph('La verifica dei dati di ingresso, dei risultati e della loro applicabilità al caso specifico, nonché il corretto utilizzo del software e le conseguenti scelte progettuali, restano sotto l’esclusiva responsabilità del progettista. L’autore del software declina ogni responsabilità per l’utilizzo dei risultati forniti.')
    d.save(path)

def bridge_section(d,r):
    """Azioni per unità di lunghezza su impalcato ed elemento verticale (CNR-DT 207 R1/2018 G.10–G.11)."""
    b=r.get('bridge');p=r['inputs']
    if not b:return
    k=b['deck']
    d.heading('Azioni sul ponte')
    d.paragraph('NTC 2018 §5.1.3.7: l’azione del vento è riferita alla componente principale, orizzontale e ortogonale all’asse del ponte, agente sulla proiezione verticale delle superfici investite, compresi parapetti e barriere. I carichi transitanti sono una superficie continua alta 3 m dal piano stradale. Coefficienti di forza e di momento da CNR-DT 207 R1/2018 G.11.1 (Circolare C3.3.8), indicazioni preliminari per impalcati a sezione costante dei tipi di Figura G.56 e ponti fino a 200 m.')
    d.paragraph(f"Condizione: {p['traffic']}. Altezza d’ingombro htot = h + max(hv; hb), con h altezza dell’impalcato, hv altezza della sagoma del traffico e hb altezza delle barriere. L’azione si valuta alla quota z̄ = zinf + htot/2.")
    d.equation('h_tot = h + max(h_v ; h_b)')
    d.equation('q_p(z̄) = q_r c_e(z̄)')
    if k['cfy'] is not None:
        d.paragraph('Con d/htot ≥ 2 la dimensione di riferimento è l = d. I coefficienti (G.25a-c) valgono, per 2 ≤ d/htot ≤ 5: cfX = 1,85/(d/htot) − 0,10 e cfY = ±(0,7 + 0,1·d/htot); per d/htot > 5: cfX = 1,35/(d/htot) e cfY = ±1,2; in ogni caso cmZ = ±0,2. Le espressioni sono ricostruite dal testo della CNR-DT 207 e controllate per continuità e con la Figura G.57: vanno verificate a vista sul documento originale.')
    else:
        d.paragraph('Con d/htot < 2 l’impalcato è trattato come sezione rettangolare (G.10.3, formula G.22) con l = htot. cfY e cmZ non sono forniti dal programma e vanno assunti dal progettista con valori cautelativi.')
    d.paragraph('Forze e momento per unità di lunghezza (formule 3.14a-c della CNR-DT 207). Il coefficiente cd è applicato in coerenza con la [3.3.4] NTC; le formule (3.14) della CNR non lo comprendono.')
    d.equation('f_X = q_p(z̄) l c_fX c_d')
    d.equation('f_Y = q_p(z̄) d c_fY c_d')
    d.equation('m_Z = q_p(z̄) d² c_mZ c_d')
    rows=[x for x in b['rows'] if x['note']=='Impalcato']
    d.table([['Grandezza','Valore','Unità','Riferimento']]+[[x['key']+' — '+x['name'],fmt(x['value']),x['unit'],x['ref']] for x in rows],larghezze=[4300,1300,1000,2500],allineamenti=['left','right','center','left'])
    e=b.get('element')
    if e:
        d.paragraph(f"{p['element']}: azione per unità di altezza con il profilo di esposizione, l = b = {fv(p['el_b'])} m. Il coefficiente di forza è {'assegnato (Figura G.53, dipendente dal numero di Reynolds)' if p['element']=='Pila circolare' else 'quello della sezione rettangolare a spigoli vivi, formula (G.22) in funzione di d/b'}. Risultante e momento alla base sono integrati numericamente (Simpson, 200 intervalli) sull’altezza H = {fv(p['el_H'])} m.")
        d.equation('f(z) = q_r c_e(z) b c_f,0 c_d')
        d.equation('F = ∫ f(z) dz ,  M = ∫ f(z) z dz')
        rows=[x for x in b['rows'] if x['note']!='Impalcato']
        d.table([['Grandezza','Valore','Unità','Riferimento']]+[[x['key']+' — '+x['name'],fmt(x['value']),x['unit'],x['ref']] for x in rows],larghezze=[4300,1300,1000,2500],allineamenti=['left','right','center','left'])