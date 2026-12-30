/* Versione web di VerificaTorsioneCA.
   Il calcolo è eseguito da calc_engine.py (copia identica del programma desktop) tramite Pyodide.
   Questo file gestisce solo interfaccia, schemi e file: replica gui_app.py, schema.py e pannello_esito.py. */
'use strict';

const BLU = '#1a4d7a', ROSSO = '#b64a3c', VERDE = '#0a7a2a', ROSSO_NO = '#b30000';
const PY_FILE = ['calc_engine.py', 'campi.py', 'ponte_web.py'];
const GRUPPI = [
  ['Azioni e geometria', ['TEd', 'VEd', 'VRcd', 'theta', 'tipo_sezione', 'b', 'h', 'c', 't_top', 't_bottom', 't_left', 't_right']],
  ['Materiali', ['fck', 'alpha_cc', 'gamma_c', 'fyk', 'gamma_s']],
  ['Armature', ['phi_s', 'n_s', 's', 'phi_top', 'n_top', 'phi_bottom', 'n_bottom', 'phi_side', 'n_side']],
];
// Etichette brevi del pannello input, come in gui_app.py
const BREVI = { TEd: 'TEd — Momento torcente', VEd: 'VEd — Taglio di progetto', VRcd: 'VRcd — Resistenza cls a taglio', theta: 'θ — Angolo bielle', b: 'b — Larghezza esterna', h: 'h — Altezza esterna', c: 'c — Bordo-centro barra', fck: 'fck — Resistenza cls', fyk: 'fyk — Acciaio armature' };
const NOTE = {
  'Azioni e geometria': 'VRcd: da verifica a taglio della stessa sezione. c: dal bordo esterno al centro barra. Sezioni cave: NTC richiede pareti di spessore almeno 2c; una parete più sottile è accettata con avviso e t è lo spessore minimo reale.',
  'Armature': 'Barre laterali escluse quelle agli spigoli. n efficaci = 1 indica un braccio della staffa chiusa. Armature assegnate alla torsione.',
};
const PARETI = ['t_top', 't_bottom', 't_left', 't_right'];

let ponte = null, META = null, res = null, attesa = null;
const campi = {};
const $ = (id) => document.getElementById(id);

/* ---------- Formattazione numeri (virgola decimale) ---------- */
function numero(x, dec) {
  if (!isFinite(x)) return '∞';
  const [int, fr] = Math.abs(x).toFixed(dec).split('.');
  const s = int.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (fr ? ',' + fr : '');
  return (x < 0 && Number(x.toFixed(dec)) !== 0 ? '-' : '') + s;
}
function fmt(x) { // come gui_app.fmt
  if (typeof x === 'boolean') return x ? 'OK' : 'NON OK';
  if (x === 'inf') return '∞';
  if (typeof x === 'string') return x;
  return numero(x, 3);
}
function g(x) { // equivalente di :g con virgola decimale
  return String(Number(Number(x).toPrecision(6))).replace('.', ',');
}
const val = (x) => (x === 'inf' ? Infinity : x === '-inf' ? -Infinity : x);

/* ---------- Schede ---------- */
function creaSchede(idSchede, idPannelli, titoli) {
  const schede = $(idSchede), pannelli = $(idPannelli), out = [];
  titoli.forEach((t, i) => {
    const b = document.createElement('button');
    b.type = 'button'; b.role = 'tab'; b.textContent = t; b.setAttribute('aria-selected', i === 0);
    const p = document.createElement('div');
    p.className = 'pannello'; p.role = 'tabpanel'; p.hidden = i !== 0;
    b.onclick = () => {
      [...schede.children].forEach((x) => x.setAttribute('aria-selected', x === b));
      [...pannelli.children].forEach((x) => (x.hidden = x !== p));
      if (t === 'Schema') disegna();
    };
    schede.appendChild(b); pannelli.appendChild(p); out.push(p);
  });
  return out;
}

/* ---------- Pannello input ---------- */
function costruisciInput() {
  const lookup = Object.fromEntries(META.FIELDS.map(([k, l, u]) => [k, [l, u]]));
  const pagine = creaSchede('schede-input', 'pannelli-input', GRUPPI.map((x) => x[0]));
  GRUPPI.forEach(([titolo, chiavi], i) => {
    const fs = document.createElement('fieldset');
    fs.innerHTML = `<legend>${titolo}</legend>`;
    for (const k of chiavi) {
      const riga = document.createElement('label');
      riga.className = 'campo';
      let etichetta, unita, el;
      if (k === 'tipo_sezione') {
        [etichetta, unita] = ['Tipo di sezione', '-'];
        el = document.createElement('select');
        el.innerHTML = '<option>Piena</option><option>Cava</option>';
        el.onchange = () => { aggiornaPareti(); modificato(); };
      } else {
        [etichetta, unita] = lookup[k];
        etichetta = BREVI[k] || etichetta;
        el = document.createElement('input');
        el.type = 'text'; el.inputMode = 'decimal'; el.autocomplete = 'off';
        el.oninput = modificato;
        el.onkeydown = (e) => { if (e.key === 'ArrowUp' || e.key === 'ArrowDown') { naviga(el, e.key === 'ArrowUp' ? -1 : 1); e.preventDefault(); } };
      }
      riga.innerHTML = `<span>${etichetta}</span>`;
      riga.appendChild(el);
      riga.insertAdjacentHTML('beforeend', `<span class="unita">${unita}</span>`);
      fs.appendChild(riga);
      campi[k] = el;
    }
    pagine[i].appendChild(fs);
    if (NOTE[titolo]) pagine[i].insertAdjacentHTML('beforeend', `<p class="nota">${NOTE[titolo]}</p>`);
  });
}
function naviga(el, d) {
  const attivi = Object.values(campi).filter((x) => x.tagName === 'INPUT' && !x.disabled && x.offsetParent);
  const n = attivi[(attivi.indexOf(el) + d + attivi.length) % attivi.length];
  n.focus(); n.select();
}
function aggiornaPareti() {
  const cava = campi.tipo_sezione.value === 'Cava';
  PARETI.forEach((k) => (campi[k].disabled = !cava));
}
function imposta(dati) {
  const m = Object.assign({}, META.DEFAULTS, dati);
  for (const [k, el] of Object.entries(campi)) el.value = String(m[k]).replace('.', ',');
  aggiornaPareti();
  ricalcola(false);
}
function valori() { // come gui_app.values: virgola o punto decimale
  const v = {}, errati = [];
  for (const [k, el] of Object.entries(campi)) {
    el.classList.remove('errato');
    if (k === 'tipo_sezione') { v[k] = el.value; continue; }
    const s = el.value.trim().replace(',', '.');
    if (!/^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/.test(s)) { el.classList.add('errato'); errati.push(k); continue; }
    v[k] = Number(s);
  }
  return { v, errati };
}
function modificato() {
  clearTimeout(attesa);
  attesa = setTimeout(() => ricalcola(false), 350);
}

/* ---------- Calcolo ---------- */
function ricalcola(mostra = true) {
  clearTimeout(attesa);
  const { v, errati } = valori();
  let errore = null;
  if (errati.length) {
    const nomi = Object.fromEntries(META.FIELDS.map(([k, l]) => [k, BREVI[k] || l]));
    errore = 'Valore non numerico: ' + errati.map((k) => nomi[k]).join(', ');
  } else {
    const r = JSON.parse(ponte.calcola(JSON.stringify(v)));
    if (r.errore) errore = r.errore; else res = r;
  }
  if (errore) {
    res = null;
    document.querySelectorAll('[data-chiave]').forEach((td) => (td.textContent = '—'));
    svuotaEsito('esito-torsione'); svuotaEsito('esito-interazione');
    $('stato').textContent = 'Correggere i dati: ' + errore;
    disegna();
    if (mostra) alert('Dati non validi\n\n' + errore);
    return false;
  }
  document.querySelectorAll('[data-chiave]').forEach((td) => (td.textContent = fmt(res[td.dataset.chiave])));
  aggiornaEsito();
  $('stato').textContent = 'Calcolo aggiornato — ' + res.outcome;
  disegna();
  return true;
}

/* ---------- Risultati ---------- */
function costruisciRisultati() {
  const [schema, derivate, torsione, interazione] = creaSchede('schede-risultati', 'pannelli-risultati',
    ['Schema', 'Grandezze derivate', 'Verifica torsione', 'Interazione taglio torsione']);
  schema.innerHTML = `<div class="schemi">
    <fieldset><legend>Sezione</legend><svg id="svg-sezione"></svg></fieldset>
    <fieldset><legend>Sviluppo longitudinale</legend><svg id="svg-sviluppo"></svg></fieldset></div>`;
  const tabella = (righe) => '<fieldset><legend>Valori calcolati</legend><table class="valori">' +
    righe.map(([k, l, u]) => `<tr><td>${l}</td><td class="v" data-chiave="${k}">—</td><td class="u">${u}</td></tr>`).join('') + '</table></fieldset>';
  derivate.innerHTML = '<div class="titolo-sezione">Grandezze derivate</div>' + tabella(META.DERIVED);
  torsione.innerHTML = '<div class="titolo-sezione">Verifica torsione</div><div id="avvisi"></div>' +
    '<div class="esito" id="esito-torsione" data-sub="Sfruttamento — NTC 2018 §4.1.2.3.6"></div>' + tabella(META.RESISTANCES);
  interazione.innerHTML = '<div class="titolo-sezione">Interazione taglio torsione</div>' +
    '<div class="esito" id="esito-interazione" data-sub="Sfruttamento — interazione [4.1.40]"></div>' + tabella(META.INTERACTION) +
    '<p style="margin-top:14px">VRcd deve riferirsi alla stessa sezione e allo stesso angolo θ.</p>';
}
// come pannello_esito.riga
function riga(label, domanda, capacita, unita, { dec = 2, eta = null, ok = null, stato = null } = {}) {
  if (eta === null && domanda !== null && capacita !== null && stato === null)
    eta = capacita > 0 ? Math.abs(domanda) / capacita : (domanda === 0 ? 0 : Infinity);
  if (ok === null && eta !== null && stato === null) ok = eta <= 1 + 1e-12;
  return { label, domanda, capacita, unita, eta, ok, dec, stato };
}
function mostraEsito(id, righe, ok) {
  const box = $(id);
  let html = `<div class="esito-titolo ${ok ? 'ok' : 'no'}">${ok ? 'VERIFICA SODDISFATTA' : 'VERIFICA NON SODDISFATTA'}</div>`;
  const conEta = righe.filter((r) => r.eta !== null);
  let sub = box.dataset.sub;
  if (conEta.length) {
    const max = conEta.reduce((a, b) => (b.eta > a.eta ? b : a));
    sub += ' · Sfruttamento massimo ' + (isFinite(max.eta) ? numero(100 * max.eta, 1) + ' %' : 'non finito') + ' (' + max.label + ')';
  }
  html += `<div class="esito-sub">${sub}</div>`;
  for (const r of righe) {
    const valori = r.domanda !== null ? numero(r.domanda, r.dec) + (r.capacita !== null ? ' / ' + numero(r.capacita, r.dec) : '') + (r.unita !== '—' ? ' ' + r.unita : '') : '';
    const f = r.eta === null ? 0 : (isFinite(r.eta) ? Math.max(0, Math.min(1, r.eta)) : 1);
    const colore = r.ok ? VERDE : ROSSO_NO;
    const barra = r.eta !== null && r.ok !== null ? `<div class="barra"><span style="width:${100 * f}%;background:${colore}"></span></div>` : '<div></div>';
    const pc = r.eta !== null && isFinite(r.eta) ? numero(100 * r.eta, 1) + ' %' : '—';
    const st = r.stato ? `<span class="st c-av">${r.stato}</span>` : r.ok === null ? '<span class="st c-na">—</span>' : `<span class="st ${r.ok ? 'c-ok' : 'c-no'}">${r.ok ? 'OK' : 'NON OK'}</span>`;
    html += `<div class="riga-esito"><div>${r.label}<br><small style="color:var(--testo-tenue)">${valori}</small></div>${barra}<div class="pc">${pc}</div>${st}</div>`;
  }
  box.innerHTML = html;
}
function svuotaEsito(id) {
  $(id).innerHTML = '<div class="esito-titolo" style="color:var(--na)">Dati incompleti o non validi</div>';
  $('avvisi').innerHTML = '';
}
function aggiornaEsito() { // come gui_app.update_esito
  const r = res, T = r.input.TEd;
  const righe = [
    riga('Bielle compresse TRcd [4.1.35]', T, val(r.TRcd), 'kNm'),
    riga('Staffe TRsd [4.1.36]', T, val(r.TRsd), 'kNm'),
    riga('Barre longitudinali TRld [4.1.37]', T, val(r.TRld), 'kNm'),
    riga('Limiti 1 ≤ ctg θ ≤ 2,5 [4.1.38]', r.cot, null, '—', { ok: r.angle_ok }),
    riga('Barre longitudinali nei quattro spigoli', null, null, '—', { ok: r.corners_ok }),
  ];
  if (r.avvisi && r.avvisi.length) righe.push(riga('Spessore pareti ≥ 2c (t = spessore minimo reale)', r.t, r.two_c, 'mm', { dec: 0, stato: 'AVVISO' }));
  mostraEsito('esito-torsione', righe, r.ok);
  mostraEsito('esito-interazione', [riga('Interazione TEd/TRcd + VEd/VRcd [4.1.40]', val(r.interaction), 1, '—', { eta: val(r.interaction) })], r.interaction_ok);
  $('avvisi').innerHTML = (r.avvisi || []).map((a) => `<div class="avvisi">${a}</div>`).join('');
}

/* ---------- Schemi (come schema.py) ---------- */
function svgEl(svg, tag, attr, testo) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [k, v] of Object.entries(attr)) e.setAttribute(k, v);
  if (testo !== undefined) e.textContent = testo;
  svg.appendChild(e);
  return e;
}
function preparaSvg(svg) {
  const { width, height } = svg.getBoundingClientRect();
  const w = Math.max(width, 300), h = Math.max(height, 300);
  svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
  svg.innerHTML = `<defs><marker id="${svg.id}-f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="${BLU}"/></marker></defs>`;
  return [w, h];
}
function testo(svg, x, y, s, ruota = false) {
  const righe = String(s).split('\n');
  const t = svgEl(svg, 'text', { x, y, 'text-anchor': 'middle', 'dominant-baseline': 'middle', 'font-size': 12, fill: '#10233a', transform: ruota ? `rotate(-90 ${x} ${y})` : '' });
  righe.forEach((r, i) => {
    const sp = document.createElementNS('http://www.w3.org/2000/svg', 'tspan');
    sp.setAttribute('x', x); sp.setAttribute('dy', i === 0 ? `${-(righe.length - 1) * 0.6}em` : '1.2em');
    sp.textContent = r; t.appendChild(sp);
  });
}
function quota(svg, x, y, X, Y, s, verticale = false) {
  const m = `url(#${svg.id}-f)`;
  svgEl(svg, 'line', { x1: x, y1: y, x2: X, y2: Y, stroke: BLU, 'marker-start': m, 'marker-end': m });
  if (verticale) testo(svg, x + 16, (y + Y) / 2, s, true); else testo(svg, (x + X) / 2, y - 15, s);
}
function disegna() {
  const sez = $('svg-sezione'), svl = $('svg-sviluppo');
  if (!sez || !sez.getBoundingClientRect().width) return;
  disegnaSezione(sez); disegnaSviluppo(svl);
}
function disegnaSezione(svg) {
  const [w, h] = preparaSvg(svg);
  if (!res) return;
  const v = res.input, b = v.b, H = v.h, cava = v.tipo_sezione === 'Cava';
  const k = Math.min((w - 160) / b, (h - 200) / H), x = (w - b * k) / 2, y = (h - H * k) / 2, X = x + b * k, Y = y + H * k;
  svgEl(svg, 'rect', { x, y, width: b * k, height: H * k, fill: '#eef1f5', stroke: '#475569' });
  let ml, mr, mt, mb;
  if (cava) {
    svgEl(svg, 'rect', { x: x + v.t_left * k, y: y + v.t_top * k, width: (b - v.t_left - v.t_right) * k, height: (H - v.t_top - v.t_bottom) * k, fill: 'white', stroke: '#475569' });
    [mt, mb, ml, mr] = [v.t_top * k / 2, v.t_bottom * k / 2, v.t_left * k / 2, v.t_right * k / 2];
  } else ml = mr = mt = mb = (res.t * k) / 2;
  svgEl(svg, 'rect', { x: x + ml, y: y + mt, width: X - mr - x - ml, height: Y - mb - y - mt, fill: 'none', stroke: BLU, 'stroke-width': 2, 'stroke-dasharray': '7 4' });
  const attivi = ['top', 'bottom', 'side'].filter((a) => v['n_' + a] > 0).map((a) => v['phi_' + a]);
  const o = (v.c - Math.max(0, ...attivi) / 2 - v.phi_s / 2) * k;
  svgEl(svg, 'rect', { x: x + o, y: y + o, width: b * k - 2 * o, height: H * k - 2 * o, fill: 'none', stroke: ROSSO, 'stroke-width': 2 });
  const barra = (xx, yy, d) => svgEl(svg, 'circle', { cx: xx, cy: yy, r: Math.max(3, Math.min(10, (d * k) / 2)), fill: ROSSO });
  for (const [suf, yy] of [['top', y + v.c * k], ['bottom', Y - v.c * k]]) {
    const n = Math.trunc(v['n_' + suf]);
    for (let i = 0; i < Math.min(n, 300); i++) barra(n === 1 ? (x + X) / 2 : x + v.c * k + (i * (b - 2 * v.c) * k) / (n - 1), yy, v['phi_' + suf]);
  }
  const ns = Math.trunc(v.n_side), nl = Math.floor((ns + 1) / 2), nr = Math.floor(ns / 2);
  for (const [n, xx] of [[nl, x + v.c * k], [nr, X - v.c * k]])
    for (let i = 0; i < Math.min(n, 300); i++) barra(xx, y + v.c * k + ((i + 1) * (H - 2 * v.c) * k) / (n + 1), v.phi_side);
  quota(svg, x, y - 32, X, y - 32, `b = ${g(b)} mm`);
  quota(svg, X + 25, y, X + 25, Y, `h = ${g(H)} mm`, true);
  quota(svg, x, Y + 35, x + v.c * k, Y + 35, `c = ${g(v.c)} mm`);
  testo(svg, w / 2, 24, 'Sezione rettangolare ' + v.tipo_sezione.toLowerCase());
  testo(svg, w / 2, h - 38, cava ? `t sup/inf = ${g(v.t_top)}/${g(v.t_bottom)} mm\nt sx/dx = ${g(v.t_left)}/${g(v.t_right)} mm` : 'Rosso: armature\nBlu: fibra media del profilo resistente');
  // freccia del momento torcente (arco da 40° a 320° in senso antiorario)
  const cx = x - 45, cy = (y + Y) / 2, R = 23, rad = (a) => (a * Math.PI) / 180;
  svgEl(svg, 'path', { d: `M ${cx + R * Math.cos(rad(40))} ${cy - R * Math.sin(rad(40))} A ${R} ${R} 0 1 0 ${cx + R * Math.cos(rad(320))} ${cy - R * Math.sin(rad(320))}`, fill: 'none', stroke: BLU, 'stroke-width': 2 });
  svgEl(svg, 'line', { x1: cx + R * 0.76, y1: cy + R * 0.64, x2: cx + R * 0.94, y2: cy + R * 0.3, stroke: BLU, 'stroke-width': 2, 'marker-end': `url(#${svg.id}-f)` });
  testo(svg, cx, cy + 48, `TEd\n${g(v.TEd)} kNm`);
}
function disegnaSviluppo(svg) {
  const [w, h] = preparaSvg(svg);
  if (!res) return;
  const v = res.input, H = v.h, L = Math.max(4 * v.s, H);
  const k = Math.min((w - 140) / L, (h - 170) / H), x = (w - L * k) / 2, y = (h - H * k) / 2, X = x + L * k, Y = y + H * k;
  svgEl(svg, 'rect', { x, y, width: L * k, height: H * k, fill: '#eef1f5', stroke: '#475569' });
  if (v.tipo_sezione === 'Cava')
    for (const yy of [y + v.t_top * k, Y - v.t_bottom * k]) svgEl(svg, 'line', { x1: x, y1: yy, x2: X, y2: yy, stroke: '#94a3b8', 'stroke-dasharray': '4 3' });
  const n = Math.trunc(L / v.s);
  for (let i = 0; i <= Math.min(n, 300); i++) {
    const xx = x + i * v.s * k;
    if (xx <= X) svgEl(svg, 'line', { x1: xx, y1: y + v.c * k, x2: xx, y2: Y - v.c * k, stroke: ROSSO, 'stroke-width': 2 });
  }
  for (const yy of [y + v.c * k, Y - v.c * k]) svgEl(svg, 'line', { x1: x, y1: yy, x2: X, y2: yy, stroke: ROSSO, 'stroke-width': 2 });
  quota(svg, x, Y + 32, x + v.s * k, Y + 32, `s = ${g(v.s)} mm`);
  quota(svg, X + 22, y, X + 22, Y, `h = ${g(H)} mm`, true);
  testo(svg, w / 2, h - 25, `Staffe chiuse ϕ ${g(v.phi_s)} mm — n efficaci = ${g(v.n_s)}`);
}

/* ---------- File ---------- */
function scarica(nome, contenuto, tipo) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([contenuto], { type: tipo }));
  a.download = nome; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function collegaComandi() {
  $('cmd-nuovo').onclick = () => imposta(META.DEFAULTS);
  $('cmd-calcola').onclick = () => ricalcola(true);
  $('cmd-salva').onclick = () => { if (ricalcola(true)) scarica('torsione.vtor', ponte.salva_vtor(JSON.stringify(valori().v)), 'application/json'); };
  $('cmd-csv').onclick = () => { if (ricalcola(true)) { scarica('torsione.csv', '\ufeff' + ponte.csv_risultati(JSON.stringify(valori().v)), 'text/csv'); $('stato').textContent = 'CSV salvato'; } };
  $('cmd-apri').onclick = () => $('file-apri').click();
  $('file-apri').onchange = async (e) => {
    const f = e.target.files[0]; e.target.value = '';
    if (!f) return;
    try { imposta(JSON.parse(ponte.leggi_vtor(await f.text()))); $('stato').textContent = 'Dati aperti: ' + f.name; }
    catch (ex) { alert('Apertura dati\n\n' + String(ex.message || ex).split('\n').filter(Boolean).pop()); }
  };
  document.addEventListener('keydown', (e) => { if (e.key === 'F5') { e.preventDefault(); ricalcola(true); } });
  window.addEventListener('resize', disegna);
  document.querySelectorAll('.app-comandi button').forEach((b) => (b.disabled = false));
}

/* ---------- Avvio ---------- */
(async function avvio() {
  try {
    const py = await loadPyodide();
    for (const nome of PY_FILE) {
      const r = await fetch('../../py/torsione/' + nome, { cache: 'no-cache' });
      if (!r.ok) throw new Error('File non trovato: ' + nome);
      py.FS.writeFile('/home/pyodide/' + nome, await r.text());
    }
    ponte = py.pyimport('ponte_web');
    META = JSON.parse(ponte.meta());
    costruisciInput();
    costruisciRisultati();
    collegaComandi();
    $('caricamento').hidden = true;
    imposta(META.DEFAULTS);
  } catch (ex) {
    $('caricamento-testo').textContent = 'Impossibile avviare il motore di calcolo: ' + (ex.message || ex) + '. Serve una connessione a Internet e un browser aggiornato.';
    document.querySelector('.ruota').style.display = 'none';
  }
})();
