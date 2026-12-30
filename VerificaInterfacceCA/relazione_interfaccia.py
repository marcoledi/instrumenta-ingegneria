"""Relazione Word autonoma con formule e riferimenti normativi."""
import math
from datetime import datetime
from pathlib import Path
from docx_writer import DocxWriter
from calc_engine_interfaccia import LIMITI_NON_IMPLEMENTATI

def fmt(value):
 if value is None:return '—'
 if isinstance(value,bool):return 'SI' if value else 'NO'
 if isinstance(value,(int,float)):
  return f'{value:.3f}'.replace('.',',') if math.isfinite(value) else 'Non finito'
 return str(value)
FIELDS={
 'v_direct':('τEdi diretto — tensione assegnata','MPa'),'VEd':('VEd — taglio di progetto','kN'),
 'a':('a — lunghezza superficie in x','mm'),'b':('b — lunghezza superficie in y','mm'),
 'beta':('βnew — quota di taglio trasferita','—'),'bi':('bi — larghezza efficace interfaccia','mm'),
 'h':('h — altezza assegnata per il calcolo di d','mm'),'c_eff':('c_eff — copriferro netto per d','mm'),'z':('z — braccio interno della sezione composta (0 = 0,9 d)','mm'),'s':('s — passo delle staffe','mm'),
 'sigma_n':('σn — tensione normale positiva a compressione','MPa'),
 'fck':('fck — resistenza minima dei calcestruzzi','MPa'),'ktc':('ktc — effetto dei carichi di lunga durata (5.3)','—'),'k_denti':('Ai,denti/Ai — quota di area dei denti (superficie dentata)','—'),
 'gamma_c':('γC — coefficiente parziale calcestruzzo','—'),
 'fyk':('fyk — resistenza caratteristica acciaio','MPa'),'gamma_s':('γS — coefficiente parziale acciaio','—'),
 'surface':('Classe di rugosità della superficie','—'),'phi':('ϕ — diametro armatura attraversante','mm'),
 'n':('n — spinotti totali o bracci efficaci per passo','—'),'alpha':('α — inclinazione rispetto all’interfaccia','°'),
 'nx':('nx — colonne di spinotti in x','—'),'ny':('ny — righe di spinotti in y','—'),
 'sx':('sx — passo spinotti in x','mm'),'sy':('sy — passo spinotti in y','mm')}
RESULTS=[('Ai_lorda','Ai,lorda — area geometrica di interfaccia','mm²'),('Ai','Ai — area di interfaccia adottata','mm²'),('Asi','Asi — area efficace di armatura','mm²'),('rho','ρi — rapporto di armatura','—'),('d','d — altezza resistente assegnata','mm'),('z','z — braccio interno adottato','mm'),('eta_cc','ηcc — coefficiente (5.4)','—'),('fcd','fcd — resistenza di progetto cls','MPa'),('fyd','fyd — resistenza di progetto acciaio','MPa'),('cv1','cv1 — coefficiente coesivo','—'),('mu','μv — coefficiente di attrito','—'),('tau_E','τEdi — tensione di progetto','MPa'),('cohesion','Contributo coesivo','MPa'),('friction','Contributo di attrito','MPa'),('steel','Contributo armatura','MPa'),('tau_R','τRdi — resistenza adottata','MPa'),('tau_max','τRdi,max — limite superiore','MPa'),('VR','VRdi — taglio resistente','kN'),('index','τEdi / τRdi — indice di utilizzo','—'),('Asi_req','Asi,req — armatura richiesta','mm²'),('Asi_lim','Asi,lim — armatura massima (α > 90°)','mm²'),('n_req','n,req — spinotti minimi con ϕ assegnato','—'),('s_max','smax — passo massimo con n e ϕ assegnati','mm')]

def export_report(path,values,mode,result):
 d=DocxWriter('Verifica delle interfacce tra calcestruzzi','Ing. Febbo Marco')
 d.title('Verifica delle interfacce tra calcestruzzi')
 d.paragraph('Relazione di calcolo · '+('Superficie con spinotti' if mode=='surface' else 'Trave con staffe a passo'),align='center')
 d.paragraph('Ing. Febbo Marco · '+datetime.now().strftime('%d/%m/%Y %H:%M'),align='center')
 d.heading('Esito del calcolo')
 d.paragraph('VERIFICA SODDISFATTA' if result['ok'] and result['upper_ok'] else 'VERIFICA NON SODDISFATTA',bold=True,color='08752A' if result['ok'] and result['upper_ok'] else 'B30000')
 d.paragraph('Verifica del trasferimento di taglio tra calcestruzzi gettati in tempi diversi secondo UNI EN 1992-1-1:2024 §8.2.6. La resistenza è valutata con armatura adeguatamente ancorata ai due lati dell’interfaccia, secondo la formula 8.76. Il documento riporta dati assegnati, ipotesi e risultati.')
 d.heading('Azioni e geometria')
 def inputs(keys):d.table([['Grandezza','Valore','Unità']]+[[FIELDS[k][0],fmt(values[k]),FIELDS[k][1]] for k in keys],larghezze=[5850,1850,1300])
 inputs(['v_direct','VEd','sigma_n']+(['a','b'] if mode=='surface' else ['beta','bi','h','c_eff','z','s']))
 d.paragraph('La tensione diretta, se maggiore di zero, prevale su quella ricavata dal taglio. Il valore fck deve rappresentare il minore dei calcestruzzi a contatto.')
 if mode=='beam':d.paragraph('La sagoma a I della trave in c.a.p. è illustrativa e non entra nei calcoli. Il braccio interno è valutato con i dati assegnati, d = h − c_eff, e non è ricavato dalle proporzioni del disegno. Nella (8.75) z è il braccio della sezione composta: se non assegnato (z = 0) si adotta z = 0,9 d, approssimazione accettabile per travi rettangolari; con soletta di secondo getto sottile e asse neutro nella soletta il braccio reale può discostarsi e va assegnato dal progettista.' + (' Adottato z = 0,9 d.' if not values.get('z') else ' Adottato z assegnato.'))
 d.page_break();d.heading('Materiali e armatura di connessione')
 inputs(['fck','ktc','gamma_c','fyk','gamma_s','surface','k_denti','phi','alpha','n']+(['nx','ny','sx','sy'] if mode=='surface' else []))
 if mode=='surface':d.paragraph('Griglia centrata: n = nx · ny. La sezione A–A rappresenta una sola riga con nx spinotti; la pianta rappresenta l’insieme delle ny righe. I passi sono misurati tra gli assi.')
 else:d.paragraph('n indica il numero di bracci efficaci che attraversano l’interfaccia per ciascun passo s. La pianta rappresenta i singoli bracci su un tratto longitudinale di 1000 mm, ripetuti al passo s assegnato. La sezione trasversale mostra una sola posizione di staffatura.')
 d.paragraph('Gli spinotti e i bracci sono assunti tutti efficaci e ancorati per sviluppare fyd. La verifica delle lunghezze di ancoraggio non è svolta da questo modulo. Le eventuali trazioni normali richiedono armatura aggiuntiva. Le classi di rugosità e i coefficienti seguono la tabella 8.2 della norma.')
 d.page_break();d.heading('Formule di calcolo')
 for title,formula,reference in [
 ('Resistenze dei materiali','f_cd = η_cc · k_tc · f_ck / γ_C;    η_cc = (f_ck,ref / f_ck)^(1/3) ≤ 1;    f_yd = f_yk / γ_S','UNI EN 1992-1-1:2024 §5.1.6(1), formule 5.3 e 5.4, con f_ck,ref = 40 MPa e k_tc da Nota (1,00 oppure 0,85) salvo Appendice Nazionale.'),
 ('Area di interfaccia','A_i = k_denti · a · b' if mode=='surface' else 'A_i = k_denti · b_i · s;    d = h − c_eff;    z assegnato oppure z = 0,9 · d','Geometria della superficie o area per passo di staffatura. Per la superficie dentata i coefficienti si applicano all’area dei denti (tabella 8.2 nota b, figure 8.14 e 8.15c): k_denti = A_i,denti / A_i; per le altre superfici k_denti = 1.'),
 ('Area e rapporto di armatura','A_si = n · π · ϕ² / 4;    ρ_i = A_si / A_i','UNI EN 1992-1-1:2024 §8.2.6(5).'),
 ('Tensione di progetto','τ_Edi = V_Ed · 1000 / A_i' if mode=='surface' else 'τ_Edi = β_new · |V_Ed| · 1000 / (z · k_denti · b_i)','Formula 8.74 per superficie; formula 8.75 per interfaccia longitudinale.'),
 ('Resistenza di interfaccia','τ_Rdi,base = c_v1 · √f_ck / γ_C + μ_v · σ_n,eff + ρ_i · f_yd · (μ_v · sinα + cosα)','Formula 8.76 e tabella 8.2. σn,eff = max(0; min(σn; 0,60 fcd)); con σn < 0 si pone cv1 = 0.'),
 ('Limite superiore','τ_Rdi,max = max(0; 0,30 · f_cd + ρ_i · f_yd · cosα)','Formula 8.76. τRdi = min(τRdi,base; τRdi,max), con resistenza non negativa. Limiti di α da §8.2.6(5): 35° ≤ α ≤ 135°, superficie molto liscia α ≤ 90°.'),
 ('Condizione di verifica','τ_Edi ≤ τ_Rdi;    η = τ_Edi / τ_Rdi ≤ 1','Formula 8.73. Il limite superiore è controllato anche separatamente.')]:
  d.heading(title,2);d.equation(formula);d.paragraph(reference,size=9)
 d.page_break();d.heading('Risultati della verifica')
 rows=[['Grandezza','Valore','Unità']]
 for key,label,unit in RESULTS:
  if result.get(key) is None:continue
  val=f'{result[key]:.6f}'.replace('.',',') if key=='rho' else fmt(result[key])
  if key=='max_value':label='Ai,max — area limite' if mode=='surface' else 'smax — passo limite';unit='mm²' if mode=='surface' else 'mm'
  rows.append([label,val,unit])
 d.table(rows,larghezze=[5850,1850,1300])
 d.paragraph('Asi,req è il minimo valore di armatura che soddisfa insieme la condizione di resistenza e il limite superiore della formula 8.76. Con α > 90° il limite superiore decresce con ρi e può esistere un valore massimo Asi,lim. Per la superficie con spinotti n,req è il numero minimo di spinotti del diametro assegnato; per la trave smax è il passo massimo con n e ϕ assegnati (τEdi non dipende dal passo). Un trattino indica un valore non richiesto o non ottenibile.')
 for a in result.get('avvisi',[]):d.paragraph('Avviso: '+a,size=9)
 d.paragraph('Esito interfaccia: '+('SODDISFATTA' if result['ok'] else 'NON SODDISFATTA')+' · Limite superiore: '+('SODDISFATTO' if result['upper_ok'] else 'NON SODDISFATTO'),bold=True)
 d.heading('Limiti di applicazione')
 for x in LIMITI_NON_IMPLEMENTATI:d.paragraph('– '+x,size=9)
 d.heading('Responsabilità del progettista')
 d.paragraph('Il progettista è responsabile della correttezza dei dati inseriti, della scelta del modello e della verifica dell’attendibilità e dell’applicabilità dei risultati al caso specifico. L’autore del software declina ogni responsabilità per l’utilizzo dei risultati forniti.')
 d.save(str(path))
