from calc_engine import calculate,fmt,DEFAULT

def fv(x):
    """Numero con la virgola, senza decimali se intero (TEM-06)."""
    return str(int(round(x))) if abs(x-round(x))<1e-9 else fmt(float(x))
from docx_writer import DocxWriter

def create_report(path,parameters):
    r=calculate(parameters);d=DocxWriter('Calcolo delle azioni della temperatura','Ing. Marco Febbo')
    d.title('Calcolo delle azioni della temperatura')
    comune=parameters.get('bridge_comune' if parameters.get('mode')=='Ponti' else 'comune','Non specificato')
    d.paragraph('Comune dichiarato: '+comune)
    d.paragraph(f"Opera: {r['mode']}. Sito: {r['province']}, quota {fv(r['altitude'])} m. Temperatura iniziale {fv(r['t0'])} °C. La relazione determina le componenti termiche da applicare al modello strutturale; non comprende la verifica di resistenza della struttura.")
    d.heading('Dati di ingresso')
    keys=(['bridge_province','bridge_altitude','bridge_t0','deck','surface','member','steel_minus3','bearing_increment'] if r['mode']=='Ponti' else ['province','altitude','t0','orientation','colour','material','tint']+(['protected'] if r['mode']=='Edifici' else ['industrial_type','process_max','process_min']))
    names={'bridge_province':'Provincia','province':'Provincia','bridge_altitude':'Quota sito [m]','altitude':'Quota sito [m]','bridge_t0':'T0 [°C]','t0':'T0 [°C]','deck':'Impalcato','surface':'Rivestimento superiore','member':'Elementi o cavi','orientation':'Orientamento','colour':'Colore superficie','material':'Materiale','tint':'Tint informativa [°C]','protected':'Struttura protetta','industrial_type':'Tipologia industriale','process_max':'Top,max [°C]','process_min':'Top,min [°C]','steel_minus3':'Te,max ridotta di 3 °C (fig. 6.1 nota 2)','bearing_increment':'Maggiorazione appoggi e giunti [°C]'}
    d.table([['Parametro','Valore']]+[[names[k],str(parameters.get(k,DEFAULT[k])).replace('.',',')] for k in keys],larghezze=[5600,3500])
    d.heading('Metodo e riferimenti')
    d.paragraph('Riferimenti: D.M. 17 gennaio 2018, NTC 2018 §3.5, ed EN 1991-1-5:2003. La numerazione di figure e paragrafi di quest’ultima norma si riferisce all’edizione 2003. Clima caratteristico con periodo di ritorno di 50 anni; non sono applicate correzioni per altri periodi.')
    z=r['values']['zona'];a=[15,8,8,2][z-1];b=[4,6,7,9][z-1];c=[6,2,.3,2][z-1]
    d.equation(f'T_min = −{a} − {b} a_s / 1000')
    d.equation(f'T_max = 42 − {fv(c)} a_s / 1000')
    d.paragraph('Temperature in °C e quota as in m sul livello del mare. NTC 2018 §3.5.2, espressioni [3.5.1]–[3.5.8]; eventuali condizioni climatiche locali particolari richiedono valutazione specifica.')
    if r['mode']=='Ponti':
        d.paragraph('EN 1991-1-5:2003 figura 6.1: per acciaio Te,max = Tmax + 16 e Te,min = Tmin − 3; per strutture miste +4 e +4; per calcestruzzo +2 e +8. Per travi reticolari e a parete piena in acciaio i massimi del tipo 1 possono essere ridotti di 3 °C (figura 6.1, NOTA 2): opzione '+('applicata' if r['values'].get('Te,max') is not None and parameters.get('steel_minus3')=='Sì' and parameters.get('deck')=='Acciaio' else 'non applicata')+'. ΔTN,con è il valore della contrazione secondo la (6.1), positivo quando Te,min < T0; nelle combinazioni entra con segno negativo.')
        for f in ['ΔT_N,exp = T_e,max − T_0     (6.2)','ΔT_N,con = T_0 − T_e,min     (6.1)','ΔT_N,exp,app = ΔT_N,exp + Δ_app ;  ΔT_N,con,app = ΔT_N,con + Δ_app     §6.1.3.3(3) NOTA 2','ΔT_M,heat = k_heat × ΔT_M,heat,50','ΔT_M,cool = k_cool × ΔT_M,cool,50','ΔT_N = T_e,max − T_e,min']:d.equation(f)
        d.paragraph('Differenziali base riscaldamento/raffreddamento della tabella 6.1: acciaio 18/13 °C; misto 15/18 °C; cassone in c.a. 10/5 °C; trave o soletta in c.a. 15/8 °C. Fattori di rivestimento secondo tabella 6.2. Differenze tra elementi e cavi secondo §6.1.6, da valutare come componente distinta.')
    elif r['mode']=='Edifici':
        d.paragraph('NTC 2018 §3.5.5 e tabella 3.5.II: per acciaio ΔTu = ±25 °C esposto o ±15 °C protetto; per calcestruzzo strutturale e precompresso ±15 °C esposto o ±10 °C protetto. Per altri materiali il metodo non assegna una variazione uniforme.')
        for f in ['T_e,max = T_0 + ΔT_u','T_e,min = T_0 − ΔT_u','T_s,max = T_max + ΔT_sol']:d.equation(f)
        d.paragraph('Incrementi solari secondo tabella 3.5.I e dilatazione termica secondo tabella 3.5.III. Tint è informativa e non entra nella variazione uniforme semplificata.')
    else:
        d.paragraph('Stime limite di confronto fra clima e processo, nel quadro delle azioni industriali EN 1991-1-5:2003 §7. I seguenti estremi non costituiscono una soluzione di trasmissione del calore e non comprendono resistenze termiche, isolamento o scambi superficiali.')
        for f in ['T_e,max,stima = max(T_max; T_op,max)','T_e,min,stima = min(T_min; T_op,min)','ΔT_proc,+ = max(0; T_op,max − T_min)','ΔT_proc,− = max(0; T_max − T_op,min)','ΔT_N,+ = T_e,max,stima − T_0','ΔT_N,− = T_e,min,stima − T_0']:d.equation(f)
        d.paragraph('Il gradino di 15 °C, quando applicabile, è il riferimento di §7.5(4) per un quadrante rispetto al resto di una condotta in calcestruzzo. Non rappresenta un gradiente attraverso la parete.')
    d.page_break();d.heading('Risultati del calcolo')
    for group in ['Clima e parametri','Componenti']:
        d.heading(group,livello=2)
        d.table([['Grandezza','Valore','Unità','Tipo']]+[[x['key']+' — '+x['name'],fmt(x['value']),x['unit'],x['status']] for x in r['rows'] if x['group']==group],larghezze=[4900,1200,1100,1900])
    if r['combinations']:
        d.heading('Combinazioni delle componenti',livello=2)
        d.paragraph('EN 1991-1-5:2003 §6.1.5. Caso A: componente uniforme intera e differenziale moltiplicata per 0,75. Caso B: uniforme moltiplicata per 0,35 e differenziale intera. Si applicano entrambi i gruppi al modello e si ricerca l’effetto più gravoso; non si sommano le due temperature in un unico scalare.')
        d.table([['Caso','Uniforme [°C]','Differenziale [°C]']]+[[n,fmt(u),fmt(g)] for n,u,g in r['combinations']],larghezze=[5700,1700,1700])
    d.heading('Campo di applicazione e responsabilità')
    for note in r['notes']:d.paragraph(note)
    d.paragraph('La verifica dei dati di ingresso, dei risultati e della loro applicabilità al caso specifico, nonché il corretto utilizzo del software e le conseguenti scelte progettuali, restano sotto l’esclusiva responsabilità del progettista. L’autore del software declina ogni responsabilità per l’utilizzo dei risultati forniti.')
    d.save(path)
