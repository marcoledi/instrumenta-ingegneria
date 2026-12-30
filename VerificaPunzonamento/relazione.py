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


def _campo_visibile(key, inputs):
    """Un campo con visibilita' condizionata e' incluso nella relazione solo
    se la condizione (definita in campi.CONDIZIONI_VISIBILITA) e' soddisfatta
    per i valori di input correnti."""
    cond = campi.CONDIZIONI_VISIBILITA.get(key)
    if cond is None:
        return True
    campo_ctrl, valori = cond
    return inputs.get(campo_ctrl) in valori


def esporta_relazione(path, inputs, res, intestazione=None):
    """
    path           percorso del .docx da creare
    inputs         dizionario dei dati di input (chiavi di calc_engine)
    res            risultati restituiti da calc_engine.calculate()
    intestazione   dict opzionale con 'progetto', 'elemento', 'note'
    """
    intestazione = intestazione or {}
    doc = DocxWriter(titolo="Relazione di calcolo — verifica a punzonamento",
                     autore=campi.AUTORE)

    # ------------------------------------------------------------ intestazione
    logo = campi.resource_path("assets", "icona.png")
    if os.path.isfile(logo):
        doc.image(logo, larghezza_cm=2.4, align="center")
    doc.paragraph("RELAZIONE DI CALCOLO", bold=True, size=18, align="center",
                  color="10233A", space_after=40)
    doc.paragraph("Verifica a punzonamento di soletta/platea in c.a. su pilastro — UNI EN 1992-1-1:2024 §8.4",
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
    righe.append(["Tipo di elemento", inputs.get("tipo_elemento", "")])
    righe.append(["Posizione del supporto", inputs.get("pos_supp", "")])
    righe.append(["Software", f"{campi.APP_NAME} v{campi.VERSIONE}"])
    doc.table([["Riferimento", "Descrizione"]] + righe,
              larghezze=[2800, 6400], allineamenti=["left", "left"])
    if intestazione.get("note"):
        doc.paragraph("Note: " + intestazione["note"], italic=True, size=9)

    # ------------------------------------------------------------ 1. input
    doc.heading("1. Dati di input", 1)
    for titolo_sez, lista in campi.INPUT_SECTIONS:
        righe_sez = [["Grandezza", "Valore", "Unità"]]
        for key, label, unit, tipo, opzioni in lista:
            if not _campo_visibile(key, inputs):
                continue
            righe_sez.append([label, fmt_auto(inputs.get(key)), unit])
        if len(righe_sez) == 1:
            continue
        doc.heading(titolo_sez.capitalize(), 3)
        doc.table(righe_sez, larghezze=[5600, 2000, 1600],
                  allineamenti=["left", "right", "center"])

    # ------------------------------------------------------- 2. grandezze di base
    doc.page_break()
    doc.heading("2. Grandezze di base", 1)
    righe = [["Parametro", "Valore", "Unità"]]
    for key, label, unit, dec, nota in campi.GRANDEZZE_DI_BASE:
        righe.append([label, fmt(res.get(key), dec), unit])
    doc.table(righe, larghezze=[5600, 2000, 1600],
              allineamenti=["left", "right", "center"])

    # --------------------------------------- 3. verifica senza armatura
    doc.page_break()
    doc.heading("3. Verifica senza armatura a punzonamento", 1)
    for f in norme.FORMULE_SENZA_ARMATURA:
        _scheda_formula(doc, f)
    righe = [["Grandezza", "Valore", "Unità"]]
    for key, label, unit, dec, nota in campi.SENZA_ARMATURA:
        righe.append([label, fmt(res.get(key), dec), unit])
    doc.table(righe, larghezze=[5600, 2000, 1600],
              allineamenti=["left", "right", "center"])
    _esito(doc, res.get("esito_senza", ""))

    # ---------------------------------------- 4. verifica con armatura
    doc.page_break()
    doc.heading("4. Verifica con armatura a punzonamento", 1)
    for f in norme.FORMULE_CON_ARMATURA:
        _scheda_formula(doc, f)
    righe = [["Grandezza", "Valore", "Unità"]]
    for key, label, unit, dec, nota in campi.CON_ARMATURA:
        righe.append([label, fmt(res.get(key), dec), unit])
    doc.table(righe, larghezze=[5600, 2000, 1600],
              allineamenti=["left", "right", "center"])

    doc.heading("4.1 Dettagli costruttivi", 2)
    righe = [["Grandezza", "Valore", "Unità"]]
    for key, label, unit, dec, nota in campi.DETTAGLI_COSTRUTTIVI:
        righe.append([label, fmt(res.get(key), dec), unit])
    for key, label in (("chk_s0", "Prima fila (s0,min ≤ s0 ≤ s0,max)"),
                        ("chk_phiw", "Diametro (ϕw ≤ ϕw,max)"),
                        ("chk_sr", "Passo radiale (sr ≤ sr,max)"),
                        ("chk_st", "Passo tangenziale (st ≤ st,max)"),
                        ("chk_aout", "Ultima fila (0 ≤ aout ≤ aout,max)")):
        if key in res:
            righe.append([label, res.get(key, ""), ""])
    doc.table(righe, larghezze=[5600, 2000, 1600],
              allineamenti=["left", "right", "center"])

    doc.heading("4.2 Esito complessivo", 2)
    _esito(doc, res.get("esito_tot", ""))

    # ------------------------------------------------------------ chiusura
    doc.page_break()
    doc.heading("5. Riferimenti normativi", 1)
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


def _esito(doc, testo):
    ok = str(testo).startswith("VERIFICA SODDISFATTA")
    doc.paragraph(testo or "—", bold=True, size=12,
                  color="0A7A2A" if ok else "B30000")


_RIFERIMENTI = [
    "UNI EN 1992-1-1:2024 (Eurocodice 2, nuova generazione) — §8.4 Verifica a punzonamento",
    "UNI EN 1992-1-1:2024 — §12.5.1 Dettagli costruttivi dell'armatura a punzonamento",
    "UNI EN 1992-1-1:2024 — §8.2.1(4) Parametro di scabrezza ddg",
    "UNI EN 1992-1-1:2024 — §4.3.3, Tab. 4.3: valori raccomandati di γV e γC (Allegato nazionale italiano non disponibile nell'archivio normativo: valori da confermare)",
    "Formule di §8.4.3-§8.4.4 allineate al testo pubblicato della norma (dicembre 2026)",
]
