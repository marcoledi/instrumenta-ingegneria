# -*- coding: utf-8 -*-
"""Controlli ripetibili: regressione, casi indipendenti calcolati a mano, tabelle, GUI, file e relazione Word.

Uso: py -3 verifica_programma.py   (esito PASS/FAIL per ogni controllo, codice di uscita 1 se ci sono FAIL)
"""
import json, sys, tempfile, zipfile
from pathlib import Path
import calc_engine as ce
from calc_engine import calculate, DEFAULT_INPUTS, InputError

# Regressione: valori dei dati iniziali, registrati il 19/12/2026 (prima versione)
REGRESSIONE = dict(CdA_strutturale='Medio-Alta', CdA_sismica='Medio-Alta', CdA_frane='Bassa',
                   CdA_idraulica='Medio-Alta', CdA_idraulica_frane='Media', CdA_complessiva='Medio-Alta')
INTERMEDI = {('strutturale', 'P'): 'Alta', ('strutturale', 'V'): 'Medio-Alta', ('strutturale', 'E'): 'Media',
             ('sismica', 'P'): 'Alta', ('sismica', 'V'): 'Medio-Alta', ('idraulica', 'sormonto'): 'Media',
             ('idraulica', 'erosione'): 'Medio-Alta'}


def _caso(**kw):
    return calculate({**DEFAULT_INPUTS, **kw})


def casi_indipendenti():
    """Casi ricostruiti a mano sulle tabelle del PDF (non con il motore)."""
    out = []
    # 1. Difettosità Alta → vulnerabilità Alta (Fig. 4.2); P Alta (strada A, 500 veicoli → frequenza Media,
    #    Tab. 4.3) → Tab. 4.10 riga V Alta tutta Alta; Tab. 4.28: strutturale Alta → complessiva Alta.
    r = _caso(difettosita='Alto')
    out.append(('Difettosità Alta → CdA strutturale e complessiva Alta',
                (r['strutturale']['V'], r['CdA_strutturale'], r['CdA_complessiva']), (ce.A, 'Alta', 'Alta')))
    # 2. Ponte recente e poco esposto. Strada E → P Bassa (Tab. 4.3). Difettosità Bassa, 2010 → Medio-Bassa
    #    (Fig. 4.2); norma II cat., L = 20 m ≥ 10, anno 2010 ≥ 2008 → C (Istr. 4.2.2.4bis) → Bassa;
    #    continue c.a. 15 ≤ L < 25 → Media (Tab. 4.6); Fig. 4.2 Bassa/Media → V Bassa. Tab. 4.10 P B, V B → B.
    #    Sismica: ag 0,04 g, T1 → Bassa (Tab. 4.12), suolo A; Tab. 4.13 c.a. iperstatico multi-campata
    #    L ≤ 20 → Medio-Bassa; progetto sismico; difettosità Bassa → Medio-Bassa (Fig. 4.5); Tab. 4.10 P B,
    #    V MB, E ≤ MB → Bassa. Frane e idraulica assenti → Bassa; Tab. 4.29 → Bassa; Tab. 4.28 → Bassa.
    r = _caso(classe_strada=[k for k in ce.CLASSI_STRADA if k.startswith('E')][0],
              difettosita='Basso', difettosita_sismica='Basso', anno_costruzione=2010, anno_progetto=2010,
              schema=ce.SCHEMA_CONTINUE, tgm=3000, alternative=True, ente='Bassa',
              ag=0.04, sottosuolo='A', progetto_sismico=True, frane_assenti=True, idraulica_assente=True)
    out.append(('Ponte recente poco esposto → tutte Bassa',
                (r['strutturale']['P'], r['strutturale']['V'], r['CdA_strutturale'], r['sismica']['V'],
                 r['CdA_sismica'], r['CdA_complessiva']), (ce.B, ce.B, 'Bassa', ce.MB, 'Bassa', 'Bassa')))
    # 3. Frane: PA 3 + PM 9 + PV 2 = 14 → Media (Tab. 4.17); affidabilità limitata → Medio-Alta;
    #    mitigazione assente → Alta. Vulnerabilità: Tab. 4.13 c.a. isostatico multi-campata L ≤ 20 → Medio-Alta;
    #    fondazioni superficiali → Alta; interferenza parziale → Alta. E Media. Tab. 4.18 S A, V A, E M → Alta.
    #    Tab. 4.29: idraulica Medio-Alta, frane Alta → Alta. Tab. 4.28: SF MA, sismica MA, I+F A → Alta.
    r = _caso(frane_assenti=False)
    out.append(('Frane riconosciute, valori iniziali → frane Alta, complessiva Alta',
                (r['frane']['P_somma'], r['frane']['P'], r['frane']['V'], r['CdA_frane'], r['CdA_idraulica_frane'],
                 r['CdA_complessiva']), (14, ce.A, ce.A, 'Alta', 'Alta', 'Alta')))
    # 4. Erosione localizzata: ds = 2a = 2,4 m, df = 2,0 m → IEL = 1,20, non > 1,2 → Medio-Alta (Tab. 4.23)
    r = _caso()
    out.append(('IEL = 1,20 al limite → Medio-Alta (intervalli aperti in basso)',
                (round(r['idraulica']['IEL'], 9), [p for p in r['idraulica']['passi'] if p[0].startswith('ds =')][0][1]),
                (1.2, 'Medio-Alta')))
    # 5. Tetto di roccia a 1,0 m: ds = 1,0, IEL = 0,50 → Bassa (Istr. 4.5.1.9, Tab. 4.23)
    r = _caso(ds_roccia=1.0)
    out.append(('Roccia a 1 m limita ds → IEL 0,50 Bassa',
                (round(r['idraulica']['ds'], 9), [p for p in r['idraulica']['passi'] if p[0].startswith('ds =')][0][1]),
                (1.0, 'Bassa')))
    # 6. Opzione Istr. 4.2.4.2: CdA strutturale Bassa
    r = _caso(io_4242=True)
    out.append(('Istr. 4.2.4.2 → CdA strutturale Bassa', r['CdA_strutturale'], 'Bassa'))
    # 7. Classe della norma (Istr. 4.2.2.4bis)
    out.append(('Classe norma: 1951 → A; I cat. L<10 1990 → B, 1991 → C; II cat. L≥10 2007 → B, 2008 → C',
                (ce.classe_norma(1951, 'I categoria', 5), ce.classe_norma(1990, 'I categoria', 5),
                 ce.classe_norma(1991, 'I categoria', 5), ce.classe_norma(2007, 'II categoria', 12),
                 ce.classe_norma(2008, 'II categoria', 12)), ('A', 'B', 'C', 'B', 'C')))
    # 8. Più di 3 campate nel meccanismo: Tab. 4.6 +1 livello (c.a. appoggiate 20 m: Medio-Alta → Alta)
    r = _caso(n_campate=5, campate_meccanismo=4)
    passi = [p for p in r['strutturale']['passi'] if p[0].startswith('Più di 3')]
    out.append(('4 campate nel meccanismo → Tab. 4.6 da Medio-Alta ad Alta', passi[0][1] if passi else None, 'Alta'))
    # 9-11. Valori esattamente al limite (rilievo 1 della revisione): (inf; sup] senza errori di virgola mobile
    def iel_classe(**kw):
        r = _caso(**kw)
        return [p for p in r['idraulica']['passi'] if p[0].startswith('ds =')][0][1]
    out.append(('a 2,70 / df 4,50: IEL = 1,20 → Medio-Alta', iel_classe(a_pila=2.7, df=4.5), 'Medio-Alta'))
    out.append(('a 1,35 / df 4,50: IEL = 0,60 → Bassa', iel_classe(a_pila=1.35, df=4.5), 'Bassa'))
    r = _caso(Wal=2.7, Wa=18.0)
    out.append(('Wa,l 2,7 / Wa 18: Ca = 15,0 % → Medio-Bassa (Tab. 4.22, riga 10-15 %)',
                [p for p in r['idraulica']['passi'] if p[0].startswith('Ca =')][0][1], 'Medio-Bassa'))
    # 12. Istr. 4.2.2.8 (scelta (a)): continue c.a. L = 8 m (Tab. 4.6 Medio-Bassa), difettosità Medio-Bassa,
    #     anno 2010 → rapidità Media; I cat. L < 10 1995 → classe C → Medio-Bassa; Fig. 4.2 → V Medio-Bassa.
    #     Con progetto 1995 l'opzione non si applica (V resta Medio-Bassa); con progetto 2010 → V Bassa.
    base = dict(schema=ce.SCHEMA_CONTINUE, luce_max=8, luce_media=8, difettosita='Medio-Basso',
                anno_costruzione=2010, categoria_progetto='I categoria', io_4228=True)
    out.append(('Istr. 4.2.2.8 solo con progetto dal 2005',
                (_caso(anno_progetto=1995, **base)['strutturale']['V'], _caso(anno_progetto=2010, **base)['strutturale']['V']),
                (ce.MB, ce.B)))
    # 13. Avviso per frana potenziale con affidabilità buona (Istr. 4.4.2.8)
    r = _caso(frane_assenti=False, tipo_frana='Potenziale', affidabilita='Buona')
    out.append(('Avviso frana potenziale con affidabilità buona', any('4.4.2.8' in a for a in r['avvisi']), True))
    return out


def lettura_numeri():
    from gui_app import parse
    casi = [(('25.000', True), 25000.0), (('25.000', False), 25.0), (('1.20', False), 1.2), (('1,20', False), 1.2),
            (('12.000,5', True), 12000.5), (('1.234.567', True), 1234567.0), (('0,15', False), 0.15)]
    return [('Lettura "%s" (migliaia=%s)' % a, parse(*a), atteso) for a, atteso in casi]


def tabelle():
    """Monotonia: aumentando un fattore la classe non può diminuire."""
    out = []
    def mono2(t):
        return all(t[i][j] <= t[i + 1][j] for i in range(4) for j in range(5)) and \
               all(t[i][j] <= t[i][j + 1] for i in range(5) for j in range(4))
    for nome, d in (('Tab. 4.10', ce.TAB_4_10), ('Tab. 4.18', ce.TAB_4_18), ('Tab. 4.28', ce.TAB_4_28)):
        # in memoria righe e colonne vanno da Alta a Bassa: si confronta in ordine inverso
        ok = all(mono2([r[::-1] for r in d[k][::-1]]) for k in d)
        ok = ok and all(d[k][i][j] <= d[k + 1][i][j] for k in range(4) for i in range(5) for j in range(5))
        out.append((nome + ' monotona', ok, True))
    for nome, t in (('Tab. 4.29', ce.TAB_4_29), ('Tab. 4.27', ce.TAB_4_27), ('Tab. 4.22', ce.TAB_4_22)):
        out.append((nome + ' monotona', mono2([r[::-1] for r in t[::-1]]), True))
    out.append(('Fig. 4.2 schema monotona', all(
        ce.FIG_4_2_SCHEMA[d][s] <= ce.FIG_4_2_SCHEMA[d][s + 1] for d in range(5) for s in range(4)) and all(
        ce.FIG_4_2_SCHEMA[d][s] <= ce.FIG_4_2_SCHEMA[d + 1][s] for d in range(4) for s in range(5)), True))
    out.append(('Fig. 4.5 monotona', all(
        ce.FIG_4_5_DIFETTOSITA[s][d] <= ce.FIG_4_5_DIFETTOSITA[s][d + 1] for s in range(5) for d in range(4)) and all(
        ce.FIG_4_5_DIFETTOSITA[s][d] <= ce.FIG_4_5_DIFETTOSITA[s + 1][d] for s in range(4) for d in range(5)), True))
    return out


def errori():
    out = []
    for nome, kw in (('Luce media > luce massima', dict(luce_media=30)), ('Campate nel meccanismo > campate',
                     dict(campate_meccanismo=5)), ('Wa nulla', dict(Wa=0)), ('Wa,l > Wa', dict(Wal=60)),
                     ('Wg,l > Wg', dict(Wg=10, Wgl=20)), ('Combinazione Tab. 4.6 assente',
                     dict(materiale=ce.MAT_MUR))):
        try:
            _caso(**kw); esito = 'nessun errore'
        except InputError:
            esito = 'InputError'
        out.append(('Dato non valido: ' + nome, esito, 'InputError'))
    return out


def campi():
    from campi import CAMPI
    attesi = set(DEFAULT_INPUTS) - {'note', 'presunti'}
    return [('Campi GUI = dati del motore', sorted(set(CAMPI) ^ attesi), [])]


def gui_e_file():
    out = []
    import tkinter as tk
    import gui_app as g
    from relazione import export_report
    a = g.App(); a.update()
    try:
        out.append(('GUI: calcolo iniziale', a.res['CdA_complessiva'] if a.res else None, 'Medio-Alta'))
        a.vars['frane_assenti'].set(False); a.presunti['ag'].set(True); a.recalc(False)
        out.append(('GUI: frane attive e presunto', (a.res['CdA_complessiva'], a.res['presunti']), ('Alta', ['ag'])))
        stato = str(a.entries['FP3'].cget('state'))
        out.append(('GUI: FP3 disattivato per Tab. 4.21', stato, 'disabled'))
        a.vars['luce_media'].set('30'); a.recalc(False)
        out.append(('GUI: errore nei dati senza eccezioni', a.res, None))
        a.vars['luce_media'].set('20'); a.recalc(False)
        d = Path(tempfile.mkdtemp(prefix='cdap_'))
        # salvataggio e riapertura con le stesse funzioni dati del menu
        dati = {k: (bool(v.get()) if g.CAMPI[k][2] == 'si' else v.get()) for k, v in a.vars.items()}
        dati['presunti'] = ['ag']
        (d / 'p.cdap').write_text(json.dumps({'input': dati}, ensure_ascii=False), encoding='utf-8')
        a.load_defaults(); a._set({**DEFAULT_INPUTS, **json.loads((d / 'p.cdap').read_text('utf-8'))['input']})
        a.recalc(False)
        out.append(('File .cdap: riapertura', (a.res['CdA_complessiva'], a.res['presunti']), ('Alta', ['ag'])))
        export_report(d / 'r.docx', a.values(), a.res)
        with zipfile.ZipFile(d / 'r.docx') as z:
            xml = z.read('word/document.xml').decode('utf-8')
        out.append(('Relazione Word: struttura e contenuti',
                    all(t in xml for t in ('Responsabilità del progettista', 'PRESUNTO', 'Tab. 4.28', 'ALTA',
                                           'Informazioni minime di Livello 0', 'Criterio: Tab. 4.5')), True))
        a.vars['difettosita'].set('Alto'); a.recalc(False)
        out.append(('GUI: guida difettosità aggiornata', a.guide['difettosita'].cget('text').startswith(
            'Tab. 4.5, Alto: G = 5 o 4'), True))
        a.vars['difettosita'].set('Medio'); a.vars['tgm'].set('25.000'); a.recalc(False)
        out.append(('GUI: TGM "25.000" letto come 25 000 (Tab. 4.7 Alto)',
                    any('25.000' in p[1] for p in a.res['strutturale']['passi'] if p[0] == 'Livello di TGM'), True))
        a.vars['tgm'].set('12000'); a.recalc(False)
        prima = a.res['CdA_complessiva']
        for dpi, work in ((96, (0, 0, 1920, 1040)), (192, (0, 0, 3840, 2160)), (144, (-1366, 0, 0, 728))):
            a.monitor_adapter.apply(dpi, work); a.update()
        out.append(('Adattamento DPI 96/192/144 senza modifiche ai risultati', a.res['CdA_complessiva'], prima))
    finally:
        a.destroy()
    return out


def run(con_gui=True):
    righe = []
    r = calculate(DEFAULT_INPUTS)
    for k, v in REGRESSIONE.items():
        righe.append(('Regressione ' + k, r[k], v))
    for (rischio, k), v in INTERMEDI.items():
        righe.append((f'Regressione {rischio}.{k}', ce.nome(r[rischio][k]), v))
    righe += casi_indipendenti() + tabelle() + errori() + campi() + lettura_numeri()
    if con_gui:
        try:
            righe += gui_e_file()
        except Exception as ex:                                   # pragma: no cover
            righe.append(('GUI e file', repr(ex), 'nessuna eccezione'))
    esiti = [dict(controllo=n, ottenuto=repr(o), atteso=repr(a), esito='PASS' if o == a else 'FAIL')
             for n, o, a in righe]
    return dict(totale=len(esiti), fail=sum(e['esito'] == 'FAIL' for e in esiti), controlli=esiti)


if __name__ == '__main__':
    res = run('--senza-gui' not in sys.argv)
    for e in res['controlli']:
        print(f"{e['esito']:4}  {e['controllo']}" + ('' if e['esito'] == 'PASS' else
                                                      f"   ottenuto {e['ottenuto']}, atteso {e['atteso']}"))
    print(f"\n{res['totale'] - res['fail']}/{res['totale']} PASS")
    sys.exit(1 if res['fail'] else 0)
