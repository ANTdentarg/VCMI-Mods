"""Creature records."""
from .common import cost, num

EXP_TITLES = {('PRIMARY_SKILL', 'attack'): 'Attack', ('PRIMARY_SKILL', 'defence'): 'Defense', 'PRIMARY_SKILL': 'Primary skill',
              ('CREATURE_DAMAGE', 'creatureDamageMin'): 'Minimum damage', ('CREATURE_DAMAGE', 'creatureDamageMax'): 'Maximum damage',
              'CREATURE_DAMAGE': 'Damage', 'STACKS_SPEED': 'Speed', 'STACK_HEALTH': 'Health %', 'SHOTS': 'Shots',
              'CASTS': 'Casts', 'MORALE': 'Morale', 'LUCK': 'Luck'}
WAR_MACHINES = {'ballista', 'firstAidTent', 'ammoCart', 'catapult', 'cannon'}


def name(ctx, o):
    n = o.data.get('name') if isinstance(o.data.get('name'), dict) else {}
    return (ctx.text('creatures', o, 'name', 'singular', inline=n.get('singular')) or o.name,
            ctx.text('creatures', o, 'name', 'plural', inline=n.get('plural')) or o.name)


def build(ctx, bonuses, names):
    out = {}
    objs = ctx.c.get('creatures', {})
    up_of = {}
    for key, o in objs.items():
        for u in o.data.get('upgrades') or []:
            uk = ctx.ref('creatures', u, o.scope)
            if uk:
                up_of.setdefault(uk, []).append(key)
    for key, o in objs.items():
        d = o.data
        if d.get('disabled') or not d.get('hitPoints'):
            continue
        sing, plur = name(ctx, o)
        fac = ctx.ref('factions', d.get('faction') or 'neutral', o.scope) or 'core:neutral'
        idx = d.get('index')
        g = d.get('graphics') or {}
        fs = ctx.fs
        portrait = ctx.art.image(g.get('iconLarge'), 'portrait', fs) if g.get('iconLarge') else None
        if not portrait and isinstance(idx, int):
            portrait = ctx.art.frame('TWCRPORT', idx + 2, 0, 'portrait', fs)
        small = ctx.art.image(g.get('iconSmall'), 'small', fs) if g.get('iconSmall') else None
        if not small and isinstance(idx, int):
            small = ctx.art.frame('CPRSMALL', idx + 2, 0, 'small', fs)
        battle = ctx.art.battle(g['animation'], fs) if isinstance(g.get('animation'), str) else None
        ab = d.get('abilities') or {}
        flags = {b.get('type') for b in (ab.values() if isinstance(ab, dict) else ab) if isinstance(b, dict)}
        fly = next((b for b in (ab.values() if isinstance(ab, dict) else ab) if isinstance(b, dict) and b.get('type') == 'FLYING'), None)
        move = 'Teleporting' if fly and 'Teleport' in str(fly.get('subtype', '')) else 'Flying' if fly else 'Ground'
        dmg = d.get('damage') or {}
        war = o.name in WAR_MACHINES or 'SIEGE_WEAPON' in flags and o.name != 'arrowTower'
        rec = {
            'key': key, 'id': o.name, 'name': sing, 'plural': plur, 'mod': o.scope, 'modLabel': ctx.mod_label(o.scope),
            'town': fac, 'level': num(d.get('level')), 'attack': num(d.get('attack')), 'defense': num(d.get('defense')),
            'dmg': [num(dmg.get('min')), num(dmg.get('max'))], 'hp': num(d.get('hitPoints')), 'speed': num(d.get('speed')),
            'shots': num(d.get('shots')), 'casts': num(d.get('spellPoints')), 'growth': num(d.get('growth')),
            'horde': num(d.get('horde')), 'ai': num(d.get('aiValue')), 'fight': num(d.get('fightValue')),
            'cost': cost(d.get('cost')), 'size': 2 if d.get('doubleWide') else 1, 'move': move,
            'map': [num((d.get('advMapAmount') or {}).get('min')), num((d.get('advMapAmount') or {}).get('max'))],
            'upgrades': [k for k in (ctx.ref('creatures', u, o.scope) for u in d.get('upgrades') or []) if k],
            'upgradeOf': up_of.get(key, []), 'special': bool(d.get('special')), 'war': war,
            'abilities': bonuses.list(ab, names, f'creatures.{o.scope}.{o.name}.bonus'), 'portrait': portrait, 'small': small, 'battle': battle,
            'desc': ctx.text('creatures', o, 'description', inline=d.get('description')) or '',
            'h3text': d.get('_abilityText') or '', 'history': ctx.history(o),
        }
        exp = d.get('stackExperience')
        if isinstance(exp, list) and exp:
            rows = []
            for e in exp:
                b = e.get('bonus') if isinstance(e, dict) else None
                desc = bonuses.describe(b, names) if b else None
                vals = e.get('values') if isinstance(e, dict) else None
                if isinstance(vals, list) and isinstance(b, dict) and (desc or b.get('type') in EXP_TITLES):
                    title = EXP_TITLES.get((b.get('type'), b.get('subtype')), EXP_TITLES.get(b.get('type'))) or desc['title']
                    ref = desc.get('ref') if desc else None
                    if ref in names and names[ref] not in title:
                        title += f': {names[ref]}'
                    if isinstance(b.get('addInfo'), dict) and b['addInfo'].get('massive'):
                        title += ' (all allies)'
                    row = {'title': title, 'icon': desc['icon'] if desc else None, 'values': vals}
                    if desc and desc.get('text'):
                        row['text'] = desc['text']
                    if ref:
                        row['ref'] = ref
                    rows.append(row)
            if rows:
                rec['experience'] = rows
        out[key] = rec
    return out
