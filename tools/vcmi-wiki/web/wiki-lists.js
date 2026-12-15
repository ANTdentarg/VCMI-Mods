(() => {
'use strict';
const {D, esc} = W;
const F = W.filters = {};

W.townOrder = (() => {
  let cache;
  return () => {
    if (cache) return cache;
    const ts = Object.values(D.towns);
    const rank = t => ({h3: 0, hota: 1, mod: 2}[W.group(t).k] ?? 3) * 100;
    cache = {};
    ts.sort((a, b) => rank(a) - rank(b)).forEach((t, i) => cache[t.key] = i);
    return cache;
  };
})();
const townRank = k => W.townOrder()[k] ?? 999;
const ctl = (id, html) => `<span data-f="${id}">${html}</span>`;
const sel = (id, opts, cur, label) => `<select data-f="${id}" aria-label="${esc(label)}">${opts.map(([v, l]) => `<option value="${esc(v)}"${String(cur) === String(v) ? ' selected' : ''}>${esc(l)}</option>`).join('')}</select>`;
const searchBox = (id, cur, ph) => `<input type="search" data-f="${id}" value="${esc(cur || '')}" placeholder="${esc(ph)}" aria-label="${esc(ph)}">`;
const chips = (id, opts, set) => `<div class="chips">${opts.map(([v, l]) => `<button type="button" class="chip" data-chip="${id}" data-v="${esc(v)}" aria-pressed="${set.has(v)}">${esc(l)}</button>`).join('')}</div>`;
document.addEventListener('input', e => {
  const k = e.target.dataset.f;
  if (!k) return;
  F[k] = e.target.type === 'checkbox' ? e.target.checked : e.target.value;
  const pos = e.target.selectionStart;
  W.render();
  const el = document.querySelector(`[data-f="${k}"]`);
  if (el && el.type === 'search') { el.focus(); try { el.setSelectionRange(pos, pos); } catch (x) {} }
});
document.addEventListener('click', e => {
  const c = e.target.closest('[data-chip]');
  if (!c) return;
  const s = F[c.dataset.chip];
  s.has(c.dataset.v) ? s.delete(c.dataset.v) : s.add(c.dataset.v);
  W.render();
});
const has = (q, ...xs) => !q || xs.some(x => String(x || '').toLowerCase().includes(q.toLowerCase()));
const townOpts = () => [['', 'All towns'], ...Object.values(D.towns).filter(W.visible).sort((a, b) => townRank(a.key) - townRank(b.key)).map(t => [t.key, t.name]), ['core:neutral', 'Neutral']];

W.route('towns', () => {
  const groups = W.townGroups(W.list('towns'));
  return `<div data-title="Towns"></div>${groups.map(([k, l, ts]) => W.panel(l, `<div class="grid" style="--cell:132px">${ts.map(W.townCard).join('')}</div>`)).join('')}
  ${W.panel('Towns compared', W.sortTable('towns', [
    {k: 'name', l: 'Town', f: t => `<span class="who">${W.img(t.fortSmall)}${W.link('towns', t.key)}</span>`},
    {k: 'alignment', l: 'Alignment', f: t => esc(W.cap(t.alignment))},
    {k: 'terrain', l: 'Native terrain', v: t => t.terrain.join(', '), f: t => esc(t.terrain.join(', '))},
    {k: 'classes', l: 'Hero classes', nosort: 1, f: t => t.classes.map(c => W.link('classes', c)).join(', ')},
    {k: 'mageGuild', l: 'Mage Guild', n: 1},
    {k: 'weekly', l: 'Weekly troop cost', n: 1, v: weeklyGold, f: t => W.num(weeklyGold(t))},
    {k: 'mod', l: 'Source', v: t => W.group(t).label, f: t => W.badge(t)},
  ], W.list('towns'), {sort: []}))}`;
});
function weeklyGold(t) {
  let g = 0;
  for (const tier of t.lineup) { const c = D.creatures[tier[tier.length - 1]]; if (c) g += (c.cost.gold || 0) * (c.growth || 0); }
  return g;
}
W.weeklyGold = weeklyGold;

const strength = c => Math.sqrt(Math.max(1, c.hp) * 1.05 ** c.attack * Math.max(.1, (c.dmg[0] + c.dmg[1]) / 2) * 1.05 ** c.defense)
  * (c.shots ? 1.35 : 1) * (c.move !== 'Ground' ? 1.1 : 1) * (c.abilities.some(a => a.type === 'ADDITIONAL_ATTACK') ? 1.3 : 1) * (c.abilities.some(a => a.type === 'BLOCKS_RETALIATION') ? 1.15 : 1);
W.strength = c => Math.round(strength(c) * 10) / 10;

W.route('creatures', () => {
  F.cq ??= ''; F.ctown ??= ''; F.clvl ??= ''; F.cup ??= ''; F.cgrp ??= new Set(['h3', 'hota', 'mod', 'neutral']); F.cshade ??= true; F.cext ??= false;
  const up = c => c.upgradeOf.length > 0;
  const grp = c => c.war || c.special ? 'war' : c.town === 'core:neutral' ? 'neutral' : W.group(c).k;
  let rows = W.list('creatures').filter(c => F.cgrp.has(grp(c)) && (!F.ctown || c.town === F.ctown) && (F.clvl === '' || c.level == F.clvl)
    && (F.cup === '' || (up(c) ? '1' : '0') === F.cup) && has(F.cq, c.name, c.plural, W.name('towns', c.town), ...c.abilities.map(a => a.title)));
  const peers = {};
  for (const c of rows) (peers[c.level + '|' + up(c)] ||= []).push(c);
  const band = {};
  const shadeOf = k => c => {
    if (!F.cshade) return '';
    const key = c.level + '|' + up(c) + '|' + k;
    if (!band[key]) { const v = (peers[c.level + '|' + up(c)] || []).map(x => typeof x[k] === 'function' ? 0 : k === 'dmg' ? x.dmg[0] + x.dmg[1] : k === 'str' ? W.strength(x) : x[k]).filter(x => x > 0).sort((a, b) => a - b); band[key] = v.length >= 5 ? [v[Math.floor(v.length * .2)], v[Math.ceil(v.length * .8) - 1]] : null; }
    const b = band[key]; if (!b) return '';
    const x = k === 'dmg' ? c.dmg[0] + c.dmg[1] : k === 'str' ? W.strength(c) : c[k];
    const lowGood = k === 'gold';
    return x >= b[1] ? (lowGood ? ' lo' : ' hi') : x <= b[0] ? (lowGood ? ' hi' : ' lo') : '';
  };
  const st = W.tables.cr;
  const grouped = !st || !st.sort.length;
  if (grouped) {
    rows.sort((a, b) => (townRank(a.town) - townRank(b.town)) || (grp(a) === 'war') - (grp(b) === 'war') || a.level - b.level || up(a) - up(b) || a.name.localeCompare(b.name));
    const out = []; let last;
    for (const c of rows) { const g = grp(c) === 'war' ? 'War machines and special units' : W.name('towns', c.town) || 'Neutral'; if (g !== last) { out.push({__group: g}); last = g; } out.push(c); }
    rows = out;
  }
  const cols = [
    {k: 'name', l: 'Creature', f: c => `<span class="who">${W.img(c.small || c.portrait)}<span>${W.link('creatures', c.key)}<br><small>${esc(c.modLabel)}</small></span></span>`},
    {k: 'town', l: 'Town', v: c => W.name('towns', c.town), f: c => c.town === 'core:neutral' ? 'Neutral' : W.link('towns', c.town)},
    {k: 'level', l: 'Lvl', n: 1, f: c => c.level + (up(c) ? '+' : '')},
    {k: 'attack', l: 'Att', n: 1, shade: shadeOf('attack')}, {k: 'defense', l: 'Def', n: 1, shade: shadeOf('defense')},
    {k: 'dmg', l: 'Dmg', n: 1, v: c => c.dmg[0] + c.dmg[1], f: c => c.dmg[0] === c.dmg[1] ? c.dmg[0] : c.dmg.join('–'), shade: shadeOf('dmg')},
    {k: 'hp', l: 'HP', n: 1, shade: shadeOf('hp')}, {k: 'speed', l: 'Spd', n: 1, shade: shadeOf('speed')},
    {k: 'shots', l: 'Shots', n: 1, f: c => c.shots || '–'},
    {k: 'growth', l: 'Grw', n: 1, f: c => c.growth + (c.horde ? `<small> +${c.horde}</small>` : ''), shade: shadeOf('growth')},
    {k: 'ai', l: 'AI val', n: 1, f: c => W.num(c.ai)}, {k: 'fight', l: 'Fight val', n: 1, f: c => W.num(c.fight)},
    {k: 'gold', l: 'Cost', n: 1, v: c => c.cost.gold || 0, f: c => W.cost(c.cost, 1), shade: shadeOf('gold')},
  ];
  if (F.cext) cols.push({k: 'str', l: 'Strength', n: 1, v: W.strength, f: c => W.strength(c), shade: shadeOf('str')},
    {k: 'wk', l: 'Weekly', n: 1, v: c => W.strength(c) * c.growth, f: c => Math.round(W.strength(c) * c.growth)},
    {k: 'gps', l: 'Gold / str', n: 1, v: c => (c.cost.gold || 0) / W.strength(c), f: c => ((c.cost.gold || 0) / W.strength(c)).toFixed(1)});
  cols.push({k: 'ab', l: 'Special', nosort: 1, cls: 'wrap', f: c => esc(c.abilities.filter(a => !/^Hates /.test(a.title)).map(a => a.title).join(', '))});
  const levels = [...new Set(W.list('creatures').map(c => c.level))].sort((a, b) => a - b);
  const n = rows.filter(r => !r.__group).length;
  return `<div data-title="Creatures"></div>${W.panel('Creatures', `<div class="filters">${searchBox('cq', F.cq, 'Filter by name or ability')}
    ${sel('ctown', townOpts(), F.ctown, 'Town')}${sel('clvl', [['', 'All levels'], ...levels.map(l => [l, 'Level ' + l])], F.clvl, 'Level')}
    ${sel('cup', [['', 'Basic and upgraded'], ['0', 'Basic only'], ['1', 'Upgraded only']], F.cup, 'Upgrade')}
    ${chips('cgrp', [['h3', 'Heroes III'], ['hota', 'HotA'], ['mod', 'Added towns'], ['neutral', 'Neutral'], ['war', 'War machines']], F.cgrp)}
    <label class="tog"><input type="checkbox" data-f="cshade"${F.cshade ? ' checked' : ''}> Shade against same level</label>
    <label class="tog"><input type="checkbox" data-f="cext"${F.cext ? ' checked' : ''}> Strength columns</label>
    <span class="count">${n} creatures${grouped ? '' : ' · click a heading again to reverse, shift-click to add a second sort'}</span></div>
    ${W.sortTable('cr', cols, rows, {group: grouped})}
    <p class="small dim">Green and red shading compare each value with creatures of the same level and upgrade state: top and bottom fifth. Strength is √(HP × 1.05<sup>Def</sup> × avg damage × 1.05<sup>Att</sup>) with bonuses for shooters, flyers, double attack and no retaliation, carried over from the old Creature Ledger.</p>`)}`;
});

W.route('heroes', () => {
  F.hq ??= ''; F.htown ??= ''; F.hspec ??= '';
  let rows = W.list('heroes').filter(h => !h.special || F.hq).filter(h => (!F.htown || h.town === F.htown) && (!F.hspec || h.specialty.kind === F.hspec)
    && has(F.hq, h.name, W.name('classes', h.class), h.specialty.name));
  if (!W.tables.he || !W.tables.he.sort.length) rows.sort((a, b) => townRank(a.town) - townRank(b.town) || String(a.class).localeCompare(String(b.class)) || a.name.localeCompare(b.name));
  return `<div data-title="Heroes"></div>${W.panel('Heroes', `<div class="filters">${searchBox('hq', F.hq, 'Filter by name, class or specialty')}${sel('htown', townOpts().slice(0, -1), F.htown, 'Town')}
    ${sel('hspec', [['', 'Any specialty'], ['creature', 'Creature'], ['skill', 'Secondary skill'], ['spell', 'Spell'], ['resource', 'Resource'], ['other', 'Other']], F.hspec, 'Specialty')}<span class="count">${rows.length} heroes (campaign-only heroes appear when you search)</span></div>
    ${W.heroTable('he', rows)}`)}`;
});
W.heroTable = (id, rows) => W.sortTable(id, [
  {k: 'name', l: 'Hero', f: h => `<span class="who">${W.img(h.small || h.portrait)}${W.link('heroes', h.key)}</span>`},
  {k: 'class', l: 'Class', v: h => W.name('classes', h.class), f: h => W.link('classes', h.class)},
  {k: 'town', l: 'Town', v: h => W.name('towns', h.town), f: h => W.link('towns', h.town)},
  {k: 'spec', l: 'Specialty', v: h => h.specialty.name, f: h => `<span class="who">${W.img(h.specialty.icon)}${h.specialty.ref ? W.link(h.specialty.kind === 'creature' ? 'creatures' : h.specialty.kind === 'skill' ? 'skills' : 'spells', h.specialty.ref, {label: h.specialty.name}) : esc(h.specialty.name)}</span>`},
  {k: 's1', l: 'Skill 1', v: h => h.skills[0] ? W.name('skills', h.skills[0][0]) : '', f: h => h.skills[0] ? W.skillLink(h.skills[0]) : ''},
  {k: 's2', l: 'Skill 2', v: h => h.skills[1] ? W.name('skills', h.skills[1][0]) : '', f: h => h.skills[1] ? W.skillLink(h.skills[1]) : ''},
  {k: 'sp', l: 'Spell', v: h => h.spells[0] ? W.name('spells', h.spells[0]) : '', f: h => h.spells.map(s => W.link('spells', s, {icon: 1})).join(', ')},
  {k: 'mod', l: 'Source', v: h => W.group(h).label, f: h => W.badge(h)},
], rows);
W.LV = ['', 'Basic', 'Advanced', 'Expert'];
W.skillLink = ([k, lv]) => { const s = D.skills[k]; return `<span class="who">${s ? W.img(s.levels[lv - 1] && s.levels[lv - 1].icon, '', '', 'style="width:32px;height:32px"') : ''}${W.link('skills', k, {label: `${W.LV[lv]} ${W.name('skills', k)}`})}</span>`; };

W.route('classes', () => {
  const rows = W.list('classes');
  return `<div data-title="Hero classes"></div>${W.panel('Hero classes', W.sortTable('cl', [
    {k: 'name', l: 'Class', f: c => W.link('classes', c.key)},
    {k: 'town', l: 'Town', v: c => W.name('towns', c.town), f: c => W.link('towns', c.town)},
    {k: 'affinity', l: 'Type', f: c => esc(W.cap(c.affinity))},
    ...['Attack', 'Defense', 'Power', 'Knowledge'].map((l, i) => ({k: 'p' + i, l, n: 1, v: c => c.primary[i], f: c => c.primary[i]})),
    {k: 'heroes', l: 'Heroes', n: 1, v: c => (W.idx.byClass[c.key] || []).length, f: c => (W.idx.byClass[c.key] || []).filter(k => W.visible(D.heroes[k])).length},
    {k: 'top', l: 'Most likely skills', nosort: 1, cls: 'wrap', f: c => Object.entries(c.skills).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k]) => W.link('skills', k)).join(', ')},
    {k: 'mod', l: 'Source', v: c => W.group(c).label, f: c => W.badge(c)},
  ], rows, {sort: [{k: 'town', d: 1}]}))}`;
});

const ART_CLASSES = [['TREASURE', 'Treasures'], ['MINOR', 'Minor artifacts'], ['MAJOR', 'Major artifacts'], ['RELIC', 'Relics'], ['SPECIAL', 'Special artifacts']];
W.SLOTS = {HEAD: 'Helm', SHOULDERS: 'Cape', NECK: 'Necklace', RIGHT_HAND: 'Weapon', LEFT_HAND: 'Shield', TORSO: 'Armor', RIGHT_RING: 'Ring', LEFT_RING: 'Ring', FEET: 'Boots', MISC1: 'Misc', MISC2: 'Misc', MISC3: 'Misc', MISC4: 'Misc', MISC5: 'Misc', MACH1: 'War machine', MACH2: 'War machine', MACH3: 'War machine', MACH4: 'War machine', SPELLBOOK: 'Spellbook', RING: 'Ring', MISC: 'Misc'};
W.slotNames = a => [...new Set((a.slots || []).map(s => W.SLOTS[s] || W.cap(String(s).toLowerCase())))];
W.route('artifacts', () => {
  F.aq ??= ''; F.aslot ??= '';
  const all = W.list('artifacts').filter(a => a.icon || a.name);
  const slots = [...new Set(all.flatMap(W.slotNames))].sort();
  const rows = all.filter(a => has(F.aq, a.name, a.desc) && (!F.aslot || W.slotNames(a).includes(F.aslot)));
  const card = a => `<a class="card" href="${W.url('artifacts', a.key)}" title="${esc(a.desc.replace(/\{[^}]*\}\s*/, ''))}">${W.img(a.icon, a.name, 'px', 'width="44" height="44"')}<span>${esc(a.name)}</span><span class="sub">${esc(W.slotNames(a).join(' / '))}${a.components.length ? ' · Combination' : ''}</span></a>`;
  const combos = rows.filter(a => a.components.length);
  return `<div data-title="Artifacts"></div>${W.panel('Artifacts', `<div class="filters">${searchBox('aq', F.aq, 'Filter by name or effect')}${sel('aslot', [['', 'All slots'], ...slots.map(s => [s, s])], F.aslot, 'Slot')}<span class="count">${rows.length} artifacts</span></div>`)}
  ${combos.length ? W.panel('Combination artifacts', `<div class="grid" style="--cell:120px">${combos.map(card).join('')}</div>`) : ''}
  ${ART_CLASSES.map(([k, l]) => { const xs = rows.filter(a => a.class === k && !a.components.length).sort((a, b) => a.value - b.value || a.name.localeCompare(b.name)); return xs.length ? W.panel(l, `<div class="grid" style="--cell:120px">${xs.map(card).join('')}</div>`) : ''; }).join('')}`;
});

W.SCHOOLS = {air: 'Air', earth: 'Earth', fire: 'Fire', water: 'Water'};
W.route('spells', () => {
  F.sq ??= ''; F.sschool ??= ''; F.stype ??= '';
  const rows = W.list('spells').filter(s => s.type !== 'ability' && !s.special && (s.icon || s.scroll))
    .filter(s => has(F.sq, s.name, ...s.levels.map(l => l.desc)) && (!F.sschool || (F.sschool === 'all' ? s.schools.length === 4 : s.schools.includes(F.sschool) && s.schools.length < 4)) && (!F.stype || s.type === F.stype));
  const levels = [...new Set(rows.map(s => s.level))].sort((a, b) => a - b);
  const card = s => `<a class="card spellcard" href="${W.url('spells', s.key)}">${W.img(s.icon, s.name, '', 'width="78" height="65"')}<span>${esc(s.name)}</span><span class="sub">${s.schools.length === 4 ? 'All schools' : esc(s.schools.map(x => W.SCHOOLS[x]).join(', '))} · ${s.levels[1].cost} mana</span></a>`;
  return `<div data-title="Spells"></div>${W.panel('Spells', `<div class="filters">${searchBox('sq', F.sq, 'Filter by name or effect')}
    ${sel('sschool', [['', 'All schools'], ['air', 'Air'], ['earth', 'Earth'], ['fire', 'Fire'], ['water', 'Water'], ['all', 'Every school']], F.sschool, 'School')}
    ${sel('stype', [['', 'Adventure and combat'], ['adventure', 'Adventure'], ['combat', 'Combat']], F.stype, 'Type')}<span class="count">${rows.length} spells</span></div>`)}
  ${levels.map(l => W.panel(`Level ${l}`, `<div class="spellgrid">${rows.filter(s => s.level === l).sort((a, b) => a.name.localeCompare(b.name)).map(card).join('')}</div>`)).join('')}
  ${W.creatureSpells()}`;
});

W.creatureSpells = () => {
  const xs = Object.values(D.spells).filter(s => (W.idx.casters[s.key] || []).length && (s.type === 'ability' || s.special)).sort((a, b) => a.name.localeCompare(b.name));
  return xs.length ? W.panel('Spells cast by creatures', W.sortTable('crsp', [
    {k: 'name', l: 'Spell', f: s => W.link('spells', s.key, {icon: 1})},
    {k: 'fx', l: 'Effect', nosort: 1, cls: 'wrap', f: s => esc(W.spellEffects(s).join('; '))},
    {k: 'by', l: 'Cast by', nosort: 1, cls: 'wrap', f: s => W.listOf('creatures', [...new Set(W.idx.casters[s.key])])}], xs)) : '';
};

W.route('skills', () => {
  const rows = W.list('skills').filter(s => !s.special).sort((a, b) => a.name.localeCompare(b.name));
  return `<div data-title="Secondary skills"></div>${W.panel('Secondary skills', `<div class="grid" style="--cell:170px">${rows.map(s => `<a class="card" href="${W.url('skills', s.key)}">${W.img(s.levels[2] && s.levels[2].icon, s.name, '', 'width="44" height="44"')}<span>${esc(s.name)}</span><span class="sub">${W.group(s).k === 'h3' ? '' : esc(W.group(s).label)}</span></a>`).join('')}</div>`)}`;
});
})();
