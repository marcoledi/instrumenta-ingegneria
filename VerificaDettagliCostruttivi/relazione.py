from calc_engine import calculate,MODEL,fmt
from docx_writer import DocxWriter
from datetime import datetime
EQUATIONS={
'Travi':['A_s = n π Ø² / 4','A_s,min = max(0,26 f_ctm b_t d / f_yk; 0,0013 b_t d)','A_s,max = 0,04 A_c','ρ = A_s / A_c'],
'Pilastri':['A_c = b h','f_cd = α_cc f_ck / γ_c','f_yd = f_yk / γ_s','b_0 = b − 2 c − Ø_st','h_0 = h − 2 c − Ø_st','ω_wd = A_st L_st f_yd,st / (s b_0 h_0 f_cd)','α_n = 1 − Σ b_i² / (6 b_0 h_0)','α_s = (1 − s / (2 b_0)) (1 − s / (2 h_0))','α = α_n α_s','ν_d = N_Ed / (A_c f_cd)','ε_sy,d = f_yd / E_s','α ω_wd ≥ 30 μ_φ ν_d ε_sy,d b_c / b_0 − 0,035'],
'Nodi':['e_amm = b_c / 4','s_base = min(s_inf; s_sup)','s_max = min(2 s_base; 150 mm)','l_prov ≥ l_req'],
'Fondazioni superficiali':['A_s,min,platea = 0,001 × 1000 × h','A_s,min,trave = 0,002 b h','N_col = ± k N_sd a_max / g'],
'Pareti':['b_w,min = max(150 o 200 mm; h_libera/20)','A_sv = 2 π Ø_v² / 4 × 1000 / s_v','A_sh = 2 π Ø_h² / 4 × 1000 / s_h','ρ_v = A_sv / (1000 b_w)','ρ_h = A_sh / (1000 b_w)'],
'Pali':['A_c = π D² / 4','A_s = n π Ø_long² / 4','A_s,min = 0,003 A_c','A_s,diss = 0,01 A_c','s_gen = 8 Ø_long','s_diss = 6 Ø_long']}
def create_report(path,t,parameters):
    r=calculate(t,parameters);d=DocxWriter('Verifica dei dettagli costruttivi','Ing. Marco Febbo');d.title('Verifica dei dettagli costruttivi')
    d.paragraph(f"Modulo {t}. Relazione generata il {datetime.now():%d/%m/%Y}. {r['status']}. Controlli non soddisfatti o dichiarazioni da confermare: {r['failed']}.",bold=True)
    d.paragraph('La relazione documenta i controlli geometrici e di armatura elencati, secondo NTC 2018 e Circolare 2019. Le voci “Confermato” registrano dati o verifiche dichiarati dal progettista; non equivalgono a una verifica resistente eseguita dal programma. Le verifiche strutturali non comprese sono indicate nel campo di applicazione.')
    d.heading('Dati di ingresso')
    d.table([['Parametro','Valore','Unità']]+[[f['label'],fmt(r['inputs'][f['key']]),f['unit']] for f in MODEL[t]['fields']],larghezze=[5300,2500,1300],allineamenti=['left','right','center'])
    d.heading('Metodo di calcolo')
    d.paragraph('Riferimenti: D.M. 17 gennaio 2018, §§4.1.6, 7.2.5 e 7.4.6, e Circolare 21 gennaio 2019 n. 7. Lunghezze in mm, forze di calcolo convertite da kN a N, tensioni in MPa. Il confronto è eseguito a piena precisione; i valori esposti sono arrotondati a due decimali.')
    if t=='Pilastri':
        d.paragraph('La sezione è rettangolare. Il nucleo confinato si misura alla linea media della staffa perimetrale. Ogni barra intermedia è trattenuta da una legatura collegata alla barra più vicina sul lato opposto; le legature duplicate sono conteggiate una sola volta. Lst comprende il perimetro della staffa e i tratti efficaci delle legature, escludendo ganci e code. Le distanze bi si ricavano tra barre perimetrali consecutive vincolate. Questa è la disposizione da realizzare per utilizzare i risultati.')
        d.paragraph('La domanda μφ è assegnata dall’analisi allo SLC e NEd dalla combinazione sismica SLV. Il valore iniziale μφ = 5 è dimostrativo. La [7.4.29] è applicata allo spiccato dei primari o alle estremità dei secondari, con le soglie minime di ωwd pertinenti. Il valore di esito della [7.4.29] è un margine, disponibile meno richiesto, e deve essere non negativo.')
    if t=='Nodi':d.paragraph('Il raddoppio del passo è consentito soltanto per il nodo dichiarato interamente confinato. In tal caso rimane il limite di 150 mm; negli altri casi si conserva il passo più fitto delle zone adiacenti.')
    for eq in EQUATIONS.get(t,[]):
        if t=='Pilastri':eq=eq.replace('b_0 = b −','b_0 = min(b; h) −').replace('h_0 = h −','h_0 = max(b; h) −')
        d.equation(eq.replace('Ø','φ'))
    d.heading('Relazioni e condizioni applicate')
    if t=='Pilastri':
        for eq in ['A_s = Σ n π φ²/4','A_s,min = max(0,1 N_Ed/f_yd; 0,003 A_c)','A_s,max = 0,04 A_c']:d.equation(eq)
        d.paragraph('Il passo generale è limitato a min(12 Ølong,min; 250 mm). In zona dissipativa il limite è il minimo fra un terzo del lato minore, 125 mm e 6 Ølong,min per CD A; metà del lato minore, 175 mm e 8 Ølong,min per CD B. Il diametro di contenimento richiesto è max(6 mm; 0,4 Ølong,max √(fyk/fyk,st)) per CD A e 6 mm per CD B, fermo il limite generale max(6 mm; Ølong,max/4).')
    elif t=='Fondazioni superficiali':
        d.paragraph('L’area effettiva delle barre è n π Ø²/4. Per le platee si converte per metro moltiplicando per 1000/b in direzione X e per 1000/L in direzione Y; per le travi si conserva l’area effettiva della sezione.')
        d.paragraph('Per il collegamento g = 9,81 m/s² e il coefficiente k è 0,2 per suolo A, 0,3 per B, 0,4 per C e 0,6 per D. Il suolo E è assimilato esplicitamente a C oppure D.')
    else:
        for formula in r['formulas']:d.paragraph(formula)
    d.heading('Grandezze derivate')
    d.table([['Grandezza','Valore','Unità']]+[[x['key']+' — '+x['name'],fmt(x['value']),x['unit']] for x in r['derived']],larghezze=[6400,1500,1200],allineamenti=['left','right','center'])
    d.heading('Esiti dei controlli')
    d.paragraph('Ogni riga riporta l’indice o il valore di controllo e la relativa condizione. Gli indici non hanno tutti lo stesso verso. “Non applicabile” esclude la riga dal risultato complessivo; “Da confermare” impedisce un esito positivo.')
    d.table([['Controllo','Valore','Esito']]+[[x['name'],fmt(x['value']),x['status']] for x in r['checks']],larghezze=[5400,1300,2400],allineamenti=['left','right','left'])
    d.heading('Condizioni e riferimenti dei controlli')
    for x in r['checks']:
        d.paragraph(x['name']+'. '+x['limit']+'. NTC '+x['ref']+'. '+x.get('note',''))
    d.heading('Campo di applicazione')
    for note in r['notes']:d.paragraph(note)
    d.paragraph('La verifica dei dati di ingresso, dei risultati e della loro applicabilità al caso specifico, nonché il corretto utilizzo del software e le conseguenti scelte progettuali, restano sotto l’esclusiva responsabilità del progettista. L’autore del software declina ogni responsabilità per l’utilizzo dei risultati forniti.')
    d.save(path)
