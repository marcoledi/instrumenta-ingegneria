# -*- coding: utf-8 -*-
"""Prepara la parte del sito che riguarda i programmi con l'interfaccia originale.

- py/<slug>.zip: copie non modificate dei file del programma, controllate una per una;
- py/tkinter-web.zip: il modulo tkinter per il browser;
- programmi/<slug>/index.html e app.html, esempi da scaricare, logo;
- il catalogo della home, fra i segni CATALOGO.
Uso:  py -3 strumenti\\prepara.py
"""
import hashlib, html, io, json, re, shutil, sys, zipfile
from pathlib import Path
from PIL import Image
from programmi import PROGRAMMI, REPOSITORY, versione

SITO = Path(__file__).resolve().parent.parent
RADICE = SITO.parent
ESCLUSI_PY = re.compile(r'^(verifica_|test|build)')
ESCLUSI_DATI = {'regressione.json', 'manifest_sha256.json', 'Controlli_eseguiti.json', 'Controlli_interfaccia_v1_1.json', 'Controlli_monitor.json', 'dati_esempio_cubi.json'}
PROGETTI = {'.termica', '.vvento', '.cdap', '.vanc', '.vdett', '.vfess', '.vica', '.vlab', '.vmen', '.vtcir', '.vtraf', '.vapp', '.vfrp', '.vmix', '.vurt'}
IN_TEST = '<span class="in-test">In fase di test</span>'
TORSIONE = dict(slug='verifica-torsione', gruppo='Verifiche di sezioni ed elementi in c.a.', titolo='Verifica a torsione di sezioni in c.a.', norma='NTC 2018 §4.1.2.3.6',
                scheda='Sezioni rettangolari piene o cave monocellulari. Resistenza delle bielle, delle staffe e delle barre longitudinali, interazione taglio-torsione.')


def scrivi(p, t):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(t, encoding='utf-8', newline='\n')


def archivio(dest, voci):
    """Zip riproducibile (date fisse); poi lo rilegge e confronta ogni file con l'originale."""
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nome, origine in sorted(voci):
            z.writestr(zipfile.ZipInfo(nome, (2026, 1, 1, 0, 0, 0)), origine.read_bytes(), zipfile.ZIP_DEFLATED)
    dest.write_bytes(b.getvalue())
    with zipfile.ZipFile(dest) as z:
        for nome, origine in voci:
            if hashlib.sha256(z.read(nome)).digest() != hashlib.sha256(origine.read_bytes()).digest():
                sys.exit(f"Copia diversa dall'originale: {origine}")
    return hashlib.sha256(b.getvalue()).hexdigest()[:10]


def file_programma(base):
    v = [(p.name, p) for p in base.glob('*.py') if not ESCLUSI_PY.match(p.name)]
    v += [(p.name, p) for p in base.glob('*.json') if p.name not in ESCLUSI_DATI]
    for p in (base / 'assets').rglob('*'):
        if p.is_file() and p.suffix.lower() in ('.png', '.ico', '.jpeg', '.jpg'):
            # delle formule bastano la misura base e quella a 100 dpi: il browser usa scala 1
            if re.search(r'@(2x|\d+dpi)\.png$', p.name) and not p.name.endswith('@100dpi.png') and '@2x' not in p.name:
                continue
            v.append((p.relative_to(base).as_posix(), p))
    return v


def scarica(cartella):
    """Pulsante del download: attivo solo quando REPOSITORY, in programmi.py, è compilato."""
    if not REPOSITORY:
        return '<a class="pulsante secondario" aria-disabled="true" title="Il download sarà disponibile alla pubblicazione">Scarica per Windows</a>'
    return f'<a class="pulsante secondario" href="{REPOSITORY}/releases/latest/download/{cartella}.zip">Scarica per Windows</a>'


def tabella(righe, t1='Verifica'):
    return (f'<table class="dati">\n          <tr><th>{t1}</th><th>Riferimento</th></tr>\n' +
            '\n'.join(f'          <tr><td>{a}</td><td>{b}</td></tr>' for a, b in righe) + '\n        </table>')


TESTA = '''<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titolo} — Instrumenta Ingegneria</title>
<meta name="description" content="{descr}">
<link rel="icon" href="../../assets/img/favicon.ico">
<link rel="stylesheet" href="../../assets/css/stile.css">
{altro}</head>
'''


def documentazione(p, esempi):
    e = p.get('extra')
    return TESTA.format(titolo=p['titolo'], descr=html.escape(re.sub('<.*?>', '', p['scheda']) + ' ' + p['norma'] + '. Gratuito, online.'), altro='') + f'''<body>
<header class="testata">
  <div class="contenitore">
    <a class="marchio" href="../../" aria-label="Instrumenta Ingegneria, pagina iniziale"><img src="../../assets/img/instrumenta-logo-fondo-scuro.svg" alt="Instrumenta Ingegneria" width="274" height="56"></a>
    <nav class="menu">
      <a href="../../">Programmi</a>
      <a href="../../chi-sono.html">Chi sono</a>
      <a href="../../avvertenze.html">Avvertenze</a>
    </nav>
  </div>
</header>

<main class="contenitore">
  <div class="briciole"><a href="../../">Programmi</a> › {p['breve']}</div>
  <div class="scheda-testa" style="margin-bottom:12px">
    <img src="../../assets/img/logo-{p['slug']}.png" alt="" style="width:56px;height:56px">
    <div>
      <h2 style="margin:0">{p['titolo']}</h2>
      <span class="norma">{p['norma']} · versione {p['versione']}</span>
    </div>
  </div>
  <p class="testo">{p['intro']}</p>

  <div class="azioni" style="margin:20px 0 28px">
    <a class="pulsante" href="app.html">Usa online</a>
    {scarica(p['cartella'])}
  </div>

  <div class="avvertenza" style="margin-bottom:32px">
    <strong>Avvertenza.</strong> Strumento di supporto fornito senza garanzia. I risultati devono essere controllati dal progettista, che resta responsabile delle verifiche. <a href="../../avvertenze.html">Avvertenze complete</a>.
  </div>

  <div class="testo">
    <section class="sezione">
      <h2>Riferimenti normativi</h2>
      <div class="riquadro">
        {tabella(p['verifiche'], 'Argomento')}
      </div>
    </section>
''' + (f'''
    <section class="sezione">
      <h2>{e[0]}</h2>
      <div class="riquadro">
        {tabella(e[1], 'Formulazione')}
      </div>
    </section>
''' if e else '') + f'''
    <section class="sezione">
      <h2>Campo di applicazione e limiti</h2>
      <div class="riquadro">
        <ul>
''' + '\n'.join(f'          <li>{x}</li>' for x in p['limiti']) + '''
        </ul>
      </div>
    </section>
''' + ('''
    <section class="sezione">
      <h2>Punti ancora da confermare</h2>
      <div class="riquadro">
        <ul>
''' + '\n'.join(f'          <li>{x}</li>' for x in p['dubbi']) + '''
        </ul>
      </div>
    </section>
''' if p.get('dubbi') else '') + '''
    <section class="sezione">
      <h2>Uso online</h2>
      <div class="riquadro">
        <p>La versione online è lo stesso programma della versione per Windows, eseguito nel browser. Salva e riapre gli stessi file, e crea la relazione di calcolo in Word. Serve uno schermo da computer: su telefono le finestre sono troppo grandi.</p>
''' + (('        <p>Esempi da aprire nel programma con File › Apri: ' + ', '.join(f'<a href="esempi/{html.escape(n)}" download>{html.escape(n)}</a>' for n in esempi) + '.</p>\n') if esempi else '') + '''      </div>
    </section>
  </div>
</main>

<footer class="piede">
  <div class="contenitore">
    <p>Instrumenta Ingegneria · Programmi distribuiti con licenza <a href="https://www.gnu.org/licenses/gpl-3.0.html">GNU GPL-3.0</a>, senza garanzia.</p>
    <p>I risultati vanno sempre verificati dal progettista. <a href="../../avvertenze.html">Avvertenze</a> · <a href="../../privacy.html">Privacy</a></p>
  </div>
</footer>
<script src="../../assets/js/privacy.js"></script>
</body>
</html>
'''


def applicazione(p, v_prog, v_web, v_js):
    conf = dict(zip=f"../../py/{p['slug']}.zip?v={v_prog}", web=f'../../py/tkinter-web.zip?v={v_web}', modulo=p['modulo'])
    scelta = ''
    if 'scelta' in p:
        conf.update(classe=p['classe'], scelta=True)
        scelta = f'''
<div class="pannello-app" id="scelta" hidden>
  <div>
    <h2>{p['scelta'][0]}</h2>
    <p>Il programma usa percorsi di verifica diversi nei due casi.</p>
    <div class="azioni">{''.join(f'<button class="pulsante" type="button" data-v="{a}">{b}</button>' for a, b in p['scelta'][1])}</div>
  </div>
</div>
'''
    return TESTA.format(titolo=p['titolo'] + ' — online', descr=p['titolo'] + ', versione online.', altro=f'<link rel="stylesheet" href="../../assets/css/app.css">\n<link rel="stylesheet" href="../../assets/css/tk.css?v={v_js}">\n') + f'''<body class="app-tk">
<div class="barra-sito">
  <a class="barra-marchio" href="../../"><img src="../../assets/img/instrumenta-icona-fondo-scuro.svg" alt="" width="18" height="18">Instrumenta Ingegneria</a> <span>›</span> <strong>{p['titolo']}</strong>
  <a class="fine" href="./">Documentazione</a>
</div>
<nav class="tk-menu" id="menu" aria-label="Menu del programma" hidden></nav>
<div id="area"></div>
<div class="segnala" id="segnala" role="alert" hidden>Il programma ha incontrato un errore in questa operazione. Se si ripete, <a href="../../avvertenze.html#segnalazioni">segnalalo</a> indicando i dati usati.</div>
{scelta}
<div class="pannello-app" id="caricamento">
  <div>
    <div class="ruota"></div>
    <strong>Caricamento del programma</strong>
    <p id="caricamento-testo">Al primo avvio scarica circa 10 MB, poi resta nella memoria del browser.</p>
  </div>
</div>

<script type="application/json" id="configurazione">{json.dumps(conf, ensure_ascii=False)}</script>
<script src="https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js"></script>
<script src="../../assets/js/tk-dom.js?v={v_js}"></script>
<script src="../../assets/js/app-tk.js?v={v_js}"></script>
<script src="../../assets/js/privacy.js"></script>
</body>
</html>
'''


def scheda(p):
    if p.get('in_test'):
        return f'''      <article class="scheda scheda-test">
        <div class="scheda-testa">
          <img src="assets/img/logo-{p['slug']}.png" alt="">
          <div>
            <h3>{p['titolo']}</h3>
            <span class="norma">{p['norma']}</span>
          </div>
        </div>
        <p>{p['scheda']}</p>
        <div class="azioni">{IN_TEST}</div>
      </article>'''
    return f'''      <article class="scheda">
        <div class="scheda-testa">
          <img src="assets/img/logo-{p['slug']}.png" alt="">
          <div>
            <h3><a href="programmi/{p['slug']}/">{p['titolo']}</a></h3>
            <span class="norma">{p['norma']}</span>
          </div>
        </div>
        <p>{p['scheda']}</p>
        <div class="azioni">
          <a class="pulsante" href="programmi/{p['slug']}/app.html">Usa online</a>
          <a class="pulsante secondario" href="programmi/{p['slug']}/">Documentazione</a>
        </div>
      </article>'''


def main():
    img = SITO / 'assets' / 'img'
    v_web = archivio(SITO / 'py' / 'tkinter-web.zip', [('tkinter/' + p.name, p) for p in (SITO / 'py' / 'web' / 'tkinter').glob('*.py')])
    h = hashlib.sha256()
    for n in ('css/tk.css', 'js/tk-dom.js', 'js/app-tk.js'):
        h.update((SITO / 'assets' / n).read_bytes())
    v_js = h.hexdigest()[:10]
    if (img / 'logo-torsione.png').exists() and not (img / 'logo-verifica-torsione.png').exists():
        shutil.copyfile(img / 'logo-torsione.png', img / 'logo-verifica-torsione.png')
    for p in PROGRAMMI:
        base, cart = RADICE / p['cartella'], SITO / 'programmi' / p['slug']
        if (base / p['logo']).exists() or not p.get('in_test'):
            im = Image.open(base / p['logo'])
            if p['logo'].endswith('.ico'):
                im.size = max(im.info['sizes'])
            im.convert('RGBA').resize((112, 112), Image.LANCZOS).save(img / f"logo-{p['slug']}.png")
        if p.get('in_test'):  # solo la scheda: si tolgono le pagine generate in precedenza
            shutil.rmtree(cart, ignore_errors=True)
            (SITO / 'py' / f"{p['slug']}.zip").unlink(missing_ok=True)
            print(f"{p['cartella']}: in fase di test, solo scheda")
            continue
        voci = file_programma(base)
        v = archivio(SITO / 'py' / f"{p['slug']}.zip", voci)
        esempi = sorted(x for x in base.iterdir() if x.suffix in PROGETTI or x.name == 'dati_esempio_cubi.json')
        for x in esempi:
            (cart / 'esempi').mkdir(parents=True, exist_ok=True)
            shutil.copyfile(x, cart / 'esempi' / x.name)
        scrivi(cart / 'index.html', documentazione(p, [x.name for x in esempi]))
        scrivi(cart / 'app.html', applicazione(p, v, v_web, v_js))
        print(f"{p['cartella']}: {len(voci)} file, {(SITO / 'py' / (p['slug'] + '.zip')).stat().st_size // 1024} kB, identici agli originali")
    # le pagine della torsione sono scritte a mano: si aggiornano solo versione e pulsante del download
    tors = SITO / 'programmi' / TORSIONE['slug'] / 'index.html'
    t, n = re.subn(r'<a class="pulsante secondario"[^>]*>Scarica per Windows</a>', lambda m: scarica('VerificaTorsioneCA'), tors.read_text(encoding='utf-8'))
    if n != 1:
        sys.exit('Pulsante del download non trovato nella pagina della torsione')
    v = versione('VerificaTorsioneCA')
    t, n = re.subn(r'(· versione )[^<]+', lambda m: m[1] + v, t)
    app = tors.with_name('app.html')
    a, k = re.subn(r'(· v)\d[^<]*', lambda m: m[1] + v, app.read_text(encoding='utf-8'))
    if n != 1 or k != 1:
        sys.exit('Versione non trovata nelle pagine della torsione')
    scrivi(tors, t)
    scrivi(app, a)
    # catalogo della home, per argomento
    tutti = PROGRAMMI[:1] + [TORSIONE] + PROGRAMMI[1:]
    gruppi = list(dict.fromkeys(p['gruppo'] for p in tutti))
    cat = ''.join(f'\n  <section class="sezione">\n    <h2>{g}</h2>\n    <div class="catalogo">\n' + '\n\n'.join(scheda(p) for p in tutti if p['gruppo'] == g) + '\n    </div>\n  </section>\n' for g in gruppi)
    home = SITO / 'index.html'
    t = home.read_text(encoding='utf-8')
    t, n = re.subn(r'(<!-- CATALOGO -->).*?(  <!-- /CATALOGO -->)', lambda m: m[1] + cat + m[2], t, flags=re.S)
    if n != 1:
        sys.exit('Segni CATALOGO non trovati in index.html')
    scrivi(home, t)


main()
