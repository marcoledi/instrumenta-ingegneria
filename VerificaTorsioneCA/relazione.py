from datetime import datetime
from xml.sax.saxutils import escape
from docx_writer import DocxWriter
from campi import FIELDS
from calc_engine import DERIVED,RESISTANCES,INTERACTION
import math

def fmt(v):
 if isinstance(v,bool):return 'OK' if v else 'NON OK'
 if isinstance(v,str):return v
 if not math.isfinite(v):return '∞'
 return f'{v:,.3f}'.replace(',','X').replace('.',',').replace('X','.')
def run(s):return '<m:r><m:t xml:space="preserve">'+escape(s)+'</m:t></m:r>'
def symbol(s):
 if '_' not in s:return run(s)
 b,sub=s.split('_',1);return '<m:sSub><m:e>'+run(b)+'</m:e><m:sub>'+run(sub)+'</m:sub></m:sSub>'
def frac(a,b):return '<m:f><m:num>'+a+'</m:num><m:den>'+b+'</m:den></m:f>'
def eq(doc,*parts):doc._body.append('<w:p><w:pPr><w:spacing w:before="80" w:after="120"/></w:pPr><m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'+''.join(parts)+'</m:oMath></w:p>')
def table(doc,rows,values):doc.table([['Grandezza','Valore','Unità']]+[[label,fmt(values[k]),unit] for k,label,unit in rows],larghezze=[5200,2200,1500],allineamenti=['left','right','left'])
def export_report(path,r):
 v=r['input'];d=DocxWriter('Verifica a torsione di elementi in calcestruzzo armato','Ing. Febbo Marco')
 d.title('Verifica a torsione di elementi in calcestruzzo armato')
 d.paragraph('Relazione di calcolo — '+datetime.now().strftime('%d/%m/%Y'))
 d.paragraph(r['outcome'],bold=True,color='0A7A2A' if r['ok'] else 'B30000')
 hollow=v.get('tipo_sezione','Piena')=='Cava'
 d.paragraph('La verifica riguarda una sezione rettangolare '+('cava monocellulare con quattro spessori indipendenti' if hollow else 'piena')+' allo stato limite ultimo, secondo NTC 2018 §4.1.2.3.6. Sono controllate le resistenze delle bielle, delle staffe e delle barre longitudinali, i limiti di inclinazione e l’interazione con il taglio. Il meccanismo governante è '+r['governing']+'.')
 d.heading('Azioni geometria e materiali')
 table(d,[x for x in FIELDS if x[0] in ['TEd','VEd','VRcd','theta','b','h','c','fck','alpha_cc','gamma_c','fyk','gamma_s']],v)
 if hollow:table(d,[x for x in FIELDS if x[0] in ['t_top','t_bottom','t_left','t_right']],v)
 d.paragraph('VRcd è la resistenza del calcestruzzo a taglio assegnata dal progettista mediante una verifica separata, riferita alla stessa sezione e inclinazione θ. c indica la distanza fra il bordo e il centro dell’armatura longitudinale.')
 d.paragraph('Avvertenza: la verifica a taglio che fornisce VRcd deve adottare la stessa inclinazione θ delle bielle usata nella verifica a torsione (θ = '+f"{v['theta']:g}".replace('.',',')+'°), come richiesto dalla combinazione di torsione e taglio di NTC 2018 §4.1.2.3.6. Il programma non controlla questa coerenza.',bold=True,color='B30000')
 for avviso in r.get('avvisi',[]):d.paragraph('Avviso: '+avviso,bold=True,color='B30000')
 d.page_break();d.heading('Armature del traliccio periferico')
 table(d,[x for x in FIELDS if x[0] in ['phi_s','n_s','s','phi_top','n_top','phi_bottom','n_bottom','phi_side','n_side']],v)
 d.paragraph('As è l’area efficace delle staffe per passo s. n = 1 corrisponde all’area di un braccio di una staffa chiusa. Le barre superiori e inferiori comprendono gli spigoli; le barre di parete sono aggiuntive e sono conteggiate complessivamente sulle due facce laterali.')
 d.page_break();d.heading('Grandezze derivate')
 table(d,DERIVED,r)
 d.page_break();d.heading('Modello resistente e formule delle NTC 2018')
 d.paragraph('Le NTC 2018 §4.1.2.3.6 adottano un traliccio periferico, con armature longitudinali e trasversali tese e bielle di calcestruzzo compresse. A e um si riferiscono alla fibra media del profilo periferico.')
 if hollow:
  d.equation('b_i = b − t_sx − t_dx ; h_i = h − t_sup − t_inf')
  d.equation('A_c = b · h − b_i · h_i')
  d.equation('b_m = b − (t_sx + t_dx)/2 ; h_m = h − (t_sup + t_inf)/2')
  d.equation('A = b_m · h_m ; u_m = 2(b_m + h_m)')
  d.equation('t = min(t_sup; t_inf; t_sx; t_dx)')
  d.paragraph('Le quattro pareti definiscono un unico foro rettangolare, eventualmente eccentrico. La linea media passa a metà di ciascuna parete. Il limite delle bielle è verificato assumendo lo stesso flusso torsionale T/(2A) e lo stesso angolo θ sulle pareti: governa lo spessore minimo. Questa è l’estensione geometrica del modello alle pareti differenti; non si sostituisce lo spessore reale con Ac/u o con uno spessore maggiore del calcestruzzo disponibile. t0 indica in questo caso lo spessore minimo. La prescrizione NTC t ≥ 2c è controllata su tutte le pareti: una parete più sottile è accettata con avviso e si adotta come t lo spessore minimo reale, senza incrementarlo a 2c (scelta del programma, da valutare dal progettista). Ogni parete deve comunque contenere le barre longitudinali (spessore > c + ϕ/2).')
 else:
  eq(d,symbol('t_0'),run(' = '),frac(symbol('A_c'),run('u')),run(' ;  t = max(t₀, 2c)'))
  d.equation('A = (b − t) · (h − t) ; u_m = 2 · [(b − t) + (h − t)]')
 eq(d,symbol('f_cd'),run(' = '),frac(symbol('α_cc')+run(' · ')+symbol('f_ck'),symbol('γ_c')),run(' ; '),symbol('f_yd'),run(' = '),frac(symbol('f_yk'),symbol('γ_s')))
 d.paragraph('Il valore ridotto del calcestruzzo d’anima è f′cd = 0,5·fcd, secondo il chiarimento della Circolare 21 gennaio 2019 n. 7 §C4.1.2.3.6.')
 eq(d,symbol('T_Rcd'),run(' = '),frac(run('2 · A · t · ')+symbol('f′_cd')+run(' · ctg θ'),run('1 + ctg² θ')),run('     [4.1.35]'))
 eq(d,symbol('T_Rsd'),run(' = 2 · A · '),frac(symbol('A_s'),run('s')),run(' · '),symbol('f_yd'),run(' · ctg θ     [4.1.36]'))
 eq(d,symbol('T_Rld'),run(' = 2 · A · '),frac(run('Σ')+symbol('A_l')+run(' · ')+symbol('f_yd'),symbol('u_m')),run(' · '),frac(run('1'),run('ctg θ')),run('     [4.1.37]'))
 d.equation('1 ≤ ctg θ ≤ 2,5     [4.1.38]')
 d.equation('T_Rd = min(T_Rcd, T_Rsd, T_Rld)     [4.1.39]')
 d.paragraph('Con mm e MPa le formule forniscono momenti in N·mm, convertiti in kNm dividendo per 10⁶.')
 table(d,RESISTANCES[:4],r)
 d.page_break();d.heading('Verifiche e risultati')
 d.equation('T_Rd ≥ T_Ed     [4.1.34]')
 eq(d,frac(symbol('T_Ed'),symbol('T_Rcd')),run(' + '),frac(symbol('V_Ed'),symbol('V_Rcd')),run(' ≤ 1     [4.1.40]'))
 table(d,[('index','Indice torsione TEd/TRd','-')]+INTERACTION,r)
 d.table([['Controllo','Esito'],['Resistenza a torsione',fmt(r['torsion_ok'])],['Interazione torsione e taglio',fmt(r['interaction_ok'])],['Limiti ctg θ',fmt(r['angle_ok'])],['Barre nei quattro spigoli',fmt(r['corners_ok'])],['Esito complessivo',r['outcome']]],larghezze=[5100,3800],allineamenti=['left','left'])
 d.heading('Condizioni di applicazione')
 d.paragraph('La verifica riguarda le armature assegnate alla torsione. Le NTC richiedono che le armature longitudinali necessarie alla torsione siano aggiunte a quelle richieste da flessione e sforzo normale, secondo le regole del §4.1.2.3.6. Il software non verifica autonomamente tali sollecitazioni, gli ancoraggi, le sovrapposizioni, l’interferro o tutti i dettagli costruttivi. Le staffe devono essere chiuse e le barre longitudinali devono essere contenute nel profilo periferico, con una barra in ogni spigolo.')
 d.heading('Riferimenti normativi')
 d.paragraph('D.M. 17 gennaio 2018, NTC 2018: §4.1.2.1.1.1 e §4.1.2.1.1.3 per le resistenze dei materiali; §4.1.2.3.6, equazioni [4.1.34]–[4.1.40], per la torsione. Circolare 21 gennaio 2019 n. 7, §C4.1.2.3.6, per la resistenza ridotta del calcestruzzo d’anima.')
 d.heading('Responsabilità del progettista')
 d.paragraph('Il sottoscritto Ing. Febbo Marco declina ogni responsabilità per i risultati forniti dal software e per il loro utilizzo; la verifica dei dati, dei calcoli e della loro idoneità al caso specifico resta a carico del progettista.',size=10)
 d.save(path)
