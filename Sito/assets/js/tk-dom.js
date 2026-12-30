/* Disegno nel browser delle interfacce Tkinter originali.
   Il modulo Python Sito/py/web/tkinter calcola la disposizione e invia qui un elenco
   di operazioni già pronte; questo file le applica al DOM e restituisce gli eventi.
   Nessun calcolo strutturale viene svolto qui. */
(function () {
  'use strict';
  const el = {};              // numero del widget -> elemento
  let py = null;              // funzione Python che riceve gli eventi
  let radice = null, barra = null, area = null, tenda = null;
  let occupato = false; const coda = [];
  let moto = false, rotella = 0, rotellaPresa = false;
  const penna = document.createElement('canvas').getContext('2d');

  function invia(tipo, id, dati) {
    if (!py) return false;
    if (occupato) { coda.push([tipo, id, dati]); setTimeout(svuota, 0); return false; }
    return py(tipo, id, JSON.stringify(dati || {}));
  }
  function svuota() { while (coda.length && !occupato) { const e = coda.shift(); invia(e[0], e[1], e[2]); } }

  function crea(id, tipo, padre) {
    let e;
    if (tipo === 'entry') { e = document.createElement('input'); e.type = 'text'; e.autocomplete = 'off'; e.spellcheck = false; }
    else if (tipo === 'select') e = document.createElement('select');
    else if (tipo === 'text') { e = document.createElement('textarea'); e.spellcheck = false; }
    else {
      e = document.createElement('div');
      if (tipo === 'canvas') {
        e._k = document.createElement('div'); e._k.className = 'tk-tela';
        e._s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        e._k.appendChild(e._s); e.appendChild(e._k);
      } else if (tipo === 'tree') {
        e._t = document.createElement('div'); e._t.className = 'tk-testa';
        e._k = document.createElement('div'); e._k.className = 'tk-righe';
        e.appendChild(e._t); e.appendChild(e._k);
        e._k.addEventListener('scroll', () => { e._t.scrollLeft = e._k.scrollLeft; scorso(id, e._k); });
      } else if (tipo === 'scroll') {
        e._c = document.createElement('div'); e._c.className = 'tk-cursore'; e.appendChild(e._c); trascina(e, id);
      } else { e._c = document.createElement('div'); e._c.className = 'tk-dec'; e.appendChild(e._c); }
      if (tipo === 'canvas') e.addEventListener('scroll', () => scorso(id, e));
    }
    e.dataset.w = id; e.classList.add('tk', 'tk-' + tipo);
    if (!/entry|select|text/.test(tipo)) e.tabIndex = (tipo === 'button' || tipo === 'check') ? 0 : -1;
    if (tipo === 'button') e.setAttribute('role', 'button');
    el[id] = e;
    if (tipo === 'root') { area.appendChild(e); radice = e; }
    else if (tipo === 'toplevel') finestra(id, e);
    else { const p = el[padre]; (p._s && p._k ? p._k : p).appendChild(e); }
  }
  function scorso(id, n) {
    if (Math.abs((n._px || 0) - n.scrollLeft) < 1 && Math.abs((n._py || 0) - n.scrollTop) < 1) return;
    n._px = n.scrollLeft; n._py = n.scrollTop; invia('scorri', id, { x: n.scrollLeft, y: n.scrollTop });
  }
  function finestra(id, e) {
    const f = document.createElement('div'); f.className = 'tk-finestra';
    const t = document.createElement('div'); t.className = 'tk-titolo';
    t.innerHTML = '<span></span><button type="button" aria-label="Chiudi">×</button>';
    t.lastChild.onclick = () => invia('chiudi', id);
    const m = document.createElement('div'); m.className = 'tk-menu'; m.hidden = true;
    f.appendChild(t); f.appendChild(m); f.appendChild(e); e._f = f; e._m = m; area.appendChild(f);
  }
  function trascina(e, id) {
    e.addEventListener('pointerdown', ev => {
      ev.preventDefault(); const v = e.classList.contains('v'), r = e.getBoundingClientRect(), c = e._c.getBoundingClientRect();
      const pos = v ? ev.clientY : ev.clientX, ini = v ? c.top : c.left, fin = v ? c.bottom : c.right;
      const lung = v ? r.height : r.width, org = v ? r.top : r.left;
      if (pos < ini || pos > fin) { invia('barra', id, { op: 'pagina', n: pos < ini ? -1 : 1 }); return; }
      const scarto = pos - ini; e.setPointerCapture(ev.pointerId);
      // il cursore ha una lunghezza minima: la corsa utile è quella che resta
      const corsa = Math.max(1, lung - (fin - ini)), campo = 1 - (e._b - e._a); let attesa = 0, ultimo = 0;
      const vai = () => { attesa = 0; invia('barra', id, { op: 'vai', f: Math.max(0, Math.min(1, (ultimo - scarto - org) / corsa)) * campo }); };
      const muovi = m => { ultimo = v ? m.clientY : m.clientX; if (!attesa) attesa = requestAnimationFrame(vai); };
      const fine = () => { e.removeEventListener('pointermove', muovi); for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) e.removeEventListener(t, fine); };
      e.addEventListener('pointermove', muovi); for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) e.addEventListener(t, fine);
    });
  }

  const operazioni = {
    crea, css(id, s) { el[id].style.cssText = s; if (el[id]._f) el[id]._f.style.display = el[id].style.display; },
    cls(id, c, si) { el[id].classList.toggle(c, !!si); },
    html(id, h) { const e = el[id]; (e._c || e).innerHTML = h; },
    val(id, v) { const e = el[id]; if (e.value !== v) e.value = v; },
    att(id, k, v) { const e = el[id]; if (k === 'disabled' || k === 'readOnly') e[k] = !!v; else if (v === null) e.removeAttribute(k); else e.setAttribute(k, v); },
    opz(id, valori, scelto) {
      const e = el[id]; if (e.tagName !== 'SELECT') return;
      const c = JSON.stringify(valori);
      if (e._v !== c) { e._v = c; e.innerHTML = ''; for (const v of valori) e.add(new Option(v, v)); }
      const via = e.querySelector('option[hidden]'); if (via) via.remove();
      if (valori.includes(scelto)) e.value = scelto;
      else { const o = new Option(scelto, scelto); o.hidden = true; e.add(o); e.value = scelto; }
    },
    spunta(id, v) { const i = el[id]._c.querySelector('input'); if (i) i.checked = !!v; },
    tela(id, w, h, x, y) { const e = el[id]; e._k.style.width = w + 'px'; e._k.style.height = h + 'px'; e._s.setAttribute('width', w); e._s.setAttribute('height', h); e._s.setAttribute('viewBox', x + ' ' + y + ' ' + w + ' ' + h); },
    svg(id, h) { el[id]._s.innerHTML = h; },
    testa(id, h) { el[id]._t.innerHTML = h; }, righe(id, h) { el[id]._k.innerHTML = h; },
    scorri(id, x, y) { const e = el[id], n = e._t ? e._k : e; if (Math.abs(n.scrollLeft - x) > 1) n.scrollLeft = x; if (Math.abs(n.scrollTop - y) > 1) n.scrollTop = y; n._px = n.scrollLeft; n._py = n.scrollTop; if (e._t) e._t.scrollLeft = x; },
    barra(id, a, b, v) { const e = el[id]; e.classList.toggle('v', !!v); const p = v ? ['top', 'height'] : ['left', 'width'], q = v ? ['left', 'width'] : ['top', 'height']; const s = e._c.style, l = 'max(28px,' + 100 * (b - a) + '%)', k = b - a < 1 ? a / (1 - (b - a)) : 0; e._a = a; e._b = b; e.classList.toggle('piena', b - a >= .9999); s[p[0]] = 'calc((100% - ' + l + ')*' + k + ')'; s[p[1]] = l; s[q[0]] = '2px'; s[q[1]] = 'calc(100% - 4px)'; },
    via(id) { const e = el[id]; if (!e) return; (e._f || e).remove(); delete el[id]; },
    su(id) { const e = el[id]._f || el[id]; if (e.parentNode.lastChild !== e) e.parentNode.appendChild(e); },
    fuoco(id) { const e = el[id]; if (e && document.activeElement !== e) e.focus({ preventScroll: true }); },
    selez(id, a, b) { const e = el[id]; if (e.setSelectionRange) e.setSelectionRange(a, b); },
    titolo(id, t) { const e = el[id]; if (e._f) e._f.firstChild.firstChild.textContent = t; },
    menu(id, voci) { disegnaMenu((el[id] && el[id]._m) || barra, voci); },
    cornice(id, x, y) { area.style.overflowX = x ? 'scroll' : 'hidden'; area.style.overflowY = y ? 'scroll' : 'hidden'; if (!x) area.scrollLeft = 0; if (!y) area.scrollTop = 0; },
    cursore(id, c) { el[id].style.cursor = c; }
  };

  function chiudiMenu() { if (tenda) { tenda.remove(); tenda = null; } document.querySelectorAll('.tk-menu .aperto').forEach(b => b.classList.remove('aperto')); }
  function tendina(voci, x, y) {
    chiudiMenu(); const d = document.createElement('div'); d.className = 'tk-tendina'; d.setAttribute('role', 'menu');
    const riempi = (vv, liv) => {
      for (const v of vv) {
        if (v.t === 'separator') { d.appendChild(document.createElement('hr')); continue; }
        if (v.t === 'tearoff') continue;
        const b = document.createElement('button'); b.type = 'button'; b.setAttribute('role', 'menuitem'); b.style.paddingLeft = 14 + 14 * liv + 'px';
        b.innerHTML = '<span></span><kbd></kbd>'; b.firstChild.textContent = (v.s ? '✓ ' : '') + v.l; b.lastChild.textContent = v.a || '';
        if (v.t === 'cascade') { b.disabled = true; d.appendChild(b); riempi(v.v, liv + 1); continue; }
        b.disabled = v.d; b.onclick = () => { chiudiMenu(); invia('menu', v.m, { i: v.i }); }; d.appendChild(b);
      }
    };
    riempi(voci, 0); d.style.left = x + 'px'; d.style.top = y + 'px'; document.body.appendChild(d); tenda = d;
  }
  function disegnaMenu(barra, voci) {
    barra.innerHTML = ''; barra.hidden = !voci.length;
    for (const v of voci) {
      if (v.t === 'separator' || v.t === 'tearoff') continue;
      const b = document.createElement('button'); b.type = 'button'; b.textContent = v.l;
      const apri = () => { const r = b.getBoundingClientRect(); tendina(v.v, r.left + scrollX, r.bottom + scrollY); b.classList.add('aperto'); };
      b.onclick = () => v.t === 'cascade' ? (b.classList.contains('aperto') ? chiudiMenu() : apri()) : invia('menu', v.m, { i: v.i });
      b.onmouseenter = () => { if (tenda && v.t === 'cascade') apri(); };
      barra.appendChild(b);
    }
  }

  const quale = t => { const e = t && t.closest ? t.closest('[data-w]') : null; return e ? +e.dataset.w : 0; };
  function mouse(ev, id, extra) {
    const r = el[id].getBoundingClientRect();
    return Object.assign({ x: Math.round(ev.clientX - r.left), y: Math.round(ev.clientY - r.top), X: Math.round(ev.clientX), Y: Math.round(ev.clientY), n: ev.button + 1, c: ev.detail,
      s: (ev.shiftKey ? 1 : 0) | (ev.ctrlKey ? 4 : 0) | (ev.altKey ? 131072 : 0) | (ev.buttons & 1 ? 256 : 0) }, extra || {});
  }
  /* Il riquadro che contiene il punto può scorrere? Allora la rotella è sempre del browser:
     stesso movimento ovunque, anche con il touchpad. Altrimenti decide il programma. */
  function scorrevole(t, dx, dy) {
    for (let n = t; n && n !== area; n = n.parentNode) {
      if (!n.classList) continue;
      if (n.tagName === 'TEXTAREA' && n.scrollHeight > n.clientHeight + 1) return true;
      if (!n.classList.contains('tk-canvas') && !n.classList.contains('tk-righe')) continue;
      const s = getComputedStyle(n);
      if (dy && s.overflowY === 'auto' && n.scrollHeight > n.clientHeight + 1) return true;
      if (dx && s.overflowX === 'auto' && n.scrollWidth > n.clientWidth + 1) return true;
    }
    return false;
  }
  function parte(t) {
    const r = t.closest && t.closest('[data-i]'); if (!r) return {};
    return { i: r.dataset.i, segno: !!t.closest('.tk-segno'), testa: !!t.closest('.tk-testa') };
  }
  function ascolta() {
    const a = area; let premuto = 0;
    document.addEventListener('mousedown', ev => { if (tenda && !tenda.contains(ev.target) && !(ev.target.closest && ev.target.closest('.tk-menu'))) chiudiMenu(); }, true);
    a.addEventListener('mousedown', ev => {
      const id = quale(ev.target); if (!id) return; premuto = id;
      const e = el[id]; const p = invia('giu', id, mouse(ev, id, parte(ev.target)));
      if (p) ev.preventDefault();
      else if (e && e.tagName === 'DIV' && !ev.target.closest('label,input,button')) ev.preventDefault();
    });
    document.addEventListener('mouseup', ev => { if (premuto && el[premuto]) invia('su', premuto, mouse(ev, premuto)); premuto = 0; });
    document.addEventListener('mousemove', ev => {
      if (!moto) return; const id = (premuto && el[premuto]) ? premuto : quale(ev.target); if (id) invia('muovi', id, mouse(ev, id));
    });
    a.addEventListener('mouseover', ev => { const id = quale(ev.target), da = quale(ev.relatedTarget); if (id === da) return; if (da && el[da]) invia('esce', da, mouse(ev, da)); if (id) invia('entra', id, mouse(ev, id)); });
    a.addEventListener('mouseleave', ev => { const id = quale(ev.target); if (id) invia('esce', id, mouse(ev, id)); });
    a.addEventListener('click', ev => { const id = quale(ev.target); if (id && el[id].classList.contains('tk-button')) invia('comando', id); });
    a.addEventListener('wheel', ev => {
      const id = quale(ev.target); if (!id || ev.ctrlKey || scorrevole(ev.target, ev.deltaX || ev.shiftKey, ev.deltaY)) return;
      const dy = ev.deltaMode === 1 ? ev.deltaY * 33 : ev.deltaY; if (!dy) return;
      if (Math.sign(dy) !== Math.sign(rotella)) rotella = 0; rotella += dy;
      const passi = Math.trunc(rotella / 60) || (Math.abs(dy) >= 60 ? Math.sign(dy) : 0);
      if (passi) { rotella = 0; rotellaPresa = !!invia('rotella', id, mouse(ev, id, { d: -120 * passi })); }
      if (rotellaPresa) ev.preventDefault();
    }, { passive: false });
    a.addEventListener('keydown', ev => {
      const id = quale(ev.target) || (radice && +radice.dataset.w); if (!id) return;
      if (ev.target.classList.contains('tk-button') && (ev.key === 'Enter' || ev.key === ' ')) { ev.preventDefault(); invia('comando', id); return; }
      if (invia('tasto', id, { k: ev.key, s: (ev.shiftKey ? 1 : 0) | (ev.ctrlKey || ev.metaKey ? 4 : 0) | (ev.altKey ? 131072 : 0), c: ev.keyCode })) ev.preventDefault();
    });
    document.addEventListener('keydown', ev => {
      if (ev.key === 'Escape') chiudiMenu();
      if (a.contains(ev.target) || !radice || document.querySelector('dialog[open]')) return;
      if (/^F\d+$/.test(ev.key) || ev.ctrlKey) if (invia('tasto', +radice.dataset.w, { k: ev.key, s: (ev.shiftKey ? 1 : 0) | (ev.ctrlKey ? 4 : 0), c: ev.keyCode })) ev.preventDefault();
    });
    a.addEventListener('keyup', ev => { const id = quale(ev.target); if (id) invia('tastosu', id, { k: ev.key, s: (ev.shiftKey ? 1 : 0) | (ev.ctrlKey ? 4 : 0), c: ev.keyCode }); });
    a.addEventListener('input', ev => { const id = quale(ev.target); if (!id) return; if (ev.target.type === 'checkbox' || ev.target.type === 'radio') return; if (ev.target.tagName !== 'SELECT') invia('scritto', id, { v: ev.target.value }); });
    a.addEventListener('change', ev => { const id = quale(ev.target); if (!id) return; if (ev.target.tagName === 'SELECT') invia('scelto', id, { v: ev.target.value }); else if (/checkbox|radio/.test(ev.target.type)) invia('comando', id); });
    a.addEventListener('focusin', ev => { const id = quale(ev.target); if (id) invia('fuoco', id); });
    a.addEventListener('focusout', ev => { const id = quale(ev.target); if (id) invia('sfuoco', id); });
    a.addEventListener('paste', ev => { window.tkdom._appunti = (ev.clipboardData || {}).getData ? ev.clipboardData.getData('text') : ''; const id = quale(ev.target); if (id && el[id].tagName === 'DIV' || (id && invia('incollabile', id))) { if (invia('incolla', id)) ev.preventDefault(); } });
    new ResizeObserver(() => invia('misura', 0)).observe(area);
  }

  window.tkdom = {
    _appunti: '',
    avvia(contenitore, menu) { area = contenitore; barra = menu; ascolta(); },
    collega(f) { py = f; },
    applica(testo) {
      occupato = true;
      try { for (const o of JSON.parse(testo)) { if (o[0] !== 'crea' && o[0] !== 'menu' && o[0] !== 'cornice' && typeof o[1] === 'number' && !el[o[1]]) continue; operazioni[o[0]].apply(null, o.slice(1)); } }
      finally { occupato = false; }
    },
    misura(font, testo) { penna.font = font; return penna.measureText(testo).width; },
    timer(n, ms) { setTimeout(() => invia('timer', n), ms); },
    larghezza() { return Math.floor(area.getBoundingClientRect().width); }, altezza() { return Math.floor(area.getBoundingClientRect().height); },
    spessore() { if (this._sp === undefined) { const d = document.createElement('div'); d.style.cssText = 'position:absolute;visibility:hidden;overflow:scroll;width:60px;height:60px'; document.body.appendChild(d); this._sp = Math.ceil(d.offsetWidth - d.clientWidth); d.remove(); } return this._sp; },

    moto() { moto = true; },
    sotto(x, y) { return quale(document.elementFromPoint(x, y)); },
    origine(id) { const r = (el[id] || area).getBoundingClientRect(); return Math.round(r.left) + ',' + Math.round(r.top); },
    appunti() { return this._appunti; },
    avviso(t) { window.alert(t); }, conferma(t) { return window.confirm(t); },
    popup(voci, x, y) { tendina(JSON.parse(voci), x + scrollX, y + scrollY); },
    scegli(estensioni) {
      const i = document.createElement('input'); i.type = 'file'; if (estensioni) i.accept = estensioni;
      i.onchange = async () => { const f = i.files[0]; if (!f) return; const b = new Uint8Array(await f.arrayBuffer()); let s = ''; for (let k = 0; k < b.length; k += 32768) s += String.fromCharCode.apply(null, b.subarray(k, k + 32768)); invia('file', 0, { n: f.name, b: btoa(s) }); };
      i.click();
    },
    scarica(nome, b64) {
      const s = atob(b64), b = new Uint8Array(s.length); for (let k = 0; k < s.length; k++) b[k] = s.charCodeAt(k);
      const u = URL.createObjectURL(new Blob([b])), a = document.createElement('a'); a.href = u; a.download = nome; a.click(); setTimeout(() => URL.revokeObjectURL(u), 10000);
      this.ultimo = { nome, byte: b.length };
    },
    chiuso() { document.dispatchEvent(new Event('programma-chiuso')); },
    errore(t) { console.error(t); document.dispatchEvent(new CustomEvent('programma-errore', { detail: t })); }
  };
})();
