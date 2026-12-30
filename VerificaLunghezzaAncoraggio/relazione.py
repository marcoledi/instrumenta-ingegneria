from datetime import datetime
from xml.sax.saxutils import escape
from docx_writer import DocxWriter
from campi import FIELDS,GROUPS
from calc_engine import MODES,COMMON_ROWS,HEAD_ROWS
from gui_app import fmt

def run(s):return '<m:r><m:t xml:space="preserve">'+escape(s)+'</m:t></m:r>'
def sym(s):
 if '_' not in s:return run(s)
 b,x=s.split('_',1);return '<m:sSub><m:e>'+run(b)+'</m:e><m:sub>'+run(x)+'</m:sub></m:sSub>'
def frac(a,b):return '<m:f><m:num>'+a+'</m:num><m:den>'+b+'</m:den></m:f>'
def power(a,b):
 if a.startswith('<m:f>'):a=run('(')+a+run(')')
 return '<m:sSup><m:e>'+a+'</m:e><m:sup>'+run(b)+'</m:sup></m:sSup>'
def eq(doc,*parts):doc._body.append('<w:p><w:pPr><w:spacing w:before="90" w:after="120"/></w:pPr><m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'+''.join(parts)+'</m:oMath></w:p>')
def inputs(doc,keys,v):doc.table([['Parametro','Valore','Unità']]+[[FIELDS[k]['label'],fmt(v[k]),FIELDS[k]['unit']] for k in keys],larghezze=[5400,2100,1400],allineamenti=['left','right','left'])
def outputs(doc,rows,r):doc.table([['Grandezza','Valore','Unità']]+[[label,fmt(r[k]),unit] for k,label,unit in rows if k in r],larghezze=[5400,2100,1400],allineamenti=['left','right','left'])
def formula_lbd(doc):
 eq(doc,sym('l_bd'),run(' = max{10ϕ; '),sym('k_lb'),run(' · '),sym('k_cp'),run(' · ϕ · '),power(run('(')+frac(sym('σ_sd'),run('435'))+run(')'), 'nσ'),run(' · '),sym('F_c'),run(' · '),sym('F_ϕ'),run(' · '),sym('F_d'),run('}  (11.3)'))
 eq(doc,sym('F_c'),run(' = '),power(run('max{')+frac(run('25'),sym('f_ck'))+run('; 0,3}'),'1/2'),run(' ; '),sym('F_ϕ'),run(' = '),power(run('max{')+frac(run('ϕ'),run('20'))+run('; 0,6}'),'1/3'),run(' ; '),sym('F_d'),run(' = '),power(run('(')+frac(run('1,5ϕ'),sym('c_d'))+run(')'),'1/2'))

def export_report(path,result):
 v=result['input'];d=DocxWriter('Verifica della lunghezza di ancoraggio delle barre','Ing. Febbo Marco')
 d.title('Verifica della lunghezza di ancoraggio delle barre')
 d.paragraph('Relazione di calcolo — '+datetime.now().strftime('%d/%m/%Y'))
 d.paragraph('La relazione verifica le lunghezze di ancoraggio delle barre dritte, dei fasci, delle pieghe e uncini e delle barre con testa secondo UNI EN 1992-1-1:2024 §§11.4.2, 11.4.3, 11.4.4 e 11.4.7. Ogni tipologia ha un proprio esito; non costituisce una verifica complessiva di tutte le disposizioni costruttive dell’elemento.')
 d.table([['Tipologia','Esito']]+[[mode.replace('diritte','dritte'),'NON DISPONIBILE' if 'error' in r else ('SODDISFATTA' if r['ok'] else 'NON SODDISFATTA')] for mode,r in result['results'].items()],larghezze=[5400,3500],allineamenti=['left','left'])
 d.heading('Dati comuni')
 confkeys=['conf','phi_t','st','phi_c','nc','nb','sc','pressure'];inputs(d,[k for k in GROUPS[0] if k not in confkeys],v)
 d.paragraph('Controllo della tensione: σsd = '+fmt(result['sigma'])+' MPa ≤ fyd = fyk/γS = '+fmt(result['fyd'])+' MPa; se non è rispettato, tutte le verifiche risultano non soddisfatte.')
 d.paragraph('Nsd è la forza sulla singola barra: la tensione σsd è conservata anche nel calcolo dei fasci. cx, cy e cs sono copriferri e interferro netti, da determinare nelle geometrie delle Figure 11.3 e 11.6. Il valore iniziale dello spessore della testa è stato assunto pari al diametro della barra; deve corrispondere al dettaglio reale.')
 d.page_break();d.heading('Confinamento e parametri di progetto');inputs(d,confkeys+GROUPS[4],v)
 d.paragraph('klb = 50 nelle situazioni persistenti e transitorie e 35 nelle situazioni accidentali, con nσ = 1,5, sono i valori raccomandati del §11.4.2(3). Eventuali valori diversi dell’Appendice Nazionale devono essere assegnati dal progettista. kcp vale 1 per aderenza buona, 1,2 per scarsa e 1,4 per esecuzione sotto bentonite o sospensioni analoghe, salvo dati specifici.')
 d.paragraph('Il beneficio del confinamento richiede le disposizioni del §11.4.2(5), con armatura che attraversi la potenziale superficie di splitting e sia posta entro la distanza netta ammessa, oppure armatura trasversale tra barra e superficie libera, o pressione esterna efficace. Se disattivato, cd,conf coincide con cd e gli incrementi non sono utilizzati.')
 eq(d,sym('ρ_conf'),run(' = '),frac(sym('n_c')+run(' · π · ')+power(sym('ϕ_c'),'2'),run('4 · ')+sym('n_b')+run(' · ϕ · ')+sym('s_c')),run('   (11.5)'))
 eq(d,sym('Δc_d'),run(' = (70 · '),sym('ρ_conf'),run(' + 12 · '),frac(sym('σ_ccd'),power(sym('f_ck'),'1/2')),run(') · ϕ'))
 eq(d,sym('c_d,conf'),run(' = min{6ϕ; min{'),sym('c_x'),run('; '),sym('c_y'),run(' + 25 · '),frac(power(sym('ϕ_t'),'2'),sym('s_t')),run('; '),frac(sym('c_s'),run('2')),run('; 3,75ϕ} + '),sym('Δc_d'),run('}  (11.4)'))
 d.page_break();d.heading('Barre dritte');d.paragraph('Calcolo secondo §11.4.2(3), senza usare la tabella semplificata. Il limite inferiore è 10ϕ. In compressione, la riduzione di 15ϕ si applica solo con distanza dell’estremità dalla superficie libera, misurata parallelamente all’asse della barra, almeno pari a 5ϕ, secondo §11.4.2(6).')
 eq(d,sym('σ_sd'),run(' = '),frac(run('1000 · ')+sym('N_sd'),sym('A_s')),run(' ; '),sym('A_s'),run(' = '),frac(run('π · ')+power(run('ϕ'),'2'),run('4')))
 d.equation('c_d = min{0,5c_s; c_x; c_y; 3,75ϕ}')
 formula_lbd(d);outputs(d,COMMON_ROWS,result['results'][MODES[0]])
 d.page_break();d.heading('Fasci di barre');inputs(d,GROUPS[1],v)
 r=result['results'][MODES[1]]
 d.paragraph('Secondo §11.4.3, l’ancoraggio di una sola barra di un fascio usa il diametro della barra; l’ancoraggio di più barre usa il diametro equivalente e i relativi copriferri. Per barre uguali ϕb = ϕ√n. La tensione assegnata resta quella della singola barra. Secondo §11.2(3) i fasci in trazione hanno al massimo 3 barre; 4 barre sono ammesse per barre verticali compresse e nelle sovrapposizioni.')
 eq(d,sym('ϕ_b'),run(' = '),power(frac(run('4 · ')+sym('A_s,tot'),run('π')),'1/2'),run('   (11.6)'))
 if 'error' in r:d.paragraph(r['error'],bold=True,color='B30000')
 else:outputs(d,[('bundle_area','Area totale fascio','mm²'),('phi_bundle','Diametro equivalente fascio','mm')]+COMMON_ROWS,r)
 d.page_break();d.heading('Pieghe e uncini');inputs(d,GROUPS[2],v);r=result['results'][MODES[2]]
 d.paragraph('Per pieghe e uncini il parametro cd segue la Figura 11.6c. Gli ancoraggi standard in trazione conformi alla Figura 11.6 possono beneficiare di una riduzione di 15ϕ, con minimo 10ϕ. Per pieghe e uncini generali in trazione la lunghezza totale è misurata lungo l’asse della barra; non si applica automaticamente la riduzione standard. In compressione contribuisce normalmente il primo tratto rettilineo proiettato; la riduzione di 15ϕ richiede tutte le superfici libere perpendicolari ad almeno 3,5ϕ, mantenendo il minimo 10ϕ.')
 d.equation('c_d = min{c_s/2; c_x; c_y; c_yb}  — Figura 11.6c')
 if v['conf']=='SI':d.equation('c_d,conf = min{6ϕ; min{c_x; c_y + 25ϕ_t²/s_t; c_s/2; c_yb} + Δc_d}  — (11.4) con c_yb al posto di 3,75ϕ')
 d.paragraph('Nel programma, per pieghe e uncini, c_yb sostituisce 3,75ϕ sia in cd (Figura 11.6c) sia in cd,conf della (11.4). La norma non indica esplicitamente come trattare cd,conf per le pieghe: la scelta resta al progettista.',size=9)
 if 'error' in r:d.paragraph(r['error'],bold=True,color='B30000')
 else:outputs(d,COMMON_ROWS,r)
 d.page_break();d.heading('Geometria delle barre con testa');inputs(d,GROUPS[3],v)
 d.paragraph('Il §11.4.7 si applica a barre con testa in trazione. Le dimensioni efficaci della testa, circolare, quadrata o rettangolare, sono limitate a quattro volte lo spessore th. Il diametro equivalente usa l’area efficace. ddg = 16 mm + Dlower ≤ 40 mm secondo §8.2.1(4). Per ad = ay la barra singola richiede ax ≥ 2ay + 1,2ϕh, il gruppo lungo bordo sx ≥ 4ay e ax ≥ 2ay. Se ax è minore di ay, le distanze vengono scambiate nella verifica, come richiesto dal §11.4.7(1). Per teste rettangolari allungate ax deve essere determinato sulla geometria della Figura 11.9c.')
 eq(d,sym('ϕ_h'),run(' = 2 · '),power(frac(sym('A_h'),run('π')),'1/2'),run('   (11.7)'))
 d.page_break();d.heading('Resistenza delle teste e lunghezza integrativa');r=result['results'][MODES[3]]
 if 'error' in r:d.paragraph(r['error'],bold=True,color='B30000')
 else:
  eq(d,sym('k_h,A'),run(' = '),frac(sym('A_h')+run(' − ')+sym('A_s'),sym('A_s')),run('   (11.9)'))
  eq(d,sym('σ′_sd'),run(' = min{'),sym('k_h,A'),run(' · '),sym('ν_part'),run(' · '),sym('f_cd'),run('; '),sym('k_h,A'),run(' · '),sym('f_cd'),run(' + '),sym('ν_part'),run(' · '),power(frac(sym('f_ck'),sym('γ_C')),'1/2'),run(' · '),sym('F_h'),run('}  (11.8)'))
  eq(d,sym('F_h'),run(' = '),frac(sym('a_d'),run('ϕ')),run(' · '),power(frac(sym('ϕ_h'),run('ϕ')),'5/6'),run(' · '),power(frac(sym('d_dg'),run('ϕ')),'1/3'))
  eq(d,sym('f_cd'),run(' = '),sym('η_cc'),run(' · '),sym('k_tc'),run(' · '),frac(sym('f_ck'),sym('γ_C')),run(' ; '),sym('η_cc'),run(' = min{1; '),power(frac(sym('f_ck,ref'),sym('f_ck')),'1/3'),run('}  (5.3), (5.4)'))
  d.paragraph('ktc va scelto secondo §5.1.6(1): il valore iniziale 1 richiede le condizioni previste per età di riferimento e applicazione del carico; negli altri casi il valore raccomandato è 0,85. Non è assunto automaticamente in funzione del solo fck.')
  d.paragraph('νpart è 11 nel calcestruzzo non fessurato e 8 nel calcestruzzo fessurato. Per il caso con distanze sufficienti ad = ay; presso un angolo ad = 0,5ay + 0,25ax − 0,3ϕh. Per il gruppo lungo bordo con interasse ridotto si applica la (11.10), entro la geometria ammessa.')
  eq(d,sym('a_d'),run(' = '),sym('a_y'),run(' · '),frac(sym('s_x')+run(' − ')+sym('ϕ_h'),run('4')+sym('a_y')+run(' − ')+sym('ϕ_h')),run(' + 0,23('),sym('a_y'),run(' − '),frac(sym('ϕ_h'),run('2')),run(') · '),frac(run('4')+sym('a_y')+run(' − ')+sym('s_x'),run('4')+sym('a_y')+run(' − ')+sym('ϕ_h')),run(' · [1 − (ϕ/ϕh)²]  (11.10)'))
  eq(d,sym('l_bd,integrativa'),run(' = max{0; 1,1['),sym('l_bd'),run('('),sym('σ_sd'),run(') − '),sym('l_bd'),run('('),sym('σ′_sd'),run(')]}  (11.11)'))
  d.paragraph('Nella (11.11) le due lunghezze lbd(σsd) e lbd(σ′sd) sono calcolate con la (11.3) senza il minimo 10ϕ, che riguarda la lunghezza finale di una barra diritta; in questo modo la differenza non si riduce quando σ′sd è piccola.',size=9)
  outputs(d,HEAD_ROWS,r)
 d.page_break();d.heading('Esiti e condizioni di applicazione')
 for mode,r in result['results'].items():
  d.heading(mode.replace('diritte','dritte'),2)
  d.paragraph('NON DISPONIBILE — '+r['error'] if 'error' in r else ('VERIFICA SODDISFATTA' if r['ok'] else 'VERIFICA NON SODDISFATTA'),bold=True,color='0A7A2A' if r.get('ok') else 'B30000')
  for a in r.get('avvisi',[]):d.paragraph('Avviso: '+a,size=9,color='B30000')
 if 'conditions' in result['results'][MODES[3]]:d.table([['Condizione del metodo semplificato','Esito']]+[[name,fmt(ok)] for name,ok in result['results'][MODES[3]]['conditions'].items()],larghezze=[5900,3000],allineamenti=['left','left'])
 d.paragraph('Il metodo semplificato per le teste sviluppa una tensione fino a 435 MPa solo quando tutte le condizioni del §11.4.7(1) sono rispettate. Il metodo dettagliato combina capacità della testa e ancoraggio integrativo della barra. Non vengono inclusi il modello raffinato del §11.4.7(5), ancoraggi post-installati, barre saldate, loop a U o sovrapposizioni. Mandrini, raggi, interferro, copriferri minimi, resistenza dell’acciaio e disposizioni costruttive devono essere verificati separatamente. Per diametri oltre 32 mm controllare le armature aggiuntive del §11.4.2(7).')
 d.heading('Riferimenti e responsabilità del progettista')
 d.paragraph('UNI EN 1992-1-1:2024 §§5.1.6, 11.4.1–11.4.4 e 11.4.7; equazioni (5.3), (5.4), (11.3)–(11.11) per i casi implementati. Verificare l’Appendice Nazionale applicabile e le condizioni di aderenza al momento del getto.')
 d.paragraph('Il sottoscritto Ing. Febbo Marco declina ogni responsabilità per i risultati forniti dal software e per il loro utilizzo; la verifica dei dati, dei calcoli e della loro idoneità al caso specifico resta a carico del progettista.',size=10)
 d.save(path)
