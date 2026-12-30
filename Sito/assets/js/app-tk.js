/* Avvio online dei programmi con interfaccia originale.
   Scarica Pyodide, il pacchetto del programma (file originali non modificati) e il
   modulo tkinter per il browser, poi esegue il programma come farebbe Python su Windows. */
(function () {
  'use strict';
  const conf = JSON.parse(document.getElementById('configurazione').textContent);
  const $ = id => document.getElementById(id);
  const carica = $('caricamento'), testo = $('caricamento-testo');

  function errore(messaggio) {
    carica.innerHTML = '<div><h2>Il programma non è partito</h2><p></p><div class="azioni"><button class="pulsante" type="button">Riprova</button></div></div>';
    carica.querySelector('p').textContent = messaggio;
    carica.querySelector('button').onclick = () => location.reload();
    carica.hidden = false;
  }
  document.addEventListener('programma-errore', () => { const s = $('segnala'); s.hidden = false; clearTimeout(s._t); s._t = setTimeout(() => { s.hidden = true; }, 12000); });
  document.addEventListener('programma-chiuso', () => {
    carica.innerHTML = '<div><h2>Programma chiuso</h2><p>I dati non salvati sono andati persi.</p><div class="azioni"><button class="pulsante" type="button">Riapri</button><a class="pulsante secondario" href="./">Documentazione</a></div></div>';
    carica.querySelector('button').onclick = () => location.reload();
    carica.hidden = false;
  });

  function scegli() {
    if (!conf.scelta) return Promise.resolve('');
    return new Promise(ok => {
      const p = $('scelta'); p.hidden = false; carica.hidden = true;
      p.querySelectorAll('button').forEach(b => { b.onclick = () => { p.hidden = true; carica.hidden = false; ok(b.dataset.v); }; });
    });
  }
  async function pacchetto(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error('File non disponibile: ' + url.split('?')[0]);
    return r.arrayBuffer();
  }

  async function avvia() {
    if (typeof loadPyodide === 'undefined') { errore('Non è stato possibile scaricare il motore Python da internet. Controlla la connessione e riprova.'); return; }
    // il motore si scarica mentre l'utente sceglie
    const pronti = Promise.all([loadPyodide(), pacchetto(conf.web), pacchetto(conf.zip)]);
    pronti.catch(() => {});
    try {
      const scelto = await scegli();
      const [py, web, prog] = await pronti;
      testo.textContent = 'Avvio del programma…';
      await new Promise(r => setTimeout(r, 30));
      py.unpackArchive(web, 'zip', { extractDir: '/web' });
      py.unpackArchive(prog, 'zip', { extractDir: '/programma' });
      tkdom.avvia($('area'), $('menu'));
      py.globals.set('_modulo', conf.modulo); py.globals.set('_scelto', scelto); py.globals.set('_classe', conf.classe || '');
      await py.runPythonAsync(`
import sys, os, types
sys.path[:0] = ['/programma', '/web']
os.chdir('/programma')
sys.argv = [_modulo]
import tkinter
tkinter._avvia()
if _classe:
    _m = __import__(_modulo[:-3])
    _app = getattr(_m, _classe)(_scelto)
else:
    _m = types.ModuleType('__main__')
    _m.__file__ = '/programma/' + _modulo
    sys.modules['__main__'] = _m
    with open(_m.__file__, encoding='utf-8-sig') as _f:
        exec(compile(_f.read(), _m.__file__, 'exec'), _m.__dict__)
tkinter._aggiorna()
`);
      window.motorePython = py;
      carica.hidden = true;
      document.body.dataset.pronto = '1';
    } catch (e) {
      console.error(e);
      errore(navigator.onLine ? 'Si è verificato un errore durante l\'avvio. Riprova; se continua, segnalalo dalla pagina Avvertenze.' : 'Il computer non è connesso a internet.');
    }
  }
  window.addEventListener('beforeunload', ev => { if (document.body.dataset.usato && carica.hidden) ev.preventDefault(); });
  $('area').addEventListener('input', () => { document.body.dataset.usato = '1'; });
  avvia();
})();
