# Instrumenta Ingegneria

Programmi gratuiti e open source per il calcolo strutturale, con versione online e versione per Windows.

> **Avvertenza.** I programmi sono strumenti di supporto al calcolo strutturale e non sostituiscono il progettista. Ogni
risultato va controllato da un tecnico abilitato, che resta responsabile del progetto e delle verifiche.

| Cartella | Programma | Riferimenti | Versione |
|---|---|---|---|
| [CalcoloAzioneTemperatura](CalcoloAzioneTemperatura/) | Azione della temperatura | NTC 2018 §3.5 · EN 1991-1-5:2003 | 1.2-standard.1 |
| [CalcoloAzioneVento](CalcoloAzioneVento/) | Azione del vento sui ponti | NTC 2018 §3.3 · CNR-DT 207 R1/2018 | 1.1-standard.1 |
| [ClasseAttenzionePonti](ClasseAttenzionePonti/) | Classe di attenzione dei ponti | Istruzioni Operative ANSFISA, rev. 04/08/2025, Cap. 4 | 1-standard.1 |
| [ValutazioneMateriali](ValutazioneMateriali/) | Valutazione dei materiali esistenti | NTC 2018 §11.2 · Circolare 7/2019 §C8.5.4.2, §C11.2.6 | 10 |
| [VerificaAncoraggi](VerificaAncoraggi/) | Verifica di ancoraggi post-installati | EN 1992-4:2018 §7.2 | 1.5-standard.1 |
| [VerificaDettagliCostruttivi](VerificaDettagliCostruttivi/) | Verifica dei dettagli costruttivi | NTC 2018 §4.1.6, §7.4.6 | 1.1-standard.1 |
| [VerificaFessurazione](VerificaFessurazione/) | Verifica della fessurazione | EN 1992-1-1:2024 §9.2.3 | 1.1-standard.1 |
| [VerificaInterfacceCA](VerificaInterfacceCA/) | Verifica di interfacce fra getti in c.a. | UNI EN 1992-1-1:2024 §8.2.6 | 5.1-standard.1 |
| [VerificaLunghezzaAncoraggio](VerificaLunghezzaAncoraggio/) | Lunghezza di ancoraggio delle barre | EN 1992-1-1:2024 §11.4 | 1.3-standard.1 |
| [VerificaMensoleTozze](VerificaMensoleTozze/) | Verifica di mensole tozze in c.a. | NTC 2018 §4.1.2.3.7 · EN 1992-1-1:2005 App. J.3 | 1-standard.1 |
| [VerificaPunzonamento](VerificaPunzonamento/) | Verifica a punzonamento di solette e platee | UNI EN 1992-1-1:2024 §8.4 | 1.4-standard.1 |
| [VerificaTaglioCA](VerificaTaglioCA/) | Verifica a taglio di sezioni in c.a. | NTC 2018 §4.1.2.3.5 · confronto fra 13 formulazioni | 2.7-standard.1 |
| [VerificaTaglioCircolare](VerificaTaglioCircolare/) | Verifica a taglio di sezioni circolari in c.a. | EN 1992-1-1:2024 §8.2.3 · NTC 2018 §4.1.2.3.5 · EN 1998-3:2005 App. A | 1.5-standard.1 |
| [VerificaTorsioneCA](VerificaTorsioneCA/) | Verifica a torsione di sezioni in c.a. | NTC 2018 §4.1.2.3.6 | 1.6.1 |

## Uso
- **Online:** la cartella [Sito](Sito/) contiene il sito, che esegue gli stessi programmi nel browser.
- **Windows:** scaricare lo ZIP del programma dalla pagina Releases, estrarlo e aprire il file EXE. Non richiede installazione.
  Gli eseguibili non sono firmati: al primo avvio Windows può mostrare un avviso di SmartScreen.
- **Da sorgente:** con Python 3 e Tkinter, dalla cartella del programma eseguire `py -3 gui_app.py`
  (`gui_materiali.py` per ValutazioneMateriali, `gui_app_interfaccia.py` per VerificaInterfacceCA).

I programmi usano solo la libreria standard di Python. Unità: mm, m, kN, MPa. Numeri con la virgola decimale.

## Creare gli eseguibili
```powershell
py -3 -m pip install -r requirements-build.txt
```
Poi, dalla cartella del programma: `py -3 -m PyInstaller --noconfirm NomeProgramma.spec`.

## Test
I file `verifica_*.py` di ogni programma sono i test. Alcuni aprono per poco la finestra del programma.

## Segnalazioni
Per un errore di calcolo indicare i dati inseriti, il risultato ottenuto, quello atteso e il paragrafo della norma.

## Licenza
Copyright (C) 2026 Marco Febbo

Questo programma è software libero: è possibile ridistribuirlo e modificarlo secondo i termini della
GNU General Public License, versione 3, pubblicata dalla Free Software Foundation. È distribuito nella
speranza che sia utile, ma SENZA ALCUNA GARANZIA, neppure quella implicita di commerciabilità o di
idoneità a uno scopo particolare. Il testo completo è nel file [LICENSE](LICENSE).

Componenti e dati di terzi: vedere [TERZE_PARTI.md](TERZE_PARTI.md).
