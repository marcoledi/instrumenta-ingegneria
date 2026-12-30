# -*- coding: utf-8 -*-
"""Relazione Word della classificazione, ordinata secondo l'Istr. Op. 4.6.1."""
from datetime import datetime
from docx_writer import DocxWriter
import calc_engine as ce
from campi import SEZIONI, CAMPI, guida_difettosita
from versione import VERSIONE

AUTORE = 'Ing. Febbo Marco'
FONTE = ('Istruzioni Operative per l\'applicazione delle Linee Guida per la classificazione e gestione del rischio, '
         'la valutazione della sicurezza ed il monitoraggio dei ponti esistenti (ANSFISA), Revisione 1, '
         'parere del C.S.LL.PP. n. 17 del 24/07/2025, Capitolo 4')
# colore del testo per classe (più scuro di quello della GUI, per la stampa)
COLORE = {'Alta': 'B30000', 'Medio-Alta': 'C55A11', 'Media': '9C7A00', 'Medio-Bassa': '548235', 'Bassa': '375623'}
LARG = [5200, 2000, 1800]

# Scelte interpretative confermate dal progettista il 19/12/2026
IPOTESI = [
    'Rapidità di evoluzione del degrado: periodi "prima del 1945", "1945-1980", "dopo il 1980" come nel testo '
    'del §4.2.2 (la Fig. 4.2 riporta "≤ 1945" e "≥ 1980").',
    'Tab. 4.23: la riga Medio-Bassa, stampata "0,80 < IEL ≤ 0,60", è letta 0,60 < IEL ≤ 0,80; Bassa per IEL ≤ 0,60.',
    'Tab. 4.22 e 4.23: intervalli aperti al limite inferiore (Istr. Op. 4.5.1.7bis e 4.5.1.10).',
    'Fig. 4.2 e Tab. 4.18 applicate come stampate (difettosità Medio-Alta prima del 1945 resta Medio-Alta; '
    'con suscettibilità Bassa le righe di vulnerabilità Alta e Medio-Alta coincidono).',
    'Le facoltà espresse con "si può" dalle Istruzioni Operative sono applicate solo se scelte dal progettista '
    '(elencate nei dati); l\'aumento per elementi di vulnerabilità sismica è esteso alle frane salvo diversa scelta '
    '(Istr. Op. 4.3.3.1ter).',
    'Classe della norma di progettazione (Istr. Op. 4.2.2.4bis): la soglia di 10 m è riferita alla luce della '
    'campata più lunga.',
    'Aumento di un livello della Tab. 4.6: riferito alle campate coinvolte in un possibile meccanismo di collasso '
    '(Istr. Op. 4.2.2.7).',
    'Vulnerabilità per sormonto (Tab. 4.24): si adotta la classe più severa attribuibile (Istr. Op. 4.5.2.1).',
    'Tab. 4.13: impalcati misti acciaio-calcestruzzo, in legno e metallici storici trattati come acciaio '
    '(Istr. Op. 4.3.3.1bis).',
    'Esposizione per frane e idraulica: esposizione strutturale corretta per la strategicità (Fig. 4.6, §4.4.4, §4.5.3).',
    'Istr. Op. 4.2.2.8: la facoltà di assumere vulnerabilità Bassa è applicata solo ai ponti progettati con norme dal '
    '2005 in poi (anno di progetto ≥ 2005 e classe della norma C).',
    'Tab. 4.16: i confini delle classi di velocità, stampati in modo non coerente, sono letti come intervalli '
    'ordinati (V > 3 m/min; 1,8 m/h < V ≤ 3 m/min; 13 m/mese < V ≤ 1,8 m/h; 1,6 m/anno < V ≤ 13 m/mese; '
    'V < 1,6 m/anno); i punteggi sono quelli della tabella.',
]


def _val(k, v):
    tipo = CAMPI[k][2]
    if tipo == 'si':
        return 'Sì' if v else 'No'
    if tipo in ('num', 'int'):
        return format(float(v), '.10g').replace('.', ',')
    return str(v) if v not in (None, '') else '—'


def _titolo(t):
    """'STRUTTURA (Tab. 4.6)' -> 'Struttura (Tab. 4.6)': minuscole solo le parole tutte maiuscole."""
    parole = [p.lower() if p.isupper() and len(p) > 1 else p for p in t.split(' ')]
    s = ' '.join(parole)
    return s[0].upper() + s[1:]


def _classe(i):
    return ce.nome(i) if isinstance(i, int) else '—'


def _passi(d, passi):
    righe = [['Passaggio', 'Esito', 'Riferimento']] + [[v, e, r] for v, e, r in passi]
    colori = [None] + [[None, COLORE.get(e), None] for _, e, _ in passi]
    d.table(righe, larghezze=[4900, 1700, 2400], colori=colori, allineamenti=['left', 'left', 'left'])


def _fattori(d, r, etich_p='Pericolosità'):
    righe = [['Fattore', 'Classe', ''], [etich_p, _classe(r.get('P')), ''], ['Vulnerabilità', _classe(r.get('V')), ''],
             ['Esposizione', _classe(r.get('E')), ''], ['Classe di attenzione', _classe(r['CdA']), '']]
    colori = [None] + [[None, COLORE.get(x[1])] for x in righe[1:]]
    d.table(righe, larghezze=LARG, colori=colori, allineamenti=['left', 'left', 'left'])


def export_report(path, values, result):
    d = DocxWriter('Classe di attenzione del ponte', AUTORE)
    d.title('Classe di attenzione del ponte')
    d.paragraph(values.get('nome_opera') or '', bold=True, align='center')
    d.paragraph('Classificazione di Livello 2 · ' + AUTORE + ' · ' + datetime.now().strftime('%d/%m/%Y %H:%M'),
                align='center')
    d.paragraph('Programma ClasseAttenzionePonti, versione ' + VERSIONE, align='center', size=9)

    d.heading('Esito della classificazione')
    tot = result['CdA_complessiva']
    d.paragraph('CLASSE DI ATTENZIONE COMPLESSIVA: ' + tot.upper(), bold=True, color=COLORE[tot])
    righe = [['Rischio', 'Classe di attenzione', 'Riferimento'],
             ['Strutturale e fondazionale', result['CdA_strutturale'], '§4.2, Tab. 4.10'],
             ['Sismico', result['CdA_sismica'], '§4.3, Tab. 4.10'],
             ['Frane', result['CdA_frane'], '§4.4, Tab. 4.18'],
             ['Idraulico', result['CdA_idraulica'], '§4.5.4 (max sormonto, Tab. 4.27)'],
             ['Idraulico e frane', result['CdA_idraulica_frane'], 'Tab. 4.29'],
             ['Complessiva', tot, '§4.6, Tab. 4.28']]
    d.table(righe, larghezze=LARG, colori=[None] + [[None, COLORE.get(x[1])] for x in righe[1:]],
            allineamenti=['left', 'left', 'left'])
    d.paragraph('La classificazione segue il metodo per classi e operatori logici del Capitolo 4 delle ' + FONTE + '. '
                'La classe di attenzione è una stima approssimata dei fattori di rischio, utile per stabilire priorità '
                'di indagini, verifiche e interventi: non è una valutazione quantitativa della sicurezza (§4.1).')

    d.heading('1. Contestualizzazione dell\'opera')
    d.table([['Dato', 'Valore', '']] + [[CAMPI[k][0], _val(k, values.get(k)), ''] for k, *_ in SEZIONI[0][1]],
            larghezze=LARG, allineamenti=['left', 'left', 'left'])

    presunti = set(result.get('presunti') or [])
    d.heading('2. Informazioni minime di Livello 0')
    liv0 = ['anno_costruzione', 'anno_intervento', 'anno_progetto', 'categoria_progetto', 'schema', 'materiale',
            'n_campate', 'luce_max', 'luce_media', 'classe_strada', 'tgm', 'veicoli_commerciali', 'progetto_sismico']
    d.paragraph('Esito della ricerca documentale delle informazioni minime di Livello 0 (Istr. Op. §1.5) usate per '
                'la classificazione. Per ciascun dato si indica se è documentato o presunto (Istr. Op. 4.1.3).')
    d.table([['Informazione', 'Valore', 'Fonte']] +
            [[CAMPI[k][0], _val(k, values.get(k)), 'PRESUNTO' if k in presunti else 'documentato'] for k in liv0],
            larghezze=[5200, 2200, 1600], colori=[None] + [[None, None, 'B30000' if k in presunti else None]
                                                         for k in liv0], allineamenti=['left', 'left', 'left'])
    d.paragraph('Documenti consultati e lacune riscontrate: ______________________________________________')

    d.heading('3. Dati utilizzati')
    for titolo, campi in SEZIONI[1:]:
        d.heading(_titolo(titolo), 2)
        rows = [['Parametro', 'Valore', 'Unità / note']]
        cols = [None]
        for k, etichetta, unita, tipo, _ in campi:
            nota = (unita + ' ' if unita and unita != '-' else '') + ('PRESUNTO' if k in presunti else '')
            rows.append([etichetta, _val(k, values.get(k)), nota.strip()])
            cols.append([None, None, 'B30000' if k in presunti else None])
        d.table(rows, larghezze=[5200, 2600, 1200], colori=cols, allineamenti=['left', 'left', 'left'])
    if presunti:
        d.paragraph('I parametri indicati come PRESUNTI non sono documentati: prima delle attività successive si '
                    'suggerisce di approfondirne la conoscenza (Istr. Op. 4.1.3).', bold=True, color='B30000')

    d.heading('4. Stato di conservazione')
    d.paragraph(f'Livello di difettosità assegnato dal progettista ai fini strutturali-fondazionali: '
                f'{values.get("difettosita")} (Tab. 4.5); ai fini sismici: {values.get("difettosita_sismica")} '
                '(Tab. 4.14). Il livello è attribuito sulla base delle schede di difettosità di Livello 1 e dei criteri '
                'delle Istr. Op. 4.2.2.1 e 4.3.3.3 (elemento, campata e sottostruttura, intera opera). Le schede '
                'compilate in sede di ispezione vanno allegate al presente documento (Istr. Op. 4.6.1).')
    for k in ('difettosita', 'difettosita_sismica'):
        d.paragraph('Criterio: ' + guida_difettosita(k, values.get(k)), size=9)
    d.paragraph('Descrizione dello stato di conservazione e considerazioni dell\'ispezione su frane e idraulica: '
                '______________________________________________')

    titoli = [('strutturale', '5. Classe di attenzione strutturale e fondazionale (§4.2)', 'Pericolosità'),
              ('sismica', '6. Classe di attenzione sismica (§4.3)', 'Pericolosità'),
              ('idraulica', '7. Classe di attenzione idraulica (§4.5)', None),
              ('frane', '8. Classe di attenzione frane (§4.4)', 'Suscettibilità')]
    for k, titolo, etich in titoli:
        d.page_break(); d.heading(titolo)
        r = result[k]
        if etich and r.get('P') is not None:
            _fattori(d, r, etich)
        _passi(d, r['passi'])

    d.page_break(); d.heading('9. Classe di attenzione complessiva (§4.6)')
    d.paragraph(f'CdA idraulica e frane (Tab. 4.29): idraulica {result["CdA_idraulica"]} e frane '
                f'{result["CdA_frane"]} → {result["CdA_idraulica_frane"]}.')
    d.paragraph(f'CdA complessiva (Tab. 4.28): strutturale e fondazionale {result["CdA_strutturale"]}, sismica '
                f'{result["CdA_sismica"]}, idraulica e frane {result["CdA_idraulica_frane"]} → {tot}.', bold=True,
                color=COLORE[tot])
    d.paragraph('Indagini, controlli e verifiche dei livelli successivi si basano sulla CdA complessiva, tenendo conto '
                'delle classi dei singoli rischi e della loro genesi (§4.6, Istr. Op. 4.6.1). Commento del progettista '
                'sul giudizio ottenuto: ______________________________________________')
    if result['avvisi']:
        d.heading('Avvisi', 2)
        for a in result['avvisi']:
            d.paragraph('• ' + a)
    d.heading('Ipotesi interpretative adottate', 2)
    for i, t in enumerate(IPOTESI, 1):
        d.paragraph(f'{i}. {t}', size=9)
    d.heading('Responsabilità del progettista')
    d.paragraph('Il progettista è responsabile della correttezza dei dati inseriti, dell\'attribuzione del livello di '
                'difettosità e delle scelte facoltative, e della verifica dell\'applicabilità dei risultati al caso '
                'specifico. L\'autore del software declina ogni responsabilità per l\'utilizzo dei risultati forniti.')
    d.save(str(path))
