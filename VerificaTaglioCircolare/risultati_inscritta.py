"""Shared output descriptions for the GUI, CSV and Word report."""
ROWS=[
 ('xsb','xsb — Altezza calotta compressa','mm'),('bw','bw — Larghezza anima inscritta','mm'),('bx','bx — Corda alla base della calotta','mm'),
 ('Ac_cap','Acc — Area netta corda compressa','mm²'),('Ast','Ast — Barre della corda tesa entro bw','mm²'),
 ('yc','yc — Asse corda compressa dal centro','mm'),('yt','yt — Asse corda tesa dal centro','mm'),('web_mid','ym — Asse medio delle corde dal centro','mm'),
 ('M_local','Mloc — Momento rispetto all’asse medio','kNm'),('z','z,EC2 — Braccio della sezione inscritta','mm'),('d','d,EC2 — Profondità della corda tesa','mm'),
 ('Nvd','NVd — Compressione longitudinale nell’anima','kN'),('Ft','Ftd — Forza nella corda tesa','kN'),('Ft_Rd','Ftd,Rd — Resistenza della corda tesa','kN'),
 ('Fc','Fcd — Forza nella corda compressa','kN'),('Fc_Rd','Fcd,Rd — Resistenza della corda compressa','kN'),
 ('tension_ratio','UR,t — Utilizzo corda tesa','—'),('compression_ratio','UR,c — Utilizzo corda compressa','—'),
 ('V_Rd_s','VRd,s — Resistenza armatura trasversale','kN'),('V_Rd_max','VRd,max — Resistenza biella compressa','kN'),
 ('V_Rd_t','VRd,t — Limite imposto dalla corda tesa','kN'),('V_min','Vmin — Limite inferiore del modello scelto','kN'),
 ('capacity','VRd — Limite superiore del modello scelto','kN'),('utilization','UR,EC2 — Utilizzo governante locale','—'),
 ('residual_N','ΔN — Residuo equilibrio incluse le corde','kN'),('residual_M','ΔM — Residuo momento incluse le corde','kNm'),
]
NOTES={
 'xsb':'EC2 §8.2.3(9), figura 8.10c. Calotta superiore con tensione uniforme non maggiore di fcd; profondità scelta numericamente nel semicerchio compresso. Non coincide con l’asse neutro x del modello a fibre.',
 'Ac_cap':'Area geometrica della calotta, sottratta l’area effettivamente intersecata dalle barre. Il contributo resistente delle barre compresse non viene utilizzato.',
 'Ast':'Somma delle barre interamente nella metà tesa ed entro la fascia bw, senza riutilizzare barre della calotta compressa. Nessuna quota di armatura è riservata all’anima.',
 'z':'Distanza fra il baricentro della calotta netta e il baricentro delle barre della corda tesa. È distinto da z,NM della sezione circolare intera.',
 'M_local':'Mloc = |MEd| − NEd·ym. La traslazione dall’asse del cerchio all’asse medio delle corde è indispensabile; NEd positivo a compressione.',
 'Ft':'EC2 (8.50)-(8.51): Ftd = Mloc/z − (NEd−NVd)/2, NVd = |VEd| cotθ. Forze in kN con unità coerenti.',
 'Fc':'EC2 (8.52): Fcd = Mloc/z + (NEd−NVd)/2. Si controlla Fcd ≤ Acc·fcd, senza contributo delle barre compresse.',
 'V_min':'Il modello scelto richiede anche VEd ≥ Vmin: il solo confronto VEd/VRd ≤ 1 non esprime tutti i controlli. L’esito include sempre entrambe le corde.',
 'capacity':'Minimo fra resistenza delle staffe, biella compressa, limite della corda tesa e limite di assenza di inversione della corda compressa, a MEd e NEd fissati.',
 'utilization':'Massimo dei rapporti domanda/capacità di corda tesa, corda compressa, armatura trasversale e biella. I controlli di campo, geometria e armatura minima concorrono separatamente all’esito.',
 'checks':'La verifica comprende il modello locale di resistenza con armatura trasversale; restano esclusi ancoraggi, sovrapposizioni, dettagli esecutivi, zone D e precompressione.',
}
