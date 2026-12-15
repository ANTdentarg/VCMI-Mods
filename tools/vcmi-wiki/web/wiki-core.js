(() => {
'use strict';
const D = window.WIKI;
const W = window.W = {D, routes: {}, state: {player: 'red'}};
const $ = s => document.querySelector(s);
W.$ = $;

W.CATS = {
  towns: {route: 'town', list: 'towns', label: 'Towns', one: 'Town'},
  creatures: {route: 'creature', list: 'creatures', label: 'Creatures', one: 'Creature'},
  heroes: {route: 'hero', list: 'heroes', label: 'Heroes', one: 'Hero'},
  classes: {route: 'class', list: 'classes', label: 'Hero classes', one: 'Hero class'},
  artifacts: {route: 'artifact', list: 'artifacts', label: 'Artifacts', one: 'Artifact'},
  spells: {route: 'spell', list: 'spells', label: 'Spells', one: 'Spell'},
  skills: {route: 'skill', list: 'skills', label: 'Skills', one: 'Secondary skill'},
  mods: {route: 'mod', list: 'mods', label: 'Mods', one: 'Mod'},
};
const ROUTE_CAT = Object.fromEntries(Object.entries(W.CATS).map(([c, v]) => [v.route, c]));
W.RES = ['gold', 'wood', 'ore', 'mercury', 'sulfur', 'crystal', 'gems'];
W.PLAYERS = {red: '#d0201c', blue: '#2c4ad0', tan: '#a88a5c', green: '#2f8f2a', orange: '#e07a10', purple: '#8a2cb0', teal: '#1f9f9a', pink: '#d87aa8'};

W.esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const esc = W.esc;
W.get = (cat, key) => (D[cat] || {})[key];
W.url = (cat, key) => `#/${W.CATS[cat].route}/${encodeURIComponent(key)}`;
W.ui = name => (D.meta.ui || {})[name];
W.img = (src, alt = '', cls = '', extra = '') => src ? `<img src="${esc(src.startsWith('img/') ? src : 'img/' + src)}" alt="${esc(alt)}" class="${cls}" loading="lazy" ${extra}>` : '';
W.uimg = (name, alt = '', cls = '') => W.ui(name) ? `<img src="${esc(W.ui(name))}" alt="${esc(alt)}" class="${cls}">` : '';
W.visible = r => !!r;
W.num = n => (n === undefined || n === null || n === '') ? '–' : (typeof n === 'number' ? n.toLocaleString('en-US') : n);
W.cap = s => s ? s[0].toUpperCase() + s.slice(1) : '';
W.plural = (n, one, many) => `${n} ${n === 1 ? one : (many || one + 's')}`;

W.name = (cat, key) => {
  const r = W.get(cat, key);
  return r ? (r.name || key) : (key || '').split(':').pop();
};
W.icon = (cat, r) => {
  if (!r) return null;
  return {towns: r.fortSmall || r.fort, creatures: r.small || r.portrait, heroes: r.small || r.portrait, classes: null,
    artifacts: r.icon, spells: r.scroll || r.icon, skills: r.levels && r.levels[0] && r.levels[0].icon, mods: null}[cat];
};
W.link = (cat, key, opt = {}) => {
  const r = W.get(cat, key);
  const label = opt.label || (cat === 'creatures' && opt.plural && r ? r.plural : W.name(cat, key));
  if (!r) return `<span class="dim">${esc(label)}</span>`;
  const ic = opt.icon ? W.img(W.icon(cat, r), '', '', `width="${opt.size || 22}" height="${opt.size || 22}" style="object-fit:contain;vertical-align:middle"`) : '';
  return `<a href="${W.url(cat, key)}">${ic}${ic ? ' ' : ''}${esc(label)}</a>`;
};

W.group = r => {
  const m = (r.mod || r.id || '').split('.')[0].split(':')[0];
  if (!r.mod || r.mod === 'core') return {k: 'h3', label: 'Heroes III'};
  if (m === 'hota') return {k: 'hota', label: 'Horn of the Abyss'};
  return {k: 'mod', label: (D.mods[m] && D.mods[m].name) || m};
};
W.badge = r => {
  const g = W.group(r);
  const href = r.mod && r.mod !== 'core' ? ` href="${W.url('mods', r.mod.split('.')[0])}"` : '';
  return `<a class="badge ${g.k}"${href} title="${esc(r.modLabel || g.label)}">${esc(g.label)}</a>`;
};

W.md = text => {
  let s = esc(text || '').replace(/\r/g, '');
  s = s.replace(/\{(#[0-9a-fA-F]{6}|[a-zA-Z]+)\|([^{}]*)\}/g, (m, c, t) => `<span style="color:${c === 'gold' ? 'var(--gold)' : c}">${t}</span>`);
  s = s.replace(/\{([^{}]*)\}/g, '<span class="hl">$1</span>');
  return s.trim().replace(/\n/g, '<br>');
};
W.body = text => String(text || '').replace(/^\s*\{[^{}|]*\}\s*/, '');
W.markdown = text => {
  const lines = esc(text || '').replace(/\r/g, '').split('\n');
  let out = '', list = false;
  const inline = t => t.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/(^|[^*])\*([^*]+)\*/g, '$1<i>$2</i>').replace(/_([^_]+)_/g, '<i>$1</i>')
    .replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  for (const l of lines) {
    const h = l.match(/^(#{1,4})\s+(.*)/), li = l.match(/^\s*[*-]\s+(.*)/);
    if (li) { if (!list) { out += '<ul>'; list = true; } out += `<li>${inline(li[1])}</li>`; continue; }
    if (list) { out += '</ul>'; list = false; }
    if (h) out += `<h3>${inline(h[2])}</h3>`;
    else if (l.trim()) out += `<p>${inline(l)}</p>`;
  }
  return `<div class="md">${out}${list ? '</ul>' : ''}</div>`;
};

W.h3 = (text, f = 'med', s = 1) => `<span class="h3t" data-f="${f}" data-s="${s}">${esc(text)}</span>`;
const FONTS = {};
for (const [k, f] of Object.entries(window.H3FONTS || {})) {
  const img = new Image();
  FONTS[k] = {...f, img, ready: new Promise(r => { img.onload = r; img.onerror = r; })};
  img.src = f.src;
}
W.paint = root => {
  for (const el of (root || document).querySelectorAll('.h3t:not([data-done])')) {
    const f = FONTS[el.dataset.f], text = el.textContent, scale = +el.dataset.s || 1;
    el.dataset.done = '1';
    if (!f || [...text].some(ch => !f.m[ch] && ch !== ' ')) { el.classList.add('raw'); continue; }
    f.ready.then(() => {
      let w = 0;
      for (const ch of text) { const m = f.m[ch]; w += m ? m[2] + m[1] + m[3] : Math.round(f.h / 3); }
      const c = document.createElement('canvas');
      c.width = Math.max(1, w) * scale; c.height = f.h * scale;
      c.style.width = c.width + 'px'; c.style.height = c.height + 'px';
      const g = c.getContext('2d');
      g.imageSmoothingEnabled = false;
      let x = 0;
      for (const ch of text) {
        const m = f.m[ch];
        if (!m) { x += Math.round(f.h / 3); continue; }
        x += m[2];
        g.drawImage(f.img, m[0], 0, m[1], f.h, x * scale, 0, m[1] * scale, f.h * scale);
        x += m[1] + m[3];
      }
      el.setAttribute('role', 'img');
      el.setAttribute('aria-label', text);
      el.textContent = '';
      el.appendChild(c);
    });
  }
};

W.panel = (title, body, cls = '', font = 'med') => `<section class="panel ${cls}">${title ? `<div class="ptitle">${W.h3(title, font)}</div>` : ''}${body}</section>`;
W.cost = (c, small) => {
  const parts = W.RES.filter(r => c && c[r]).map(r => `<span>${W.uimg((small ? 's_' : '') + r, r) || esc(r)}${W.num(c[r])}</span>`);
  return parts.length ? `<span class="cost">${parts.join('')}</span>` : '<span class="dim">–</span>';
};
W.addCost = (a, b, n = 1) => { const o = {...a}; for (const r in b || {}) o[r] = (o[r] || 0) + b[r] * n; return o; };
W.kv = rows => `<dl class="kv">${rows.filter(Boolean).map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>`;

W.history = r => {
  const h = (r && r.history) || [];
  if (!h.length) return '<p class="empty">No mod in this setup changes this entry; it plays as its source defines it.</p>';
  return `<div class="hist">${h.map(x => `<details${h.length < 4 ? ' open' : ''}><summary>${esc(x.label)} <span class="dim">· ${W.plural(x.changes.length + (x.more || 0), 'change')}</span></summary><table>${
    x.changes.map(([p, a, b]) => `<tr><td>${esc(W.field(p))}</td><td class="old">${esc(W.val(a))}</td><td class="new">${esc(W.val(b))}</td></tr>`).join('')}</table></details>`).join('')}</div>`;
};
W.field = p => p.replace(/^damage\.min$/, 'Damage (min)').replace(/^damage\.max$/, 'Damage (max)').replace(/^hitPoints$/, 'Health').replace(/^cost\./, 'Cost: ')
  .replace(/^abilities\./, 'Ability: ').replace(/\./g, ' › ');
W.val = v => v === null || v === undefined ? '(none)' : typeof v === 'object' ? JSON.stringify(v) : String(v);

W.extLink = (cat, r) => {
  if (!r || !['h3', 'hota'].includes(W.group(r).k)) return '';
  const name = cat === 'towns' ? r.name : r.name;
  return `<li>Heroes 3 wiki (community reference): <a href="https://heroes.thelazy.net/index.php/${encodeURIComponent(name.replace(/ /g, '_'))}" target="_blank" rel="noopener">${esc(name)}</a></li>`;
};
W.sources = (cat, r, extra = []) => {
  const g = W.group(r), items = [];
  if (r.mod === 'core') items.push('<li>Heroes III game data from your install (original text tables), merged with VCMI’s core configuration.</li>');
  else { const m = D.mods[r.mod] || D.mods[(r.mod || '').split('.')[0]]; items.push(`<li>Defined by ${m ? W.link('mods', m.id, {label: r.modLabel}) : esc(r.modLabel)}${m && m.version ? ` v${esc(m.version)}` : ''}.</li>`); }
  if ((r.history || []).length) items.push(`<li>Changed in your preset by: ${r.history.map(h => esc(h.label)).join(', ')}.</li>`);
  items.push(...extra);
  const ext = W.extLink(cat, r);
  if (ext) items.push(ext);
  if (r.mod && r.mod !== 'core') { const m = D.mods[r.mod.split('.')[0]]; if (m && m.contact && /^https?:/.test(m.contact)) items.push(`<li>Mod home page: <a href="${esc(m.contact)}" target="_blank" rel="noopener">${esc(m.contact)}</a></li>`); }
  return `<ul class="src">${items.join('')}</ul>`;
};
W.sortTable = (id, cols, rows, opt = {}) => {
  const st = W.tables[id] || (W.tables[id] = {sort: opt.sort || []});
  const cmp = (a, b) => {
    for (const {k, d} of st.sort) {
      const c = cols.find(c => c.k === k), x = c.v ? c.v(a) : a[k], y = c.v ? c.v(b) : b[k];
      const r = typeof x === 'string' || typeof y === 'string' ? String(x ?? '').localeCompare(String(y ?? '')) : (x ?? -1e9) - (y ?? -1e9);
      if (r) return r * d;
    }
    return 0;
  };
  const sorted = st.sort.length ? [...rows].sort(cmp) : rows;
  const head = cols.map(c => {
    const s = st.sort.findIndex(x => x.k === c.k);
    const ar = s < 0 ? '' : (st.sort[s].d > 0 ? ' ▲' : ' ▼');
    return `<th class="${c.n ? 'n ' : ''}${c.nosort ? '' : 's'}" data-k="${c.k}" ${c.nosort ? '' : 'tabindex="0"'} aria-sort="${s === 0 ? (st.sort[0].d > 0 ? 'ascending' : 'descending') : 'none'}">${c.l}${ar}</th>`;
  }).join('');
  const body = sorted.map(r => opt.group && r.__group ? `<tr class="grp"><td colspan="${cols.length}">${r.__group}</td></tr>` :
    `<tr>${cols.map(c => `<td class="${c.n ? 'n' : ''}${c.cls ? ' ' + c.cls : ''}${c.shade ? c.shade(r) : ''}">${c.f ? c.f(r) : esc(r[c.k] ?? '')}</td>`).join('')}</tr>`).join('');
  return `<div class="tbl-wrap"><table class="tbl" data-t="${id}"><thead><tr>${head}</tr></thead><tbody>${body || `<tr><td colspan="${cols.length}" class="empty">Nothing matches.</td></tr>`}</tbody></table></div>`;
};
W.tables = {};
document.addEventListener('click', e => {
  const th = e.target.closest('th.s');
  if (!th) return;
  const id = th.closest('table').dataset.t, st = W.tables[id], k = th.dataset.k;
  if (!st) return;
  const cur = st.sort.find(x => x.k === k);
  if (e.shiftKey) { if (cur) cur.d = -cur.d; else st.sort.push({k, d: -1}); }
  else st.sort = [{k, d: cur && st.sort[0].k === k ? -cur.d : (th.classList.contains('n') ? -1 : 1)}];
  W.render();
});
document.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('th.s')) { e.preventDefault(); e.target.click(); } });

W.idx = {};
W.index = () => {
  const I = W.idx = {byTown: {}, byClass: {}, spec: {}, startSkill: {}, startSpell: {}, partOf: {}, immune: {}, casters: {}, all: []};
  for (const [k, h] of Object.entries(D.heroes)) {
    (I.byClass[h.class] = I.byClass[h.class] || []).push(k);
    if (h.town) (I.byTown[h.town] = I.byTown[h.town] || []).push(k);
    if (h.specialty && h.specialty.ref) (I.spec[h.specialty.ref] = I.spec[h.specialty.ref] || []).push(k);
    for (const [s] of h.skills || []) (I.startSkill[s] = I.startSkill[s] || []).push(k);
    for (const s of h.spells || []) (I.startSpell[s] = I.startSpell[s] || []).push(k);
  }
  const CAST = new Set(['SPELLCASTER', 'ENCHANTER', 'SPELL_AFTER_ATTACK', 'SPELL_BEFORE_ATTACK', 'SPELL_LIKE_ATTACK', 'ADJACENT_SPELLCASTER', 'RANDOM_SPELLCASTER', 'SPELL_RESISTANCE_AURA', 'DEATH_STARE', 'ACID_BREATH']);
  for (const [k, c] of Object.entries(D.creatures)) {
    for (const a of c.abilities || []) {
      if (!a.ref) continue;
      if (/IMMUNITY/.test(a.type)) (I.immune[a.ref] = I.immune[a.ref] || []).push(k);
      else if (CAST.has(a.type)) (I.casters[a.ref] = I.casters[a.ref] || []).push(k);
    }
  }
  for (const cat of ['towns', 'creatures', 'heroes', 'classes', 'artifacts', 'spells', 'skills']) {
    for (const [k, r] of Object.entries(D[cat])) I.all.push({cat, k, r, n: (r.name || '').toLowerCase(), alt: (r.plural || r.id || '').toLowerCase()});
  }
  for (const [k, m] of Object.entries(D.mods)) I.all.push({cat: 'mods', k, r: m, n: (m.name || k).toLowerCase(), alt: k});
};
W.list = cat => Object.entries(D[cat]).filter(([, r]) => W.visible(r)).map(([k, r]) => r);

W.route = (name, fn) => { W.routes[name] = fn; };
W.render = () => {
  const h = decodeURIComponent(location.hash.replace(/^#\/?/, ''));
  const [name, ...rest] = h.split('/');
  const arg = rest.join('/');
  const fn = W.routes[name || ''] || W.routes['404'];
  const view = $('#view');
  const y = W._same === h ? window.scrollY : 0;
  view.innerHTML = fn(arg) || '';
  W.paint(view);
  for (const a of document.querySelectorAll('#nav a')) a.setAttribute('aria-current', a.dataset.r === (ROUTE_CAT[name] || name) || a.dataset.r === name ? 'page' : 'false');
  const t = view.querySelector('[data-title]');
  document.title = (t ? t.dataset.title + ' – ' : '') + 'Heroes III Wiki';
  if (W._same !== h) { window.scrollTo(0, 0); view.focus({preventScroll: true}); } else window.scrollTo(0, y);
  W._same = h;
  if (W.after) { const f = W.after; W.after = null; f(); }
};
W.route('404', () => W.panel('Not found', '<p>That page does not exist in this build. Try the search box.</p>'));

W.save = () => { try { localStorage.setItem('h3wiki', JSON.stringify({player: W.state.player})); } catch (e) {} };
W.setPlayer = p => {
  W.state.player = p;
  if (W.ui('border_' + p)) document.documentElement.style.setProperty('--border', `url("${W.ui('border_' + p)}")`);
  for (const b of document.querySelectorAll('#players button')) b.setAttribute('aria-pressed', b.dataset.p === p);
  W.save();
};

const search = () => {
  const q = $('#q'), drop = $('#drop');
  let sel = 0, hits = [];
  const show = () => {
    const s = q.value.trim().toLowerCase();
    if (!s) { drop.hidden = true; return; }
    hits = W.idx.all.filter(x => x.n.includes(s) || x.alt.includes(s))
      .sort((a, b) => (b.n.startsWith(s) - a.n.startsWith(s)) || a.n.localeCompare(b.n)).slice(0, 40);
    sel = 0;
    drop.innerHTML = hits.length ? hits.map((x, i) => `<a href="${W.url(x.cat, x.k)}" role="option" class="${i === 0 ? 'on' : ''}">${W.img(W.icon(x.cat, x.r)) || '<span style="width:32px"></span>'}<span>${esc(x.r.name || x.k)}</span><small>${W.CATS[x.cat].one}</small></a>`).join('')
      : '<p class="empty" style="padding:8px">No matches.</p>';
    drop.hidden = false;
  };
  q.addEventListener('input', show);
  q.addEventListener('keydown', e => {
    const items = [...drop.querySelectorAll('a')];
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length; items.forEach((a, i) => a.classList.toggle('on', i === sel)); items[sel] && items[sel].scrollIntoView({block: 'nearest'}); }
    if (e.key === 'Enter' && items[sel]) { location.hash = items[sel].getAttribute('href'); q.value = ''; drop.hidden = true; }
    if (e.key === 'Escape') { drop.hidden = true; }
  });
  drop.addEventListener('click', () => { q.value = ''; drop.hidden = true; });
  document.addEventListener('click', e => { if (!e.target.closest('.search')) drop.hidden = true; });
};

W.start = () => {
  try { Object.assign(W.state, JSON.parse(localStorage.getItem('h3wiki') || '{}')); } catch (e) {}
  W.index();
  const nav = [['towns', 'Towns'], ['creatures', 'Creatures'], ['heroes', 'Heroes'], ['classes', 'Classes'], ['artifacts', 'Artifacts'], ['spells', 'Spells'], ['skills', 'Skills'], ['mods', 'Mods']];
  $('#nav').innerHTML = nav.map(([r, l]) => `<a href="#/${r}" data-r="${r}">${esc(l)}</a>`).join('');
  $('#preset').textContent = `Preset: ${D.meta.preset}`;
  $('#players').innerHTML = Object.entries(W.PLAYERS).map(([p, c]) => `<button type="button" data-p="${p}" style="background:${c}" aria-label="${p} borders" aria-pressed="false"></button>`).join('');
  $('#players').addEventListener('click', e => { const b = e.target.closest('button'); if (b) W.setPlayer(b.dataset.p); });
  W.setPlayer(W.state.player || 'red');
  $('#foot').innerHTML = `Built ${esc(D.meta.generated)} from preset “${esc(D.meta.preset)}” with ${D.meta.order.length - 1} mods and submods. Game art and text come from your own Heroes III and mod files; rebuild after changing mods with <code>build_wiki.py</code>.`;
  search();
  W.paint(document);
  window.addEventListener('hashchange', () => { $('#drop').hidden = true; W.render(); });
  W.render();
};
})();
