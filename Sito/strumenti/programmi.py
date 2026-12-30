# -*- coding: utf-8 -*-
"""Elenco dei programmi pubblicati con l'interfaccia originale: file, testi e riferimenti.

I testi vengono dai CLAUDE.md dei programmi. Le voci di 'verifiche' citano solo norme e paragrafi
già dichiarati nei programmi: nessuna formula è scritta o modificata qui.
"""

import ast, html, re
from pathlib import Path

ANNESSO = "I coefficienti nazionali iniziali sono i valori raccomandati: l'allegato nazionale italiano a EC2:2024 non è stato considerato."

# Indirizzo del repository pubblico, senza / finale (es. https://github.com/nome/repository).
# Finché è vuoto i pulsanti "Scarica per Windows" restano disattivati.
REPOSITORY = 'https://github.com/marcoledi/instrumenta-ingegneria'

PROGRAMMI = [
  dict(slug="verifica-taglio", cartella="VerificaTaglioCA", modulo="gui_app.py", versione="2.7-standard.1", logo="assets/icona.png",
    gruppo="Verifiche di sezioni ed elementi in c.a.",
    titolo="Verifica a taglio di sezioni in c.a.", breve="Taglio in c.a.",
    norma="NTC 2018 §4.1.2.3.5 · confronto fra 13 formulazioni",
    scheda="Resistenza a taglio con e senza armatura trasversale e confronto fra NTC, Eurocodice 2, fib Model Code e altre norme internazionali.",
    intro="Verifica a taglio di sezioni in calcestruzzo armato con e senza armatura trasversale secondo NTC 2018, con il confronto della resistenza a taglio fra le principali formulazioni normative italiane e internazionali.",
    verifiche=[("Elementi senza armatura trasversale", "NTC 2018 §4.1.2.3.5.1 [4.1.23]"),
      ("Resistenza dell'armatura trasversale", "NTC 2018 §4.1.2.3.5.2 [4.1.27]"),
      ("Resistenza delle bielle compresse", "NTC 2018 §4.1.2.3.5.2 [4.1.28]"),
      ("Resistenza a taglio dell'elemento", "NTC 2018 §4.1.2.3.5.2 [4.1.29]"),
      ("Carichi vicino all'appoggio (a<sub>v</sub> ≤ 2d)", "NTC 2018 §4.1.2.3.5.2 [4.1.32], [4.1.33]")],
    extra=("Formulazioni a confronto", [("EC2 2005 / NTC 2018", "EN 1992-1-1:2005 §6.2.2 — NTC 2018 [4.1.23]"),
      ("EC2 2023", "UNI EN 1992-1-1:2024 §8.2.2"), ("Linee guida ponti esistenti", "DM 204/2022 — ANSFISA"),
      ("ACI 318-14 (V·d/M) e semplificata", "ACI 318-14 §22.5.5.1"), ("fib Model Code 2010 — LoA I e LoA II", "fib MC2010 §7.3.3.2"),
      ("fib Model Code 2020 — LoA I e LoA II", "fib MC2020"), ("FD P 18-717 — v<sub>min</sub> solette", "Guida francese di applicazione dell'EC2"),
      ("SIA 262", "SIA 262:2013 §4.3.3.2"), ("CSA A23.3-04", "CSA A23.3-04 §11.3.6"), ("JSCE 2007", "JSCE Standard Specifications 2007")]),
    limiti=["V<sub>Ed</sub> e M<sub>Ed</sub> sono positivi o nulli; N<sub>Ed</sub> è positivo se di compressione.",
      "a<sub>v</sub> = 0 significa che il carico non è vicino all'appoggio.",
      "Il confronto è di orientamento: ogni norma ha il proprio campo di applicazione e i propri coefficienti di sicurezza.",
      "Model Code 2020, ACI 318-14, CSA, JSCE, SIA, FD P 18-717 e Linee guida ponti: formule e coefficienti non sono stati ricontrollati sul testo originale."]),
  dict(slug="verifica-taglio-circolare", cartella="VerificaTaglioCircolare", modulo="gui_app.py", versione="1.5-standard.1", logo="assets/logo_96.png",
    classe="TaglioCircolareApp", scelta=("Tipo di costruzione", [("Nuovo", "Nuova"), ("Esistente", "Esistente")]),
    gruppo="Verifiche di sezioni ed elementi in c.a.",
    titolo="Verifica a taglio di sezioni circolari in c.a.", breve="Taglio di sezioni circolari",
    norma="EN 1992-1-1:2024 §8.2.3 · NTC 2018 §4.1.2.3.5 · EN 1998-3:2005 App. A",
    scheda="Pile e pilastri circolari, nuovi ed esistenti: confronto fra percorsi normativi e modelli di letteratura.",
    intro="Verifica a taglio di sezioni circolari in calcestruzzo armato, per elementi nuovi ed esistenti. Mette a confronto i percorsi normativi, le stime di letteratura, la sezione inscritta, l'equilibrio N-M a fibre e il procedimento SMCFT iterativo.",
    verifiche=[("Elementi nuovi secondo EC2", "EN 1992-1-1:2024 §8.2.3, §5.1.6, §12.2"), ("Elementi nuovi secondo NTC", "NTC 2018 §4.1.2.3.5"),
      ("Elementi esistenti", "UNI EN 1998-3:2005 Appendice A"), ("Elementi esistenti, pile da ponte", "Circolare 21/01/2019 n. 7 §C8.7.2"),
      ("Sezione inscritta", "EN 1992-1-1:2024 §8.2.3(8)-(9)"), ("Stime di letteratura", "Occhiuzzi §2.5"),
      ("SMCFT semplificata iterativa", "Bentz, Vecchio e Collins (2006)")],
    limiti=["Nessuno dei modelli è certificato: usare il programma come confronto fra metodi.",
      "Le stime di letteratura e la SMCFT sono informative, non sono verifiche normative.",
      "N è positivo a compressione; M positivo comprime il bordo superiore.",
      "L'equilibrio N-M a fibre non sostituisce la verifica della sezione inscritta di EC2 §8.2.3(9).",
      "Se il calcolo iterativo non converge, il programma lo segnala e non dà un valore.",
      "Ancoraggi e dettagli esecutivi sono esclusi."]),
  dict(slug="verifica-punzonamento", cartella="VerificaPunzonamento", modulo="gui_app.py", versione="1.4-standard.1", logo="assets/icona.png",
    gruppo="Verifiche di sezioni ed elementi in c.a.",
    titolo="Verifica a punzonamento di solette e platee", breve="Punzonamento", norma="UNI EN 1992-1-1:2024 §8.4",
    scheda="Solette e platee con pilastri interni, di bordo e d'angolo, con e senza armatura a punzonamento.",
    intro="Verifica a punzonamento di solette e platee in calcestruzzo armato, con supporto quadrato, rettangolare, circolare o assegnato, in posizione interna, di bordo o d'angolo. Il calcolo copre il caso senza armatura e quello con pioli, staffe o spilli.",
    verifiche=[("Resistenza senza armatura a punzonamento", "UNI EN 1992-1-1:2024 §8.4.3"), ("Resistenza con armatura a punzonamento", "UNI EN 1992-1-1:2024 §8.4.4"),
      ("Dettagli dell'armatura a punzonamento", "UNI EN 1992-1-1:2024 §12.5")],
    limiti=["γ<sub>V</sub> e γ<sub>C</sub> sono i valori raccomandati (Tab. 4.3): l'allegato nazionale italiano a EC2:2024 non è stato considerato.",
      "Le azioni di punzonamento e le reazioni favorevoli sono dati forniti dal progettista."]),
  dict(slug="verifica-interfacce", cartella="VerificaInterfacceCA", modulo="gui_app_interfaccia.py", versione="5.1-standard.1", logo="assets/logo.png",
    gruppo="Verifiche di sezioni ed elementi in c.a.",
    titolo="Verifica di interfacce fra getti in c.a.", breve="Interfacce fra getti", norma="UNI EN 1992-1-1:2024 §8.2.6",
    scheda="Taglio all'interfaccia fra calcestruzzi gettati in tempi diversi: superfici con spinotti e travi con staffe a passo.",
    intro="Verifica a taglio dell'interfaccia fra calcestruzzi gettati in tempi diversi. Si può studiare una superficie con spinotti oppure una trave con staffe a passo.",
    verifiche=[("Taglio all'interfaccia", "UNI EN 1992-1-1:2024 §8.2.6"), ("Resistenza di calcolo del calcestruzzo", "UNI EN 1992-1-1:2024 §5.1.6 (5.3)-(5.4)")],
    limiti=["Nel caso trave il braccio z è un dato facoltativo: con 0 il programma usa 0,9d.", "Le parti della norma non trattate sono elencate nella relazione Word.", ANNESSO]),
  dict(slug="verifica-mensole-tozze", cartella="VerificaMensoleTozze", modulo="gui_app.py", versione="1-standard.1", logo="assets/icona.ico",
    gruppo="Verifiche di sezioni ed elementi in c.a.",
    titolo="Verifica di mensole tozze in c.a.", breve="Mensole tozze", norma="NTC 2018 §4.1.2.3.7 · EN 1992-1-1:2005 App. J.3",
    scheda="Mensole rettangolari, rastremate o con smusso con modello tirante-puntone: tirante, nodi, puntone e staffe.",
    intro="Verifica di mensole tozze in calcestruzzo armato, rettangolari, rastremate o con smusso, con un modello tirante-puntone. Controlla il tirante principale, i nodi, il puntone e le staffe orizzontali o verticali.",
    verifiche=[("Elementi tozzi e gerarchia delle resistenze", "NTC 2018 §4.1.2.3.7"), ("Modello della mensola e staffe", "UNI EN 1992-1-1:2005 Appendice J.3"),
      ("Tensioni nei nodi e nel puntone", "UNI EN 1992-1-1:2005 §6.5.2, §6.5.4"), ("Compressione del puntone", "UNI EN 1992-1-1:2005 §6.2.2(6)")],
    limiti=["Il modello vale per 1 ≤ tan θ ≤ 2,5 e a<sub>c</sub> &lt; z. Se il tirante non è teso il modello non è applicabile.",
      "f<sub>ck</sub> non superiore a 90 MPa.", "H<sub>Ed</sub> positiva è di trazione, cioè verso l'esterno.",
      "Il braccio z = 0,8d e la ripartizione fra i due tralicci vengono dal modello di riferimento (Model Code 1990 §6.8.2.2.1), non da un paragrafo di NTC o EC2.",
      "Il limite 0,83 per ν′ con l'opzione NTC viene dall'Appendice nazionale e non è stato ricontrollato sul testo originale."]),
  dict(slug="verifica-fessurazione", cartella="VerificaFessurazione", modulo="gui_app.py", versione="1.1-standard.1", logo="assets/logo96.png",
    gruppo="Verifiche di sezioni ed elementi in c.a.",
    titolo="Verifica della fessurazione", breve="Fessurazione", norma="EN 1992-1-1:2024 §9.2.3",
    scheda="Controllo raffinato dell'apertura delle fessure in una sezione rettangolare in c.a.",
    intro="Controllo raffinato della fessurazione di una sezione rettangolare in calcestruzzo armato, su una faccia e con uno strato di armatura.",
    verifiche=[("Apertura delle fessure, controllo raffinato", "EN 1992-1-1:2024 §9.2.3"), ("Regole generali e armatura minima", "EN 1992-1-1:2024 §9.2.1, §9.2.2"),
      ("Proprietà del calcestruzzo", "EN 1992-1-1:2024 §5.1.3, §5.1.4")],
    limiti=["La tensione nell'acciaio σ<sub>s</sub> e l'asse neutro x sono dati di ingresso: vengono da un'analisi della sezione svolta a parte.",
      "Una faccia e uno strato di armatura per volta.", ANNESSO]),
  dict(slug="verifica-dettagli-costruttivi", cartella="VerificaDettagliCostruttivi", modulo="gui_app.py", versione="1.1-standard.1", logo="assets/logo96.png",
    gruppo="Armature e ancoraggi",
    titolo="Verifica dei dettagli costruttivi", breve="Dettagli costruttivi", norma="NTC 2018 §4.1.6, §7.4.6",
    scheda="Armature minime e massime, staffe e confinamento di travi, pilastri, pareti e travi di fondazione.",
    intro="Controllo dei dettagli costruttivi di elementi in calcestruzzo armato: travi, pilastri, pareti e travi di fondazione. Confronta armature longitudinali, staffe e confinamento con i limiti della norma.",
    verifiche=[("Dettagli in condizioni non sismiche", "NTC 2018 §4.1.6.1"), ("Fondazioni", "NTC 2018 §7.2.5"), ("Prescrizioni sismiche", "NTC 2018 §7.3.1, §7.4.4.3"),
      ("Dettagli in zona sismica", "NTC 2018 §7.4.6"), ("Istruzioni applicative", "Circolare 21/01/2019 n. 7")],
    limiti=["Pareti: solo armatura distribuita fuori dalla zona dissipativa. Bordi, duttilità, resistenza e aperture sono esclusi.",
      "Travi di fondazione: le staffe sono solo un dato e uno schema, la verifica a taglio è separata.",
      "Pilastri: N<sub>Ed</sub> e N<sub>Ed,SLV</sub> sono due dati distinti.", "Le dichiarazioni dell'utente sono riportate a parte rispetto ai valori calcolati."]),
  dict(slug="lunghezza-ancoraggio", cartella="VerificaLunghezzaAncoraggio", modulo="gui_app.py", versione="1.3-standard.1", logo="assets/logo.png",
    gruppo="Armature e ancoraggi",
    titolo="Lunghezza di ancoraggio delle barre", breve="Lunghezza di ancoraggio", norma="EN 1992-1-1:2024 §11.4",
    scheda="Barre diritte, fasci di barre, pieghe e uncini, barre con testa.",
    intro="Verifica della lunghezza di ancoraggio delle barre d'armatura per quattro casi: barre diritte, fasci di barre, pieghe e uncini, barre con testa.",
    verifiche=[("Barre diritte", "EN 1992-1-1:2024 §11.4.2"), ("Fasci di barre", "EN 1992-1-1:2024 §11.4.3"), ("Pieghe e uncini", "EN 1992-1-1:2024 §11.4.4"), ("Barre con testa", "EN 1992-1-1:2024 §11.4.7")],
    limiti=["La tensione nella barra σ<sub>sd</sub> è un dato e non può superare f<sub>yd</sub>.", ANNESSO]),
  dict(slug="verifica-ancoraggi", cartella="VerificaAncoraggi", modulo="gui_app.py", versione="1.5-standard.1", logo="assets/logo_96.png",
    gruppo="Armature e ancoraggi",
    titolo="Verifica di ancoraggi post-installati", breve="Ancoraggi post-installati", norma="EN 1992-4:2018 §7.2",
    scheda="Ancoraggi ad aderenza: trazione, taglio, interazione e armatura supplementare.",
    intro="Verifica di ancoraggi post-installati ad aderenza in calcestruzzo, a trazione e a taglio, con interazione e armatura supplementare.",
    verifiche=[("Trazione", "EN 1992-4:2018 §7.2.1"), ("Taglio", "EN 1992-4:2018 §7.2.2"), ("Interazione", "EN 1992-4:2018 §7.2.3"), ("Ancoraggio dell'armatura supplementare", "EN 1992-1-1 §8.4")],
    limiti=["I carichi sono valori di progetto forniti dal progettista: il programma non li ripartisce fra gli ancoraggi.",
      "Il cono di calcestruzzo e l'aderenza combinata usano la fila 1; il bordo verificato è quello superiore.",
      "La verifica completa richiede anche la valutazione tecnica europea (ETA) del prodotto, gli altri bordi e i dettagli d'armatura."]),
  dict(slug="azione-vento", cartella="CalcoloAzioneVento", modulo="gui_app.py", versione="1.1-standard.1", logo="assets/logo96.png",
    gruppo="Azioni sulle costruzioni",
    titolo="Azione del vento sui ponti", breve="Azione del vento", norma="NTC 2018 §3.3 · CNR-DT 207 R1/2018",
    scheda="Velocità, pressioni e azioni per unità di lunghezza su impalcato, pile e spalle.",
    intro="Calcolo dell'azione del vento sui ponti come azione statica equivalente: velocità di riferimento, esposizione, pressioni e azioni per unità di lunghezza su impalcato, pile e spalle.",
    verifiche=[("Azione del vento", "NTC 2018 §3.3"), ("Azione del vento sui ponti", "NTC 2018 §5.1.3.7"), ("Periodo di ritorno oltre 50 anni", "CNR-DT 207 R1/2018 §3.2.2"), ("Pile e impalcati", "CNR-DT 207 R1/2018 G.10, G.11")],
    limiti=["Calcola solo le azioni: non esegue verifiche di resistenza.", "La zona è proposta dalla provincia. Per la Sardegna si sceglie a mano fra zona 5 e 6; isole minori e confini vanno confermati.",
      "Il coefficiente dinamico c<sub>d</sub> è un dato di ingresso."]),
  dict(slug="azione-temperatura", cartella="CalcoloAzioneTemperatura", modulo="gui_app.py", versione="1.2-standard.1", logo="assets/logo96.png",
    gruppo="Azioni sulle costruzioni",
    titolo="Azione della temperatura", breve="Azione della temperatura", norma="NTC 2018 §3.5 · EN 1991-1-5:2003",
    scheda="Temperature e componenti dell'azione termica per edifici, strutture industriali e ponti.",
    intro="Calcolo delle azioni termiche per edifici, strutture industriali e ponti: zona climatica, temperature minima e massima dell'aria e componenti uniforme e lineare.",
    verifiche=[("Azione della temperatura", "NTC 2018 §3.5.2, §3.5.3, §3.5.5"), ("Edifici", "EN 1991-1-5:2003 §5"), ("Ponti", "EN 1991-1-5:2003 §6"), ("Strutture industriali", "EN 1991-1-5:2003 §7")],
    limiti=["Calcola solo le azioni: non esegue verifiche di resistenza.", "I parametri nazionali iniziali sono quelli raccomandati dalla EN: l'annesso italiano non è stato considerato.",
      "Oltre 2100 m di quota il programma dà un avviso, oltre 4810 m un errore: sono soglie del programma, la norma non le fissa.",
      "Per le strutture industriali le differenze di temperatura sono stime limite, senza un modello della parete."]),
  dict(slug="classe-attenzione-ponti", cartella="ClasseAttenzionePonti", modulo="gui_app.py", versione="1-standard.1", logo="assets/icona.ico",
    gruppo="Strutture esistenti",
    titolo="Classe di attenzione dei ponti", breve="Classe di attenzione dei ponti", norma="Istruzioni Operative ANSFISA, rev. 04/08/2025, Cap. 4",
    scheda="Classe di attenzione strutturale e fondazionale, sismica, frane, idraulica e complessiva dei ponti esistenti.",
    intro="Determina la classe di attenzione di un ponte esistente secondo il Capitolo 4 delle Istruzioni Operative ANSFISA per le Linee Guida Ponti: strutturale e fondazionale, sismica, frane, idraulica e complessiva, con il percorso logico di ogni classe.",
    verifiche=[("Classe strutturale e fondazionale", "Istruzioni Operative §4.2"), ("Classe sismica", "Istruzioni Operative §4.3"), ("Classe frane", "Istruzioni Operative §4.4"), ("Classe idraulica", "Istruzioni Operative §4.5"), ("Classe complessiva", "Istruzioni Operative §4.6")],
    limiti=["Il livello di difettosità è scelto dal progettista sulla base delle schede di ispezione: il programma non lo ricava.",
      "Ogni file descrive una sola porzione omogenea dell'opera (Istr. Op. 4.1.2). Con più porzioni si adotta la classe più gravosa.",
      "Dove il testo è ambiguo o contiene refusi il programma adotta alcune letture, elencate nella relazione Word."]),
  dict(slug="valutazione-materiali", cartella="ValutazioneMateriali", modulo="gui_materiali.py", versione="10", logo="assets/icona.png",
    gruppo="Strutture esistenti",
    titolo="Valutazione dei materiali esistenti", breve="Valutazione dei materiali", norma="NTC 2018 §11.2 · Circolare 7/2019 §C8.5.4.2, §C11.2.6",
    scheda="Resistenze di calcestruzzo e acciaio esistenti da prove su carote, cubi e barre.",
    intro="Valutazione delle resistenze dei materiali esistenti a partire dalle prove: carote e cubi di calcestruzzo e provini di acciaio.",
    verifiche=[("Controllo della resistenza del calcestruzzo", "NTC 2018 §11.2.1, §11.2.5, §11.2.10.1"), ("Strutture esistenti", "Circolare 21/01/2019 n. 7 §C8.5.4.2"),
      ("Carote e fattore di disturbo", "Circolare 21/01/2019 n. 7 §C11.2.6, Tab. C11.2.6.I"), ("Ponti esistenti", "ANSFISA, Istruzioni operative §6.3.4")],
    limiti=["Il fattore di disturbo si applica alle carote e segue la tabella a gradini; ai cubi non si applica.", "I cubi sono convertiti in resistenza cilindrica con il coefficiente 0,83.",
      "Sotto 10 MPa il programma usa il fattore 1,10 e dà un avviso."]),
  # in_test=True: nella home compare solo la scheda, senza pagine, versione online, sorgenti pubblici e ZIP.
  # Per aprire un programma si toglie in_test=True e si aggiunge il titolo nel modulo di avvertenze.html;
  # limiti e punti da confermare si leggono dal suo definizione.py.
  dict(slug="carichi-traffico", cartella="CalcoloCarichiTraffico", modulo="gui_app.py", versione="", logo="assets/icona.ico", in_test=True,
    gruppo="Azioni sulle costruzioni",
    titolo="Carichi da traffico sui ponti stradali", breve="Carichi da traffico", norma="NTC 2018 §5.1.3 · Circolare 7/2019",
    scheda="Corsie convenzionali, Schema di Carico 1 e ripartizione fra le travi: momento, taglio e gruppi di azioni.",
    intro="Divide la carreggiata in corsie, dispone lo Schema di Carico 1 nella posizione più sfavorevole per una trave e calcola momento, taglio e gruppi di azioni. La ripartizione fra le travi si sceglie fra Courbon, Engesser e Guyon-Massonnet-Bares.",
    verifiche=[("Corsie convenzionali", "NTC 2018 Tab. 5.1.I"), ("Schema di Carico 1", "NTC 2018 Tab. 5.1.II, Fig. 5.1.2"), ("Folla sui marciapiedi", "NTC 2018 §5.1.3.3.3, Tab. 5.1.IV"),
      ("Frenamento", "NTC 2018 §5.1.3.5 [5.1.4]"), ("Azione centrifuga", "NTC 2018 §5.1.3.6"), ("Combinazioni", "NTC 2018 Tab. 5.1.V, Tab. 5.1.VI"), ("Modello di carico di fatica 3", "NTC 2018 §5.1.4.3"),
      ("Ripartizione fra le travi", "Petrangeli, Progettazione e costruzione di ponti, §6.3, §6.4")]),
  dict(slug="verifica-travi-miste", cartella="VerificaTraviMiste", modulo="gui_app.py", versione="", logo="assets/icona.ico", in_test=True,
    gruppo="Ponti",
    titolo="Travi composte acciaio-calcestruzzo", breve="Travi composte", norma="NTC 2018 §4.3 · Circolare 7/2019 · EN 1994-2",
    scheda="Travi in semplice appoggio: fase di getto, esercizio, stato limite ultimo, connessione a pioli e fatica.",
    intro="Verifica una trave composta acciaio-calcestruzzo in semplice appoggio, in fase di getto, in esercizio e allo stato limite ultimo, con la connessione a pioli e la fatica.",
    verifiche=[("Sola trave in fase di getto", "NTC 2018 §4.2.4.1.2"), ("Larghezza collaborante", "NTC 2018 §4.3.2.3"), ("Coefficienti di omogeneizzazione", "EN 1994-2 §5.4.2.2"),
      ("Resistenza a flessione", "NTC 2018 §4.3.4.2.1"), ("Taglio", "NTC 2018 §4.2.4.1.2 · EN 1993-1-5 §5"), ("Connessione a pioli", "NTC 2018 [4.3.8]–[4.3.11], §4.3.4.3.3"),
      ("Armatura trasversale", "NTC 2018 §4.3.4.3.5 · Circolare [C4.3.7]–[C4.3.9]"), ("Fatica dei pioli", "EN 1994-2 §6.8.6.2, §6.8.7.2"), ("Fatica dell'ala inferiore", "EN 1993-2 §9.5.2")]),
  dict(slug="urto-barriera", cartella="VerificaUrtoBarriera", modulo="gui_app.py", versione="", logo="assets/icona.ico", in_test=True,
    gruppo="Ponti",
    titolo="Urto su barriera, cordolo e sbalzo", breve="Urto su barriera", norma="NTC 2018 §5.1.3.10 · Circolare 7/2019",
    scheda="Azioni dell'urto trasmesse dai montanti al cordolo e alla soletta a sbalzo, con le verifiche delle sezioni.",
    intro="Calcola le azioni dell'urto trasmesse dai montanti della barriera al cordolo e alla soletta a sbalzo, e verifica le sezioni a flessione con trazione e a taglio.",
    verifiche=[("Urto sulla barriera", "NTC 2018 §5.1.3.10"), ("Schema di Carico 2", "NTC 2018 §5.1.3.3.3, §5.1.3.3.6"), ("Flessione con trazione", "NTC 2018 §4.1.2.3.4.2, §4.1.4"), ("Taglio", "NTC 2018 [4.1.23] · UNI EN 1992-1-1 §6.2.2")]),
  dict(slug="rinforzi-frp", cartella="VerificaRinforziFRP", modulo="gui_app.py", versione="", logo="assets/icona.ico", in_test=True,
    gruppo="Strutture esistenti",
    titolo="Rinforzo di travi in c.a. con FRP", breve="Rinforzi FRP", norma="CNR-DT 200 R2/2025 · NTC 2018 §8 · Circolare 7/2019",
    scheda="Travi esistenti con compositi incollati all'esterno: flessione, ancoraggio, taglio e tensioni di esercizio.",
    intro="Verifica una trave esistente in calcestruzzo armato rinforzata con compositi FRP incollati all'esterno: flessione, ancoraggio, taglio e tensioni di esercizio.",
    verifiche=[("Materiali esistenti", "CNR-DT 200 R2/2025 §3.3.3(6) · NTC 2018 §8.5.4"), ("Distacco del composito", "CNR-DT 200 R2/2025 (4.7)–(4.13)"), ("Flessione", "CNR-DT 200 R2/2025 §4.3.2"),
      ("Ancoraggio", "CNR-DT 200 R2/2025 §4.3.2.5"), ("Taglio", "CNR-DT 200 R2/2025 §4.4.3 · NTC 2018 [4.1.27], [4.1.28]"), ("Tensioni di esercizio", "CNR-DT 200 R2/2025 (4.58)–(4.63)")]),
]


def versione(cartella, altrimenti=None):
    """Versione scritta nel programma: è l'unico punto da cambiare."""
    base = Path(__file__).resolve().parent.parent.parent / cartella
    for nome in ('versione_standard.py', 'versione.py'):
        if (base / nome).exists():
            return re.search(r'VERSIONE\s*=\s*["\'](.+?)["\']', (base / nome).read_text(encoding='utf-8'))[1]
    return altrimenti


def elenco_definizione(cartella, nome):
    """Elenco di testi (LIMITI o DUBBI) scritto in definizione.py, letto senza eseguire il programma."""
    f = Path(__file__).resolve().parent.parent.parent / cartella / 'definizione.py'
    for n in ast.parse(f.read_text(encoding='utf-8')).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == nome:
            return [html.escape(x, quote=False) for x in ast.literal_eval(n.value)]
    raise ValueError(f'{nome} non trovato in {f}')


for _p in PROGRAMMI:
    if 'limiti' not in _p and not _p.get('in_test'):
        _p['limiti'] = elenco_definizione(_p['cartella'], 'LIMITI')
        _p['dubbi'] = elenco_definizione(_p['cartella'], 'DUBBI')

# La versione scritta nelle schede vale solo per i programmi senza file di versione (ValutazioneMateriali).
for _p in PROGRAMMI:
    _p['versione'] = versione(_p['cartella'], _p['versione'])
