from campi import fmt
from risultati_inscritta import ROWS

def append_equilibrium(d,r):
 e=r.get('equilibrium')
 if not e:return
 p=r['inputs'];s=r.get('inscribed');d.page_break();d.heading('Equilibrio della sezione circolare N M')
 d.paragraph('Calcolo monoassiale a fibre dell’intera sezione circolare: sezioni piane, aderenza perfetta, cls teso trascurato, barre discrete e sottrazione del calcestruzzo occupato dalle barre. MEd positivo comprime il bordo superiore; per MEd negativo gli assi locali sono orientati verso il bordo inferiore. NEd è positivo a compressione.')
 d.paragraph('MEd = '+fmt(p['MEd'])+' kNm; NEd = '+fmt(p['NEd'])+' kN. fcd adottato = '+fmt(e['fcd'])+' MPa; fyd = '+fmt(e['fyd'])+' MPa. Per Nuovo si adotta il minore fra fcd NTC e fcd EC2; per Esistente si usano resistenze medie ridotte da FC e coefficienti parziali. Le altre verifiche conservano i propri materiali.')
 for f in ['ε(y) = ε_0 + κ y','N_calc = Σ σ_c A_c + Σ (σ_s − σ_c) A_s = N_Ed','M_calc = Σ σ_c A_c y + Σ (σ_s − σ_c) A_s y = M_Ed','z_NM = y_C − y_T']:
  d.equation(f)
 d.paragraph('Legame cls parabola-rettangolo, esponente 2; acciaio elastico perfettamente plastico. εc2 = '+fmt(p['eps_c2'])+'; εcu = '+fmt(p['eps_cu'])+'; |εsu| = '+fmt(p['eps_su'])+'. Modulo limitato a resistenza del cls ≤ 50 MPa, momento non nullo e asse neutro interno. Non è un dominio di capacità ultima. Le azioni assegnate devono includere imperfezioni ed effetti del secondo ordine dove richiesti.')
 d.table([['Grandezza','Valore','Unità']]+[[label,fmt(e[k]),unit] for k,label,unit in [('x','Profondità asse neutro','mm'),('z','Braccio sezione intera z,NM','mm'),('N_internal','Risultante normale interna','kN'),('M_internal','Momento interno','kNm'),('residual_N','Residuo N','kN'),('residual_M','Residuo M','kNm'),('eps_c_max','Deformazione massima cls','—'),('eps_s_max','Deformazione massima acciaio','—')]],larghezze=[5200,2400,1300],allineamenti=['left','right','left'])
 d.paragraph('L’integrazione usa un raffinamento adattivo da 240 fino a 1920 strisce con area circolare esatta. Mancata convergenza o deformazioni oltre i limiti interrompono il trasferimento dei risultati. Il successivo modello inscritto è un modello statico a corde distinto: il suo braccio z,EC2 non coincide necessariamente con z,NM.')
 d.page_break();d.heading('Controlli di convergenza numerica')
 d.paragraph('Il controllo numerico e quello resistente sono distinti. Residui N e M ammessi: 10⁻⁶ × max(1; |azione|), rispettivamente in kN e kNm. Il raffinamento richiede almeno tre discretizzazioni, variazioni normalizzate |Δq|/max(1; |q|) di x, z, C e T non maggiori di 0,1%, variazione assoluta delle deformazioni non maggiore di 10⁻⁶ e area delle barre efficaci invariata.')
 d.table([['Strisce','Variazione relativa','Variazione deformazioni']]+[[str(h['slices']),fmt(h['relative_change']) if h['relative_change'] is not None else 'Primo livello',fmt(h['strain_change']) if h['strain_change'] is not None else 'Primo livello'] for h in e['convergence_history']],larghezze=[1900,3500,3500],allineamenti=['left','right','right'])
 d.table([['Controllo N M','Esito']]+[[name,'VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA'] for name,ok in e['checks'].items()],larghezze=[4400,4500],allineamenti=['left','left'])
 if s and s.get('converged'):
  d.paragraph('La ricerca della sezione inscritta usa 160, 320, 640 e, se necessario, 1280 profondità iniziali per gruppo di barre, con raffinamento locale a ogni livello. Si richiedono almeno tre livelli, variazioni normalizzate |Δq|/max(1; |q|) non maggiori di 0,1% di utilizzo, capacità, z, bw e area della calotta, stesso gruppo di barre e stessi esiti dei controlli. La distanza di ogni utilizzo dalla soglia 1 deve superare l’ultima variazione osservata più 10⁻⁸. Questa stima di stabilità numerica non certifica l’ottimo globale della ricerca.')
  d.table([['Profondità','Variazione relativa','Esito locale']]+[[str(h['depth_steps']),fmt(h['relative_change']) if h['relative_change'] is not None else 'Primo livello',h['status']] for h in s['convergence_history']],larghezze=[1500,2600,4800],allineamenti=['left','right','left'])
 d.paragraph('Deformazioni oltre i limiti producono una verifica N M non soddisfatta. Mancata convergenza, valori non finiti, esito non stabilizzato vicino alla soglia o ramo fisico non implementato producono un risultato non valutabile o non disponibile, mai una verifica positiva. Gli esiti non sono arrotondati prima del confronto.')
 d.page_break();d.heading('Sezione inscritta e corde secondo EC2')
 d.paragraph('Riferimenti: UNI EN 1992-1-1:2024 §8.2.3(8)-(9), formule (8.42)-(8.44), (8.50)-(8.52), figura 8.10c e armatura minima §12.2(4). Si considera una calotta compressa a tensione uniforme ≤ fcd, un’anima rettangolare interna al cerchio e una corda tesa composta dalle barre completamente nella metà tesa e dentro bw. Non si utilizzano barre compresse nella resistenza della calotta, né barre longitudinali d’anima aggiuntive.')
 d.paragraph('La ricerca numerica seleziona una calotta nel semicerchio compresso e un gruppo discreto di barre tese, riducendo l’utilizzo massimo locale. Si sottrae l’area effettivamente intercettata delle barre dalla calotta. Le estremità del rettangolo d’anima sono contenute nel cerchio e bw ≤ Dh. È una scelta di modello statico resistente; la ricerca non certifica il massimo globale della capacità.')
 for f in ['y_m = (y_c + y_t) / 2 ; z_EC2 = y_c − y_t',
           'M_loc = |M_Ed| − N_Ed y_m',
           'N_Vd = |V_Ed| cot θ  (8.50)',
           'F_td = M_loc / z_EC2 − (N_Ed − N_Vd) / 2  (8.51)',
           'F_cd = M_loc / z_EC2 + (N_Ed − N_Vd) / 2  (8.52)',
           'N_calc = F_cd − F_td + N_Vd = N_Ed',
           'M_calc = F_cd y_c − F_td y_t + N_Vd y_m = |M_Ed|',
           'F_td ≤ A_st f_yd ; F_cd ≤ A_cc f_cd',
           'V_Rd,s = [A_sw / (D_h s)] f_ywd cot θ b_w z_EC2',
           'V_Rd,max = [ν f_cd / (cot θ + tan θ)] b_w z_EC2']:
  d.equation(f)
 d.paragraph('Le formule delle corde sono scritte con NEd positivo a compressione. Mloc include la traslazione dal centro del cerchio all’asse medio delle corde; senza questa traslazione non si ricostruisce correttamente il momento esterno. Le unità sono N, mm e MPa, con risultati finali in kN e kNm.')
 d.paragraph('Il modello esclude inversioni di forza nelle corde, casi senza armatura trasversale, precompressione, zone D, torsione e fori. Se la compressione richiede §8.2.3(11), l’esito è non disponibile. Per costruzioni esistenti è un confronto resistente con i materiali selezionati e non sostituisce i percorsi Circolare ed EC8-3; quest’ultimo richiede ancora il confronto EC2:2004 esterno.')
 d.page_break();d.heading('Risultati della sezione inscritta')
 if not s:
  d.paragraph('Modello non attivato.');return
 rows=[['Grandezza','Valore','Unità']]+[[label,fmt(s[k]),unit] for k,label,unit in ROWS if k in s]
 d.table(rows,larghezze=[5200,2400,1300],allineamenti=['left','right','left'])
 d.paragraph('UR è il massimo utilizzo di corda tesa, corda compressa, staffe e biella, non il semplice VEd/VRd. Il limite VRd è riferito al modello scelto a NEd e MEd fissati; occorre rispettare anche Vmin, tutti i controlli di campo e i limiti geometrici.')
 d.heading('Esiti dei controlli locali')
 d.table([['Controllo','Esito']]+[[name,'VERIFICA SODDISFATTA' if ok else 'VERIFICA NON SODDISFATTA'] for name,ok in s['checks'].items()]+[['Esito locale sezione inscritta',s['status']]],larghezze=[4300,4600],allineamenti=['left','left'])
 d.paragraph('L’esito riguarda il modello locale di resistenza. Ancoraggi, sovrapposizioni, dettagli esecutivi, resistenza globale, stabilità, deformazioni e duttilità dell’elemento restano da verificare separatamente. Un esito non soddisfatto riguarda il modello e la geometria ricercati, senza dimostrare l’assenza di ogni altra soluzione resistente.')
 d.page_break()
