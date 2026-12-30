"""Ponte fra la pagina web e il motore di VerificaTorsioneCA.

Non esegue calcoli: chiama calc_engine.calculate (copiato senza modifiche dal
programma desktop) e scrive salvataggi .vtor e CSV con lo stesso formato di
gui_app.py (save_data e write_csv). Scambia dati con JavaScript in JSON.
"""
import csv, io, json, math
from campi import FIELDS, DEFAULTS
from calc_engine import calculate, DERIVED, RESISTANCES, INTERACTION


def _js(x):
    # JSON non ammette infinito: lo si passa come testo
    if isinstance(x, float) and not math.isfinite(x):
        return 'inf' if x > 0 else '-inf'
    if isinstance(x, dict):
        return {k: _js(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_js(v) for v in x]
    return x


def meta():
    return json.dumps({'FIELDS': FIELDS, 'DEFAULTS': DEFAULTS, 'DERIVED': DERIVED,
                       'RESISTANCES': RESISTANCES, 'INTERACTION': INTERACTION})


def calcola(dati_json):
    try:
        r = calculate(json.loads(dati_json))
    except (ValueError, OverflowError) as ex:
        return json.dumps({'errore': str(ex)})
    return json.dumps(_js(r))


def salva_vtor(dati_json):
    # come gui_app.save_data: schema versione 2
    r = calculate(json.loads(dati_json))
    return json.dumps({'version': 2, 'input': r['input']}, indent=2)


def leggi_vtor(testo):
    # come gui_app.load_data: legge 'input' e lo convalida con il motore
    data = json.loads(testo.lstrip('\ufeff'))['input']
    calculate(data)
    merged = dict(DEFAULTS)
    merged.update(data)
    return json.dumps(merged)


def csv_risultati(dati_json):
    # come gui_app.write_csv: separatore punto e virgola, virgola decimale (BOM aggiunto dalla pagina)
    r = calculate(json.loads(dati_json))

    def value(v):
        if isinstance(v, bool): return 'OK' if v else 'NON OK'
        if isinstance(v, (int, float)): return str(v).replace('.', ',')
        return str(v)
    out = io.StringIO()
    w = csv.writer(out, delimiter=';')
    w.writerow(['Sezione', 'Grandezza', 'Valore', 'Unità'])
    w.writerow(['Input', 'Tipo di sezione', r['input']['tipo_sezione'], '-'])
    for k, label, unit in FIELDS: w.writerow(['Input', label, value(r['input'][k]), unit])
    for k, label, unit in DERIVED + RESISTANCES + INTERACTION: w.writerow(['Risultati', label, value(r[k]), unit])
    w.writerow(['Risultati', 'Esito complessivo', r['outcome'], '-'])
    return out.getvalue()
