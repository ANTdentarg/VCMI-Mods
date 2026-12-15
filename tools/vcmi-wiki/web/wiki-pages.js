(() => {
'use strict';
const {D, esc} = W;
const head = (cat, r, sub, icon) => `<div data-title="${esc(r.name)}"></div>
  <div class="pagehead">${icon || ''}<div><div class="crumbs"><a href="#/${W.CATS[cat].list}">${esc(W.CATS[cat].label)}</a></div>${W.h3(r.name, 'big', 1)}<div class="sub">${sub || ''}</div></div><div style="margin-left:auto">${W.badge(r)}</div></div>`;
const missing = cat => W.panel('Not found', `<p>No such entry. Back to <a href="#/${W.CATS[cat].list}">${W.CATS[cat].label}</a>.</p>`);
const listOf = (cat, keys, opt = {}) => {
  const ks = (keys || []).filter(k => D[cat][k] && (opt.all || W.visible(D[cat][k])));
  return ks.length ? ks.map(k => W.link(cat, k, {icon: 1, ...opt})).join(opt.sep || ', ') : `<span class="empty">${opt.none || 'None'}</span>`;
};
W.listOf = listOf;

const crBg = c => { const t = D.towns[c.town]; return (t && t.creatureBg) ? 'img/' + t.creatureBg : W.ui('neutralbg'); };
W.creatureWindow = c => {
  const growth = c.growth + (c.horde ? ` <span class="dim">(+${c.horde} horde)</span>` : '');
  const rows = [
    ['stat_attack', 'Attack Skill', c.attack], ['stat_defense', 'Defense Skill', c.defense],
    [null, 'Shots', c.shots || null], ['stat_damage', 'Damage', c.dmg[0] === c.dmg[1] ? c.dmg[0] : c.dmg.join(' – ')],
    ['stat_health', 'Health', c.hp], ['stat_speed', 'Speed', c.speed], [null, 'Spell points', c.casts || null],
    [null, 'Movement', c.move], [null, 'Size', c.size === 2 ? 'Two hexes' : 'One hex'], ['stat_growth', 'Growth', growth],
    [null, 'AI value', W.num(c.ai)], [null, 'Fight value', W.num(c.fight)], [null, 'Cost', W.cost(c.cost)],
    [null, 'On the map', c.map[1] ? `${c.map[0]}–${c.map[1]}` : null],
  ].filter(r => r[2] !== null && r[2] !== undefined);
  return `<div class="panel tight"><div class="crname">${W.link('creatures', c.key, {label: c.name})}</div><div class="crwin">
    <div class="crpic" style="background-image:url('${esc(crBg(c))}')">${W.img(c.battle || c.portrait, c.name)}</div>
    <table class="stats">${rows.map(([ic, l, v]) => `<tr><td>${ic ? W.uimg(ic, '') : '<span style="display:inline-block;width:28px"></span>'}${l}</td><td>${v}</td></tr>`).join('')}</table></div></div>`;
};
W.abilities = list => list && list.length ? `<div class="abil">${list.map(a => {
  const icon = a.icon || (D.spells[a.ref] || {}).icon;
  return `<div>${icon ? W.img(icon, '', '', 'width="44" height="44"') : '<span class="noicon"></span>'}<div><b>${esc(a.title)}</b><span class="mut">${W.linkSpells(W.md(a.text), W.CASTS.has(a.type) ? a.ref : null)}</span>${W.CASTS.has(a.type) ? W.spellNote(a.ref) : ''}</div></div>`;
}).join('')}</div>` : '<p class="empty">No special abilities.</p>';
W.CASTS = new Set(['SPELLCASTER', 'SPELL_AFTER_ATTACK', 'SPELL_BEFORE_ATTACK', 'ENCHANTER', 'SPELL_LIKE_ATTACK', 'BATTLE_EVENT_TRIGGER', 'DEATH_STARE', 'SPELL_BEFORE_DEFENSE', 'SPELL_AFTER_DEFENSE', 'RANDOM_SPELLCASTER']);
W.spellTip = key => { const s = D.spells[key]; return s ? [W.spellEffects(s).join('; '), W.body(s.levels[3].desc || s.levels[0].desc).replace(/\s+/g, ' ').trim()].filter(Boolean).join(' — ') : ''; };
W.linkSpells = (html, skip) => {
  if (!W._spellRe) {
    W._spellName = {};
    for (const s of Object.values(D.spells).sort((a, b) => (a.special - b.special) || (a.mod !== 'core') - (b.mod !== 'core')))
      if (s.name.length > 3 && /^[A-Z]/.test(s.name) && !(s.name in W._spellName)) W._spellName[s.name] = s.key;
    const names = Object.keys(W._spellName).sort((a, b) => b.length - a.length).map(n => n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    W._spellRe = new RegExp(`\\b(${names.join('|')})\\b`, 'g');
  }
  return html.split(/(<[^>]+>)/).map(part => part.startsWith('<') ? part : part.replace(W._spellRe, n => {
    const key = W._spellName[n];
    return key === skip ? n : `<a href="${W.url('spells', key)}" title="${esc(W.spellTip(key))}">${n}</a>`;
  })).join('');
};
W.spellEffects = s => { const l = [...s.levels].reverse().find(x => x.effects && x.effects.length); return l ? l.effects : []; };
W.spellNote = key => {
  const s = D.spells[key];
  if (!s) return '';
  const fx = W.spellEffects(s), tip = W.spellTip(key);
  return `<span class="eff" title="${esc(tip)}">${W.img(s.icon, '', '', 'width="26" height="22"')}<a href="${W.url('spells', key)}">${esc(s.name)}</a>${fx.length ? ': ' + esc(fx.join('; ')) : ''}${s.cannotTarget && s.cannotTarget.length ? ` <span class="dim">(not on ${esc(s.cannotTarget.join(', '))})</span>` : ''}</span>`;
};
W.dwelling = c => {
  const t = D.towns[c.town];
  const b = t && t.buildings.find(x => x.creature === c.key);
  return b ? ['Dwelling', `<span class="who">${W.img(b.icon, '', '', 'style="width:60px;height:28px;object-fit:cover"')}<a href="${W.url('towns', t.key)}">${esc(b.name)}</a></span>`] : null;
};

W.route('creature', key => {
  const c = D.creatures[key];
  if (!c) return missing('creatures');
  const t = D.towns[c.town];
  const family = new Set([key]);
  const walk = k => { for (const u of (D.creatures[k] || {}).upgrades || []) if (!family.has(u)) { family.add(u); walk(u); } };
  let root = key; while ((D.creatures[root] || {}).upgradeOf && D.creatures[root].upgradeOf.length) root = D.creatures[root].upgradeOf[0];
  family.add(root); walk(root);
  const fam = [...family].filter(k => D.creatures[k]).sort((a, b) => (a === root ? -1 : 0) - (b === root ? -1 : 0) || D.creatures[a].upgradeOf.length - D.creatures[b].upgradeOf.length);
  const tier = t ? `<div class="tier">${t.lineup.map((lv, i) => `<a href="${W.url('creatures', lv[0])}" class="${lv.includes(key) ? 'on' : ''}"><span class="pairimg">${lv.slice(0, 2).map(k => W.img((D.creatures[k] || {}).small, '')).join('')}</span>Level ${i + 1}</a>`).join('')}</div>` : '';
  const exp = c.experience ? W.panel('Stack experience', W.sortTable('exp' + key, [{k: 'title', l: 'Bonus', nosort: 1, f: r => `<span class="who" title="${esc(W.body(r.text || '').replace(/\s+/g, ' '))}">${W.img(r.icon || (D.spells[r.ref] || {}).icon, '', '', 'width="32" height="32"')}${D.spells[r.ref] ? `<a href="${W.url('spells', r.ref)}" title="${esc(W.spellTip(r.ref))}">${esc(r.title)}</a>` : esc(r.title)}</span>`},
    ...Array.from({length: 11}, (_, i) => ({k: 'r' + i, l: i ? 'Rank ' + i : 'Basic', n: 1, nosort: 1, f: r => { const v = r.values[i - 1]; return i === 0 ? '–' : v === true ? '✓' : v === false || v === 0 || v === undefined ? '–' : v; }}))], c.experience) + '<p class="small dim">From the stack experience mod in this setup. Values are what the stack gains at each rank.</p>') : '';
  const specs = (W.idx.spec[key] || []).concat(...c.upgradeOf.map(u => W.idx.spec[u] || []));
  const body = `${tier ? W.panel(t.name + ' creatures', tier, 'tight') : ''}
    <div class="pair">${fam.map(k => W.creatureWindow(D.creatures[k])).join('')}</div>
    <div class="cols"><div class="stack">
      ${W.panel('Abilities', W.abilities(c.abilities))}
      ${c.desc ? W.panel('Description', `<div class="desc">${W.linkSpells(W.md(c.desc))}</div>`) : ''}
      ${(art => art ? W.panel('War machine', `<div class="flexrow">${W.img(art.icon, '', '', 'width="44" height="44"')}<div><b>${W.link('artifacts', art.key)}</b><div class="desc">${W.linkSpells(W.md(W.body(art.desc)))}</div></div></div>`) : '')(Object.values(D.artifacts).find(a => a.warMachine === key))}
      ${c.h3text ? W.panel('Original game text', `<p class="quote">${esc(c.h3text)}</p>`) : ''}
      ${exp}
      ${W.panel('Changed by your mods', W.history(c))}
    </div><div class="stack">
      ${W.panel('Facts', W.kv([['Town', c.town === 'core:neutral' ? 'Neutral' : W.link('towns', c.town, {icon: 1})], ['Level', c.level], W.dwelling(c), ['Upgrades to', listOf('creatures', c.upgrades, {all: 1})], ['Upgraded from', listOf('creatures', c.upgradeOf, {all: 1})], ['Plural', esc(c.plural)], ['Identifier', `<code>${esc(c.key)}</code>`]]))}
      ${W.panel('Heroes with this specialty', `<p>${listOf('heroes', [...new Set(specs)], {sep: '<br>', none: 'None'})}</p>`)}
      ${W.panel('Sources', W.sources('creatures', c, c.h3text ? ['<li>Ability line from the original CRTRAITS.TXT.</li>'] : []))}
    </div></div>`;
  return head('creatures', c, `Level ${c.level} ${c.town === 'core:neutral' ? 'neutral creature' : esc(W.name('towns', c.town)) + ' creature'}`, W.img(c.portrait, c.name, 'portrait')) + body;
});

W.route('town', key => {
  const t = D.towns[key];
  if (!t) return missing('towns');
  const by = k => t.buildings.filter(b => b.kind === k);
  const sum = list => list.reduce((a, b) => W.addCost(a, b.cost), {});
  const groups = [['Common buildings', by('hall').concat(by('fort'), by('common'))], ['Mage Guild', by('mage')], ['Dwellings', by('dwelling')], ['Unique buildings', by('unique')]];
  const weekly = t.lineup.reduce((a, tier) => { const c = D.creatures[tier[tier.length - 1]]; return c ? W.addCost(a, c.cost, c.growth) : a; }, {});
  const overview = W.sortTable('tov' + key, [{k: 'l', l: 'Group', nosort: 1, f: x => x.l}, ...W.RES.map(r => ({k: r, l: W.uimg('s_' + r, r) || r, n: 1, nosort: 1, f: x => x[r] ? W.num(x[r]) : '–'}))],
    [...groups.map(([l, bs]) => ({l, ...sum(bs)})), {l: '<b>Total building cost</b>', ...sum(t.buildings)}, {l: 'Weekly troop cost (fully upgraded)', ...weekly}]);
  const bcard = b => `<div class="bld">${W.img(b.icon, b.name)}<b>${esc(b.name)}</b><br>${W.cost(b.cost, 1)}</div>`;
  const dwell = W.sortTable('tdw' + key, [
    {k: 'name', l: 'Dwelling', f: b => `<span class="who">${W.img(b.icon, '', '', 'style="width:75px;height:35px"')}${esc(b.name)}</span>`},
    {k: 'cost', l: 'Cost', nosort: 1, f: b => W.cost(b.cost, 1)},
    {k: 'cr', l: 'Creature', nosort: 1, f: b => b.creature ? W.link('creatures', b.creature, {icon: 1, size: 32}) : ''},
    {k: 'g', l: 'Per week', n: 1, nosort: 1, f: b => { const c = D.creatures[b.creature]; return c ? c.growth + (c.horde ? ` <small>+${c.horde}</small>` : '') : ''; }},
    {k: 'w', l: 'Cost per week', nosort: 1, f: b => { const c = D.creatures[b.creature]; return c ? W.cost(W.addCost({}, c.cost, c.growth), 1) : ''; }},
  ], by('dwelling').sort((a, b) => (a.level - b.level) || (a.upgraded - b.upgraded)));
  const uniq = W.sortTable('tun' + key, [
    {k: 'name', l: 'Building', f: b => `<span class="who">${W.img(b.icon, '', '', 'style="width:75px;height:35px"')}${esc(b.name)}</span>`},
    {k: 'cost', l: 'Cost', nosort: 1, f: b => W.cost(b.cost, 1)},
    {k: 'desc', l: 'Effect', nosort: 1, cls: 'wrap', f: b => W.linkSpells(W.md(b.desc))},
  ], by('unique'));
  const heroes = (W.idx.byTown[key] || []).map(k => D.heroes[k]).filter(h => W.visible(h) && !h.special);
  const lineup = `<div class="lineup">${t.lineup.map((tier, i) => `<div class="lv"><b>Level ${i + 1}</b><div class="crs">${tier.map(k => { const c = D.creatures[k]; return c ? `<a href="${W.url('creatures', k)}" title="${esc(c.name)}">${W.img(c.portrait, c.name)}</a>` : ''; }).join('')}</div>${tier.map(k => W.link('creatures', k)).join('<br>')}</div>`).join('')}</div>`;
  return `<div data-title="${esc(t.name)}"></div>
  <div class="hero-banner">${t.panorama ? W.img(t.panorama, `${t.name}, fully built`, 'pano') : W.img(t.background, t.name, 'pano')}
    <div class="cap">${W.img(t.fort, '', '', 'style="width:58px;height:64px;border:1px solid #000"')}<div>${W.h3(t.name, 'big', 1)}<div class="mut">${esc(W.cap(t.alignment))} town${t.terrain.length ? ' · native terrain ' + esc(t.terrain.join(', ')) : ''}</div></div><div style="margin-left:auto">${W.badge(t)}</div></div></div>
  <div class="cols"><div class="stack">
    ${t.desc ? W.panel('About', `<div class="desc">${W.md(t.desc)}</div>`) : ''}
    ${W.panel('Creatures', lineup)}
    ${W.panel('Construction overview', overview)}
    ${W.panel('Common buildings', `<div class="blds">${groups[0][1].map(bcard).join('')}</div>`)}
    ${W.panel('Mage Guild', `<div class="blds">${groups[1][1].map(bcard).join('')}</div><p class="small mut">Highest Mage Guild level: ${t.mageGuild || '–'}.</p>`)}
    ${W.panel('Creature dwellings', dwell)}
    ${W.panel('Unique buildings', uniq)}
    ${W.panel('Heroes', W.heroTable('th' + key, heroes))}
    ${W.panel('Changed by your mods', W.history(t))}
  </div><div class="stack">
    ${W.panel('Facts', W.kv([['Alignment', esc(W.cap(t.alignment))], ['Native terrain', esc(t.terrain.join(', ') || '–')], ['Hero classes', t.classes.map(c => W.link('classes', c)).join('<br>') || '–'], ['Mage Guild', t.mageGuild], ['Heroes', heroes.length], ['Identifier', `<code>${esc(t.key)}</code>`]]))}
    ${t.names.length ? W.panel('Town names', `<p class="small">${t.names.map(esc).join(', ')}</p>`) : ''}
    ${W.panel('Sources', W.sources('towns', t, ['<li>The town picture is drawn from the game’s own town screen and building art, every top-tier building in place.</li>']))}
    ${W.panel('Other towns', `<div class="grid" style="--cell:64px">${Object.values(D.towns).filter(W.visible).map(o => `<a class="card" href="${W.url('towns', o.key)}" title="${esc(o.name)}" style="padding:3px">${W.img(o.fortSmall || o.fort, o.name, '', 'style="width:48px;height:32px;object-fit:cover"')}</a>`).join('')}</div>`)}
  </div></div>`;
});

const P = ['Attack', 'Defense', 'Spell Power', 'Knowledge'], PI = ['attack', 'defence', 'spellpower', 'knowledge'];
W.route('hero', key => {
  const h = D.heroes[key];
  if (!h) return missing('heroes');
  const cl = D.classes[h.class];
  const sp = h.specialty;
  const sib = (W.idx.byTown[h.town] || []).filter(k => k !== key && W.visible(D.heroes[k]) && !D.heroes[k].special);
  return head('heroes', h, `${cl ? W.link('classes', h.class) : ''}${h.town ? ' · ' + W.link('towns', h.town) : ''} · ${h.female ? 'Female' : 'Male'}`, W.img(h.portrait, h.name, 'portrait')) + `
  <div class="cols"><div class="stack">
    ${W.panel('Specialty', `<div class="flexrow">${W.img(sp.icon, '', 'bigicon', 'style="width:44px;height:44px"')}<div><b>${sp.ref ? W.link(sp.kind === 'creature' ? 'creatures' : sp.kind === 'skill' ? 'skills' : 'spells', sp.ref, {label: sp.name}) : esc(sp.name)}</b><div class="mut">${W.md(sp.desc || sp.tooltip)}</div></div></div>`)}
    ${W.panel('Starting skills, spells and army', W.kv([
      ...h.skills.map((s, i) => [`Skill ${i + 1}`, W.skillLink(s)]),
      ['Spell', h.spells.length ? h.spells.map(s => W.link('spells', s, {icon: 1})).join(', ') : '<span class="dim">none</span>'],
      ...h.army.map(([k, lo, hi], i) => [`Army ${i + 1}`, `${W.link('creatures', k, {icon: 1, plural: 1})} <span class="dim">${lo}–${hi}</span>`])]))}
    ${h.bio ? W.panel('Biography', `<p class="quote">${esc(h.bio)}</p>`) : ''}
    ${W.panel('Changed by your mods', W.history(h))}
    ${sib.length ? W.panel(`Other ${W.name('towns', h.town)} heroes`, `<div class="grid" style="--cell:84px">${sib.map(k => { const o = D.heroes[k]; return `<a class="card" href="${W.url('heroes', k)}">${W.img(o.small || o.portrait, o.name, '', 'style="height:32px"')}<span class="small">${esc(o.name)}</span></a>`; }).join('')}</div>`) : ''}
  </div><div class="stack">
    ${cl ? W.panel('Primary skills', `<div class="grid" style="--cell:70px">${P.map((l, i) => `<div class="card" title="${l}">${W.uimg(PI[i], l)}<span class="small">${l}</span><b>${cl.primary[i]}</b></div>`).join('')}</div><p class="small mut">Starting values from the ${W.link('classes', h.class)} class.</p>`) : ''}
    ${W.panel('Facts', W.kv([['Class', W.link('classes', h.class)], ['Town', W.link('towns', h.town, {icon: 1})], ['Gender', h.female ? 'Female' : 'Male'], ['Campaign only', h.special ? 'Yes' : 'No'], ['Identifier', `<code>${esc(h.key)}</code>`]]))}
    ${W.panel('Sources', W.sources('heroes', h))}
  </div></div>`;
});

W.route('class', key => {
  const c = D.classes[key];
  if (!c) return missing('classes');
  const heroes = (W.idx.byClass[key] || []).map(k => D.heroes[k]).filter(h => W.visible(h));
  const skills = Object.entries(c.skills).filter(([k]) => D.skills[k] && W.visible(D.skills[k])).sort((a, b) => b[1] - a[1]);
  const total = skills.reduce((a, [, v]) => a + v, 0) || 1;
  const tav = Object.entries(c.tavern).filter(([k]) => D.towns[k] && W.visible(D.towns[k])).sort((a, b) => b[1] - a[1]);
  return head('classes', c, `${esc(W.cap(c.affinity))} class of ${W.link('towns', c.town)}`) + `<div class="cols"><div class="stack">
    ${W.panel('Primary skills', W.sortTable('cp' + key, [{k: 'l', l: '', nosort: 1, f: r => `<span class="who">${W.uimg(r.i, r.l)}${r.l}</span>`}, {k: 's', l: 'Starting', n: 1, nosort: 1}, {k: 'lo', l: 'Level 2–9', n: 1, nosort: 1, f: r => r.lo + '%'}, {k: 'hi', l: 'Level 10+', n: 1, nosort: 1, f: r => r.hi + '%'}],
      P.map((l, i) => ({l, i: PI[i], s: c.primary[i], lo: c.low[i], hi: c.high[i]}))) + '<p class="small dim">Chance of each primary skill going up on level-up.</p>')}
    ${W.panel('Secondary skill chances', W.sortTable('cs' + key, [{k: 'n', l: 'Skill', v: r => W.name('skills', r[0]), f: r => W.link('skills', r[0], {icon: 1})}, {k: 'w', l: 'Weight', n: 1, v: r => r[1], f: r => r[1]}, {k: 'p', l: 'Share', n: 1, v: r => r[1], f: r => (100 * r[1] / total).toFixed(1) + '%'}], skills))}
    ${W.panel('Heroes', W.heroTable('ch' + key, heroes))}
    ${W.panel('Changed by your mods', W.history(c))}
  </div><div class="stack">
    ${W.panel('Facts', W.kv([['Town', W.link('towns', c.town, {icon: 1})], ['Type', esc(W.cap(c.affinity))], ['Commander', c.commander ? W.link('creatures', c.commander, {icon: 1}) : '–'], ['Identifier', `<code>${esc(c.key)}</code>`]]))}
    ${tav.length ? W.panel('Tavern appearance', W.kv(tav.map(([k, v]) => [W.link('towns', k, {icon: 1}), v]))) : ''}
    ${W.panel('Sources', W.sources('classes', c))}
  </div></div>`;
});

W.route('artifact', key => {
  const a = D.artifacts[key];
  if (!a) return missing('artifacts');
  const same = W.list('artifacts').filter(x => x.class === a.class && x.key !== key && !x.components.length).sort((x, y) => x.name.localeCompare(y.name));
  return head('artifacts', a, `${esc(W.cap(a.class.toLowerCase()))} artifact · ${esc(W.slotNames(a).join(' / ') || 'No slot')}`, W.img(a.icon, a.name, 'bigicon', 'width="88" height="88"')) + `<div class="cols"><div class="stack">
    ${W.panel('Effect', `<div class="desc">${W.linkSpells(W.md(W.body(a.desc)))}</div>`)}
    ${a.event ? W.panel('When found', `<p class="quote">${esc(a.event)}</p>`) : ''}
    ${a.bonuses.length ? W.panel('Bonuses', W.abilities(a.bonuses)) : ''}
    ${a.components.length ? W.panel('Combines', `<div class="grid" style="--cell:120px">${a.components.map(k => { const p = D.artifacts[k]; return p ? `<a class="card" href="${W.url('artifacts', k)}">${W.img(p.icon, '', 'px', 'width="44" height="44"')}<span>${esc(p.name)}</span></a>` : ''; }).join('')}</div>`) : ''}
    ${W.panel('Changed by your mods', W.history(a))}
    ${W.panel(`Other ${a.class.toLowerCase()} artifacts`, `<div class="grid" style="--cell:56px">${same.map(x => `<a class="card" href="${W.url('artifacts', x.key)}" title="${esc(x.name)}" style="padding:4px">${W.img(x.icon, x.name, 'px', 'width="44" height="44"')}</a>`).join('')}</div>`)}
  </div><div class="stack">
    ${W.panel('Facts', W.kv([['Class', esc(W.cap(a.class.toLowerCase()))], ['Slot', esc(W.slotNames(a).join(', ') || '–')], ['Value', a.value ? `<span class="cost"><span>${W.uimg('s_gold', 'gold')}${W.num(a.value)}</span></span>` : '–'], ['Part of', listOf('artifacts', a.partOf, {all: 1, none: '–'})], ['War machine', a.warMachine ? W.link('creatures', a.warMachine, {icon: 1}) : null], ['Identifier', `<code>${esc(a.key)}</code>`]].filter(r => r[1] !== null)))}
    ${W.panel('Sources', W.sources('artifacts', a))}
  </div></div>`;
});

W.route('spell', key => {
  const s = D.spells[key];
  if (!s) return missing('spells');
  const L = ['No skill', 'Basic', 'Advanced', 'Expert'];
  const towns = Object.values(D.towns).filter(W.visible);
  const chance = towns.map(t => [t, s.chance[t.key]]).filter(([, v]) => v !== undefined);
  const school = s.type === 'ability' ? 'Creature ability' : s.schools.length === 4 ? 'All schools' : s.schools.map(x => W.SCHOOLS[x]).join(', ');
  const same = s.levels.every(l => JSON.stringify(l.effects) === JSON.stringify(s.levels[0].effects));
  const fxPanel = s.levels.some(l => l.effects && l.effects.length) ? W.panel('Effects', (same ? `<ul>${s.levels[0].effects.map(e => `<li>${esc(e)}</li>`).join('')}</ul>`
    : `<table class="tbl"><tbody>${s.levels.map((l, i) => l.effects.length ? `<tr><td>${L[i]}</td><td class="wrap">${esc(l.effects.join('; '))}</td></tr>` : '').join('')}</tbody></table>`)
    + (s.cannotTarget && s.cannotTarget.length ? `<p class="small mut">Cannot target ${esc(s.cannotTarget.join(', '))} units.</p>` : '')
    + '<p class="small dim">Worked out from the spell’s own battle effects.</p>') : '';
  const descs = s.levels.filter(l => W.body(l.desc).trim());
  const nav = W.list('spells').filter(x => x.type !== 'ability' && !x.special && x.schools.some(y => s.schools.includes(y)));
  const byLv = [1, 2, 3, 4, 5].map(l => [l, nav.filter(x => x.level === l)]).filter(x => x[1].length);
  return head('spells', s, s.type === 'ability' ? 'Creature ability' : `Level ${s.level} ${esc(school)} ${esc(s.type)} spell`, W.img(s.icon, s.name, '', 'width="78" height="65"')) + `<div class="cols"><div class="stack">
    ${s.type === 'ability' ? (descs.length ? W.panel('Description', `<div class="desc">${W.md(W.body(descs[0].desc))}</div>`) : '') : W.panel('Effect by skill level', `<table class="tbl"><thead><tr><th>Level</th><th class="n">Cost</th><th class="n">Power</th><th>Description</th></tr></thead><tbody>${s.levels.map((l, i) => `<tr><td>${L[i]}</td><td class="n">${l.cost}</td><td class="n">${l.power}</td><td class="wrap">${W.md(W.body(l.desc))}</td></tr>`).join('')}</tbody></table>`)}
    ${fxPanel}
    ${chance.some(([, v]) => v) ? W.panel('Chance to appear in Mage Guilds', W.sortTable('sc' + key, [{k: 't', l: 'Town', v: r => r[0].name, f: r => W.link('towns', r[0].key, {icon: 1})}, {k: 'v', l: 'Weight', n: 1, v: r => r[1], f: r => r[1]}], chance) + '<p class="small dim">Relative weight against the other spells of this level in that town’s guild. Zero means it never appears.</p>') : ''}
    ${s.type === 'ability' && !(W.idx.startSpell[key] || W.idx.spec[key]) ? '' : W.panel('Heroes', W.kv([['Start with it', listOf('heroes', W.idx.startSpell[key], {sep: ', '})], ['Specialise in it', listOf('heroes', W.idx.spec[key], {sep: ', '})]]))}
    ${W.panel('Creatures', W.kv([['Immune', listOf('creatures', W.idx.immune[key])], ['Can cast it', listOf('creatures', W.idx.casters[key])]]) + '<p class="small dim">Immunities listed are the ones tied to this spell by name; school-wide and level-based immunities show on each creature’s page.</p>')}
    ${W.panel('Changed by your mods', W.history(s))}
  </div><div class="stack">
    ${W.panel('Facts', W.kv([['School', esc(school)], ['Level', s.type === 'ability' ? null : s.level], ['Type', esc(W.cap(s.type))], ['Target', esc(W.cap(String(s.target).toLowerCase().replace(/_/g, ' ')) || '–')], ['Scroll', W.img(s.scroll, '', '', 'style="height:32px"') || '–'], ['Identifier', `<code>${esc(s.key)}</code>`]].filter(r => r[1] !== null)))}
    ${s.type === 'ability' ? '' : W.panel(`${esc(school)} spells`, `<div class="navbox">${byLv.map(([l, xs]) => `<div class="row"><b>Level ${l}</b><div>${xs.map(x => x.key === key ? `<b>${esc(x.name)}</b>` : W.link('spells', x.key)).join(' · ')}</div></div>`).join('')}</div>`)}
    ${W.panel('Sources', W.sources('spells', s))}
  </div></div>`;
});

W.route('skill', key => {
  const s = D.skills[key];
  if (!s) return missing('skills');
  const classes = Object.values(D.classes).filter(c => W.visible(c) && c.skills[key] !== undefined).map(c => {
    const tot = Object.entries(c.skills).filter(([k]) => D.skills[k] && W.visible(D.skills[k])).reduce((a, [, v]) => a + v, 0) || 1;
    return {c, v: c.skills[key], p: 100 * c.skills[key] / tot};
  });
  return head('skills', s, 'Secondary skill', W.img(s.levels[2] && s.levels[2].icon, s.name, '', 'width="44" height="44"')) + `<div class="cols"><div class="stack">
    ${W.panel('Effect by level', `<div class="abil">${s.levels.map((l, i) => `<div>${W.img(l.icon, '', '', 'width="44" height="44"')}<div><b>${W.LV[i + 1]}</b><span class="mut">${W.md(l.desc.replace(/^\{[^}]*\}\s*/, ''))}</span></div></div>`).join('')}</div>`)}
    ${W.panel('Chance to learn', W.sortTable('sk' + key, [
      {k: 't', l: 'Town', v: r => W.name('towns', r.c.town), f: r => W.link('towns', r.c.town, {icon: 1})},
      {k: 'c', l: 'Class', v: r => r.c.name, f: r => W.link('classes', r.c.key)},
      {k: 'v', l: 'Weight', n: 1}, {k: 'p', l: 'Share', n: 1, f: r => r.p.toFixed(1) + '%'}], classes, {sort: [{k: 'v', d: -1}]}) + '<p class="small dim">Weight against every other secondary skill the class can be offered; a weight of 0 means the class never gets it.</p>')}
    ${W.panel('Heroes', W.kv([['Start with it', listOf('heroes', W.idx.startSkill[key])], ['Specialise in it', listOf('heroes', W.idx.spec[key])]]))}
    ${W.panel('Changed by your mods', W.history(s))}
  </div><div class="stack">
    ${W.panel('Facts', W.kv([['Identifier', `<code>${esc(s.key)}</code>`]]))}
    ${W.panel('Sources', W.sources('skills', s))}
    ${W.panel('All skills', `<div class="grid" style="--cell:52px">${W.list('skills').filter(x => !x.special).map(x => `<a class="card" href="${W.url('skills', x.key)}" title="${esc(x.name)}" style="padding:3px">${W.img(x.levels[2] && x.levels[2].icon, x.name, '', 'width="44" height="44"')}</a>`).join('')}</div>`)}
  </div></div>`;
});
})();
