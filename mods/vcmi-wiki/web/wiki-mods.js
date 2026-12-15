(() => {
'use strict';
const {D, esc} = W;
const F = W.filters;
const CAT_LABEL = {towns: 'towns', creatures: 'creatures', heroes: 'heroes', classes: 'hero classes', artifacts: 'artifacts', spells: 'spells', skills: 'skills'};
const ROUTE = {towns: 'towns', creatures: 'creatures', heroes: 'heroes', classes: 'classes', artifacts: 'artifacts', spells: 'spells', skills: 'skills', factions: 'towns', heroClasses: 'classes'};
const GROUPS = [
  ['Expansions and towns', m => ['Expansion', 'Town'].includes(m.type)],
  ['Creatures, heroes, artifacts, spells and skills', m => ['Creatures', 'Heroes', 'Artifacts', 'Spells', 'Skills', 'Objects', 'Resources'].includes(m.type)],
  ['Rules and AI', m => ['Mechanics', 'AI', 'Other'].includes(m.type) || (m.gameplay && !['Templates', 'Maps', 'Campaigns'].includes(m.type))],
  ['Map templates and maps', m => ['Templates', 'Maps', 'Campaigns'].includes(m.type)],
  ['Graphics, sound and interface', () => true],
];
const family = id => Object.values(D.mods).filter(m => m.id === id || m.id.startsWith(id + '.'));
const famCounts = id => {
  const out = {};
  for (const m of family(id)) for (const [c, n] of Object.entries(m.counts || {})) out[c] = (out[c] || 0) + n;
  return out;
};
const famChanges = id => family(id).reduce((n, m) => n + (m.changes || []).length, 0);
const countText = c => Object.entries(c).map(([k, v]) => `${v} ${CAT_LABEL[k] || k}`).join(', ');
const modLabel = id => { const p = id.split('.'), out = []; for (let i = 1; i <= p.length; i++) { const m = D.mods[p.slice(0, i).join('.')]; out.push(m ? m.name : p[i - 1]); } return out.join(' · '); };
const rows = list => `<div class="hist">${list.map(r => `<table>${r.rows.map(([p, a, b]) => `<tr><td>${esc(W.field(p))}</td><td class="old">${esc(W.val(a))}</td><td class="new">${esc(W.val(b))}</td></tr>`).join('')}</table>`).join('')}</div>`;

W.route('mods', () => {
  F.mq ??= '';
  const roots = Object.values(D.mods).filter(m => !m.parent && m.id !== 'vcmi')
    .filter(m => !F.mq || [m.name, m.id, m.desc, m.type].some(x => String(x || '').toLowerCase().includes(F.mq.toLowerCase())));
  const used = new Set();
  const sections = GROUPS.map(([label, test]) => {
    const xs = roots.filter(m => !used.has(m.id) && test(m)).sort((a, b) => a.name.localeCompare(b.name));
    xs.forEach(m => used.add(m.id));
    return xs.length ? W.panel(label, `<div class="mods">${xs.map(m => {
      const c = countText(famCounts(m.id)), ch = famChanges(m.id);
      return `<div class="mod"><div><a href="${W.url('mods', m.id)}"><b>${esc(m.name)}</b></a> <span class="dim small">${esc(m.type)}${m.version ? ' · v' + esc(m.version) : ''}</span></div>
        <div class="right small dim">${family(m.id).length > 1 ? W.plural(family(m.id).length - 1, 'part') : ''}</div>
        <div class="desc1">${c ? `<span style="color:var(--gold)">Adds ${esc(c)}.</span> ` : ''}${ch ? `<span style="color:var(--gold)">Changes ${W.plural(ch, 'entry', 'entries')}.</span> ` : ''}${esc(String(m.desc).replace(/[#*_>`]/g, '').slice(0, 240))}</div></div>`;
    }).join('')}</div>`) : '';
  }).join('');
  const rules = D.meta.rules.length ? W.panel('Game rules changed by these mods', `<div class="hist">${D.meta.rules.map(r => `<details><summary>${W.link('mods', r.mod, {label: modLabel(r.mod)})} <span class="dim">· ${W.plural(r.rows.length, 'setting')}</span></summary>${rows([r])}</details>`).join('')}</div>`) : '';
  return `<div data-title="Mods"></div>${W.panel('Mods in this setup', `<p>The mods in preset “${esc(D.meta.preset)}”, in the groups below. Every other page already includes what they add and change.</p>
    <div class="filters"><input type="search" data-f="mq" value="${esc(F.mq)}" placeholder="Filter mods" aria-label="Filter mods"><span class="count">${roots.length} mods</span></div>`)}${sections}${rules}`;
});

W.route('mod', id => {
  const m = D.mods[id];
  if (!m) return W.panel('Not found', '<p>That mod is not part of this setup.</p>');
  const subs = Object.values(D.mods).filter(x => x.parent === id).sort((a, b) => a.name.localeCompare(b.name));
  const adds = Object.keys(CAT_LABEL).map(cat => [cat, Object.values(D[cat]).filter(r => r.mod === id || r.mod.startsWith(id + '.'))]).filter(([, xs]) => xs.length)
    .map(([cat, xs]) => W.panel(`${W.CATS[cat].label} it adds (${xs.length})`, `<div class="grid" style="--cell:120px">${xs.sort((a, b) => a.name.localeCompare(b.name)).map(r =>
      `<a class="card" href="${W.url(cat, r.key)}">${W.img(W.icon(cat, r) || r.portrait, '', '', 'style="max-height:64px"')}<span>${esc(r.name)}</span>${r.mod !== id ? `<span class="sub">${esc(modLabel(r.mod).split(' · ').pop())}</span>` : ''}</a>`).join('')}</div>`)).join('');
  const changes = family(id).flatMap(x => (x.changes || []).map(c => ({...c, by: x.id})));
  const chPanel = changes.length ? W.panel(`Changes it makes to other content (${changes.length})`, `<div class="hist">${changes.slice(0, 300).map(c => {
    const cat = ROUTE[c.cat], label = cat && D[cat] && D[cat][c.key] ? W.link(cat, c.key) : esc(c.key);
    return `<details><summary>${label} <span class="dim">· ${c.by !== id ? esc(modLabel(c.by).split(' · ').pop()) + ' · ' : ''}${W.plural(c.rows.length, 'change')}</span></summary>${rows([c])}</details>`;
  }).join('')}</div>${changes.length > 300 ? `<p class="small dim">Showing 300 of ${changes.length}.</p>` : ''}`) : '';
  const rules = D.meta.rules.filter(r => r.mod === id || r.mod.startsWith(id + '.'));
  const author = Array.isArray(m.author) ? m.author.join(', ') : m.author;
  return `<div data-title="${esc(m.name)}"></div>
  <div class="pagehead"><div><div class="crumbs"><a href="#/mods">Mods</a>${m.parent ? ' › ' + W.link('mods', m.parent) : ''}</div>${W.h3(m.name, 'big', 1)}<div class="sub">${esc(m.type)}${m.version ? ' · v' + esc(m.version) : ''}${author ? ' · by ' + esc(author) : ''}</div></div></div>
  <div class="cols"><div class="stack">
    ${m.desc ? W.panel('Description', W.markdown(m.desc)) : ''}
    ${adds}${chPanel}
    ${rules.length ? W.panel('Game rules it changes', rows(rules)) : ''}
    ${m.changelog.length ? W.panel('Recent changes', m.changelog.map(([v, xs]) => `<p><b>${esc(v)}</b></p><ul class="small">${xs.map(x => `<li>${esc(x)}</li>`).join('')}</ul>`).join('')) : ''}
  </div><div class="stack">
    ${W.panel('Facts', W.kv([['Type', esc(m.type)], ['Version', esc(m.version || '–')], ['Part of', m.parent ? W.link('mods', m.parent) : null], ['Requires', m.depends.length ? m.depends.map(d => D.mods[d.toLowerCase()] ? W.link('mods', d.toLowerCase()) : esc(d)).join(', ') : '–'], ['Licence', esc(m.license) || null], ['Identifier', `<code>${esc(m.id)}</code>`]].filter(r => r[1] !== null)))}
    ${subs.length ? W.panel(`Parts in use (${subs.length})`, `<div class="small">${subs.map(s => `<div style="padding:3px 0;border-bottom:1px solid var(--line)">${W.link('mods', s.id)}${countText(famCounts(s.id)) ? ` <span class="dim">${esc(countText(famCounts(s.id)))}</span>` : ''}</div>`).join('')}</div>`) : ''}
    ${m.contact && /^https?:/.test(m.contact) ? W.panel('Links', `<ul class="src"><li><a href="${esc(m.contact)}" target="_blank" rel="noopener">Home page or forum thread</a></li></ul>`) : ''}
  </div></div>`;
});
})();
