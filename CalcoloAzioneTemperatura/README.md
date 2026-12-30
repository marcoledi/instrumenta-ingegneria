# Azione della temperatura

Versione 1.2-standard.1 · NTC 2018 §3.5 · EN 1991-1-5:2003

Calcolo delle azioni termiche per edifici, strutture industriali e ponti: zona climatica, temperature minima e massima dell'aria e componenti uniforme e lineare.

## Riferimenti
- Azione della temperatura: NTC 2018 §3.5.2, §3.5.3, §3.5.5
- Edifici: EN 1991-1-5:2003 §5
- Ponti: EN 1991-1-5:2003 §6
- Strutture industriali: EN 1991-1-5:2003 §7

## Campo di applicazione e limiti
- Calcola solo le azioni: non esegue verifiche di resistenza.
- I parametri nazionali iniziali sono quelli raccomandati dalla EN: l'annesso italiano non è stato considerato.
- Oltre 2100 m di quota il programma dà un avviso, oltre 4810 m un errore: sono soglie del programma, la norma non le fissa.
- Per le strutture industriali le differenze di temperatura sono stime limite, senza un modello della parete.

## Avvio
`py -3 gui_app.py` (Python 3 con Tkinter), oppure l'eseguibile per Windows dalla pagina Releases.

> **Avvertenza.** I programmi sono strumenti di supporto al calcolo strutturale e non sostituiscono il progettista. Ogni
risultato va controllato da un tecnico abilitato, che resta responsabile del progetto e delle verifiche.

Licenza GNU GPL-3.0, senza garanzia: vedere [LICENSE](../LICENSE).
