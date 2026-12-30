from datetime import datetime
from docx_writer import DocxWriter
from campi import MODEL,META,PUBLIC,fmt

def tab_inputs(d,result,keys):
    d.table([['Parametro','Valore','Unità']]+[[META[k]['label'],fmt(result['inputs'][PUBLIC[k]]),META[k]['unit']] for k in keys if PUBLIC[k]!='eps_x'],larghezze=[5200,2400,1300],allineamenti=['left','right','left'])

def tab_results(d,result,sheet,rows):
    keys=[f's{sheet}_B{r}' for r in rows]
    d.table([['Grandezza','Valore','Unità']]+[[META[k]['label'],fmt(result['values'][k]),META[k]['unit']] for k in keys],larghezze=[5200,2400,1300],allineamenti=['left','right','left'])

def formulas(d,items):
    for item in items:d.equation(item)

def esporta_relazione(path,result):
    p=result['inputs'];d=DocxWriter('Verifica a taglio di sezioni circolari in calcestruzzo armato','Ing. Febbo Marco')
    d.title('Verifica a taglio di sezioni circolari in calcestruzzo armato')
    d.paragraph('Relazione di calcolo del '+datetime.now().strftime('%d/%m/%Y')+' · Costruzione: '+p.get('costruzione','Nuovo'))
    d.paragraph('La relazione confronta la resistenza della sezione nei percorsi per strutture nuove NTC18 ed EC2, per edifici e ponti esistenti secondo la Circolare 2019 e nei modelli di letteratura descritti dal documento ReLUIS coordinato da Occhiuzzi. Gli esiti sono indipendenti. Le stime di letteratura non costituiscono verifiche normative. Il percorso EC8-3 segue UNI EN 1998-3:2005 Appendice A, con i limiti e gli input esterni indicati nella sezione dedicata.')
    d.table([['Percorso','Capacità kN','Esito']]+[[x['name'],fmt(x['resistance']),x['status']] for x in result['summary']],larghezze=[3300,1600,4000],allineamenti=['left','right','left'])
    from relazione_equilibrio import append_equilibrium
    append_equilibrium(d,result)
    d.heading('Azioni assegnate')
    tab_inputs(d,result,[f's0_B{r}' for r in [4,5,6,7,8]])
    d.paragraph('Convenzione delle azioni: VEd è una grandezza non negativa in kN; NEd è positivo a compressione. Nelle formule EC2 che usano NEd positivo a trazione è applicato il cambio di segno. La luce Ls è assunta pari a |MEd/VEd| alla sezione critica; la compatibilità con le azioni deve essere verificata esternamente.')
    d.page_break();d.heading('Materiali e coefficienti')
    tab_inputs(d,result,[f's0_B{r}' for r in [11,12,14,15,16,17,20,22,24,60,78]])
    formulas(d,['f_cd,EC2 = η_cc k_tc f_ck / γ_C ; η_cc = min{1; ³√(40/f_ck)}  (5.3–5.4)',
                'f_cd,NTC = 0,85 f_ck / γ_C ; f_yd = f_yk / γ_S ; f_ywd = f_ywk / γ_S',
                'd_dg = min{40; 16 + D_lower k_ag}',
                'k_ag = 1 se f_ck ≤ 60 MPa; altrimenti (60/f_ck)²  §8.2.1(4)'])
    d.paragraph('ktc = 1 richiede le condizioni di età di riferimento e applicazione del carico del §5.1.6(1); negli altri casi il valore raccomandato è 0,85. γV e gli altri parametri vanno confrontati con l’Appendice Nazionale applicabile. Il modello usa ν ≤ 0,5 e non implementa il calcolo deformativo di ν della (8.45).')
    d.page_break();d.heading('Geometria e armature')
    tab_inputs(d,result,[f's0_B{r}' for r in [26,27,28,29,30,31,32,36,37,57]])
    formulas(d,['A_c = π D² / 4 ; A_sl = n_l π ϕ_l² / 4',
                'd = D − c − ϕ_w − ϕ_l/2 ; D_h = D − 2c − ϕ_w',
                'b_w = min{D_h; 2√[(D/2)² − (D/2 − x)²]}',
                'A_sw = π ϕ_w²/4 ; ρ_w = A_sw/(D_h s)  §8.2.3(9)',
                'z_NM = y_C − y_T ; z_auto = 0,9d ; z_man = input'])
    d.paragraph('Le barre sono distribuite uniformemente sulla circonferenza, con la prima sul lembo superiore. Asl,eff conta le barre al di sotto dell’asse neutro e con asse entro bw. Si assume che siano efficacemente ancorate oltre la sezione: per EC2 secondo §8.2.2(2), per NTC secondo §4.1.2.3.5.1. bw segue la schematizzazione geometrica assegnata; in modalità N-M l’equilibrio e la resistenza della sezione inscritta EC2 sono controllati nel modulo dedicato; negli altri modi restano esclusi. La correzione circolare Asw·bw/Dh, esplicita in EC2, è adottata anche nel traliccio NTC come specializzazione geometrica del modello, non come formula autonoma delle NTC.')
    d.page_break();d.heading('Dati per le costruzioni esistenti e la letteratura')
    tab_inputs(d,result,[f's0_B{r}' for r in [64,65,67,68,69,70,71,72,73,75,76,77]])
    formulas(d,['FC = 1,35 per LC1 ; 1,20 per LC2 ; 1,00 per LC3',
                'V_Ed,fragile = V_Ed se estremità elastiche',
                'V_Ed,fragile = (|M_R,1| + |M_R,2|) / L se plasticizzate'])
    d.paragraph('Nella formula dei momenti si usano unità coerenti: il programma converte L da mm a m. Per ponti, i momenti assegnati non devono superare quelli di snervamento secondo C8.8.5.5. Per edifici, momenti, domanda e fattore di confidenza nella domanda devono essere determinati secondo il metodo di analisi. εx SMCFT è calcolata iterativamente a partire da fx assegnata, come descritto nel capitolo dedicato.')
    d.page_break();d.heading('Grandezze derivate')
    tab_results(d,result,0,[13,18,19,23,33,34,35,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,58,59,62,66])
    d.page_break();d.heading('Strutture nuove secondo EC2')
    formulas(d,['τ_Ed = V_Ed/(b_w z)  (8.18)',
                'τ_Rdc,min = (11/γ_V) √[(f_ck/f_yd)(d_dg/d)]  (8.20)',
                'a_cs = max{L_s; d} ; a_v = √(a_cs d/4) se a_cs < 4d',
                'a_v = d negli altri casi  (8.29–8.30)',
                'k_vp = max{0,1; 1 − N_Ed d/(3 |V_Ed| a_cs)}  (8.31)',
                'τ_Rdc,base = (0,66/γ_V) ³√[100 ρ_l,eff f_ck d_dg/(a_v k_vp)]',
                'τ_Rdc = max{τ_Rdc,min; τ_Rdc,base}  (8.27), (8.20)',
                'τ_Rd,sy = (π/2) ρ_w f_ywd cot θ  (8.42); (π/2) per staffe circolari, EN 1998-3 (A.14)',
                'τ_Rd,max = ν f_cd cot θ/(1 + cot² θ)  (8.44)',
                'V_Rd,c = τ_Rdc b_w z ; V_Rd = min{τ_Rd,sy; τ_Rd,max} b_w z',
                'ρ_w,min = 0,08 √f_ck / f_ywk × k_cl  §12.2(4)',
                'k_cl = 1 (A); 0,9 (B); 0,8 (C), riduzione per classe di duttilità dell’acciaio'])
    d.paragraph('Le azioni nelle equazioni sono in N e le dimensioni in mm; la capacità è restituita in kN. Per VEd = 0 si assume kvp = 1 evitando la divisione indeterminata. L’esito con staffe richiede cotθ nel campo del §8.2.3(4), armatura minima §12.2(4) e geometria ammissibile. cotθ,max vale ordinariamente 2,5; vale 3 con σcp ≥ 3 MPa e x < 0,25d; in trazione vale max[1; 2,5 + 0,1NEd/|VEd|]. Per VEd nullo in trazione si assume il limite conservativo 1. La classe A riduce cotθ,max del 20%. Per spirali lo scostamento arctan[s/(πDh)] deve essere ≤12° per ciascun ramo, assumendo l’inclinazione media 90°, §8.2.3(13). cotθ è il valore assegnato dall’utente e il suo limite superiore non è interpolato in funzione di σcp: si usano soltanto 2,5 oppure 3 (scelta conservativa rispetto ai valori intermedi ammessi dal §8.2.3(4)). Il contributo delle staffe circolari è moltiplicato per π/2: una fessura inclinata attraversa due bracci della staffa, non perpendicolari alla fessura, con efficacia media (π/2)·Asw, come nella EN 1998-3 (A.14) e nella Circolare [C8.7.2.10]. Il coefficiente è applicato anche alla sezione inscritta della modalità Equilibrio N-M.')
    d.page_break();d.heading('Risultati del percorso EC2')
    tab_results(d,result,1,list(range(4,18)))
    if p['metodo_z']=='Automatico 0,9d' and not (result.get('inscribed') or {}).get('available',False):d.paragraph('Percorso EC2 preliminare o non disponibile: consultare i controlli di campo e la sezione dedicata.',bold=True,color='995300')
    d.paragraph('In modalità Equilibrio N-M, il modulo dedicato controlla la sezione inscritta, le due corde e l’anima secondo §8.2.3(8)-(9). Negli altri modi restano esclusi i controlli delle corde. Il percorso specifico per compressione elevata del §8.2.3(11), gli ancoraggi e i dettagli esecutivi non sono implementati; l’esito locale non costituisce una verifica completa dell’elemento.')
    d.page_break();d.heading('Strutture nuove secondo NTC18')
    formulas(d,['ρ_l = min{A_sl,eff/(b_w d); 0,02}',
                'k = min{2; 1 + √(200/d)} ; v_min = 0,035 √(k³ f_ck)',
                'σ_cp,c = min{max[N_Ed/A_c; 0]; 0,2 f_cd,NTC}',
                'v_c = (0,18/γ_C) k ³√(100ρ_l f_ck) + 0,15σ_cp,c',
                'V_Rd,c = max{v_c; v_min + 0,15σ_cp,c} b_w d  [4.1.23]',
                'A_sw,eff = A_sw b_w/D_h',
                'V_Rsd = 0,9d (π/2) (A_sw,eff/s) f_ywd cot θ  [4.1.27]; (π/2) EN 1998-3 (A.14)',
                'V_Rcd = 0,9d b_w α_c 0,5 f_cd,NTC cot θ/(1 + cot² θ)  [4.1.28]',
                'V_Rd = min{V_Rsd; V_Rcd} ; 1 ≤ cot θ ≤ 2,5  [4.1.25–29]'])
    d.paragraph('αc usa σcp = max(NEd/Ac; 0), senza applicare il limite 0,2fcd proprio della resistenza senza staffe: vale 1+σcp/fcd fino a 0,25fcd, 1,25 fino a 0,5fcd, poi max[0;2,5(1−σcp/fcd)]. In trazione assiale il percorso senza staffe è disabilitato conservativamente. Il fattore π/2 sulle staffe circolari ha la stessa origine indicata per il percorso EC2 (EN 1998-3 (A.14)); la [4.1.27] non lo prevede in modo esplicito. Armature minime, passi e condizioni per ometterle vanno verificati secondo la tipologia strutturale; il controllo minimo EC2 non è usato come sostituto di quello NTC.')
    d.page_break();d.heading('Risultati del percorso NTC18')
    tab_results(d,result,1,list(range(19,31)))
    d.page_break();d.heading('Edifici esistenti secondo la Circolare')
    formulas(d,['μ_Δ,pl = max{0; μ_Δ − 1}',
                'k_Circ = 1 − 0,05 min{5; μ_Δ,pl}  [C8.7.2.8]; 5 come EN 1998-3 (A.12)',
                'V_N = (D − x)/(2L_s) min{max[N;0]; 0,55 A_conf f_c}',
                'V_C,0 = 0,16 max{0,5;100ρ_tot} [1 − 0,16 min{5;L_s/D}] √f_c A_conf',
                'V_W,0 = (π/2) (A_sw/s) f_yw (D − 2c)  [C8.7.2.10]',
                'V_ciclica = [V_N + k_Circ(V_C,0 + V_W,0)]/γ_el',
                'V_R,comp = 0,9d b_w α_c 0,5 f_cd / 2',
                'V_R,ed = min{V_ibrido; V_R,comp}'])
    d.paragraph('Nel coefficiente della [C8.7.2.8] si adotta min(5; μΔ,pl) al posto dello 0,5 stampato nella Circolare, ritenuto un refuso: la EN 1998-3 (A.12) e il modello Biskinis–Fardis da cui la formula deriva usano 5. Con 5 la riduzione per cicli arriva al 25 % invece che al 2,5 %, a favore di sicurezza. fc e fyw sono resistenze medie divise per FC e, per elementi primari, per i coefficienti parziali. γel = 1,15 per primari e 1 per secondari. Aconf = πDh²/4. Il modello ibrido segue C8.7.2.3.5 con soglie sulla duttilità μΔ: per μΔ ≤ 2 max(Vciclica; Vtraliccio); per μΔ ≥ 3 Vciclica [C8.7.2.8]; tra 2 e 3 interpolazione lineare fra i valori ai due estremi, calcolati con lo stesso coefficiente 1 − 0,05·min(5; μΔ,pl) della [C8.7.2.8]: il risultato è continuo e non crescente con μΔ. Il percorso senza armatura trasversale non è implementato per gli edifici esistenti.')
    d.page_break();d.heading('Risultati per edifici esistenti')
    tab_results(d,result,2,list(range(8,15))+list(range(24,37)))
    d.page_break();d.heading('Ponti esistenti secondo la Circolare')
    formulas(d,['k_p = max{0,10; min[0,29; 0,29 − 0,19(μ_Δ − 1)/3]}',
                'V_C,p = 0,8 A_conf k_p √(f_cm/FC)',
                'V_N,p = max{0; N(D − x)/(2L_s)}',
                'V_S,p = (A_sw/s) (f_yw,m/FC) z',
                'V_u,p = (V_C,p + V_N,p + V_S,p)/1,25  [C8.8.5.5]'])
    d.paragraph('L’interpolazione lineare di kp tra duttilità 1 e 4 è l’ipotesi operativa del modello: la Circolare indica l’intervallo 0,29–0,10. Non si introduce il coefficiente empirico π/2 nel contributo del ponte. Proprietà medie, fattore di confidenza, momenti di snervamento e applicabilità del modello devono essere verificati dal progettista. Con il metodo Automatico 0,9d il risultato resta preliminare.')
    tab_results(d,result,2,list(range(38,44)))
    d.page_break();d.heading('EC8 3 Appendice A')
    d.paragraph('UNI EN 1998-3:2005 A.3.3.1, valutazione degli edifici esistenti. Per sezioni circolari si applicano le formule A.12 e A.14; per colonne con Lv/D ≤ 2 anche il limite A.16. La formula A.15 riguarda le pareti e non è applicata alla sezione piena circolare di questo modulo. La domanda di duttilità μΔ e i dati da analisi devono essere assegnati dal progettista.')
    formulas(d,['D_c = D − 2c − 2ϕ_w ; A_c,EC8 = π D_c² / 4',
                'f_c = f_cm / (FC γ_C,app) ; f_yw = f_yw,m / (FC γ_S,app)',
                'μ_Δ,pl = μ_Δ − 1 ; k_EC8 = 1 − 0,05 min{5; μ_Δ,pl}',
                'V_N = [(D − x)/(2L_s)] min{max(N;0); 0,55 A_c,EC8 f_c}',
                'V_C,0 = 0,16 max{0,5;100ρ_tot} [1 − 0,16 min{5;L_s/D}] √f_c A_c,EC8',
                'V_W,0 = (π/2)(A_sw/s) f_yw (D − 2c)  (A.14)',
                'V_R,A12 = [V_N + k_EC8 (V_C,0 + V_W,0)] / γ_el  (A.12)',
                'V_R,max,A16 = (4/7)[1 − 0,02 min{5;μ_Δ,pl}]/γ_el',
                '× [1 + 1,35N/(A_c,EC8 f_c)] [1 + 0,45(100ρ_tot)]',
                '× √min{40;f_c} b_w z sin(2δ) ; tanδ = D/(2L_s)  (A.16)',
                'V_R,EC8 = min{V_R,A12; V_R,max,A16 se applicabile; V_Rd,EC2:2004}'])
    d.paragraph('Con unità N, mm e MPa i contributi di resistenza sono convertiti in kN dividendo per 1000. N è posto uguale a zero in trazione. Per elementi primari γel = 1,15 e si applicano γC e γS; per secondari γel = 1 e i divisori dei materiali sono unitari, restando FC. Il nucleo EC8 usa il diametro interno Dc, distinto dal diametro medio della staffa usato negli altri percorsi.')
    d.paragraph('Il confronto con EN 1992-1-1:2004 è richiesto da A.3.3.1(4): il valore VRd,EC2:2004 deve essere fornito dall’utilizzatore, coerente con la sezione e i materiali. Non viene sostituito con EC2:2024. Se è zero, capacità governante e utilizzo restano non disponibili e l’esito è da completare. Per A.16 occorre z da equilibrio sezionale; con il metodo Automatico 0,9d l’esito resta preliminare. A.14 tratta le staffe circolari: l’applicabilità alle spirali deve essere verificata separatamente. Senza staffe il percorso non è reso disponibile. EN 1998-3:2005 riguarda edifici, non ponti.')
    d.paragraph('Tipo di elemento EC8: '+p['ec8_elemento']+' · VRd,EC2:2004 assegnato: '+fmt(p['VR_ec2_2004'])+' kN')
    d.paragraph('Con Equilibrio N-M, x e z di questo percorso sono ottenuti con i materiali propri EC8: medie/FC e coefficienti parziali per primari, sole medie/FC per secondari. Il calcolo viene ripetuto quando i materiali differiscono da quelli del modello N-M generale. Le grandezze adottate sono riportate nella tabella seguente; zero strisce indica metodo manuale o 0,9d.')
    keys=[k for k in META if k.startswith('ec8_')]
    d.table([['Grandezza','Valore','Unità']]+[[META[k]['label'],fmt(result['values'][k]),META[k]['unit']] for k in keys],larghezze=[5200,2400,1300],allineamenti=['left','right','left'])
    d.page_break();d.heading('Modello di Biskinis e Fardis')
    formulas(d,['k_BF = 1 − 0,05 min{5; μ_Δ,pl}',
                'V_R,BF = V_N + k_BF(V_C,0 + V_W,0)  ReLUIS (2.27–2.32)'])
    d.paragraph('I contributi seguono quelli esplicitati per il modello ciclico, con proprietà medie non ridotte per FC o coefficienti parziali. Il modello adottato usa l’area interna alle staffe. Il controllo del campo nel programma segue i limiti riportati nel riferimento: Ls/D tra 0,5 e 6, fc tra 13 e 113 MPa, ρl totale fra 0,55% e 5,5%, μΔ fra 1 e 9,5. Questo controllo non certifica da solo la trasferibilità del modello al caso specifico.')
    tab_results(d,result,3,list(range(11,20)))
    from relazione_mcft import append_mcft
    append_mcft(d,result)
    d.page_break();d.heading('Modello di Maddaloni Cosenza e Pecce')
    formulas(d,['V_R,wsr = 0,232 D² ³√(100ρ_l,tot f_cm)  (2.47)',
                'ρ_w,MCP = A_sw/(sD)',
                'V_R,sr = V_R,wsr (1 + 238ρ_w,MCP)  (2.48)'])
    d.paragraph('Il modello è una stima sperimentale per sezioni circolari, con resistenze medie. Non sostituisce le verifiche normative o una valutazione del campo sperimentale applicabile alla configurazione esaminata.')
    tab_results(d,result,3,list(range(36,44)))
    d.heading('Riferimenti e responsabilità del progettista')
    d.paragraph('NTC18 DM 17 gennaio 2018 §§4.1.2.3.5 e 8; Circolare 21 gennaio 2019 n.7 §§C8.7.2.3.5 e C8.8.5.5; UNI EN 1992-1-1:2024 §§5.1.6, 8.2.1–8.2.3 e 12.2; UNI EN 1998-3:2005 A.3.3.1, formule A.12, A.14 e A.16; Occhiuzzi coordinatore, Prove sperimentali e modellazione del comportamento a taglio di elementi in calcestruzzo armato a sezione circolare, §§2.3, 2.5–2.8, documento ReLUIS fornito.')
    d.paragraph('La relazione non include il dominio ultimo N-M, la flessione biaxiale, la gerarchia delle resistenze, determinazione dei momenti di estremità, capacità di rotazione, ancoraggi, interferro minimo, copriferri e dettagli esecutivi. Le geometrie, la disposizione uniforme delle barre e l’area efficace assegnate devono essere coerenti con la sezione reale.')
    d.paragraph('Il sottoscritto Ing. Febbo Marco declina ogni responsabilità per i risultati forniti dal software e per il loro utilizzo; la verifica dei dati, dei calcoli e della loro idoneità al caso specifico resta a carico del progettista.',size=10)
    d.save(path)
