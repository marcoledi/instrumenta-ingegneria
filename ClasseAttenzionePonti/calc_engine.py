# -*- coding: utf-8 -*-
"""Motore di calcolo della Classe di Attenzione (CdA) dei ponti esistenti.

Riferimento: Istruzioni Operative per l'applicazione delle Linee Guida per la classificazione
e gestione del rischio dei ponti esistenti (ANSFISA), Revisione 1, parere C.S.LL.PP. n. 17
del 24/07/2025 (file Istr.Operative_LG_Ponti_ANSFISA_rev_04_08_2025.pdf), Capitolo 4.

Il metodo è per "classi e operatori logici" (§4.1): non si calcolano termini numerici,
salvo i parametri d'ingresso espressamente previsti (somma P della Tab. 4.16-4.17,
fattori Ca e Cg di §4.5.1, indice IEL di §4.5.1).

Tabelle e diagrammi di flusso sono trascritti dal PDF; le celle unite delle Tab. 4.10,
4.18, 4.22, 4.27, 4.28 e 4.29 sono state lette rilevando i bordi delle celle sulla pagina.
"""

class InputError(Exception):
    pass


# Classi, dalla più bassa alla più alta (§4: 5 classi)
CLASSI = ('Bassa', 'Medio-Bassa', 'Media', 'Medio-Alta', 'Alta')
LIVELLI_DIFETTOSITA = ('Basso', 'Medio-Basso', 'Medio', 'Medio-Alto', 'Alto')   # Tab. 4.5 e 4.14
B, MB, M, MA, A = range(5)


def nome(i):
    return CLASSI[i]


def _idx(valore, elenco=CLASSI, cosa='classe'):
    try:
        return elenco.index(valore)
    except ValueError:
        raise InputError(f'{cosa} non valida: {valore!r}')


def _su(i, n=1):
    """Aumenta (o diminuisce) di n livelli restando fra Bassa e Alta (§4: CdA fra Bassa e Alta)."""
    return max(B, min(A, i + n))


def _tab(righe):
    """Trasforma righe di sigle in indici di classe."""
    mappa = {'B': B, 'MB': MB, 'M': M, 'MA': MA, 'A': A}
    return [[mappa[s] for s in r.split()] for r in righe]


# --------------------------------------------------------------------------------------
# Tabelle di combinazione: TAB[c1][c2][c3] con indici di classe (0 = Bassa ... 4 = Alta).
# Le colonne sono sempre ordinate Alta, Medio-Alta, Media, Medio-Bassa, Bassa come nel PDF;
# _combina() gestisce il rovesciamento.
# --------------------------------------------------------------------------------------

# Tab. 4.10 - CdA strutturale-fondazionale (usata anche per sismica §4.3.5 e idraulica §4.5.4)
# chiave: pericolosità; righe: vulnerabilità Alta..Bassa; colonne: esposizione Alta..Bassa
TAB_4_10 = {
    A:  _tab(['A A A A A', 'A A MA MA MA', 'A MA MA M M', 'MA M M M M', 'MA M M MB MB']),
    MA: _tab(['A A A A A', 'A MA MA MA M', 'MA MA M M M', 'M M M MB MB', 'M M MB MB B']),
    M:  _tab(['A A A A A', 'MA MA MA M M', 'MA M M M M', 'M M M MB MB', 'M M MB B B']),
    MB: _tab(['A A A A A', 'MA MA M M M', 'MA M M MB MB', 'M M MB MB B', 'M MB MB B B']),
    B:  _tab(['A A A A A', 'MA M M M MB', 'M M M MB B', 'M M MB B B', 'MB MB B B B']),
}

# Tab. 4.18 - CdA frane; chiave: suscettibilità; righe: vulnerabilità; colonne: esposizione
TAB_4_18 = {
    A:  _tab(['A A A MA MA', 'A A MA MA MA', 'A MA MA MA MA', 'MA MA MA MA M', 'MA MA MA M M']),
    MA: _tab(['A MA MA MA MA', 'MA MA MA MA M', 'MA MA MA M M', 'MA MA M M M', 'MA M M M M']),
    M:  _tab(['MA MA MA M M', 'MA MA M M M', 'MA M M M M', 'M M M M MB', 'M M M MB MB']),
    MB: _tab(['MA M M M M', 'M M M M MB', 'M M M MB MB', 'M M MB MB MB', 'M MB MB MB MB']),
    B:  _tab(['M M M MB MB', 'M M M MB MB', 'M MB MB MB MB', 'MB MB MB MB B', 'MB MB MB B B']),
}

# Tab. 4.28 - CdA complessiva; chiave: CdA strutturale-fondazionale; righe: CdA sismica;
# colonne: CdA idraulica e frane
TAB_4_28 = {
    A:  _tab(['A A A A A'] * 5),
    MA: _tab(['A A MA MA MA', 'A MA MA MA M', 'MA MA MA M M', 'MA MA M M M', 'MA M M M M']),
    M:  _tab(['A MA MA M M', 'MA MA M M M', 'MA M M M M', 'M M M M MB', 'M M M MB MB']),
    MB: _tab(['MA M M M M', 'M M M M MB', 'M M M MB MB', 'M M MB MB MB', 'M MB MB MB MB']),
    B:  _tab(['M M M MB MB', 'M M MB MB MB', 'M MB MB MB MB', 'MB MB MB MB B', 'MB MB B B B']),
}

# Tab. 4.29 - CdA idraulica e frane; righe: CdA idraulica; colonne: CdA frane
TAB_4_29 = _tab(['A A MA MA M', 'A MA MA M M', 'MA MA M M MB', 'MA M M MB MB', 'M M MB MB B'])

# Tab. 4.27 - CdA per fenomeni erosivi; righe: erosione localizzata; colonne: generalizzata
TAB_4_27 = _tab(['A A A A A', 'A A A MA MA', 'A A MA M M', 'A MA M MB MB', 'A MA M MB B'])

# Tab. 4.22 - pericolosità per erosione generalizzata; righe: Ca >35, 25-35, 15-25, 10-15, <10 %;
# colonne: Cg >45, 35-45, 25-35, 15-25, <15 %
TAB_4_22 = _tab(['A A A A A', 'A A MA MA MA', 'A A MA M M', 'A MA M MB MB', 'A MA M MB B'])


def _combina(tab2, riga, colonna):
    """Legge una tabella 5x5 con righe e colonne ordinate da Alta a Bassa."""
    return tab2[A - riga][A - colonna]


# --------------------------------------------------------------------------------------
# Diagrammi di flusso (Figure 4.2-4.8), trascritti come tabelle di passaggio
# --------------------------------------------------------------------------------------

PERIODI = ('Prima del 1945', 'Dal 1945 al 1980', 'Dopo il 1980')

# Fig. 4.2, colonna "Rapidità di evoluzione del degrado": difettosità attuale -> corretta
FIG_4_2_RAPIDITA = {
    MA: {0: MA, 1: MA, 2: A},
    M:  {0: MB, 1: M, 2: MA},
    MB: {0: B, 1: MB, 2: M},
    B:  {0: B, 1: B, 2: MB},
}
# Fig. 4.2, colonna "Norma di progettazione" (classi A, B, C)
FIG_4_2_NORMA = {
    A:  {'A': A, 'B': A, 'C': A},
    MA: {'A': A, 'B': MA, 'C': M},
    M:  {'A': MA, 'B': M, 'C': MB},
    MB: {'A': M, 'B': MB, 'C': B},
    B:  {'A': B, 'B': B, 'C': B},
}
# Fig. 4.2, colonna "Schema statico, materiale, luce": [classe Tab. 4.6 Bassa..Alta]
FIG_4_2_SCHEMA = {
    A:  [M, MA, MA, A, A],
    MA: [M, M, MA, MA, MA],
    M:  [MB, M, M, MA, MA],
    MB: [B, MB, MB, M, M],
    B:  [B, B, B, MB, MB],
}
# Fig. 4.5, colonna "Livello di difettosità": classe dopo i criteri di progettazione ->
# [difettosità Basso..Alto]
FIG_4_5_DIFETTOSITA = {
    A:  [M, MA, MA, A, A],
    MA: [MB, M, MA, MA, A],
    M:  [MB, M, M, MA, A],
    MB: [MB, MB, M, M, A],
    B:  [B, B, MB, M, MA],
}

# Tab. 4.2/4.3 - pericolosità strutturale: classe strada -> [frequenza Alta, Media, Bassa]
CLASSI_STRADA = {
    'A - nessuna limitazione (carichi NTC)': (A, A, MA),
    'B - limitazione a 44 t': (A, MA, M),
    'C - limitazione a 26 t': (MA, M, MB),
    'D - limitazione a 8,0 t': (M, MB, B),
    'E - limitazione a 3,5 t': (B, B, B),
}

# Tab. 4.6 - classe di vulnerabilità per schema statico, materiale e luce
# valori per L <= 5 m, 5 < L < 15 m, 15 <= L < 25 m, L >= 25 m
SCHEMA_APPOGGIATE = 'Travate appoggiate'
SCHEMA_CONTINUE = 'Travate continue / Telaio'
SCHEMA_ARCO_MASSICCIO = 'Arco massiccio'
SCHEMA_ARCO_SOTTILE = 'Arco sottile'
SCHEMA_GERBER = 'Travate Gerber / stampella con travi tampone'
SCHEMA_SOLETTA_APP = 'Soletta appoggiata'
SCHEMA_SOLETTA_INC = 'Soletta incastrata'
SCHEMA_ALTRO = 'Altro (classe motivata dal valutatore)'
MAT_CA, MAT_CAP, MAT_ACC, MAT_MET, MAT_LEGNO, MAT_MISTO, MAT_MUR = (
    'C.a.', 'C.a.p.', 'Acciaio', 'Metallo (ponti storici)', 'Legno', 'Misto acciaio-c.a.', 'Muratura')

TAB_4_6 = {
    SCHEMA_APPOGGIATE: {MAT_CA: (MB, M, MA, A), MAT_CAP: (MB, M, M, MA), MAT_ACC: (B, MB, M, MA),
                        MAT_MET: (MB, M, MA, A), MAT_LEGNO: (M, MA, A, A), MAT_MISTO: (MB, M, MA, A)},
    SCHEMA_CONTINUE: {MAT_CA: (B, MB, M, MA), MAT_CAP: (B, MB, M, M), MAT_ACC: (B, B, MB, M),
                      MAT_MET: (B, MB, M, MA), MAT_MISTO: (B, MB, M, MA)},
    SCHEMA_ARCO_MASSICCIO: {MAT_MUR: (B, MB, MB, M), MAT_CA: (B, MB, M, M)},
    # Istr. 4.2.2.6: arco sottile in acciaio come travate continue/telaio in acciaio
    SCHEMA_ARCO_SOTTILE: {MAT_CA: (MB, M, M, MA), MAT_ACC: (B, B, MB, M)},
    SCHEMA_GERBER: {MAT_CA: (MA, A, A, A), MAT_CAP: (MA, MA, MA, A), MAT_ACC: (M, MA, MA, A),
                    MAT_MET: (MA, MA, A, A), MAT_MISTO: (MA, A, A, A)},
    SCHEMA_SOLETTA_APP: {MAT_CA: (MB, M, MA, A)},
    SCHEMA_SOLETTA_INC: {MAT_CA: (B, MB, M, MA)},
}
SCHEMI = tuple(TAB_4_6) + (SCHEMA_ALTRO,)
MATERIALI = (MAT_CA, MAT_CAP, MAT_ACC, MAT_MET, MAT_LEGNO, MAT_MISTO, MAT_MUR)

# Istr. 4.3.3.1: schema isostatico/iperstatico ai fini della Tab. 4.13
SCHEMA_ISOSTATICO = {SCHEMA_APPOGGIATE: True, SCHEMA_GERBER: True, SCHEMA_SOLETTA_APP: True,
                     SCHEMA_CONTINUE: False, SCHEMA_ARCO_MASSICCIO: False, SCHEMA_SOLETTA_INC: False}

# Tab. 4.13 - [isostatico L<=20, isostatico L>20, iperstatico L<=20, iperstatico L>20]
TAB_4_13 = {
    ('C.A.', True): (M, MA, B, MB), ('C.A.', False): (MA, A, MB, M),
    ('C.A.P.', True): (M, MA, None, None), ('C.A.P.', False): (MA, A, MB, M),
    ('Muratura', True): (None, None, B, MB), ('Muratura', False): (None, None, MB, M),
    ('Acciaio', True): (MB, MB, B, B), ('Acciaio', False): (M, M, MB, MB),
}
# Istr. 4.3.3.1bis: materiale dell'impalcato; legno, metallo storico e misto come acciaio
MATERIALE_4_13 = {MAT_CA: 'C.A.', MAT_CAP: 'C.A.P.', MAT_MUR: 'Muratura', MAT_ACC: 'Acciaio',
                  MAT_MET: 'Acciaio', MAT_LEGNO: 'Acciaio', MAT_MISTO: 'Acciaio'}

CATEGORIE_PROGETTO = ('I categoria', 'II categoria')
ENTI = ('Alta', 'Media', 'Bassa')                                       # Tab. 4.9
SOTTOSUOLI = ('A', 'B', 'C', 'D', 'E')
TOPOGRAFIE = ('T1', 'T2', 'T3', 'T4')
TIPI_FRANA = ('Riconosciuta', 'Potenziale')
STATI_ATTIVITA = {'Attiva / altamente critica': 5, 'Inattiva / critica': 3,
                  'Stabilizzata / scarsamente critica': 1}                    # Tab. 4.16
VELOCITA = {'Estremamente/molto rapida (V > 3 m/min)': 5,
            'Rapida (1,8 m/h < V <= 3 m/min)': 4,
            'Moderata (13 m/mese < V <= 1,8 m/h)': 3,
            'Lenta (1,6 m/anno < V <= 13 m/mese)': 2,
            'Estremamente/molto lenta (V < 1,6 m/anno)': 1}                  # Tab. 4.16
MAGNITUDO = {'Estremamente/molto grande (M > 10^6 m³)': 15,
             'Grande (2,5·10^5 < M <= 10^6 m³)': 12,
             'Media (10^4 < M <= 2,5·10^5 m³)': 9,
             'Piccola (10^2 < M <= 10^4 m³)': 6,
             'Molto piccola (M <= 10^2 m³)': 3}                               # Tab. 4.16
AFFIDABILITA = ('Limitata', 'Buona')                                     # Fig. 4.7
MITIGAZIONE = ('Assenti', 'Monitorato', 'Stabilizzato')                  # Fig. 4.7
INTERFERENZA = ('Totale', 'Parziale', 'Zona di approccio')               # Fig. 4.8
CORSI_ACQUA = ('Principale non arginato con FP2 e FP3 (Tab. 4.20)',
               'Secondario, arginato o con il solo FP2 (Tab. 4.21)')
SEDIMENTI = ('Assenti', 'Significativi', 'Accentuati')                   # Tab. 4.24
VEGETALE = ('Assente', 'Significativo', 'Di notevole dimensione')        # Tab. 4.24
FONDAZIONI = ('Superficiali', 'Profonde')                                # Tab. 4.25-4.26
ABBASSAMENTO = ('Assente', 'Presente', 'Molto accentuato')               # Tab. 4.25-4.26, Istr. 4.5.2.2

DEFAULT_INPUTS = dict(
    # anagrafica (solo relazione)
    nome_opera='Ponte di esempio', strada='', progressiva='', comune='', note='',
    # geometria e struttura
    schema=SCHEMA_APPOGGIATE, materiale=MAT_CA, n_campate=3, campate_meccanismo=1,
    luce_max=20.0, luce_media=20.0, arco_sottile_isostatico=False,
    classe_46_manuale='Media', classe_413_manuale='Media',
    # difettosità (scelte dal progettista, Tab. 4.5 e 4.14)
    difettosita='Medio', difettosita_sismica='Medio',
    # rapidità di evoluzione del degrado e norma di progettazione
    anno_costruzione=1970, anno_intervento=0, anno_progetto=1970,
    categoria_progetto='II categoria', classe_norma_C_forzata=False,
    # pericolosità strutturale
    classe_strada='A - nessuna limitazione (carichi NTC)', veicoli_commerciali=500.0,
    # esposizione
    tgm=12000.0, pedoni=False, alternative=False, ente='Media', merci_pericolose=False,
    strategica=False,
    # opzioni delle Istruzioni Operative ("si può", scelte dal progettista)
    io_4220=False, io_4228=False, io_4242=False,
    # sismica
    ag=0.15, topografia='T1', sottosuolo='C', elementi_vuln_sismica=False,
    progetto_sismico=False, io_4321=False, io_4352=False,
    # frane
    frane_assenti=True, tipo_frana='Riconosciuta', stato_attivita='Inattiva / critica',
    velocita='Lenta (1,6 m/anno < V <= 13 m/mese)', magnitudo='Media (10^4 < M <= 2,5·10^5 m³)',
    affidabilita='Limitata', mitigazione='Assenti', fondazioni_frane_superficiali=True,
    elementi_sismici_in_frane=True, interferenza='Parziale',
    # idraulica
    idraulica_assente=False, corso_acqua=CORSI_ACQUA[1], FP2=1.10, FP3=2.00, io_451bis=False,
    sedimenti='Significativi', vegetale='Assente', bacino=250.0,
    Wa=40.0, Wal=6.0, Wg=0.0, Wgl=0.0, fondazioni='Superficiali', abbassamento='Assente',
    curvatura=False, a_pila=1.20, df=2.00, ds_roccia=0.0, detriti=False, divagazione=False,
    protezione_piede=False, briglia=False,
    presunti=[],
)

TESTI = ('nome_opera', 'strada', 'progressiva', 'comune', 'note')
BOOLEANI = tuple(k for k, v in DEFAULT_INPUTS.items() if isinstance(v, bool))
NUMERI = tuple(k for k, v in DEFAULT_INPUTS.items() if isinstance(v, (int, float)) and not isinstance(v, bool))


# --------------------------------------------------------------------------------------
# Funzioni di supporto
# --------------------------------------------------------------------------------------

def _num(inp, k):
    try:
        return float(inp[k])
    except (TypeError, ValueError):
        raise InputError(f'Valore numerico non valido per {k}')


def _bool(inp, k):
    v = inp[k]
    if isinstance(v, str):
        return v.strip().lower() in ('1', 'si', 'sì', 'true', 'vero')
    return bool(v)


def periodo_degrado(anno):
    """§4.2.2 'Rapidità di evoluzione del degrado': prima del 1945, tra 1945 e 1980, dopo il 1980."""
    if anno < 1945:
        return 0
    if anno <= 1980:
        return 1
    return 2


def classe_norma(anno, categoria, luce):
    """Istr. Op. 4.2.2.4bis, tabelle 'LUCI < 10 m' e 'LUCI >= 10 m'."""
    cat1 = categoria == 'I categoria'
    if luce < 10:
        if anno < 1952:
            return 'A'
        if cat1:
            return 'B' if anno <= 1990 else 'C'
        if anno < 1990:
            return 'A'
        return 'B' if anno < 2005 else 'C'
    if anno < 1952:
        return 'A'
    if cat1:
        return 'B' if anno <= 2005 else 'C'
    if anno < 1990:
        return 'A'
    return 'B' if anno < 2008 else 'C'


def classe_tab_4_6(schema, materiale, luce, manuale):
    if schema == SCHEMA_ALTRO:
        return _idx(manuale, cosa='Classe Tab. 4.6 scelta dal valutatore')
    riga = TAB_4_6[schema].get(materiale)
    if riga is None:
        raise InputError(f'Tab. 4.6: combinazione "{schema}" - "{materiale}" non prevista. '
                         'Usare lo schema "Altro" con classe motivata (Istr. Op. 4.2.2.6)')
    if luce <= 5:
        return riga[0]
    if luce < 15:
        return riga[1]
    if luce < 25:
        return riga[2]
    return riga[3]


def classe_tab_4_13(inp, schema, materiale, n_campate, luce):
    if schema == SCHEMA_ALTRO:
        return _idx(inp['classe_413_manuale'], cosa='Classe Tab. 4.13 scelta dal valutatore'), 'scelta dal valutatore'
    if schema == SCHEMA_ARCO_SOTTILE:
        iso = _bool(inp, 'arco_sottile_isostatico')          # Istr. Op. 4.3.3.1
    else:
        iso = SCHEMA_ISOSTATICO[schema]
    mat = MATERIALE_4_13[materiale]                            # Istr. Op. 4.3.3.1bis
    singola = n_campate == 1
    if mat == 'C.A.P.' and singola and not iso:
        mat = 'C.A.'                                           # Istr. Op. 4.3.3.1bis
    col = (0 if iso else 2) + (0 if luce <= 20 else 1)
    v = TAB_4_13[(mat, singola)][col]
    if v is None:
        raise InputError(f'Tab. 4.13: combinazione non prevista ({mat}, '
                         f'{"isostatico" if iso else "iperstatico"}). Usare lo schema "Altro"')
    descr = (f'{mat}, {"singola campata" if singola else "multi-campata"}, '
             f'{"isostatico" if iso else "iperstatico"}, L {"≤" if luce <= 20 else ">"} 20 m')
    return v, descr


class _Registro:
    """Raccoglie i passaggi del percorso logico, per la GUI e la relazione."""

    def __init__(self):
        self.passi = []

    def __call__(self, voce, valore, rif):
        self.passi.append((voce, valore if isinstance(valore, str) else nome(valore), rif))
        return valore


# --------------------------------------------------------------------------------------
# Esposizione (comune a tutti i rischi)
# --------------------------------------------------------------------------------------

def _esposizione(inp, reg):
    tgm = _num(inp, 'tgm')
    luce_media = _num(inp, 'luce_media')
    if tgm < 0:
        raise InputError('Il TGM non può essere negativo')
    if luce_media <= 0:
        raise InputError('La luce media della campata deve essere maggiore di zero')
    # Tab. 4.7
    liv_tgm = 0 if tgm >= 25000 else (1 if tgm > 10000 else 2)      # Alta, Media, Bassa
    reg('Livello di TGM', ('Alto', 'Medio', 'Basso')[liv_tgm] + f' ({tgm:,.0f} veicoli/giorno)'.replace(',', '.'),
        'Tab. 4.7')
    # §4.2.3: grande luce > 50 m, media luce 20-50 m, piccola luce <= 20 m
    liv_luce = 0 if luce_media > 50 else (1 if luce_media > 20 else 2)
    reg('Luce media della campata', ('Grande luce', 'Media luce', 'Piccola luce')[liv_luce], '§4.2.3')
    tab_4_8 = ((A, MA, M), (MA, M, MB), (M, MB, B))
    e = reg('Classe da TGM e luce media', tab_4_8[liv_luce][liv_tgm], 'Tab. 4.8')
    if _bool(inp, 'pedoni'):
        e = reg('Transito pedonale significativo (+1 livello)', _su(e), '§4.2.3')
    # Fig. 4.3: alternative stradali, poi ente scavalcato
    if e != A and not _bool(inp, 'alternative'):
        e = reg('Assenza di alternative stradali (+1 livello)', _su(e), 'Fig. 4.3')
    else:
        reg('Alternative stradali', 'presenti' if _bool(inp, 'alternative') else 'assenti, classe già Alta', 'Fig. 4.3')
    ente = _idx(inp['ente'], ENTI, 'Classe ente scavalcato')
    if ente == 0:
        e = _su(e)
    elif ente == 2:
        e = _su(e, -1)
    e = reg(f'Ente scavalcato di classe {ENTI[ente]} → classe di esposizione', e, 'Fig. 4.3, Tab. 4.9')
    return e


def _esposizione_emergenza(e_sf, inp, reg, rif):
    """Fig. 4.6: classe di esposizione corretta per la strategicità dell'opera."""
    if _bool(inp, 'strategica'):
        return reg('Opera strategica (+1 livello)', _su(e_sf), rif)
    return reg('Opera non strategica', e_sf, rif)


# --------------------------------------------------------------------------------------
# §4.2 CdA strutturale e fondazionale
# --------------------------------------------------------------------------------------

def _strutturale(inp, geo):
    reg = _Registro()
    # Pericolosità: Tab. 4.3 e 4.4
    veicoli = _num(inp, 'veicoli_commerciali')
    if veicoli < 0:
        raise InputError('Il numero di veicoli commerciali non può essere negativo')
    freq = 0 if veicoli >= 700 else (1 if veicoli > 300 else 2)
    reg('Frequenza veicoli commerciali per corsia', ('Alta', 'Media', 'Bassa')[freq], 'Tab. 4.4')
    if inp['classe_strada'] not in CLASSI_STRADA:
        raise InputError('Classe della strada non valida')
    p = reg('Classe di pericolosità', CLASSI_STRADA[inp['classe_strada']][freq], 'Tab. 4.2, Tab. 4.3')

    # Vulnerabilità: Fig. 4.2
    d = _idx(inp['difettosita'], LIVELLI_DIFETTOSITA, 'Livello di difettosità')
    reg('Livello di difettosità attuale', LIVELLI_DIFETTOSITA[d], 'Tab. 4.5')
    s46 = classe_tab_4_6(geo['schema'], geo['materiale'], geo['luce_max'], inp['classe_46_manuale'])
    reg('Classe da schema statico, materiale e luce', s46, 'Tab. 4.6')
    if geo['campate_meccanismo'] > 3:
        s46 = reg('Più di 3 campate coinvolte nel meccanismo di collasso (+1 livello)', _su(s46),
                  '§4.2.2, Istr. Op. 4.2.2.7')
    if d == A:
        v = reg('Difettosità Alta: classe di vulnerabilità', A, 'Fig. 4.2')
    else:
        anno_rif = geo['anno_intervento'] if geo['anno_intervento'] > 0 else geo['anno_costruzione']
        per = periodo_degrado(anno_rif)
        if d == B and per == 2 and _bool(inp, 'io_4220'):
            d1 = reg('Rapidità del degrado non considerata (Basso, dopo il 1980)', B, 'Istr. Op. 4.2.2.0')
        else:
            d1 = FIG_4_2_RAPIDITA[d][per]
            reg(f'Rapidità del degrado ({PERIODI[per]}, anno {anno_rif}) → difettosità corretta',
                LIVELLI_DIFETTOSITA[d1], 'Fig. 4.2, §4.2.2')
        if _bool(inp, 'classe_norma_C_forzata'):
            cn = 'C'
            reg('Classe della norma di progettazione', 'C (adeguamento o verifica positiva dal 2005)',
                'Istr. Op. 4.2.2.4')
        else:
            cn = classe_norma(geo['anno_progetto'], inp['categoria_progetto'], geo['luce_max'])
            reg('Classe della norma di progettazione',
                f'{cn} ({inp["categoria_progetto"]}, anno {geo["anno_progetto"]})', 'Istr. Op. 4.2.2.4bis')
        d2 = FIG_4_2_NORMA[d1][cn]
        reg('Difettosità corretta per la norma di progettazione', LIVELLI_DIFETTOSITA[d2], 'Fig. 4.2')
        v = reg('Classe di vulnerabilità', FIG_4_2_SCHEMA[d2][s46], 'Fig. 4.2')
        # Istr. Op. 4.2.2.8: solo ponti progettati con norme dal 2005 in poi (classe C), scelta del 19/12/2026
        if _bool(inp, 'io_4228') and cn == 'C' and geo['anno_progetto'] >= 2005 and d in (B, MB):
            v = reg('Ponte progettato con norme dal 2005, documentazione completa: vulnerabilità', B,
                    'Istr. Op. 4.2.2.8')
        elif _bool(inp, 'io_4228'):
            reg('Istr. Op. 4.2.2.8 non applicabile (richiede progetto dal 2005, classe C, difettosità '
                'Bassa o Medio-Bassa)', 'non applicata', 'Istr. Op. 4.2.2.8')

    e = _esposizione(inp, reg)
    cda = _combina(TAB_4_10[p], v, e)
    reg('CdA strutturale e fondazionale', cda, 'Tab. 4.10')
    if _bool(inp, 'io_4242'):
        cda = reg('Verifica §8.3 NTC 2018 con esito positivo: CdA', B, 'Istr. Op. 4.2.4.2 e 4.2.4.3')
    return dict(P=p, V=v, E=e, CdA=cda, passi=reg.passi)


# --------------------------------------------------------------------------------------
# §4.3 CdA sismica
# --------------------------------------------------------------------------------------

def _sismica(inp, geo, e_sf):
    reg = _Registro()
    ag = _num(inp, 'ag')
    if ag < 0:
        raise InputError('ag non può essere negativa')
    t4 = _idx(inp['topografia'], TOPOGRAFIE, 'Categoria topografica') == 3
    if ag >= 0.25:
        p = A
    elif ag >= 0.15:
        p = A if t4 else MA
    elif ag >= 0.10:
        p = MA if t4 else M
    elif ag >= 0.05:
        p = M if t4 else MB
    else:
        p = MB if t4 else B
    reg(f'Classe da ag = {ag:.3f} g e {inp["topografia"]}'.replace('.', ','), p, 'Tab. 4.12')
    if ag < 0.05 and _bool(inp, 'io_4321'):
        p = reg('ag < 0,05 g: classe di pericolosità', B, 'Istr. Op. 4.3.2.1')
    else:
        suolo = _idx(inp['sottosuolo'], SOTTOSUOLI, 'Categoria di sottosuolo')
        if suolo >= 2:
            p = reg(f'Sottosuolo {SOTTOSUOLI[suolo]} (+1 livello) → classe di pericolosità', _su(p), 'Fig. 4.4')
        else:
            p = reg(f'Sottosuolo {SOTTOSUOLI[suolo]} → classe di pericolosità', p, 'Fig. 4.4')

    s, descr = classe_tab_4_13(inp, geo['schema'], geo['materiale'], geo['n_campate'], geo['luce_max'])
    reg(f'Classe da schema, luce e materiale ({descr})', s, 'Tab. 4.13')
    if _bool(inp, 'elementi_vuln_sismica'):
        s = reg('Elementi di vulnerabilità sismica presenti (+1 livello)', _su(s), '§4.3.3, Istr. Op. 4.3.3.1ter')
    if s != A and not _bool(inp, 'progetto_sismico'):
        s = reg('Criteri di progettazione non sismici (+1 livello)', _su(s), 'Fig. 4.5, Istr. Op. 4.3.3.2')
    else:
        reg('Criteri di progettazione', 'sismici' if _bool(inp, 'progetto_sismico') else 'non sismici, classe già Alta',
            'Fig. 4.5')
    d = _idx(inp['difettosita_sismica'], LIVELLI_DIFETTOSITA, 'Livello di difettosità sismica')
    reg('Livello di difettosità (ai fini sismici)', LIVELLI_DIFETTOSITA[d], 'Tab. 4.14')
    v = reg('Classe di vulnerabilità', FIG_4_5_DIFETTOSITA[s][d], 'Fig. 4.5')
    e = _esposizione_emergenza(e_sf, inp, reg, 'Fig. 4.6')
    reg('Classe di esposizione', e, 'Fig. 4.6')
    cda = _combina(TAB_4_10[p], v, e)
    reg('CdA sismica', cda, 'Tab. 4.10, §4.3.5')
    if _bool(inp, 'io_4352'):
        cda = reg('Ponte adeguato sismicamente (valutazione accurata): CdA', B, 'Istr. Op. 4.3.5.2')
    return dict(P=p, V=v, E=e, CdA=cda, passi=reg.passi)


# --------------------------------------------------------------------------------------
# §4.4 CdA frane
# --------------------------------------------------------------------------------------

def _frane(inp, geo, e_sf):
    reg = _Registro()
    if _bool(inp, 'frane_assenti'):
        reg('Rischio frane ritenuto assente: CdA frane', B, '§4.4.2, Istr. Op. 4.4.2.2')
        return dict(P=None, V=None, E=None, CdA=B, passi=reg.passi, assente=True)
    for k, dd in (('stato_attivita', STATI_ATTIVITA), ('velocita', VELOCITA), ('magnitudo', MAGNITUDO)):
        if inp[k] not in dd:
            raise InputError(f'Valore non valido per {k}')
    _idx(inp['tipo_frana'], TIPI_FRANA, 'Tipo di frana')
    pa, pv, pm = STATI_ATTIVITA[inp['stato_attivita']], VELOCITA[inp['velocita']], MAGNITUDO[inp['magnitudo']]
    ptot = pa + pm + pv
    sigla = 'PA' if inp['tipo_frana'] == 'Riconosciuta' else 'PC'
    reg(f'P = {sigla} + PM + PV = {pa} + {pm} + {pv}', str(ptot), 'Tab. 4.16')
    s = A if ptot >= 20 else MA if ptot >= 16 else M if ptot >= 12 else MB if ptot >= 8 else B
    reg('Instabilità di versante', s, 'Tab. 4.17')
    aff = _idx(inp['affidabilita'], AFFIDABILITA, 'Affidabilità della valutazione')
    if s != A and aff == 0:
        s = reg('Affidabilità limitata (+1 livello)', _su(s), 'Fig. 4.7, Istr. Op. 4.4.2.8')
    else:
        reg('Affidabilità della valutazione', AFFIDABILITA[aff].lower(), 'Fig. 4.7')
    mit = _idx(inp['mitigazione'], MITIGAZIONE, 'Misure di mitigazione')
    s = _su(s, (1, 0, -1)[mit])
    s = reg(f'Misure di mitigazione: {MITIGAZIONE[mit].lower()} → classe di suscettibilità', s, 'Fig. 4.7')

    t, descr = classe_tab_4_13(inp, geo['schema'], geo['materiale'], geo['n_campate'], geo['luce_max'])
    reg(f'Classe da tipologia strutturale ({descr})', t, '§4.4.3, Tab. 4.13')
    if _bool(inp, 'elementi_vuln_sismica') and _bool(inp, 'elementi_sismici_in_frane'):
        t = reg('Elementi di vulnerabilità sismica (+1 livello)', _su(t), 'Istr. Op. 4.3.3.1ter')
    if _bool(inp, 'fondazioni_frane_superficiali'):
        t = reg('Fondazioni superficiali o non progettate per azioni orizzontali (+1 livello)', _su(t), '§4.4.3')
    itf = _idx(inp['interferenza'], INTERFERENZA, 'Estensione dell\'interferenza')
    v = reg(f'Interferenza {INTERFERENZA[itf].lower()} → classe di vulnerabilità', _su(t, (1, 0, -1)[itf]),
            'Fig. 4.8')
    e = _esposizione_emergenza(e_sf, inp, reg, '§4.4.4, Fig. 4.6')
    reg('Classe di esposizione', e, '§4.4.4')
    cda = reg('CdA frane', _combina(TAB_4_18[s], v, e), 'Tab. 4.18')
    return dict(P=s, V=v, E=e, CdA=cda, passi=reg.passi, assente=False, P_somma=ptot)


# --------------------------------------------------------------------------------------
# §4.5 CdA idraulica
# --------------------------------------------------------------------------------------

def _classe_ca(ca):
    """Tab. 4.22, righe; intervalli aperti al limite inferiore (Istr. Op. 4.5.1.7bis)."""
    return 0 if ca > 35 else 1 if ca > 25 else 2 if ca > 15 else 3 if ca > 10 else 4


def _classe_cg(cg):
    """Tab. 4.22, colonne; Cg non definito (golene assenti) → colonna < 15 % (Istr. Op. 4.5.1.6bis)."""
    if cg is None:
        return 4
    return 0 if cg > 45 else 1 if cg > 35 else 2 if cg > 25 else 3 if cg > 15 else 4


def _idraulica(inp, geo, e_sf):
    reg = _Registro()
    if _bool(inp, 'idraulica_assente'):
        reg('Nessuna interferenza con corsi d\'acqua: CdA idraulica', B, '§4.5, Istr. Op. 4.5.1 e 4.5.2')
        return dict(CdA=B, passi=reg.passi, assente=True)
    e = _esposizione_emergenza(e_sf, inp, reg, '§4.5.3, Fig. 4.6')
    reg('Classe di esposizione idraulica', e, '§4.5.3')

    # Sormonto o insufficienza di franco
    if _bool(inp, 'io_451bis'):
        sorm = reg('Fondo alveo - intradosso > 15 m: CdA per sormonto', B, 'Istr. Op. 4.5.1bis')
        ps = vs = None
    else:
        fp2 = _num(inp, 'FP2')
        if inp['corso_acqua'] == CORSI_ACQUA[0]:
            fp3 = _num(inp, 'FP3')
            if fp2 <= 0.80:
                ps = A if fp3 <= 1.50 else MA
            else:
                ps = M if fp2 <= 1.00 else MB if fp2 < 1.50 else B
            reg(f'Franchi FP2 = {fp2:.2f} m, FP3 = {fp3:.2f} m'.replace('.', ','), ps, 'Tab. 4.20')
        elif inp['corso_acqua'] == CORSI_ACQUA[1]:
            ps = A if fp2 < 0.80 else MA if fp2 < 1.00 else M if fp2 < 1.20 else MB if fp2 < 1.50 else B
            reg(f'Franco F = {fp2:.2f} m'.replace('.', ','), ps, 'Tab. 4.21, Istr. Op. 4.5.1.5')
        else:
            raise InputError('Tipo di corso d\'acqua non valido')
        sed = _idx(inp['sedimenti'], SEDIMENTI, 'Sedimenti')
        veg = _idx(inp['vegetale'], VEGETALE, 'Materiale vegetale')
        sb = _num(inp, 'bacino')
        if sb <= 0:
            raise InputError('La superficie del bacino deve essere maggiore di zero')
        n_alta = (sed == 2) + (veg == 2) + (sb < 100)
        if n_alta >= 2:
            vs = A
        elif n_alta == 1:
            vs = MA
        elif sed >= 1 or veg >= 1 or sb < 500:
            vs = M
        elif sb > 500:
            vs = B
        else:
            vs = MB
        s_km2 = f'{sb:,.0f}'.replace(',', '.')
        reg(f'Vulnerabilità per sormonto (sedimenti {SEDIMENTI[sed].lower()}, vegetale {VEGETALE[veg].lower()}, '
            f'S = {s_km2} km²)', vs, 'Tab. 4.24, Istr. Op. 4.5.2.1')
        sorm = reg('CdA per sormonto', _combina(TAB_4_10[ps], vs, e), 'Tab. 4.10, §4.5.4')

    # Erosione generalizzata
    wa, wal, wg, wgl = (_num(inp, k) for k in ('Wa', 'Wal', 'Wg', 'Wgl'))
    if wa <= 0:
        raise InputError('Wa deve essere maggiore di zero')
    if wal < 0 or wg < 0 or wgl < 0:
        raise InputError('Wa,l, Wg e Wg,l non possono essere negativi')
    if wal > wa:
        raise InputError('Wa,l non può superare la larghezza dell\'alveo inciso Wa')
    if wgl > wg:
        raise InputError('Wg,l non può superare la larghezza delle golene Wg')
    # arrotondamento a 0,1 % prima del confronto: evita che un valore al limite superi la soglia
    # per errore di virgola mobile (intervalli (inf; sup], Istr. Op. 4.5.1.7bis)
    ca = round(wal / wa * 100, 6)
    cg = round(wgl / wg * 100, 6) if wg > 0 else None
    pg = _combina(TAB_4_22, A - _classe_ca(ca), A - _classe_cg(cg))
    testo_cg = 'Cg non definito (golene assenti)' if cg is None else f'Cg = {cg:.1f} %'
    reg(f'Ca = {ca:.1f} %, {testo_cg}'.replace('.', ','), pg, 'Tab. 4.22, Istr. Op. 4.5.1.6bis e 4.5.1.7bis')
    sup = _idx(inp['fondazioni'], FONDAZIONI, 'Tipo di fondazioni') == 0
    abb = _idx(inp['abbassamento'], ABBASSAMENTO, 'Abbassamento dell\'alveo')
    curv = _bool(inp, 'curvatura')
    if sup:
        n = 1 + (abb >= 1) + curv
        vg = (M, MA, A)[n - 1]
    elif abb == 2:
        vg = MA if curv else M                                # Istr. Op. 4.5.2.2
    else:
        vg = MB if (abb >= 1 or curv) else B
    reg('Vulnerabilità per erosione generalizzata', vg, 'Tab. 4.25, Istr. Op. 4.5.2.2')
    cg_cda = reg('CdA per erosione generalizzata', _combina(TAB_4_10[pg], vg, e), 'Tab. 4.10, §4.5.4')

    # Erosione localizzata
    a = _num(inp, 'a_pila')
    df = _num(inp, 'df')
    ds_roccia = _num(inp, 'ds_roccia')
    if a <= 0 or df <= 0:
        raise InputError('a e df devono essere maggiori di zero')
    ds = 2 * a                                                # §4.5.1: ds = 2a
    if ds_roccia > 0:
        ds = min(ds, ds_roccia)                               # Istr. Op. 4.5.1.9
    iel = round(ds / df, 6)          # come Ca: valori al limite non superano la soglia (Istr. Op. 4.5.1.10)
    pl = A if iel > 1.2 else MA if iel > 1.0 else M if iel > 0.8 else MB if iel > 0.6 else B
    reg(f'ds = {ds:.2f} m, df = {df:.2f} m, IEL = {iel:.2f}'.replace('.', ','), pl,
        'Tab. 4.23, Istr. Op. 4.5.1.10')
    det, div = _bool(inp, 'detriti'), _bool(inp, 'divagazione')
    if sup:
        n = 1 + (abb >= 1) + det + div
        vl = (M, MA, A, A)[n - 1]
    elif abb == 2:
        n = 1 + det + div
        vl = (M, MA, A)[n - 1]                                 # Istr. Op. 4.5.2.3
    else:
        vl = B if (_bool(inp, 'protezione_piede') and _bool(inp, 'briglia')) else MB
    reg('Vulnerabilità per erosione localizzata', vl, 'Tab. 4.26, Istr. Op. 4.5.2.3')
    cl_cda = reg('CdA per erosione localizzata', _combina(TAB_4_10[pl], vl, e), 'Tab. 4.10, §4.5.4')
    eros = reg('CdA per fenomeni erosivi', _combina(TAB_4_27, cl_cda, cg_cda), 'Tab. 4.27')
    cda = reg('CdA idraulica (la più elevata fra sormonto ed erosione)', max(sorm, eros), '§4.5.4')
    return dict(CdA=cda, passi=reg.passi, assente=False, E=e, sormonto=sorm, erosione=eros,
                Ca=ca, Cg=cg, IEL=iel, ds=ds)


# --------------------------------------------------------------------------------------
# Calcolo complessivo
# --------------------------------------------------------------------------------------

def _geometria(inp):
    if inp['schema'] not in SCHEMI:
        raise InputError('Schema statico non valido')
    if inp['materiale'] not in MATERIALI:
        raise InputError('Materiale non valido')
    g = dict(schema=inp['schema'], materiale=inp['materiale'])
    for k in ('n_campate', 'campate_meccanismo', 'anno_costruzione', 'anno_intervento', 'anno_progetto'):
        v = _num(inp, k)
        if not v.is_integer():
            raise InputError(f'{k} deve essere un numero intero')
        g[k] = int(v)
    if g['n_campate'] < 1:
        raise InputError('Il numero di campate deve essere almeno 1')
    if not 1 <= g['campate_meccanismo'] <= g['n_campate']:
        raise InputError('Le campate coinvolte nel meccanismo devono essere fra 1 e il numero di campate')
    for k in ('anno_costruzione', 'anno_progetto'):
        if not 1700 <= g[k] <= 2100:
            raise InputError(f'{k} fuori dall\'intervallo 1700-2100')
    if g['anno_intervento'] and not g['anno_costruzione'] <= g['anno_intervento'] <= 2100:
        raise InputError('L\'anno dell\'ultimo intervento significativo deve seguire l\'anno di costruzione')
    g['luce_max'] = _num(inp, 'luce_max')
    if g['luce_max'] <= 0:
        raise InputError('La luce della campata più lunga deve essere maggiore di zero')
    if _num(inp, 'luce_media') > g['luce_max'] + 1e-9:
        raise InputError('La luce media non può superare la luce della campata più lunga')
    return g


def calculate(inp):
    inp = {**DEFAULT_INPUTS, **inp}
    geo = _geometria(inp)
    sf = _strutturale(inp, geo)
    sis = _sismica(inp, geo, sf['E'])
    fr = _frane(inp, geo, sf['E'])
    idr = _idraulica(inp, geo, sf['E'])
    if_cda = _combina(TAB_4_29, idr['CdA'], fr['CdA'])                 # Tab. 4.29
    tot = TAB_4_28[sf['CdA']][A - sis['CdA']][A - if_cda]              # Tab. 4.28
    avvisi = []
    if _bool(inp, 'merci_pericolose'):
        avvisi.append('Transito abituale di merci pericolose: elemento di priorità all\'interno della classe, '
                      'non incremento della classe di esposizione (§4.2.3, Istr. Op. 4.2.3.4).')
    if not _bool(inp, 'frane_assenti') and inp['tipo_frana'] == 'Potenziale' and inp['affidabilita'] == 'Buona':
        avvisi.append('Frana potenziale con affidabilità "Buona": l\'Istr. Op. 4.4.2.8 indica di norma un livello di '
                      'conoscenza limitato; la scelta va motivata secondo l\'Istr. Op. 4.4.2.8bis.')
    if inp.get('presunti'):
        avvisi.append('Parametri presunti, da approfondire prima delle attività successive (Istr. Op. 4.1.3).')
    return dict(
        strutturale=sf, sismica=sis, frane=fr, idraulica=idr,
        CdA_strutturale=nome(sf['CdA']), CdA_sismica=nome(sis['CdA']), CdA_frane=nome(fr['CdA']),
        CdA_idraulica=nome(idr['CdA']), CdA_idraulica_frane=nome(if_cda), CdA_complessiva=nome(tot),
        indice_complessiva=tot, avvisi=avvisi, presunti=list(inp.get('presunti') or []),
    )


if __name__ == '__main__':
    r = calculate(DEFAULT_INPUTS)
    for rischio in ('strutturale', 'sismica', 'frane', 'idraulica'):
        print(f'\n== {rischio.upper()} ==')
        for voce, valore, rif in r[rischio]['passi']:
            print(f'  {voce}: {valore}   [{rif}]')
    print('\nCdA idraulica e frane:', r['CdA_idraulica_frane'], '[Tab. 4.29]')
    print('CdA COMPLESSIVA:', r['CdA_complessiva'], '[Tab. 4.28]')
