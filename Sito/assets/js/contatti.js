/* Modulo di segnalazione della pagina Avvertenze.
   Il sito è statico: la mail la spedisce il servizio Web3Forms (https://web3forms.com).
   Per attivarlo incolla qui sotto la "access key" ricevuta da Web3Forms.
   La chiave può stare nel codice pubblico: serve solo a scrivere alla casella collegata,
   che non compare nel sito. */
const CHIAVE = '5d027007-b0fb-4c8d-856a-84567d50bfdd';

(function () {
  'use strict';
  const modulo = document.getElementById('modulo-segnalazioni');
  const esito = document.getElementById('modulo-esito');
  const invia = modulo.querySelector('button');
  const mostra = (testo, tipo) => { esito.textContent = testo; esito.className = 'modulo-esito ' + tipo; };

  if (!CHIAVE) {
    modulo.querySelectorAll('input, select, textarea, button').forEach(c => { c.disabled = true; });
    mostra('Il modulo non è ancora attivo.', 'attesa');
    return;
  }

  modulo.addEventListener('submit', async ev => {
    ev.preventDefault();
    const d = Object.fromEntries(new FormData(modulo));
    if (d.botcheck) return;
    invia.disabled = true;
    mostra('Invio in corso…', 'attesa');
    try {
      const r = await fetch('https://api.web3forms.com/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({
          access_key: CHIAVE,
          subject: d.tipo + ' — ' + d.programma,
          from_name: d.nome,
          name: d.nome,
          email: d.email,
          Tipo: d.tipo,
          Programma: d.programma,
          message: d.messaggio
        })
      });
      const risposta = await r.json().catch(() => ({}));
      if (!r.ok || !risposta.success) throw new Error(risposta.message || r.status);
      modulo.reset();
      mostra('Messaggio inviato, grazie. Ti rispondo all\'indirizzo che hai indicato.', 'ok');
    } catch (e) {
      console.error(e);
      mostra('Il messaggio non è partito: il testo è ancora nel modulo. Controlla la connessione e riprova.', 'no');
    }
    invia.disabled = false;
  });
})();
