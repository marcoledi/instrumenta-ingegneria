# Sito dei programmi

Sito statico: HTML, CSS e JavaScript. Le versioni online eseguono nel browser il codice Python
dei programmi desktop, non modificato, tramite Pyodide (caricato da cdn.jsdelivr.net).

## Come funzionano i programmi online
- **Torsione**: interfaccia web dedicata (`programmi/verifica-torsione/`), motore originale in
  `py/torsione/` e `ponte_web.py`, che collega pagina e motore senza fare calcoli.
- **Gli altri 13**: girano con la loro interfaccia originale (`gui_app.py`). Al posto di Tkinter,
  che nel browser non esiste, c'è `py/web/tkinter/`: un modulo con lo stesso nome che calcola la
  disposizione della finestra e la fa disegnare a `assets/js/tk-dom.js`. Nessun calcolo strutturale
  è riscritto qui.

## Struttura
- `index.html`, `chi-sono.html`, `avvertenze.html` (con il modulo di segnalazione)
- `programmi/<programma>/`: documentazione (`index.html`), versione online (`app.html`), esempi
- `py/<programma>.zip`: copie dei file del programma, controllate con SHA-256
- `strumenti/programmi.py`: testi, norme e limiti mostrati per ogni programma
- `strumenti/prepara.py`: crea pacchetti, pagine e catalogo della home

Le pagine in `programmi/` (tranne la torsione), i file `py/*.zip` e il catalogo in `index.html`
sono generati: per cambiare un testo si modifica `strumenti/programmi.py`, non la pagina.

## Aggiornare il sito dopo una modifica a un programma
Dalla cartella `Sito` (serve Python con Pillow: `py -3 -m pip install pillow`):

```powershell
.\aggiorna_motori.ps1
```

La versione mostrata viene letta dal programma (`versione_standard.py` o `versione.py`).

## Modulo di segnalazione
Le mail partono tramite Web3Forms. Finché `CHIAVE` in `assets/js/contatti.js` è vuota il modulo
resta disattivato.

## Download per Windows
I pulsanti "Scarica per Windows" portano all'ultima Release del repository pubblico. Si attivano
compilando `REPOSITORY` in `strumenti/programmi.py` e rieseguendo `aggiorna_motori.ps1`.

## Prova in locale
Serve un server (Pyodide non funziona aprendo i file con doppio clic):

```powershell
py -3 -m http.server 8765 --directory Sito
```

poi aprire http://localhost:8765.
