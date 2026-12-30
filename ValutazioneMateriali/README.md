# Valutazione dei materiali esistenti

Versione 10 · NTC 2018 §11.2 · Circolare 7/2019 §C8.5.4.2, §C11.2.6

Valutazione delle resistenze dei materiali esistenti a partire dalle prove: carote e cubi di calcestruzzo e provini di acciaio.

## Riferimenti
- Controllo della resistenza del calcestruzzo: NTC 2018 §11.2.1, §11.2.5, §11.2.10.1
- Strutture esistenti: Circolare 21/01/2019 n. 7 §C8.5.4.2
- Carote e fattore di disturbo: Circolare 21/01/2019 n. 7 §C11.2.6, Tab. C11.2.6.I
- Ponti esistenti: ANSFISA, Istruzioni operative §6.3.4

## Campo di applicazione e limiti
- Il fattore di disturbo si applica alle carote e segue la tabella a gradini; ai cubi non si applica.
- I cubi sono convertiti in resistenza cilindrica con il coefficiente 0,83.
- Sotto 10 MPa il programma usa il fattore 1,10 e dà un avviso.

## Avvio
`py -3 gui_materiali.py` (Python 3 con Tkinter), oppure l'eseguibile per Windows dalla pagina Releases.

> **Avvertenza.** I programmi sono strumenti di supporto al calcolo strutturale e non sostituiscono il progettista. Ogni
risultato va controllato da un tecnico abilitato, che resta responsabile del progetto e delle verifiche.

Licenza GNU GPL-3.0, senza garanzia: vedere [LICENSE](../LICENSE).
