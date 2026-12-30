"""Editable Word calculation report, generated with standard-library OOXML."""
from datetime import datetime
from campi import *
from docx_writer import DocxWriter

FORMULAS=[
 ('Acciaio a trazione','EN 1992-4:2018 §7.2.1.3',
  ['N_Rk,s = A_res · f_uk / 1000','N_Rd,s = N_Rk,s / γ_Ms,N'],['s1_B5','s1_B6','s1_B7','s1_B8','s1_B9']),
 ('Cono del calcestruzzo','EN 1992-4:2018 §7.2.1.4 formule 7.1 a 7.7',
  ['N⁰_Rk,c = k_ucr,N · √f_ck · h_ef^1,5 / 1000   (k_cr,N con l’Esenzione 2 dello splitting)','N_Rk,c = N⁰_Rk,c · A_c,N / A⁰_c,N · ψ_s,N · ψ_re,N · ψ_ec,N · ψ_M,N'],
  ['s1_B15','s1_B16','s1_B17','s1_B18','s1_B19','s1_B20','s1_B21','s1_B22','s1_B23','s1_B24','s1_B26','s1_B28','s1_B29']),
 ('Sfilamento combinato','EN 1992-4:2018 §7.2.1.6 formule 7.13 a 7.21',
  ['N⁰_Rk,p = ψ_sus · τ_Rk,ucr · π · d · h_ef / 1000   (τ_Rk,cr con l’Esenzione 2 dello splitting)','N_Rk,p = N⁰_Rk,p · A_p,N / A⁰_p,N · ψ_g,Np · ψ_s,Np · ψ_re,N · ψ_ec,Np'],
  ['s1_B32','s1_B37','s1_B38','s1_B39','s1_B40','s1_B41','s1_B42','s1_B43','s1_B45','s1_B46','s1_B48','s1_B50','s1_B51']),
 ('Splitting','EN 1992-4:2018 §7.2.1.7 formule 7.23 e 7.24, formula 7.22 per l’armatura contro lo splitting, e parametri ETA',
  ['N_Rk,sp = N⁰_Rk,sp · A_c,sp / A⁰_c,sp · ψ_s,sp · ψ_re,N · ψ_ec,sp · ψ_h,sp'],
  ['s1_B53','s1_B54','s1_B55','s1_B56','s1_B57','s1_B58','s1_B59','s1_B60','s1_B61','s1_B62','s1_B64','s1_B65','s1_B66','s1_B68','s1_B69']),
 ('Acciaio a taglio','EN 1992-4:2018 §7.2.2.3 formule 7.34 a 7.38',
  ['V_Rk,s = k_7 · V⁰_Rk,s','V_Rk,s,M = α_M · M⁰_Rk,s · (1 − N_Ed,max / N_Rd,s) / l_a','V_Rd,s = V_Rk,s,adottato / γ_Ms,V'],
  ['s2_B5','s2_B6','s2_B7','s2_B8','s2_B9','s2_B10','s2_B11','s2_B12','s2_B13','s2_B14','s2_B15','s2_B16','s2_B17','s2_B18','s2_B19']),
 ('Pry out','EN 1992-4:2018 §7.2.2.4 formule 7.39c e 7.39d',
  ['V_Rk,cp = k_8 · min(N_Rk,c; N_Rk,p)','V_Rk,cp,re = 0,75 · k_8 · min(N_Rk,c; N_Rk,p)'],
  ['s2_B21','s2_B22','s2_B23','s2_B24','s2_B26','s2_B28','s2_B29']),
 ('Bordo del calcestruzzo','EN 1992-4:2018 §7.2.2.5 formule 7.40 a 7.48',
  ['V⁰_Rk,c = 2,4 · d_nom^α · l_f^β · √f_ck · c_1^1,5 / 1000','V_Rk,c = V⁰_Rk,c · A_c,V / A⁰_c,V · ψ_s,V · ψ_h,V · ψ_ec,V · ψ_α,V · ψ_re,V','ψ_α,V = 1 / √(cos² α_V + (0,5 · sin α_V)²)'],
  [f's2_B{i}' for i in range(31,49)]+['s2_B50','s2_B51']),
 ('Armatura supplementare a trazione','EN 1992-4:2018 §7.2.1.2 e §7.2.1.9 formule 7.31 e 7.33',
  ['N_Rd,re = n_re,N · A_s,i · f_yk,re / γ_Ms,re / 1000','N_Rd,a = n_re,N · min(l_1,N · π · φ_re,N · f_bd,re / 1000; A_s,i · f_yk,re / γ_Ms,re / 1000)'],
  ['s4_B8','s4_B10','s4_B13','s4_B14','s4_B15','s4_B16','s4_B17','s4_B21','s4_B25','s4_B27','s4_B28','s4_B29','s4_B30']),
 ('Ancoraggio delle barre supplementari','EN 1992-4:2018 §7.2.1.2 punto 2e e §7.2.1.3 §7.2.1.4 §7.2.1.6',
  ['N_Rk,s,re = A_s,i · f_uk,re / 1000','N⁰_Rk,c,re = k_ucr,N,re · √f_ck · l_1,N^1,5 / 1000','N⁰_Rk,p,re = ψ_sus,re · f_bd,re · π · φ_re,N · l_1,N / 1000'],
  ['s4_B39','s4_B40','s4_B41','s4_B47','s4_B48','s4_B56','s4_B58','s4_B59','s4_B67','s4_B68','s4_B69','s4_B72','s4_B79','s4_B81','s4_B82']),
 ('Armatura supplementare a taglio','EN 1992-4:2018 §7.2.2.2 e §7.2.2.6 formule 7.51 a 7.53',
  ['N_Rd,re,V = k_10 · A_s,re,V · f_yk,re / γ_Ms,re / 1000','N_Rd,a,V = n_re,V · min(l_1,V · π · φ_re,V · f_bd,re / 1000; A_s,i,V · f_yk,re / γ_Ms,re / 1000)'],
  [f's5_B{i}' for i in range(4,15)]),
]

def table(doc,keys,result):
    rows=[['Grandezza','Valore','Unità']]
    for key in keys:
        m=META[key];rows.append([m['label'],fmt(result['values'][key]),m['unit']])
    doc.table(rows,larghezze=[4800,3200,1200],allineamenti=['left','right','center'])

def esporta_relazione(path,result):
    p=result['inputs'];doc=DocxWriter(titolo='Verifica di ancoraggi post installati',autore=AUTORE)
    doc.image(resource_path('assets','icona.png'),larghezza_cm=2.1)
    doc.title('Verifica di ancoraggi post installati')
    doc.paragraph('Relazione di calcolo secondo EN 1992-4:2018',align='center',size=11)
    doc.paragraph(AUTORE,align='center',size=11)
    doc.paragraph(datetime.now().strftime('Data %d/%m/%Y ore %H:%M'),align='center',size=9)
    doc.heading('Esito del calcolo')
    doc.paragraph(result['status'],bold=True,color='0A7A2A' if result['status']=='VERIFICA SODDISFATTA' else 'B30000')
    doc.paragraph('La relazione documenta le resistenze di un gruppo di ancoranti chimici post installati per le azioni di progetto assegnate. Riporta i meccanismi a trazione e taglio, le armature supplementari e l’interazione delle azioni. L’esito riguarda il modello e le ipotesi indicati di seguito.')
    for warning in result['warnings']:doc.paragraph(warning,bold=True)
    doc.heading('Ipotesi e campo di applicazione')
    for note in result['notes']:doc.paragraph(note,size=10)
    doc.paragraph('Le aree proiettate sono rettangolari e presuppongono corpi di rottura sovrapposti. I coefficienti e le resistenze di aderenza devono essere coerenti con l’ETA del prodotto e con le condizioni di installazione. Per splitting, ccr,sp = 1,5 hef e hmin,sp = 2 hef sono i valori automatici del modello quando non si assegna il parametro ETA. N⁰Rk,sp = min(N⁰Rk,c; N⁰Rk,p) è il ripiego del modello quando il dato ETA è nullo. Queste assunzioni non sostituiscono i dati del prodotto.',size=10)
    doc.paragraph('La verifica di blow out non è richiesta per gli ancoranti chimici del modello. Il trasferimento delle forze all’elemento, l’ancoraggio fuori dai corpi di rottura, la disposizione effettiva dell’armatura e i dettagli di installazione devono essere verificati dal progettista. Il programma non tratta ancoranti meccanici, azioni sismiche o fatica. Il calcestruzzo fessurato è considerato solo per cono e sfilamento quando si applica l’Esenzione 2 dello splitting (EN 1992-4 §7.2.1.7(2)b)2), con kcr,N e τRk,cr assegnati.',size=10)
    doc.page_break();doc.heading('Dati di progetto')
    support=result['support']
    if support['existing']:
        doc.heading('Cordolo nuovo ed esistente',2)
        doc.paragraph('Schema omogeneo richiesto: si considera lo spessore totale dal bordo superiore, assegnando all’intero supporto le minori caratteristiche dei due materiali. Le lunghezze efficaci l1,N e l1,V restano riferite al bordo superiore; non sono incrementate automaticamente dello spessore nuovo. L’interfaccia fra i due getti non viene verificata.',size=10)
        doc.table([['Grandezza','Valore','Unità'],['h nuovo',fmt(p['h']),'mm'],['h esistente',fmt(p['h_esistente']),'mm'],['h totale adottato',fmt(support['h_total']),'mm'],['fck nuovo',fmt(p['fck']),'MPa'],['fck esistente',fmt(p['fck_esistente']),'MPa'],['fck adottato',fmt(support['fck']),'MPa'],['Aderenza assegnata nel calcestruzzo esistente',fmt(p['aderenza_esistente']),'MPa'],['Aderenza supplementare adottata',fmt(support['bond']),'MPa'],['Aderenza ancoranti adottata',fmt(support['tau']),'MPa']],larghezze=[4800,3200,1200],allineamenti=['left','right','center'])
        doc.paragraph('Nelle tabelle successive h e fck sono i valori adottati nel calcolo. Con l1,N inferiore allo spessore nuovo le barre rappresentate non raggiungono lo strato esistente.',size=10)
    for sheet in ('Input','Input Armatura'):
        for section in SECTIONS[sheet]:
            doc.heading(section['title'].replace('—','').strip().capitalize(),2)
            table(doc,section['rows'],result)
    doc.paragraph('Armatura a trazione a U rovesciata: nre,N conta i bracci verticali efficaci, due per U completa. Armatura a taglio a staffe chiuse: nre,V conta i bracci efficaci, due per staffa completa, e k10 = 0,5. Gli schemi sono proiezioni geometriche e non sostituiscono la verifica dei dettagli costruttivi.',size=10)
    doc.heading('Parametri ETA e coefficienti assegnati',2)
    for sheet in ('Verifiche Trazione','Verifiche Taglio','Sostitutive Trazione','Sostitutive Taglio'):
        keys=[k for section in SECTIONS[sheet] for k in section['rows'] if k in PUBLIC]
        if keys:doc.heading(sheet,3);table(doc,keys,result)
    doc.table([['Parametro','Valore','Unità'],['ccr,sp ETA con 0 automatico',fmt(p['ccr_sp']),'mm'],['hmin,sp ETA con 0 automatico',fmt(p['hmin_sp']),'mm'],['k11 per interazione',fmt(p['k11']),'−'],['kcr,N cono in cls fessurato (solo Esenzione 2)',fmt(p['kcr_N']),'−'],['τRk,cr aderenza in cls fessurato (solo Esenzione 2)',fmt(p['tau_Rk_cr']),'MPa']],larghezze=[4800,3200,1200],allineamenti=['left','right','center'])
    doc.page_break();doc.heading('Risultati delle verifiche')
    rows=[['Meccanismo','Azione kN','Resistenza kN','Utilizzo','Esito']]
    for c in result['summary']:rows.append([c['name'],fmt(c['action']),fmt(c['resistance']),fmt(c['ratio']),c['status']])
    doc.table(rows,larghezze=[2700,1300,1400,1100,2700],allineamenti=['left','right','right','right','left'])
    doc.paragraph('I risultati di cono, splitting e bordo sopra riportati sono quelli senza sostituzione. Le armature supplementari sostituiscono il rispettivo meccanismo solo quando le relative verifiche risultano soddisfatte. L’aderenza dell’ancorante e il pry out restano inclusi.',size=10)
    for title,reference,formulas,keys in FORMULAS:
        doc.heading(title,2);doc.paragraph(reference,size=9)
        for formula in formulas:doc.equation(formula)
        table(doc,keys,result)
        if title=='Armatura supplementare a taglio':doc.paragraph('Il modello assume NEd,re,V = VEd,g. L’assegnazione delle forze all’armatura deve essere controllata secondo §6.4.3, includendo l’effetto di leva e la direzione reale dell’armatura.',size=10)
    doc.heading('Interazione delle azioni',2)
    doc.paragraph('EN 1992-4:2018 §7.2.3 formule 7.54 a 7.57. Per l’acciaio si applica la somma dei quadrati; con braccio di leva l’interazione è già inclusa nella resistenza a taglio. Per il calcestruzzo si usa l’esponente 1,5 oppure k11 quando l’armatura è attiva in una sola direzione.',size=10)
    doc.equation('η_NV,s = η_N,s² + η_V,s² ≤ 1')
    doc.equation('η_NV,c = η_N,c^p + η_V,c^p ≤ 1')
    doc.equation('η_NV,lin = max(η_N,c; η_V,c; (η_N,c + η_V,c) / 1,2) ≤ 1')
    doc.paragraph('Senza armatura supplementare, o con armatura per trazione e taglio, la verifica dei meccanismi diversi dall’acciaio è soddisfatta se lo è la 7.55 oppure la 7.56 (Tab. 7.3). Con armatura per una sola delle due azioni si usa la 7.57 senza alternativa. Con taglio a braccio di leva l’interazione dell’acciaio è inclusa nella 7.37, ma la verifica individuale a taglio dell’acciaio resta richiesta. I tassi restano subordinati alla verifica individuale dei meccanismi e dell’armatura attiva.',size=10)
    i=result['interaction']
    doc.table([['Grandezza','Valore'],['Utilizzo operativo trazione',fmt(i['etaN'])],['Utilizzo operativo taglio',fmt(i['etaV'])],['Interazione acciaio',fmt(i['steel'])],['Interazione calcestruzzo',fmt(i['concrete'])],['Controllo lineare conservativo',fmt(i['linear'])],['Esito complessivo',result['status']]],larghezze=[5000,4200],allineamenti=['left','right'])
    doc.heading('Riferimenti e responsabilità')
    doc.paragraph('EN 1992-4:2018 Design of concrete structures Part 4 Design of fastenings for use in concrete. EN 1992-1-1:2004 §8.4 per l’aderenza di progetto dell’armatura supplementare, richiamata dall’EC2-4. ETA del sistema di ancoraggio e prescrizioni di installazione del produttore.',size=10)
    doc.paragraph('Il sottoscritto Ing. Febbo Marco declina ogni responsabilità per i risultati forniti dal software e per il loro utilizzo; la verifica dei dati, dei calcoli e della loro idoneità al caso specifico resta a carico dell’utilizzatore.',size=10)
    doc.save(path)
