# -*- coding: utf-8 -*-
"""Elenco dei dati d'ingresso: etichetta, unità, tipo e voci ammesse (usato da GUI e relazione)."""
import calc_engine as c

CLASSI = list(c.CLASSI)

# (chiave, etichetta, unità, tipo, valori) — tipo: 'testo', 'num', 'int', 'scelta', 'si'
SEZIONI = [
    ('ANAGRAFICA DELL\'OPERA', [
        ('nome_opera', 'Denominazione dell\'opera', '', 'testo', None),
        ('strada', 'Strada', '', 'testo', None),
        ('progressiva', 'Progressiva', '', 'testo', None),
        ('comune', 'Comune / provincia', '', 'testo', None),
    ]),
    ('STRUTTURA (Tab. 4.6, Tab. 4.13)', [
        ('schema', 'Schema statico', '', 'scelta', list(c.SCHEMI)),
        ('materiale', 'Materiale dell\'impalcato', '', 'scelta', list(c.MATERIALI)),
        ('n_campate', 'Numero di campate', '-', 'int', None),
        ('campate_meccanismo', 'Campate coinvolte nel meccanismo', '-', 'int', None),
        ('luce_max', 'L — luce della campata più lunga', 'm', 'num', None),
        ('luce_media', 'Luce media delle campate', 'm', 'num', None),
        ('arco_sottile_isostatico', 'Arco sottile isostatico (Istr. 4.3.3.1)', '', 'si', None),
        ('classe_46_manuale', 'Schema "Altro": classe Tab. 4.6', '', 'scelta', CLASSI),
        ('classe_413_manuale', 'Schema "Altro": classe Tab. 4.13', '', 'scelta', CLASSI),
    ]),
    ('STATO DI CONSERVAZIONE E STORIA', [
        ('difettosita', 'Difettosità (Tab. 4.5)', '', 'scelta', list(c.LIVELLI_DIFETTOSITA)),
        ('difettosita_sismica', 'Difettosità sismica (Tab. 4.14)', '', 'scelta', list(c.LIVELLI_DIFETTOSITA)),
        ('anno_costruzione', 'Anno di costruzione', '-', 'int', None),
        ('anno_intervento', 'Anno ultimo intervento significativo (0 = nessuno)', '-', 'int', None),
        ('anno_progetto', 'Anno della norma di progettazione', '-', 'int', None),
        ('categoria_progetto', 'Categoria di progettazione', '', 'scelta', list(c.CATEGORIE_PROGETTO)),
        ('classe_norma_C_forzata', 'Adeguato o verificato con norme dal 2005 (classe C)', '', 'si', None),
    ]),
    ('TRAFFICO ED ESPOSIZIONE', [
        ('classe_strada', 'Classe della strada (Tab. 4.2)', '', 'scelta', list(c.CLASSI_STRADA)),
        ('veicoli_commerciali', 'Veicoli commerciali per corsia', 'n/giorno', 'num', None),
        ('tgm', 'TGM sull\'intera carreggiata', 'n/giorno', 'num', None),
        ('pedoni', 'Transito pedonale significativo', '', 'si', None),
        ('alternative', 'Alternative stradali adeguate', '', 'si', None),
        ('ente', 'Ente scavalcato (Tab. 4.9)', '', 'scelta', list(c.ENTI)),
        ('merci_pericolose', 'Transito abituale di merci pericolose', '', 'si', None),
        ('strategica', 'Opera strategica (classe d\'uso III-IV)', '', 'si', None),
    ]),
    ('RISCHIO SISMICO', [
        ('ag', 'ag — accelerazione su suolo rigido', 'g', 'num', None),
        ('topografia', 'Categoria topografica', '', 'scelta', list(c.TOPOGRAFIE)),
        ('sottosuolo', 'Categoria di sottosuolo', '', 'scelta', list(c.SOTTOSUOLI)),
        ('elementi_vuln_sismica', 'Elementi di vulnerabilità sismica', '', 'si', None),
        ('progetto_sismico', 'Progettato con criteri antisismici', '', 'si', None),
    ]),
    ('RISCHIO FRANE', [
        ('frane_assenti', 'Rischio frane assente', '', 'si', None),
        ('tipo_frana', 'Tipo di frana', '', 'scelta', list(c.TIPI_FRANA)),
        ('stato_attivita', 'Stato di attività / criticità (sospese e quiescenti = attive)', '', 'scelta',
         list(c.STATI_ATTIVITA)),
        ('velocita', 'Massima velocità attesa', '', 'scelta', list(c.VELOCITA)),
        ('magnitudo', 'Magnitudo attesa', '', 'scelta', list(c.MAGNITUDO)),
        ('affidabilita', 'Affidabilità della valutazione', '', 'scelta', list(c.AFFIDABILITA)),
        ('mitigazione', 'Misure di mitigazione', '', 'scelta', list(c.MITIGAZIONE)),
        ('fondazioni_frane_superficiali', 'Fondazioni non adatte ad azioni orizzontali', '', 'si', None),
        ('elementi_sismici_in_frane', 'Elementi sismici anche per le frane', '', 'si', None),
        ('interferenza', 'Estensione dell\'interferenza', '', 'scelta', list(c.INTERFERENZA)),
    ]),
    ('RISCHIO IDRAULICO', [
        ('idraulica_assente', 'Nessuna interferenza con corsi d\'acqua', '', 'si', None),
        ('corso_acqua', 'Corso d\'acqua', '', 'scelta', list(c.CORSI_ACQUA)),
        ('FP2', 'F o FP2 — franco per piena P2', 'm', 'num', None),
        ('FP3', 'FP3 — franco per piena P3', 'm', 'num', None),
        ('sedimenti', 'Deposito di sedimenti / erosione', '', 'scelta', list(c.SEDIMENTI)),
        ('vegetale', 'Trasporto di materiale vegetale', '', 'scelta', list(c.VEGETALE)),
        ('bacino', 'S — superficie del bacino', 'km²', 'num', None),
        ('Wa', 'Wa — larghezza alveo inciso', 'm', 'num', None),
        ('Wal', 'Wa,l — alveo occupato da pile e spalle', 'm', 'num', None),
        ('Wg', 'Wg — larghezza golene (0 = assenti)', 'm', 'num', None),
        ('Wgl', 'Wg,l — golene occupate', 'm', 'num', None),
        ('fondazioni', 'Fondazioni di pile e spalle', '', 'scelta', list(c.FONDAZIONI)),
        ('abbassamento', 'Abbassamento generalizzato alveo', '', 'scelta', list(c.ABBASSAMENTO)),
        ('curvatura', 'Alveo con sensibile curvatura', '', 'si', None),
        ('a_pila', 'a — larghezza pila (2 × aggetto spalla)', 'm', 'num', None),
        ('df', 'df — profondità piano di posa', 'm', 'num', None),
        ('ds_roccia', 'Tetto di roccia compatta (0 = assente)', 'm', 'num', None),
        ('detriti', 'Accumuli di detriti a monte della pila', '', 'si', None),
        ('divagazione', 'Tendenza alla divagazione planimetrica', '', 'si', None),
        ('protezione_piede', 'Protezione al piede di pile e spalle', '', 'si', None),
        ('briglia', 'Briglia o soglia a valle del ponte', '', 'si', None),
    ]),
    ('OPZIONI DELLE ISTRUZIONI OPERATIVE ("si può")', [
        ('io_4220', 'Istr. 4.2.2.0: ignora rapidità (Basso, dopo 1980)', '', 'si', None),
        ('io_4228', 'Istr. 4.2.2.8: vulnerabilità Bassa (progetto dal 2005, documentato)', '', 'si', None),
        ('io_4242', 'Istr. 4.2.4.2: verifica §8.3 NTC positiva → CdA Bassa', '', 'si', None),
        ('io_4321', 'Istr. 4.3.2.1: ag < 0,05 g → pericolosità Bassa', '', 'si', None),
        ('io_4352', 'Istr. 4.3.5.2: adeguato sismicamente → CdA Bassa', '', 'si', None),
        ('io_451bis', 'Istr. 4.5.1bis: fondo-intradosso > 15 m → sormonto Basso', '', 'si', None),
    ]),
]

# Guida alla scelta del livello di difettosità: sintesi dei criteri della Tab. 4.5 (§4.2.2, Istr. Op. 4.2.2.1)
# e della Tab. 4.14 (§4.3.3, Istr. Op. 4.3.3.3). G = gravità del difetto nelle schede di Livello 1.
GUIDA_DIFETTOSITA = {
    'Alto': 'G = 5 o 4 di qualsiasi intensità su elementi critici ({critici}), oppure condizioni critiche '
            '({condizioni}).',
    'Medio-Alto': 'G = 5 o 4 di intensità elevata su elementi la cui crisi può compromettere {statica} '
                  '(casella PS nelle schede).',
    'Medio': 'G = 5 o 4 di intensità elevata su elementi la cui crisi non compromette {statica}; '
             'oppure G = 5 di intensità medio-bassa.',
    'Medio-Basso': 'G = 4 di intensità medio-bassa; oppure G = 3, 2, 1 di qualsiasi intensità in numero elevato.',
    'Basso': 'G = 3, 2, 1 di qualsiasi intensità in numero esiguo.',
}
_CONTESTO = {
    'difettosita': dict(critici='selle Gerber, appoggi, cavi di precompressione, fondazioni scalzate',
                        condizioni='quadri fessurativi molto estesi e intensi, cinematismi in atto, incipiente '
                                   'perdita di appoggio', statica='la statica dell\'opera', tab='Tab. 4.5'),
    'difettosita_sismica': dict(critici='apparecchi di appoggio, sezioni di estremità delle pile',
                                condizioni='cinematismi in atto, incipiente perdita di appoggio',
                                statica='il comportamento globale sotto azioni sismiche', tab='Tab. 4.14'),
}


def guida_difettosita(chiave, livello):
    testo = GUIDA_DIFETTOSITA.get(livello)
    if not testo:
        return ''
    c = _CONTESTO[chiave]
    return f'{c["tab"]}, {livello}: ' + testo.format(**c)


CAMPI = {k: (etichetta, unita, tipo, valori) for _, campi in SEZIONI for k, etichetta, unita, tipo, valori in campi}
# Parametri per cui ha senso la casella "presunto" (Istr. Op. 4.1.3): tutti tranne anagrafica e opzioni
PRESUMIBILI = tuple(k for titolo, campi in SEZIONI
                    if not titolo.startswith(('ANAGRAFICA', 'OPZIONI')) for k, *_ in campi)

# Campi attivi solo in certe condizioni
def campi_attivi(v):
    off = set()
    if v.get('schema') != c.SCHEMA_ALTRO:
        off |= {'classe_46_manuale', 'classe_413_manuale'}
    if v.get('schema') != c.SCHEMA_ARCO_SOTTILE:
        off.add('arco_sottile_isostatico')
    if v.get('frane_assenti'):
        off |= {k for k, *_ in SEZIONI[5][1] if k != 'frane_assenti'}
    if v.get('idraulica_assente'):
        off |= {k for k, *_ in SEZIONI[6][1] if k != 'idraulica_assente'}
        off.add('io_451bis')
    elif v.get('corso_acqua') != c.CORSI_ACQUA[0]:
        off.add('FP3')
    return off
