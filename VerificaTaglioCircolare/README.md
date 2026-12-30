# Verifica a taglio di sezioni circolari in c.a.

Versione 1.5-standard.1 · EN 1992-1-1:2024 §8.2.3 · NTC 2018 §4.1.2.3.5 · EN 1998-3:2005 App. A

Verifica a taglio di sezioni circolari in calcestruzzo armato, per elementi nuovi ed esistenti. Mette a confronto i percorsi normativi, le stime di letteratura, la sezione inscritta, l'equilibrio N-M a fibre e il procedimento SMCFT iterativo.

## Riferimenti
- Elementi nuovi secondo EC2: EN 1992-1-1:2024 §8.2.3, §5.1.6, §12.2
- Elementi nuovi secondo NTC: NTC 2018 §4.1.2.3.5
- Elementi esistenti: UNI EN 1998-3:2005 Appendice A
- Elementi esistenti, pile da ponte: Circolare 21/01/2019 n. 7 §C8.7.2
- Sezione inscritta: EN 1992-1-1:2024 §8.2.3(8)-(9)
- Stime di letteratura: Occhiuzzi §2.5
- SMCFT semplificata iterativa: Bentz, Vecchio e Collins (2006)

## Campo di applicazione e limiti
- Nessuno dei modelli è certificato: usare il programma come confronto fra metodi.
- Le stime di letteratura e la SMCFT sono informative, non sono verifiche normative.
- N è positivo a compressione; M positivo comprime il bordo superiore.
- L'equilibrio N-M a fibre non sostituisce la verifica della sezione inscritta di EC2 §8.2.3(9).
- Se il calcolo iterativo non converge, il programma lo segnala e non dà un valore.
- Ancoraggi e dettagli esecutivi sono esclusi.

## Avvio
`py -3 gui_app.py` (Python 3 con Tkinter), oppure l'eseguibile per Windows dalla pagina Releases.

> **Avvertenza.** I programmi sono strumenti di supporto al calcolo strutturale e non sostituiscono il progettista. Ogni
risultato va controllato da un tecnico abilitato, che resta responsabile del progetto e delle verifiche.

Licenza GNU GPL-3.0, senza garanzia: vedere [LICENSE](../LICENSE).
