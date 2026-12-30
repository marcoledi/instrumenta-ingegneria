# -*- coding: utf-8 -*-
"""
relazione.py
Composizione della relazione di calcolo in formato Microsoft Word (.docx)
a partire dai dati di input e dai risultati di calc_engine.calculate().

Usa solo docx_writer.py (libreria standard): nessun pacchetto da installare
e nessun bisogno di Microsoft Word per generare il file.
"""
import os
from datetime import datetime

import campi
import norme
from campi import fmt, fmt_auto
from docx_writer import DocxWriter


def esporta_relazione(path, inputs, res, intestazione=None, norme_selezionate=None):
    """
    path                 percorso del .docx da creare
    inputs               dizionario dei dati di input (chiavi B6, B7, ...)
    res                  risultati restituiti da calc_engine.calculate()
    intestazione         dict opzionale con 'progetto', 'elemento', 'note'
    norme_selezionate    lista di id (norme.NORME_CONFRONTO) da dettagliare;
                         None = tutte
    """
    intestazione = intestazione or {}
    doc = DocxWriter(titolo="Relazione di calcolo — verifica a taglio",
                     autore=campi.AUTORE)

    # ------------------------------------------------------------ intestazione
    logo = campi.resource_path("assets", "icona.png")
    if os.path.isfile(logo):
        doc.image(logo, larghezza_cm=2.4, align="center")
    doc.paragraph("RELAZIONE DI CALCOLO", bold=True, size=18, align="center",
                  color="10233A", space_after=40)
    doc.paragraph("Verifica a taglio di sezioni in cemento armato — confronto tra normative",
                  align="center", size=11, space_after=60)
    doc.paragraph(campi.AUTORE, align="center", bold=True, size=12, color="1A4D7A")
    doc.paragraph(datetime.now().strftime("Data: %d/%m/%Y  ore %H:%M"),
                  align="center", size=9)
    doc.separator()

    righe = []
    if intestazione.get("progetto"):
        righe.append(["Progetto / opera", intestazione["progetto"]])
    if intestazione.get("elemento"):
        righe.append(["Elemento strutturale", intestazione["elemento"]])
    righe.append(["Software", f"{campi.APP_NAME} v{campi.VERSIONE}"])
    doc.table([["Riferimento", "Descrizione"]] + righe,
              larghezze=[2800, 6400], allineamenti=["left", "left"])
    if intestazione.get("note"):
        doc.paragraph("Note: " + intestazione["note"], italic=True, size=9)

    # ------------------------------------------------------------ 1. input
    doc.heading("1. Dati di input", 1)
    for titolo_sez, lista in campi.INPUT_SECTIONS:
        doc.heading(titolo_sez.capitalize(), 3)
        righe = [["Grandezza", "Valore", "Unità"]]
        for key, label, unit in lista:
            righe.append([label, fmt_auto(inputs.get(key)), unit])
        doc.table(righe, larghezze=[5600, 2000, 1600],
                  allineamenti=["left", "right", "center"])

    # ------------------------------------------------------- 2. derivate
    doc.heading("2. Grandezze derivate", 1)
    for f in norme.FORMULE_DERIVATE:
        doc.paragraph(f["titolo"] + " — " + f["riferimento"], italic=True, size=9,
                      color="44546A", space_after=40)
        doc.image(campi.formula_image(f["id"], hidpi=True))
    righe = [["Parametro", "Valore", "Unità"]]
    for key, label, unit in campi.DERIVED_LABELS:
        righe.append([label, fmt(res.get(key), campi.DECIMALI.get(key, 2)), unit])
    doc.table(righe, larghezze=[5600, 2000, 1600],
              allineamenti=["left", "right", "center"])

    # --------------------------------------- 3. senza armatura trasversale
    doc.page_break()
    doc.heading("3. Verifica senza armatura trasversale", 1)
    for avviso in res.get("avvisi", []):
        doc.paragraph("AVVISO: " + avviso, size=10)
    if res.get("vicino_appoggio"):
        doc.paragraph("Carico vicino all'appoggio (av ≤ 2d, NTC §4.1.2.3.5.3): taglio ridotto con "
                      "β = max(av; 0,5d)/(2d) per la verifica senza armatura; con armatura si verificano "
                      "VEd,red ≤ As·fyd·sinα [4.1.32] (staffe nel tratto 0,75·av), VEd ≤ VRcd e "
                      "VEd ≤ 0,5·bw·d·ν·fcd [4.1.33] con il taglio non ridotto.", size=10)
    _scheda_formula(doc, norme.FORMULE_NTC[0])
    righe = [
        ["Grandezza", "Valore", "Unità"],
        ["VRd,c — resistenza a taglio [4.1.23]", fmt(res["VRd_c"]), "kN"],
        ["VEd,red — taglio di progetto ridotto", fmt(res["VEd_red"]), "kN"],
        ["Indice di verifica VEd,red / VRd,c", fmt(res["idx_57"]), "-"],
    ]
    doc.table(righe, larghezze=[5600, 2000, 1600],
              allineamenti=["left", "right", "center"])
    _esito(doc, res["esito_59"],
           "VERIFICA SODDISFATTA — VRd,c ≥ VEd,red",
           "VERIFICA NON SODDISFATTA — VRd,c < VEd,red")

    # ---------------------------------------- 4. con armatura trasversale
    doc.heading("4. Verifica con armatura trasversale", 1)
    for f in norme.FORMULE_NTC[1:]:
        _scheda_formula(doc, f)
    righe = [
        ["Grandezza", "Valore", "Unità"],
        ["VRsd — resistenza lato acciaio [4.1.27]", fmt(res["VRsd"]), "kN"],
        ["VRcd — resistenza lato calcestruzzo [4.1.28]", fmt(res["VRcd"]), "kN"],
        ["VRd = min(VRsd; VRcd) [4.1.29]", fmt(res["VRd"]), "kN"],
        ["Indice di verifica VEd,red / VRd", fmt(res["idx_65"]), "-"],
        ["ctgθ compreso fra 1 e 2,5", "SI" if res["ctg_ok"] else "NO", "-"],
        ["Limite appoggio non ridotto [4.1.33]", fmt(res["limite_appoggio"]), "-"],
    ]
    doc.table(righe, larghezze=[5600, 2000, 1600],
              allineamenti=["left", "right", "center"])
    _esito(doc, res["esito_67"],
           "VERIFICA SODDISFATTA — VRd ≥ VEd,red",
           "VERIFICA NON SODDISFATTA — VRd < VEd,red")

    # ----------------------------------------------- 5. confronto normative
    doc.page_break()
    doc.heading("5. Confronto tra formulazioni normative", 1)
    doc.paragraph("Sezioni prive di armatura trasversale a taglio: resistenza VRd calcolata "
                  "secondo le diverse formulazioni normative, a parità di dati di input.",
                  size=10)
    righe = [list(campi.COMPARISON_HEADERS)]
    colori = [None]
    for v in res["confronto_id"]:
        if not v["valido"]:
            esito, col = "N/A — dato insufficiente", "7F7F7F"
        elif v["ok"]:
            esito, col = "OK", "0A7A2A"
        else:
            esito, col = "NON OK", "B30000"
        righe.append([v["nome"], fmt(v["VRd"], 2), fmt(v["indice"], 2), esito])
        colori.append([None, None, None, col])
    doc.table(righe, larghezze=[4200, 1700, 1700, 2000], colori=colori,
              allineamenti=["left", "right", "right", "center"])

    doc.heading("5.1 Formulazioni adottate", 2)
    for n in norme.NORME_CONFRONTO:
        if norme_selezionate and n["id"] not in norme_selezionate:
            continue
        valori = next((v for v in res["confronto_id"] if v["id"] == n["id"]), None)
        doc.heading(n["nome"], 3)
        doc.paragraph(n["riferimento"], italic=True, size=9, color="44546A",
                      space_after=40)
        doc.image(campi.formula_image(n["id"], hidpi=True))
        if n.get("note"):
            doc.paragraph(n["note"], size=9)
        sim = [["Simbolo", "Descrizione", "Valore", "Unità"]]
        for s in n.get("simboli", []):
            etichetta, unit, descr = norme.SIMBOLI.get(s, (s, "", ""))
            sim.append([etichetta, descr, fmt(res.get(s), campi.DECIMALI.get(s, 2)), unit])
        if valori:
            sim.append(["VRd", "resistenza a taglio di calcolo",
                        fmt(valori["VRd"], 2) if valori["valido"] else "N/A", "kN"])
            sim.append(["VEd,red/VRd", "indice di verifica",
                        fmt(valori["indice"], 2) if valori["valido"] else "N/A", "-"])
        doc.table(sim, larghezze=[1400, 4600, 1700, 1200],
                  allineamenti=["left", "left", "right", "center"])

    # ------------------------------------------------------------ chiusura
    doc.heading("6. Riferimenti normativi", 1)
    for r in _RIFERIMENTI:
        doc.paragraph("•  " + r, size=9, space_after=40)
    doc.separator()
    doc.paragraph(f"Elaborato con {campi.APP_NAME} v{campi.VERSIONE} — {campi.AUTORE}. "
                  "I risultati devono essere validati dal progettista.",
                  italic=True, size=8, color="7F7F7F", align="center")

    doc.paragraph('Il sottoscritto Ing. Febbo Marco declina ogni responsabilità per i risultati forniti dal software e per il loro utilizzo; la verifica dei dati, dei calcoli e della loro idoneità al caso specifico resta a carico dell’utilizzatore.', size=9)
    doc.save(path)
    return path


def _scheda_formula(doc, f):
    doc.paragraph(f["titolo"], bold=True, size=10, color="1A4D7A", space_after=20)
    doc.paragraph(f["riferimento"], italic=True, size=9, color="44546A", space_after=40)
    doc.image(campi.formula_image(f["id"], hidpi=True))


def _esito(doc, ok, testo_ok, testo_no):
    doc.paragraph(testo_ok if ok else testo_no, bold=True, size=12,
                  color="0A7A2A" if ok else "B30000")


_RIFERIMENTI = [
    "D.M. 17/01/2018 — Norme Tecniche per le Costruzioni (NTC 2018), §4.1.2.3.5",
    "Circolare 21/01/2019 n. 7 C.S.LL.PP. — Istruzioni per l'applicazione delle NTC 2018",
    "EN 1992-1-1:2005 (Eurocodice 2) §6.2.2 — 6.2.3",
    "EN 1992-1-1:2023 (nuova generazione Eurocodice 2) §8.2",
    "D.M. 204/2022 — Linee Guida per la classificazione e gestione del rischio dei ponti esistenti",
    "ACI 318-14 — Building Code Requirements for Structural Concrete, §22.5",
    "fib Model Code for Concrete Structures 2010, §7.3.3 — fib Model Code 2020",
    "SIA 262:2013 — Construction en béton, §4.3.3",
    "CSA A23.3-04 — Design of Concrete Structures, §11.3",
    "JSCE Standard Specifications for Concrete Structures 2007 — Design",
    "FD P 18-717 — Guide d'application de l'Eurocode 2",
]
