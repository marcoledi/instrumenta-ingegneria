# Verifica di mensole tozze in c.a.

Versione 1-standard.1 · NTC 2018 §4.1.2.3.7 · EN 1992-1-1:2005 App. J.3

Verifica di mensole tozze in calcestruzzo armato, rettangolari, rastremate o con smusso, con un modello tirante-puntone. Controlla il tirante principale, i nodi, il puntone e le staffe orizzontali o verticali.

## Riferimenti
- Elementi tozzi e gerarchia delle resistenze: NTC 2018 §4.1.2.3.7
- Modello della mensola e staffe: UNI EN 1992-1-1:2005 Appendice J.3
- Tensioni nei nodi e nel puntone: UNI EN 1992-1-1:2005 §6.5.2, §6.5.4
- Compressione del puntone: UNI EN 1992-1-1:2005 §6.2.2(6)

## Campo di applicazione e limiti
- Il modello vale per 1 ≤ tan θ ≤ 2,5 e ac < z. Se il tirante non è teso il modello non è applicabile.
- fck non superiore a 90 MPa.
- HEd positiva è di trazione, cioè verso l'esterno.
- Il braccio z = 0,8d e la ripartizione fra i due tralicci vengono dal modello di riferimento (Model Code 1990 §6.8.2.2.1), non da un paragrafo di NTC o EC2.
- Il limite 0,83 per ν′ con l'opzione NTC viene dall'Appendice nazionale e non è stato ricontrollato sul testo originale.

## Avvio
`py -3 gui_app.py` (Python 3 con Tkinter), oppure l'eseguibile per Windows dalla pagina Releases.

> **Avvertenza.** I programmi sono strumenti di supporto al calcolo strutturale e non sostituiscono il progettista. Ogni
risultato va controllato da un tecnico abilitato, che resta responsabile del progetto e delle verifiche.

Licenza GNU GPL-3.0, senza garanzia: vedere [LICENSE](../LICENSE).
