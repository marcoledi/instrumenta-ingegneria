/* Sintesi dell'informativa, mostrata alla prima visita.
   È solo informativa: il sito non usa cookie che richiedono il consenso.
   La chiusura si ricorda nel browser (localStorage), senza inviare nulla.
   Se privacy.html cambia in modo rilevante, aggiornare VERSIONE: la finestra ricompare a tutti. */
(function () {
  'use strict';
  const VERSIONE = '2026-12-30';
  const VOCE = 'instrumenta-privacy';
  const pagina = new URL('../../privacy.html', document.currentScript.src).href;
  try { if (localStorage.getItem(VOCE) === VERSIONE) return; } catch (e) { /* memoria del browser bloccata */ }

  const f = document.createElement('section');
  f.className = 'finestra-privacy';
  f.setAttribute('aria-label', 'Privacy in breve');
  f.innerHTML = `
    <h2>La tua privacy in breve</h2>
    <ul>
      <li>I dati che inserisci nei programmi restano nel tuo browser.</li>
      <li>Niente pubblicità, statistiche di visita o cookie di profilazione.</li>
      <li>Nome ed email servono solo a risponderti, se mi scrivi dal modulo.</li>
      <li>Il sito usa servizi esterni, che ricevono il tuo indirizzo IP.</li>
    </ul>
    <div class="azioni">
      <button class="pulsante" type="button">Ho capito</button>
      <a href="${pagina}">Informativa completa</a>
    </div>`;
  f.querySelector('button').addEventListener('click', () => {
    try { localStorage.setItem(VOCE, VERSIONE); } catch (e) { /* ricomparirà alla prossima pagina */ }
    f.remove();
  });
  // i programmi online ascoltano la tastiera su tutta la pagina
  f.addEventListener('keydown', e => e.stopPropagation());
  document.body.append(f);
})();
