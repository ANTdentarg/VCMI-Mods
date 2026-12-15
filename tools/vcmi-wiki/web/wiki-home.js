(() => {
'use strict';
const {D, esc} = W;

W.townGroups = towns => {
  const g = {h3: [], hota: [], mod: []};
  for (const t of towns) g[W.group(t).k].push(t);
  return [['h3', 'Heroes III towns', g.h3], ['hota', 'Horn of the Abyss towns', g.hota], ['mod', 'Added towns', g.mod]].filter(x => x[2].length);
};
W.townCard = t => `<a class="card towncard" href="${W.url('towns', t.key)}">${W.img(t.fort || t.village, t.name)}${W.h3(t.name, 'med')}<span class="sub">${esc(W.cap(t.alignment))}${t.terrain.length ? ' · ' + esc(t.terrain.join(', ')) : ''}</span></a>`;

W.route('', () => {
  const towns = W.list('towns');
  const pick = (cat, f) => { const r = Object.values(D[cat]).find(f); return r ? W.icon(cat, r) : null; };
  const tiles = [
    ['creatures', 'Creatures', D.creatures['core:archangel'] && D.creatures['core:archangel'].portrait],
    ['heroes', 'Heroes', pick('heroes', h => h.id === 'orrin') && D.heroes['core:orrin'].portrait],
    ['classes', 'Hero classes', W.ui('attack')],
    ['artifacts', 'Artifacts', D.artifacts['core:angelWings'] && D.artifacts['core:angelWings'].icon],
    ['spells', 'Spells', D.spells['core:armageddon'] && D.spells['core:armageddon'].icon],
    ['skills', 'Secondary skills', D.skills['core:wisdom'] && D.skills['core:wisdom'].levels[2].icon],
    ['mods', 'Mods', W.ui('knowledge')],
  ];
  const c = D.meta.counts;
  const tabs = W.townGroups(towns);
  const sel = W.state.homeTab && tabs.find(t => t[0] === W.state.homeTab) ? W.state.homeTab : tabs[0][0];
  const activeGameplay = Object.values(D.mods).filter(m => !m.parent && m.gameplay && m.id !== 'vcmi');
  return `<div data-title="Home"></div>
  <div class="home-hero">
    <div class="art" style="background-image:url('${esc(W.ui(Math.random() < .5 ? 'menu' : 'menu2') || W.ui('menu'))}')"><div class="t">${W.h3('Your Heroes III, as you play it', 'big')}</div></div>
    ${W.panel('Welcome', `<p>A reference for every town, creature, hero, artifact, spell and skill in your VCMI setup. It is built from your own game files, so every number reflects the mods you have switched on.</p>
      ${W.kv([['Mod preset', esc(D.meta.preset)], ['Active mods and submods', D.meta.order.length - 1], ['Towns', c.towns], ['Creatures', c.creatures], ['Heroes', c.heroes], ['Artifacts', c.artifacts], ['Spells', c.spells], ['Built', esc(D.meta.generated)]])}
      <p class="small mut">Pages show which mod changed which value. Rebuild with <code>build_wiki.py</code> after changing mods and the wiki follows.</p>`)}
  </div>
  ${W.panel('Towns', `<div class="tabs" role="tablist">${tabs.map(([k, l, a]) => `<button role="tab" data-tab="${k}" aria-selected="${k === sel}">${esc(l)} (${a.length})</button>`).join('')}</div>
    <div class="grid" style="--cell:132px">${(tabs.find(t => t[0] === sel) || tabs[0])[2].map(W.townCard).join('')}</div>`)}
  ${W.panel('Encyclopedia', `<div class="grid" style="--cell:150px">${tiles.map(([cat, l, im]) => `<a class="card" href="#/${cat}">${im ? W.img(im, '', '', 'style="height:64px"') : ''}${W.h3(l, 'med')}<span class="sub">${cat === 'mods' ? Object.values(D.mods).filter(m => !m.parent && m.id !== 'vcmi').length : (c[cat] ?? '')}</span></a>`).join('')}</div>`)}
  ${W.panel('Gameplay mods in this setup', `<div class="grid" style="--cell:220px">${activeGameplay.map(m => `<a class="card" href="${W.url('mods', m.id)}"><b>${esc(m.name)}</b><span class="sub">${esc(m.type)} · v${esc(m.version)}</span></a>`).join('')}</div>
    ${D.meta.rules.length ? `<p class="small mut" style="margin-top:12px">${D.meta.rules.length} mods also change game rules. See <a href="#/mods">Mods</a> for the details.</p>` : ''}`)}`;
});

document.addEventListener('click', e => {
  const b = e.target.closest('[data-tab]');
  if (b && !b.closest('[data-tabs-local]')) { W.state.homeTab = b.dataset.tab; W.render(); }
});
})();
