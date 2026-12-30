from campi import fmt
from mcft_iterativa import ROWS


def append_mcft(d,r):
    p=r['inputs'];m=r['mcft'];d.page_break();d.heading('SMCFT con procedimento iterativo')
    d.paragraph('È completato il procedimento semplificato di Occhiuzzi §2.5, basato su Bentz, Vecchio e Collins 2006, per un pannello con tensione trasversale fz nulla. La verifica riguarda il pannello equivalente assegnato e usa resistenze medie senza FC o coefficienti parziali. Non è la MCFT originale a 15 equazioni, una verifica normativa o un modello del degrado ciclico dell’elemento esistente.')
    d.paragraph('fx è un input indipendente, positivo a trazione: non è ricavato da NEd, MEd o dall’equilibrio a fibre. Il valore iniziale zero identifica puro taglio nel pannello, anche se altre azioni sono presenti nel modello della sezione intera. Il progettista deve scegliere fx e l’armatura rappresentativa del pannello in modo coerente con l’applicazione; l’esito del pannello non certifica questa corrispondenza.')
    d.table([['Dato del pannello','Valore','Unità']]+[[label,fmt(value),unit] for label,value,unit in [
        ('fx assegnata',p['fx_mcft'],'MPa'),('Asx assegnata 0 indica automatica',p['Asx_mcft'],'mm²'),
        ('Asx effettivamente adottata',m['Asx'],'mm²'),('εx massimo nella ricerca',p['eps_mcft_max'],'—'),
        ('fcm',p['fcm'],'MPa'),('fyx medio',p['fylm'],'MPa'),('fyz medio',p['fywm'],'MPa'),('Es',p['Es'],'MPa'),
        ('bw',m['bw'],'mm'),('z',m['z'],'mm'),('sxe',m['sxe'],'mm')]],larghezze=[5200,2400,1300],allineamenti=['left','right','left'])
    d.paragraph('Con Asx = 0 si usa l’area longitudinale efficace già calcolata entro bw nella zona tesa della sezione; in alternativa si assegna direttamente Asx del pannello. ρx = Asx/(bw z). Per le staffe circolari si conserva la trasformazione equivalente Asz = (π/2) Asw e ρz = Asz/(bw s) del modello di partenza. La trasformazione delle armature circolari è un’ipotesi geometrica del pannello equivalente. Con spirale resta richiesta la corretta interpretazione della proiezione. Il braccio z viene dal metodo selezionato; 0,9d impedisce un esito definitivo del pannello.')
    d.page_break();d.heading('Equazioni e iterazione SMCFT')
    for equation in [
        'β = [0,4 / (1 + 1500 ε_x)] [1300 / (1000 + s_xe)]',
        'θ = min{75°; (29° + 7000 ε_x)(0,88 + s_xe / 2500)}',
        'v_c = β √f_cm ; v_s,y = ρ_z f_yz cot θ',
        'v = min{v_c + v_s,y ; 0,25 f_cm} ; v_s = v − v_c',
        'f_1 = v_c / cot θ ; v_ci = v_c',
        'R_el = ρ_x E_s ε_x − f_x − v cot θ + v_c / cot θ = 0',
        'f_sx,cr = [f_x + (v + v_c) cot θ] / ρ_x ≤ f_yx',
        'R_cr = ρ_x (f_sx,cr − f_yx) = 0',
        'V_R,SMCFT = v b_w z ; UR = V_Ed / V_R,SMCFT']:
        d.equation(equation)
    d.paragraph('Si cerca prima la radice elastica fra εx = 0 ed εy = fyx/Es. Se le barre non superano lo snervamento alle fessure, il procedimento termina. Se lo snervamento locale governa o la radice elastica non è nel suo intervallo, si risolve Rcr = 0 tra εy e il limite εx assegnato. In questo secondo ramo non si impone nuovamente la chiusura elastica Es εx, come previsto dal procedimento §2.5. Le radici sono trovate per bisezione, con al più 100 iterazioni.')
    d.paragraph('Il residuo governante è espresso in MPa e viene portato entro 10⁻⁸; si ripete poi la soluzione con 10⁻¹⁰. La variazione normalizzata della resistenza deve essere ≤ 10⁻⁵; se VEd dista dalla soglia meno dell’ultima variazione di VR più 10⁻⁸ kN, l’esito resta non valutabile. La formulazione adottata copre εx non negativa: se richiede una radice negativa, un ramo non racchiuso o una transizione fuori dal campo previsto, si segnala non valutabile. Non si estrapola arbitrariamente il modello.')
    d.paragraph('Il limite v ≤ 0,25 fc è il controllo conservativo del campo compresso della procedura semplificata, non una soluzione delle 15 equazioni della teoria originale. Quando governa, la tensione trasversale mobilitata è ridotta: fsz = (v − vc)/(ρz cotθ) ≤ fyz. Senza armatura trasversale si pone ρz = 0. Con staffe sxe = 300 mm; senza staffe sxe = 35 sx/(ag + 16), con ag = 0 per fcm > 70 MPa.')
    d.page_break();d.heading('Risultati del pannello SMCFT')
    if not m.get('available'):
        d.paragraph(m['status'],bold=True);return
    d.paragraph('Ramo governante: '+m['branch']+'. La deformazione riportata è il parametro iterato alla resistenza del pannello, non la deformazione dello stato N-M assegnato.')
    d.table([['Grandezza','Valore','Unità']]+[[label,fmt(m[key]),unit] for key,label,unit in ROWS if key in m],larghezze=[5200,2400,1300],allineamenti=['left','right','left'])
    d.paragraph('Variazione normalizzata di v fra tolleranze 10⁻⁸ e 10⁻¹⁰: '+fmt(m['tolerance_change'])+'. Gli esiti usano i valori numerici completi, senza arrotondamento preventivo.')
    d.page_break();d.heading('Controlli ed esito SMCFT')
    d.table([['Controllo del pannello','Esito']]+[[label,'VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA'] for label,ok in m['checks'].items()]+[['Esito del pannello SMCFT',m['status']]],larghezze=[4400,4500],allineamenti=['left','left'])
    d.paragraph('Il controllo alle fessure usa vci = vc; sono ricostruiti gli equilibri medi e locali. La convergenza numerica è distinta dal confronto VEd ≤ VR e dai limiti di tensione. Un fallimento numerico o un dato mancante non viene trasformato in verifica positiva. L’eventuale esito soddisfatto è limitato al pannello equivalente, a fx assegnata ed al campo del procedimento semplificato.')
    d.paragraph('Riferimenti: Occhiuzzi, Prove sperimentali e modellazione del comportamento a taglio di elementi in calcestruzzo armato a sezione circolare, §2.5, figure 2.8–2.13 e formule 2.33–2.45; Bentz, Vecchio e Collins, Simplified Modified Compression Field Theory for Calculating Shear Strength of Reinforced Concrete Elements, ACI Structural Journal 103(4), 2006, 614–624, DOI 10.14359/16438.')
