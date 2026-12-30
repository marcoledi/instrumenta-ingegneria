"""Relazione Word autonoma, senza Word o librerie esterne in esecuzione.

Le formule sono equazioni Office Math editabili. La generazione usa il writer
del programma di verifica a taglio, adattato alle tabelle materiali.
"""
from datetime import datetime
import math
from docx_writer import DocxWriter
from calc_engine_materiali import FC_MAP, GAMMA_C, GAMMA_S, KN

VERSIONE = '10.0'
RIF_LG = 'ANSFISA, Istruzioni operative revisione 04/08/2025, §6.3.4, pp. 113-114 del documento'
RIF_GAMMA = 'ANSFISA, §6.3.4.1, Tabelle 6.6 e 6.7, p. 115 del documento (classe di conseguenza CC3)'
RIF_FC = 'Circolare 21/01/2019 n. 7, §C8.5.4.2 e Tabella C8.5.IV, pp. 263-264 della Circolare'
RIF_FD = 'Circolare 21/01/2019 n. 7, §C11.2.6 e Tabella C11.2.6.I, p. 319 della Circolare'


def fmt(value, decimals=3):
    if value is None or value == '':
        return '-'
    try:
        value = float(value)
        return f'{value:.{decimals}f}'.replace('.', ',') if math.isfinite(value) else '-'
    except (ValueError, TypeError):
        return str(value)


def _valid(row, keys):
    try:
        return all(math.isfinite(float(str(row.get(k, '')).replace(',', '.'))) and
                   float(str(row[k]).replace(',', '.')) > 0 for k in keys)
    except (ValueError, TypeError, KeyError):
        return False


def _number(value):
    return float(str(value).replace(',', '.'))


def _stats_table(doc, statistics, title, symbol="f"):
    doc.heading(title, 2)
    n = statistics.get('n', 0)
    definitions = [
        ('n', 'Numero di campioni validi', '-', 0),
        ('mean', 'Media aritmetica f_m', 'MPa', 3),
        ('min', 'Resistenza minima', 'MPa', 3),
        ('sd', 'Deviazione standard campionaria s', 'MPa', 3),
        ('cov', 'Coefficiente di variazione COV', '%', 2),
        ('mu_ln', 'Media dei logaritmi μ_ln', '-', 5),
        ('sd_ln', 'Deviazione standard dei logaritmi s_ln', '-', 5),
        ('mu16', 'Media logaritmica corretta μ_0,16', '-', 5),
        ('fk', 'Resistenza caratteristica f_k al 5%', 'MPa', 3),
        ('ramo', 'Ramo medio f_m / (FC · γ_M)', 'MPa', 3),
        ('fk_fc', 'Ramo caratteristico f_k / FC', 'MPa', 3),
        ('fd', 'Minimo dei due rami f_d LG', 'MPa', 3),
    ]
    rows = [['Parametro', 'Valore', 'Unità']]
    for key, label, unit, decimals in definitions:
        value = statistics.get(key)
        if key == 'fk_fc':
            value = statistics.get('fk') / statistics['FC'] if n >= 2 else None
        if key == 'cov' and value is not None:
            value *= 100
        if n < 2 and key in ('sd', 'cov', 'sd_ln', 'mu16', 'fk', 'fk_fc', 'fd'):
            value = None
        rows.append([label.replace('f_', symbol+'_'), fmt(value, decimals), unit])
    doc.table(rows, larghezze=[5600, 2000, 1600], allineamenti=['left', 'right', 'center'])
    if n >= 2:
        fc = statistics['FC']; gm = statistics['gamma']
        doc.paragraph(
            f"{symbol}_k = exp({fmt(statistics['mu16'],5)} - {fmt(KN,2)} × "
            f"{fmt(statistics['sd_ln'],5)}) = {fmt(statistics['fk'])} MPa.", size=10)
        doc.paragraph(
            f"{symbol}_d = min[{fmt(statistics['mean'])}/({fmt(fc,2)} × {fmt(gm,2)}); "
            f"{fmt(statistics['fk'])}/{fmt(fc,2)}] = {fmt(statistics['fd'])} MPa.", size=10)
    else:
        doc.paragraph('Campioni validi insufficienti per la stima lognormale: con n < 2 '
                      'la deviazione standard campionaria, f_k e f_d LG non sono determinabili.', size=10)


def _equation(doc, title, formula, reference):
    doc.paragraph(title, bold=True, space_after=40)
    doc.equation(formula)
    doc.paragraph(reference, italic=True, size=9, space_after=120)


def esporta_relazione(path, data, cr, sr, logo=None, autore='Ing. Febbo Marco'):
    """Esporta i risultati ricalcolati e le righe originali, comprese quelle escluse."""
    params = data.get('parametri', {})
    cube = params.get('tipo_cls','Carote') == 'Cubi da getto'
    clv = params.get('clv', 'LC3'); cfn = params.get('cfn', 'OPERATIVITA')
    slv = params.get('slv', 'LC3'); sfn = params.get('sfn', 'UNITARIO')
    meta = data.get('relazione', {})
    doc = DocxWriter(titolo='Relazione di calcolo delle resistenze dei materiali',
                     autore=meta.get('tecnico') or autore)
    if logo:
        doc.image(logo, larghezza_cm=2, align='center')
    doc.title('Relazione di calcolo delle resistenze dei materiali')
    doc.paragraph(('Cubi da getto e acciaio da cemento armato' if cube else 'Calcestruzzo in opera e acciaio da cemento armato'), align='center', size=11)
    doc.paragraph(meta.get('tecnico') or autore, align='center', bold=True, size=11)
    doc.paragraph(datetime.now().astimezone().strftime('Data %d/%m/%Y ore %H:%M'), align='center', size=9)
    head = [['Riferimento', 'Descrizione']]
    for key, label in [('progetto', 'Progetto / opera'), ('committente', 'Committente')]:
        if meta.get(key):
            head.append([label, meta[key]])
    head.append(['Software', f'Valutazione materiali v{VERSIONE}'])
    doc.table(head, larghezze=[2800, 6400], allineamenti=['left', 'left'])
    if meta.get('note'):
        doc.paragraph('Note: ' + meta['note'])
    doc.paragraph('La relazione documenta i campioni inseriti, i coefficienti selezionati e '
                  'la stima delle resistenze caratteristiche e di calcolo con il criterio delle '
                  'Istruzioni operative ANSFISA §6.3.4. I risultati si riferiscono all’insieme '
                  'dei campioni validi della tipologia selezionata e dell’acciaio. Carote e cubi restano popolazioni separate; la tabella non selezionata è conservata nel progetto e non è elaborata in questa relazione. La colonna Elemento identifica i prelievi '
                  'e non suddivide automaticamente il campione in popolazioni statistiche.')

    doc.heading('1 Criterio di calcolo e coefficienti', 1)
    doc.table([
        ['Parametro', 'Calcestruzzo', 'Acciaio'],
        ['Livello di conoscenza', clv, slv],
        ['Fattore di confidenza FC', fmt(FC_MAP[clv],2), fmt(FC_MAP[slv],2)],
        ['Finalità della verifica', cfn, sfn],
        ['Fattore parziale γ_M', fmt(GAMMA_C[cfn],2), fmt(GAMMA_S[sfn],2)],
        ['Coefficiente del frattile k_n', fmt(KN,2), fmt(KN,2)],
    ], larghezze=[4400,2400,2400], allineamenti=['left','center','center'])
    doc.paragraph(RIF_FC + '. FC: LC1 = 1,35; LC2 = 1,20; LC3 = 1,00.', size=9)
    doc.paragraph(RIF_GAMMA + '. Per operatività/transitabilità: γ_c = 1,26 e γ_s = 1,10. '
                  'Il programma impiega questi valori per CC3. Per altre classi occorre una valutazione specifica '
                  '(le Istruzioni rimandano alla Tabella A.5 dell’Appendice). Valori e criterio del minimo riletti sul testo '
                  'ANSFISA rev. 04/08/2025 (§6.3.4, p. 114; §6.3.4.1, Tabelle 6.6 e 6.7, p. 115): secondo le Istruzioni '
                  'non si scende al di sotto di tali valori, sia per l’operatività sia per la transitabilità.', size=9)
    doc.paragraph('Per ADEGUAMENTO: γ_c = 1,50 e γ_s = 1,15, coerenti con NTC 2018 '
                  '§§4.1.2.1.1.1 e 4.1.2.1.1.3. Il criterio del minimo rimane quello LG. '
                  'UNITARIO pone γ_M = 1 per il confronto numerico e non costituisce '
                  'una finalità normativa autonoma.', size=9)

    _equation(doc, 'Media e dispersione delle resistenze',
              'f_m = (1/n) Σᵢ xᵢ     s = √[Σᵢ (xᵢ − f_m)² / (n − 1)]     COV = s / f_m',
              'Definizioni della media aritmetica, della deviazione standard campionaria e del coefficiente di variazione.')
    _equation(doc, 'Statistiche dei logaritmi',
              'μ_ln = (1/n) Σᵢ ln(xᵢ)     s_ln = √[Σᵢ (ln(xᵢ) − μ_ln)² / (n − 1)]',
              RIF_LG)
    _equation(doc, 'Stima caratteristica lognormale',
              'μ_0,16 = μ_ln − s_ln / √n     f_k,5% = exp(μ_0,16 − 1,64 · s_ln)',
              RIF_LG)
    _equation(doc, 'Resistenza di calcolo secondo le istruzioni operative',
              'f_d = min[ f_m / (FC · γ_M) ; f_k,5% / FC ]',
              RIF_LG)
    doc.paragraph('Per le carote, x_i è la resistenza corretta; per i cubi da getto x_i = Rc_i senza Fd. Per l’acciaio '
                  'x_i è alternativamente fy_i o ft_i. ftd LG è la stima relativa alla tensione '
                  'di rottura e non sostituisce fyd nelle verifiche basate sullo snervamento.', size=10)

    if cube:
        doc.heading('2 Provini cubici confezionati durante il getto',1)
        doc.paragraph('I cubi rappresentano il calcestruzzo confezionato e stagionato nelle condizioni documentate dal laboratorio. Rc è la resistenza cubica di prova: non si applica il fattore Fd delle carote. La misura non è una determinazione diretta della resistenza del calcestruzzo in opera. Le elaborazioni statistiche mantengono il criterio lognormale del programma; non costituiscono il controllo di accettazione di tipo A o B delle NTC §11.2.5, né assegnano automaticamente una classe di resistenza.')
        _equation(doc,'Resistenze cubiche e conversione convenzionale',
                  'xᵢ = R_c,ᵢ ; f_c,eq,ᵢ = 0,83 R_c,ᵢ',
                  'NTC 2018 §11.2.10.1 [11.2.1]: fck = 0,83 Rck. Il coefficiente è esteso convenzionalmente alle singole misure per rappresentare una distribuzione cilindrica equivalente; non è una prova cilindrica.')
        doc.paragraph('L è lo spigolo del cubo. Il riferimento normalizzato NTC §11.2.1 è L = 150 mm; per altre dimensioni si usano i risultati certificati senza introdurre correzioni dimensionali automatiche. La verifica di confrontabilità resta a carico del progettista. Il fattore 0,85 del confronto in opera non è un fattore universale con cui convertire i cubi da getto in carote.')
        doc.heading('2 1 Dati dei cubi e risultati per riga',2)
        rows=[['N.','Elemento','L [mm]','Rc [MPa]','fc,eq [MPa]','ln(Rc)']]
        computed=iter(cr.get('rows',[]));excluded=[]
        for i,r in enumerate(data.get('cls_cubi',[]),1):
            valid=_valid(r,('L','Rc'));d=next(computed,{}) if valid else {}
            rows.append([str(i),str(r.get('Elemento','')),str(r.get('L','')),str(r.get('Rc','')),fmt(d.get('fc_eq')),fmt(d.get('ln_Rc_fc_is'),4)])
            if not valid and any(str(r.get(k,'')).strip() for k in ('Elemento','L','Rc')):excluded.append(str(i))
        doc.table(rows,larghezze=[450,3350,1100,1400,1400,1400],allineamenti=['center','left','right','right','right','right'])
        doc.paragraph('Righe escluse per dati incompleti o non validi: '+(', '.join(excluded) if excluded else 'nessuna')+'.',size=9)
        _stats_table(doc,{**cr,'FC':FC_MAP[clv],'gamma':GAMMA_C[cfn]},'2 2 Statistiche cubiche Rc',symbol='R')
        for w in [x for x in cr.get('warnings',[]) if x.startswith(('L diverso','s_ln'))]:doc.paragraph('Avviso: '+w,bold=True,size=10)  # MAT-05, MAT-D3
        _equation(doc,'Statistiche cilindriche equivalenti',
                  'f_m,eq = 0,83 R_m ; f_k,eq = 0,83 R_k ; f_d,eq = 0,83 R_d',
                  'Scala costante positiva: medie, deviazioni standard e frattili si scalano di 0,83; COV e deviazione standard dei logaritmi restano invariati.')
        _stats_table(doc,{**cr['equivalente_cilindrico'],'FC':FC_MAP[clv],'gamma':GAMMA_C[cfn]},'2 3 Statistiche cilindriche equivalenti')
        doc.paragraph('Rd LG e fd,eq LG sono elaborazioni con i coefficienti selezionati e il criterio statistico del programma. Non sostituiscono la caratterizzazione in opera, né la resistenza di progetto delle nuove costruzioni. Non si applica automaticamente αcc = 0,85 al criterio LG.',size=10)
    else:
        doc.heading('2 Calcestruzzo in opera', 1)
        _equation(doc, 'Correzione della resistenza di prova',
                  'xᵢ = f_carota,ᵢ · F_d,ᵢ     H/D ≈ 1 → R_c,is     H/D ≈ 2 → f_c,is',
                  RIF_FD)
        doc.table([
            ['Resistenza carota nella tabella della Circolare [MPa]', 'F_d'],
            ['10-20','1,10'],['20-25','1,09'],['25-30','1,08'],
            ['30-35','1,06'],['35-40','1,04'],['oltre 40','1,00'],
        ], larghezze=[7000,2200], allineamenti=['left','center'])
        doc.paragraph('La tabella della Circolare si riferisce a H/D = 1 e d = 100 mm. '
                      'Il programma applica i valori a gradini, come nella Tabella C11.2.6.I: '
                      'il valore estremo superiore di ciascun intervallo vi è compreso (f = 20 MPa → Fd = 1,10), '
                      'coerentemente con l’ultima colonna «> 40» che attribuisce f = 40 MPa all’intervallo 35÷40. '
                      'Per f < 10 MPa, fuori dalla tabella, si assume Fd = 1,10 del primo intervallo e la relazione lo segnala.', size=10)
        valid_cls = [r for r in data.get('cls',[]) if _valid(r,('D','h','fc'))]
        ratios = [_number(r['h'])/_number(r['D']) for r in valid_cls]
        types = {1 if abs(q-1)<=.05 else 2 if abs(q-2)<=.05 else 0 for q in ratios}
        if types == {1}:
            doc.paragraph('Tutte le carote valide hanno H/D = 1 ± 0,05: la grandezza è Rc,is. '
                          'Il programma non converte automaticamente il valore cubico in cilindrico: f_d LG è quindi una resistenza cubica '
                          'e va convertita in cilindrica (f_c = 0,83 R_c, NTC 2018 §11.2.10.1 [11.2.1]) prima di impiegarla nelle verifiche.', bold=True)
        elif types == {2}:
            doc.paragraph('Tutte le carote valide hanno H/D = 2 ± 0,05: la grandezza è fc,is. '
                          'L’impiego del fattore Fd resta da verificare rispetto alla geometria di riferimento della tabella.')
        elif valid_cls:
            doc.paragraph('Il campione comprende rapporti H/D intermedi o geometrie diverse. '
                          'Le statistiche riportate sono elaborazioni numeriche senza conversione geometrica. '
                          'La popolazione deve essere resa omogenea prima di usare i valori come resistenze di progetto.', bold=True)
        if any(abs(_number(r['D'])-100)>.01 for r in valid_cls):
            doc.paragraph('Sono presenti diametri diversi da 100 mm, geometria di riferimento della tabella Fd. '
                          'Non è applicata una correzione aggiuntiva per il diametro.', size=10)
        doc.heading('2 1 Dati dei provini e risultati per riga', 2)
        cls_rows = [['N.','Elemento','D [mm]','h [mm]','f prova [MPa]','Fd','Rc/fc,is [MPa]','ln(x)']]
        computed = iter(cr.get('rows',[]));excluded_cls=[]
        for i,r in enumerate(data.get('cls',[]),1):
            valid = _valid(r,('D','h','fc'))
            d = next(computed,{}) if valid else {}
            cls_rows.append([str(i), str(r.get('Elemento','')), str(r.get('D','')),str(r.get('h','')),
                             str(r.get('fc','')),fmt(d.get('Fd_LG')),fmt(d.get('Rc_fc_is_MPa')),fmt(d.get('ln_Rc_fc_is'),4)])
            if not valid and any(str(r.get(k,'')).strip() for k in ('Elemento','D','h','fc')):
                excluded_cls.append(str(i))
        doc.table(cls_rows,larghezze=[450,2550,750,750,1100,750,1550,1300],
                  allineamenti=['center','left','right','right','right','right','right','right'])
        doc.paragraph('Righe escluse per input mancanti, non numerici, non finiti o non positivi: '
                      +(', '.join(excluded_cls) if excluded_cls else 'nessuna')+'.', size=9)
        _stats_table(doc,{**cr,'FC':FC_MAP[clv],'gamma':GAMMA_C[cfn]},'2 2 Statistiche e sostituzione numerica')
        for w in [x for x in cr.get('warnings',[]) if '10 MPa' in x or x.startswith('s_ln')]:doc.paragraph('Avviso: '+w,bold=True,size=10)  # MAT-01, MAT-D3 (gli altri avvisi sono già nel testo)

    doc.heading('3 Acciaio da cemento armato',1)
    doc.paragraph('fy e ft sono le tensioni di snervamento e di rottura delle prove, in MPa. '
                  'Il programma attuale considera valide le righe in cui entrambi i valori '
                  'sono finiti e positivi; i campioni fy e ft sono quindi appaiati. '
                  'Le righe in cui manca una delle due misure sono escluse da entrambe le distribuzioni.')
    doc.heading('3 1 Dati delle prove e risultati per riga',2)
    steel_rows=[['N.','Elemento','fy [MPa]','ft [MPa]','ln(fy)','ln(ft)']]
    computed=iter(sr.get('rows',[]));excluded_steel=[]
    for i,r in enumerate(data.get('acciaio',[]),1):
        valid=_valid(r,('fy','ft'));d=next(computed,{}) if valid else {}
        steel_rows.append([str(i),str(r.get('Elemento','')),str(r.get('fy','')),str(r.get('ft','')),
                           fmt(d.get('ln_fy'),4),fmt(d.get('ln_ft'),4)])
        if not valid and any(str(r.get(k,'')).strip() for k in ('Elemento','fy','ft')):excluded_steel.append(str(i))
    doc.table(steel_rows,larghezze=[450,3150,1500,1500,1300,1300],
              allineamenti=['center','left','right','right','right','right'])
    doc.paragraph('Righe escluse: '+(', '.join(excluded_steel) if excluded_steel else 'nessuna')+'.',size=9)
    _stats_table(doc,{**sr['fy'],'FC':FC_MAP[slv],'gamma':GAMMA_S[sfn]},'3 2 Snervamento fy')
    _stats_table(doc,{**sr['ft'],'FC':FC_MAP[slv],'gamma':GAMMA_S[sfn]},'3 3 Rottura ft')

    doc.heading('4 Grafici e interpretazione dei risultati',1)
    doc.paragraph('Nella GUI le barre rappresentano le prove valide; le linee orizzontali '
                  'tratteggiate rappresentano f_k al 5%. Per l’acciaio il blu identifica fy '
                  'e l’arancio ft; per il calcestruzzo la linea caratteristica è rossa. '
                  'Le curve continue sono densità lognormali stimate con μ_ln e s_ln; '
                  'le curve tratteggiate sono densità gaussiane stimate con f_m e s. '
                  'Le gaussiane non intervengono nel calcolo di f_k e f_d.')
    _equation(doc,'Densità lognormale',
              'p_LN(x) = exp[−(ln(x) − μ_ln)² / (2 · s_ln²)] / (x · s_ln · √(2π))',
              'x > 0 e s_ln > 0. La stessa densità è usata per fy e ft nella GUI.')
    _equation(doc,'Densità gaussiana',
              'p_N(x) = exp[−(x − f_m)² / (2 · s²)] / (s · √(2π))',
              's > 0. Con varianza nulla non esiste una densità ordinaria: '
              'la GUI indica il campione costante mediante una linea verticale.')
    doc.paragraph('Le elaborazioni non eseguono verifiche di duttilità (Agt, ft/fy) né '
                  'controlli di accettazione del prodotto. Il criterio del minimo è quello '
                  'delle istruzioni per i ponti esistenti; non va identificato con la formula '
                  'NTC delle nuove costruzioni fcd = αcc·fck/γc. Il coefficiente αcc = 0,85 '
                  'non è applicato nel criterio di calcolo adottato dal programma. '
                  'La conversione convenzionale 0,83 è riportata soltanto per i cubi da getto; non modifica le statistiche delle carote.')

    doc.heading('5 Provenienza delle formule',1)
    references=[
        ('D.M. 17/01/2018 NTC 2018', '§11.2.1 per i provini normalizzati, §11.2.5 per i controlli di accettazione e §11.2.10.1 [11.2.1] per fck = 0,83 Rck; §8.5.3 per la caratterizzazione dei materiali esistenti; '
         '§8.5.4 per i fattori di confidenza; §§4.1.2.1.1.1 e 4.1.2.1.1.3 per γc e γs '
         '(p. 72).'),
        ('Circolare 21/01/2019 n. 7 C.S.LL.PP.',
         '§C8.5.4.2, Tabella C8.5.IV (FC); §C11.2.6, Tabella C11.2.6.I (Fd).'),
        ('Istruzioni operative ANSFISA revisione 04/08/2025',
         '§6.3.4, pp. 113-114: media dei logaritmi, dispersione campionaria, μ0,16, '
         'frattile lognormale e minimo dei rami; §6.3.4.1, p. 115, Tabelle 6.6-6.7: '
         'fattori parziali dei materiali per operatività/transitabilità CC3.'),
    ]
    for title,text in references:
        doc.paragraph(title,bold=True,space_after=40);doc.paragraph(text,size=9)
    doc.paragraph('Livello di conoscenza, finalità e popolazioni omogenee sono scelte di progetto. '
                  'Per statistiche distinte per elemento, utilizzare progetti separati.',size=9)
    doc.paragraph('Il sottoscritto Ing. Febbo Marco declina ogni responsabilità per i risultati forniti dal software e per il loro utilizzo; la verifica dei dati, dei calcoli e della loro idoneità al caso specifico resta a carico dell’utilizzatore.',size=9)
    doc.save(path)
    return path
