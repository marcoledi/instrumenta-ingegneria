"""Relazione autonoma Word con formule native modificabili."""
from datetime import datetime
from calc_engine import calculate,MODEL,REF,fmt,SIMBOLI,n2_zero
from docx_writer import DocxWriter

def create_report(path,t,parameters):
    r=calculate(t,parameters);p=r['inputs'];v=r['values']
    d=DocxWriter('Verifica di apertura delle fessure','Ing. Marco Febbo')
    d.title('Verifica di apertura delle fessure')
    d.paragraph(f"{REF}. Relazione del {datetime.now():%d/%m/%Y}. {r['status']}.",bold=True)
    d.paragraph(f"Per la sezione e la combinazione assegnate l’apertura nominale alla superficie è {fmt(v['wk'])} mm, a fronte del limite {fmt(p['wlim'])} mm. Utilizzazione {fmt(v['eta'])}. σs e x sono dati dell’analisi esterna, non risultati di un equilibrio N–M eseguito dal programma.")
    d.paragraph('Il controllo riguarda una faccia di una sezione rettangolare in calcestruzzo ordinario con armatura passiva nervata in un solo strato. Non comprende tutte le verifiche SLE o di armatura minima. La scelta della combinazione e del limite di apertura compete al progettista.')
    d.heading('Dati di ingresso')
    inactive={'xg'} if p['type']!='Flessione con N' else set()
    if p['type']=='Trazione uniforme':inactive.add('x')
    if p['tensile']=='Da fctm':inactive.add('fct_eff')
    if n2_zero(p['n2']):inactive.add('phi2')
    d.table([['Parametro','Valore','Unità']]+[[f['label'],fmt(p[f['key']]),f['unit']] for f in MODEL[t]['fields'] if f['key'] not in inactive],larghezze=[5200,2500,1400],allineamenti=['left','right','center'])
    d.heading('Metodo di calcolo')
    d.paragraph('Riferimenti: §5.1.3 (tabella 5.1) e §5.1.4 (formula 5.1) per i materiali; §9.2.3 e figura 9.3 per area efficace, deformazioni, spaziatura e apertura. Il calcolo usa mm e MPa. La faccia esaminata è quella prossima alle barre di cui si assegna σs; entrambe le famiglie di diametri appartengono allo stesso strato e all’area efficace assegnata.')
    d.equation('f_cm = f_ck + 8 MPa')
    d.paragraph('Tabella 5.1: fctm = 0,3 fck^(2/3) per fck ≤ 50 MPa; fctm = 1,1 fck^(1/3) oltre 50 MPa. Formula (5.1): Ecm = kE fcm^(1/3). Le relazioni empiriche assumono tensioni espresse numericamente in MPa.')
    for eq in ['A_s = π (n_1 φ_1² + n_2 φ_2²) / 4','φ_eq = (n_1 φ_1² + n_2 φ_2²) / (n_1 φ_1 + n_2 φ_2)','a_y = h − d','h_c,eff = min(a_y + 5φ_eq; 10φ_eq; 3,5a_y; h − x; h/2)','A_c,eff = b_eff h_c,eff','ρ_p,eff = A_s / A_c,eff','α_e = E_s / E_cm']:
        d.equation(eq)
    d.paragraph('L’altezza efficace è definita dalla figura 9.3 per uno strato. Per la trazione uniforme il termine h − x non è limitante. La larghezza beff è la somma delle larghezze efficaci associate alle barre, assegnata dal progettista secondo la stessa figura; gli intervalli fra aree di barre isolate sono esclusi.')
    d.paragraph(f"Formula (9.11): kt = {fmt(v['kt'])}. Si sottrae a σs il contributo kt fct,eff (1 + αe ρp,eff)/ρp,eff, poi si divide per Es. La differenza di deformazione adottata non scende sotto (1 − kt) σs/Es (il testo estratto dal PDF riporta kf, non definito in §9.2.3: vedi le ipotesi).")
    d.equation('Δε = max((σ_s − k_t f_ct,eff (1 + α_e ρ_p,eff) / ρ_p,eff) / E_s; (1 − k_t) σ_s / E_s)')
    d.paragraph(f"Formule (9.9) e (9.16)–(9.20): k1/r = {fmt(v['kcurv'])}; kfl = {fmt(v['kfl'])}; kb = {fmt(v['kb'])}. In flessione semplice kfl = (h − hc,eff)/h. Nel caso generale si usa xg della sezione integra; in trazione uniforme kfl e k1/r valgono 1.")
    d.equation('s_r,m,cal = 1,5c + k_fl k_b φ_eq / (7,2ρ_p,eff)')
    d.paragraph('La (9.15) limita la spaziatura media a 1,3(h − x)/kw. In trazione uniforme, con asse neutro all’infinito, questo limite non è attivo. Per la faccia più tesa la (9.9) dà k1/r = (h − x)/(d − x).')
    d.equation('w_k,cal = k_w k_1/r s_r,m,cal Δε')
    d.heading('Grandezze derivate')
    d.table([['Grandezza','Valore','Unità']]+[[SIMBOLI.get(x['key'],x['key'])+' — '+x['name'],fmt(x['value']),x['unit']] for x in r['derived']],larghezze=[6400,1500,1200],allineamenti=['left','right','center'])
    d.heading('Esiti dei controlli')
    d.table([['Controllo','Valore','Esito']]+[[x['name'],fmt(x['value'])+' '+x['unit'],x['status']] for x in r['checks']],larghezze=[5100,1600,2400],allineamenti=['left','right','left'])
    for x in r['checks']:d.paragraph(x['limit']+'. '+x['note'])
    for a in r.get('avvisi',[]):d.paragraph('Avviso: '+a,size=9)
    d.heading('Ipotesi e campo di applicazione')
    for note in r['notes'][1:]:d.paragraph(note)
    d.paragraph('La verifica dei dati di ingresso, dei risultati e della loro applicabilità al caso specifico, nonché il corretto utilizzo del software e le conseguenti scelte progettuali, restano sotto l’esclusiva responsabilità del progettista. L’autore del software declina ogni responsabilità per l’utilizzo dei risultati forniti.')
    d.save(path)
