"""Relazione Word autonoma con dati, formule, riferimenti normativi e risultati."""
import math
from datetime import datetime
from docx_writer import DocxWriter
from calc_engine import K1_STAFFE, K2_STAFFE, COEFFICIENTI, TIPI_STAFFE

AUTORE = 'Ing. Febbo Marco'


def fmt(value, dec=3):
    if value is None: return '—'
    if isinstance(value, bool): return 'SI' if value else 'NO'
    if isinstance(value, (int, float)):
        return f'{value:.{dec}f}'.replace('.', ',') if math.isfinite(value) else 'Non finito'
    return str(value)


FIELDS = {
    'forma': ('Forma della mensola', '—'), 'b': ('b — larghezza della mensola', 'mm'),
    'hc': ('hc — altezza al filo del pilastro', 'mm'), 'hb': ('hb — altezza al bordo libero', 'mm'),
    'L': ('L — sbalzo', 'mm'), 'L1': ('L1 — tratto ad altezza piena', 'mm'),
    'ac': ('ac — distanza del carico dal filo del pilastro', 'mm'),
    'lc': ('lc — lunghezza della piastra di carico', 'mm'), 'bc': ('bc — larghezza della piastra di carico', 'mm'),
    's': ('s — quota di HEd sopra l’estradosso', 'mm'), 'd1': ('d′ — baricentro del tirante dall’estradosso', 'mm'),
    'VEd': ('VEd — carico verticale di progetto', 'kN'), 'HEd': ('HEd — azione orizzontale (+ trazione)', 'kN'),
    'fck': ('fck — resistenza caratteristica cls', 'MPa'), 'alpha_cc': ('αcc — coefficiente di lunga durata', '—'),
    'gamma_c': ('γC — coefficiente parziale cls', '—'), 'fyk': ('fyk — snervamento acciaio', 'MPa'),
    'gamma_s': ('γS — coefficiente parziale acciaio', '—'), 'coeff': ('Coefficienti ν, ν′', '—'),
    'n_t': ('n — barre del tirante', '—'), 'phi_t': ('ϕ — barre del tirante', 'mm'),
    'tipo_staffe': ('Tipo di staffe', '—'), 'n_st': ('n — staffe', '—'), 'phi_st': ('ϕ — staffe', 'mm'),
    'bracci': ('n — bracci per staffa', '—')}

RISULTATI = [
    ('fcd', 'fcd — resistenza di progetto cls', 'MPa'), ('fyd', 'fyd — resistenza di progetto acciaio', 'MPa'),
    ('nu1', 'ν′ — coefficiente per i nodi', '—'), ('nu', 'ν — coefficiente per il puntone', '—'),
    ('a5', 'a5 — larghezza del nodo 2', 'mm'), ('a', 'a — braccio del carico', 'mm'),
    ('e', 'e — eccentricità dovuta a HEd', 'mm'), ('a_p', 'a′ — braccio di calcolo', 'mm'),
    ('d', 'd — altezza utile', 'mm'), ('z', 'z — braccio interno', 'mm'), ('a4', 'a4 — altezza del nodo 2', 'mm'),
    ('tan_theta', 'tanθ = z / a′', '—'), ('theta', 'θ — inclinazione adottata del puntone', '°'),
    ('Fc4', 'Fc4 — corrente compresso', 'kN'), ('Ft', 'Ft — forza nel tirante', 'kN'), ('Fc', 'Fc — forza nel puntone', 'kN'),
    ('sigma_rd2', 'σRd,max — nodo 2 (CCC)', 'MPa'), ('a3', 'a3 — faccia del puntone al nodo 2', 'mm'),
    ('sc3', 'σc3 — nodo 2, faccia del puntone', 'MPa'), ('sc4', 'σc4 — nodo 2, faccia orizzontale', 'MPa'),
    ('sigma_rd1', 'σRd,max — nodo 1 (CCT)', 'MPa'), ('FEd', 'FEd — risultante sulla piastra', 'kN'),
    ('alpha', 'α — inclinazione della risultante', '°'), ('a1', 'a1 — faccia della piastra', 'mm'),
    ('u', 'u = 2 d′', 'mm'), ('beta', 'β', '°'), ('a2', 'a2', 'mm'), ('a_star', 'a* — faccia del puntone al nodo 1', 'mm'),
    ('sc1', 'σc1 — nodo 1, faccia della piastra', 'MPa'), ('sc2', 'σc2 — nodo 1, faccia del puntone', 'MPa'),
    ('As', 'As — tirante fornito', 'mm²'), ('As_req', 'As,req — tirante richiesto', 'mm²'),
    ('VRdc', 'VRd,c — taglio resistente del cls', 'kN'), ('V1', 'V′Ed — quota al traliccio 1', 'kN'),
    ('V2', 'V″Ed — quota al traliccio 2', 'kN'), ('Fwd', 'Fwd — forza nelle staffe', 'kN'),
    ('Asw_min', 'Asw,min — staffe minime', 'mm²'), ('Asw_req', 'Asw,req — staffe richieste', 'mm²'),
    ('Asw', 'Asw — staffe fornite', 'mm²'), ('VRd_max', 'VRd,max — compressione del puntone', 'kN')]


def export_report(path, r):
    v = r['inp']
    d = DocxWriter('Verifica di mensola tozza in c.a.', AUTORE)
    d.title('Verifica di mensola tozza in c.a.')
    d.paragraph('Relazione di calcolo · modello tirante-puntone', align='center')
    d.paragraph(AUTORE + ' · ' + datetime.now().strftime('%d/%m/%Y %H:%M'), align='center')
    d.heading('Esito del calcolo')
    d.paragraph('VERIFICA SODDISFATTA' if r['ok'] else 'VERIFICA NON SODDISFATTA', bold=True,
                color='08752A' if r['ok'] else 'B30000')
    d.paragraph('Sfruttamento massimo ' + fmt(100 * r['eta_max'], 1) + ' % — ' + r['governa'] + '.')
    d.paragraph('La mensola è verificata con un modello tirante-puntone secondo NTC 2018 §4.1.2.3.7, '
                'adottando i criteri di UNI EN 1992-1-1:2005 Appendice J.3 (figura J.5) e §6.5 per tiranti, '
                'puntoni e nodi. Sono verificati il tirante, i nodi 1 (CCT, sotto la piastra) e 2 (CCC, nel '
                'pilastro), la compressione del puntone e le armature secondarie.')
    for a in r['avvisi']:
        d.paragraph('Avviso: ' + a, color='B30000')
    tab = [['Verifica', 'Sollecitazione', 'Resistenza', 'Unità', 'Sfruttamento', 'Esito']]
    for t in r['verifiche']:
        dec = 0 if t['unita'] == 'mm²' else (3 if t['key'] == 'gerarchia' else 2)
        tab.append([t['label'], fmt(t['domanda'], dec), fmt(t['capacita'], dec), t['unita'],
                    fmt(100 * t['eta'], 1) + ' %', 'OK' if t['ok'] else 'NON OK'])
    d.table(tab, larghezze=[3400, 1300, 1300, 800, 1200, 1000])

    def inputs(keys):
        d.table([['Grandezza', 'Valore', 'Unità']] + [[FIELDS[k][0], fmt(v[k]), FIELDS[k][1]] for k in keys],
                larghezze=[5850, 1850, 1300])
    d.page_break(); d.heading('Geometria e azioni')
    keys = ['forma', 'b', 'hc'] + (['hb'] if v['forma'] != 'Rettangolare' else []) + ['L'] + \
        (['L1'] if v['forma'] == 'Con smusso' else []) + ['ac', 'lc', 'bc', 's', 'd1', 'VEd', 'HEd']
    inputs(keys)
    d.paragraph('HEd è positiva se di trazione (diretta verso l’esterno della mensola). Ritiro, variazioni '
                'termiche e attrito dell’appoggio vanno compresi nel valore di HEd assegnato.')
    d.heading('Materiali e armature')
    inputs(['fck', 'alpha_cc', 'gamma_c', 'fyk', 'gamma_s', 'coeff', 'n_t', 'phi_t', 'tipo_staffe', 'n_st', 'phi_st', 'bracci'])

    ntc = v['coeff'] == COEFFICIENTI[0]
    r_t = fmt(r['tan_eff'], 3)
    if r['orizzontali']:
        staffe = ('Staffe orizzontali' + (' (a_c ≤ 0,5 h_c, scelta automatica)' if v['tipo_staffe'] == TIPI_STAFFE[0]
                                          else ' (tipo imposto dal progettista)'),
                  'V′_Ed = (4 − tanθ)/(tanθ + 3) · V_Ed;  V″_Ed = (2 tanθ − 1)/(tanθ + 3) · V_Ed;  F_wd = V″_Ed / tanθ;  '
                  'A_sw,min = %s · A_s' % fmt(K1_STAFFE, 2),
                  'tanθ = %s è il valore adottato, limitato a 2,5. Ripartizione fra due tralicci (Model Code 1990 '
                  '§6.8.2.2.1, come dichiarato dal modello di riferimento); minimo da EC2 J.3(2).' % r_t)
    else:
        staffe = ('Staffe verticali' + (' (a_c > 0,5 h_c, scelta automatica)' if v['tipo_staffe'] == TIPI_STAFFE[0]
                                        else ' (tipo imposto dal progettista)'),
                  'F_wd = V_Ed · (2/tanθ − 1)/3 ≥ 0;   A_sw,min = %s · V_Ed / f_yd  se  V_Ed > V_Rd,c' % fmt(K2_STAFFE, 1),
                  'tanθ = %s è il valore adottato, limitato a 2,5. Minimo da EC2 J.3(3). '
                  'A_sw,req = max(F_wd / f_yd; A_sw,min).' % r_t)
    d.page_break(); d.heading('Formule di calcolo')
    for title, formula, ref in [
        ('Resistenze dei materiali', 'f_cd = α_cc · f_ck / γ_C;    f_yd = f_yk / γ_S', 'Coefficienti assegnati dal progettista.'),
        ('Coefficienti di riduzione',
         'ν′ = min(0,83; 1 − f_ck/250);  ν = 0,6 · (1 − f_ck/250)' if ntc else 'ν′ = 1 − f_ck/250;  ν = 0,6 · (1 − f_ck/250)',
         'Opzione NTC: ν′ = 0,83 come valore dell’Appendice nazionale (da confermare), non oltre la (6.57N) di '
         'UNI EN 1992-1-1 (governa per f_ck > 42,5 MPa); ν dalla (6.6N), che è il coefficiente della (6.5) usata per V_Rd,max '
         '(lo 0,5 di NTC 2018 §4.1.2.3.5.2 appartiene alla [4.1.28] e non viene combinato con la (6.5)). '
         'Opzione EC2: espressioni (6.57N) e (6.6N).'),
        ('Resistenza dei nodi', 'σ_Rd,max,2 = k1 · ν′ · f_cd  (k1 = 1,0);    σ_Rd,max,1 = k2 · ν′ · f_cd  (k2 = 0,85)',
         'UNI EN 1992-1-1 §6.5.4(4), espressioni (6.60) nodo compresso e (6.61) nodo compresso-teso.'),
        ('Geometria del traliccio',
         'a5 = V_Ed / (b · σ_Rd,max,2);  a = a_c + a5/2;  e = (d′ + s) · H_Ed / V_Ed;  a′ = a + e;  d = h_c − d′;  z = 0,8 · d;  a4 = 2 · (d − z)',
         'Figura J.5. Il braccio z = 0,8 d è un’ipotesi del modello adottato.'),
        ('Inclinazione del puntone', 'tanθ = z / a′,  con  1,0 ≤ tanθ ≤ 2,5',
         'UNI EN 1992-1-1 Appendice J.3(1): per tanθ > 2,5 si adotta 2,5; per tanθ < 1 o a_c ≥ z la mensola non è tozza.'),
        ('Forze nelle aste', 'F_c4 = V_Ed / tanθ;    F_t = F_c4 + H_Ed;    F_c = V_Ed / sinθ', 'Equilibrio del nodo 1.'),
        ('Nodo 2 (CCC)', 'a3 = a5 · sinθ + a4 · cosθ;   σ_c3 = F_c / (a3 · b);   σ_c4 = F_c4 / (a4 · b)',
         'Verifiche σ_c3, σ_c4 ≤ σ_Rd,max,2; la faccia verticale σ_c5 = V_Ed/(a5 · b) è verificata per costruzione.'),
        ('Nodo 1 (CCT)',
         'F_Ed = √(V_Ed² + H_Ed²);  α = arctan(H_Ed/V_Ed);  a1 = l_c · cosα;  u = 2d′;  β = arctan[(u − a1 sinα)/(a1 cosα)];  a2 = (u − a1 sinα)/sinβ;  a* = a2 · sin(θ + β)',
         'σ_c1 = F_Ed/(a1 · b_n1) ≤ σ_Rd,max,1;  σ_c2 = F_c/(a* · b_n1) ≤ σ_Rd,max,1;  b_n1 = min(b_c; b).'),
        ('Tirante', 'A_s,req = F_t / f_yd  ≤  A_s', 'UNI EN 1992-1-1 §6.5.3; NTC 2018 §4.1.2.3.7. Con F_t ≤ 0 il '
         'modello di J.3 non è applicabile.'),
        staffe,
        ('Gerarchia delle resistenze', 'λ_y : F_t(λ_y · V_Ed; λ_y · H_Ed) = A_s · f_yd;   max η(nodi, puntone)|λ_y < 1',
         'NTC 2018 §4.1.2.3.7: R_s < (R_n, R_c). Le azioni sono amplificate con rapporto H_Ed/V_Ed costante '
         'fino allo snervamento del tirante; a quel livello nodi e puntone devono avere sfruttamento minore di 1. '
         'λ_y = %s; sfruttamento dei compressi = %s.' % (fmt(r['lambda_y'], 3), fmt(r['eta_gerarchia'], 3))),
        ('Taglio del calcestruzzo',
         'V_Rd,c = max{[0,18 · k · (100 ρ1 f_ck)^(1/3) / γ_C + 0,15 σ_cp]; v_min + 0,15 σ_cp} · b · d',
         'NTC 2018 [4.1.23] con k = 1 + √(200/d) ≤ 2, ρ1 ≤ 0,02, v_min = 0,035 k^1,5 f_ck^0,5, σ_cp = −H_Ed/(b h_c) ≤ 0,2 f_cd; '
         'nullo con H_Ed di trazione (§4.1.2.3.5.1).'),
        ('Compressione del puntone', 'V_Ed ≤ 0,5 · b · d · ν · f_cd',
         'UNI EN 1992-1-1 §6.2.2(6), espressione (6.5).')]:
        d.heading(title, 2); d.equation(formula); d.paragraph(ref, size=9)

    d.page_break(); d.heading('Risultati intermedi')
    rows = [['Grandezza', 'Valore', 'Unità']]
    for key, label, unit in RISULTATI:
        rows.append([label, fmt(r[key]), unit])
    d.table(rows, larghezze=[5850, 1850, 1300])
    d.paragraph('Staffe adottate nel calcolo: ' + ('orizzontali' if r['orizzontali'] else 'verticali') + '.')

    d.heading('Limiti del modulo')
    d.paragraph('Non sono verificati dal programma: ancoraggio e piegatura del tirante (EC2 §8.4 e J.3(4)), '
                'copriferro e dettagli costruttivi, pressione localizzata e apparecchio d’appoggio (EC2 §6.7), '
                'fatica (NTC 2018 §4.1.2.3.8), verifica del pilastro. Della gerarchia Rs < (Rn, Rb, Rc) di '
                'NTC 2018 §4.1.2.3.7 il programma controlla tirante, nodi e puntone; la resistenza Rb '
                'dell’ancoraggio non è verificata. La forma della mensola '
                'interviene solo nei controlli geometrici e negli schemi: il traliccio usa hc al filo del pilastro.')
    d.heading('Responsabilità del progettista')
    d.paragraph('Il progettista è responsabile della correttezza dei dati inseriti, della scelta del modello e della '
                'verifica dell’attendibilità e dell’applicabilità dei risultati al caso specifico. L’autore del '
                'software declina ogni responsabilità per l’utilizzo dei risultati forniti.')
    d.save(str(path))
