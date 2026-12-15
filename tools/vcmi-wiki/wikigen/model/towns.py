"""Town (faction) records with buildings, line-up and a fully built town picture."""
import re
from .. import jsonv
from .common import cost, num

DWELLING = re.compile(r'dwelling(Up(\d*))?Lvl(\d+)$')
HALLS = ('villageHall', 'townHall', 'cityHall', 'capitol')
FORTS = ('fort', 'citadel', 'castle')
COMMON = ('tavern', 'marketplace', 'resourceSilo', 'blacksmith', 'shipyard', 'ship')


def _req(r):
    """Flatten a building requirement expression to the building names it mentions."""
    if isinstance(r, str):
        return [r] if r not in ('allOf', 'anyOf', 'noneOf') else []
    if isinstance(r, list):
        return [x for i in r for x in _req(i)]
    return []


def kind(bid, b):
    if bid.startswith('mageGuild'):
        return 'mage'
    if bid in HALLS or bid.startswith('extra'):
        return 'hall'
    if bid in FORTS:
        return 'fort'
    if bid.startswith('dwelling'):
        return 'dwelling'
    if bid in COMMON:
        return 'common'
    return 'unique'


def build(ctx, library, names):
    out = {}
    classes = {}
    for key, o in ctx.c.get('heroClasses', {}).items():
        f = ctx.ref('factions', o.data.get('faction'), o.scope)
        if f:
            classes.setdefault(f, []).append(key)
    terrains = ctx.c.get('terrains', {})
    for key, o in ctx.c.get('factions', {}).items():
        d = o.data
        t = d.get('town')
        if not isinstance(t, dict) or not t.get('creatures'):
            continue
        fs = ctx.fs
        tname = ctx.text('factions', o, 'name', inline=d.get('name')) or o.name
        lineup = []
        for lvl in t.get('creatures') or []:
            lineup.append([k for k in (ctx.ref('creatures', c, o.scope) for c in (lvl if isinstance(lvl, list) else [lvl])) if k])
        icons = t.get('buildingsIcons')
        blds, upgraded_by = [], {}
        raw = {k: v for k, v in (t.get('buildings') or {}).items() if isinstance(v, dict)}
        for bid, b in raw.items():
            b = jsonv.merge(library.get(b.get('type') or bid) or library.get(bid) or {}, b)
            raw[bid] = b
            if isinstance(b.get('upgrades'), str):
                upgraded_by[b['upgrades']] = bid
        for bid, b in raw.items():
            if bid == 'ship' or b.get('mode') == 'auto':
                continue
            num_id = b.get('id')
            k = kind(bid, b)
            m = DWELLING.match(bid)
            level, up = (int(m.group(3)), int(m.group(2) or 1) if m.group(1) else 0) if m else (None, 0)
            creature = None
            if level and level <= len(lineup) and lineup[level - 1]:
                tier = lineup[level - 1]
                creature = tier[min(len(tier) - 1, up)]
            icon = ctx.art.frame(icons, num_id, 0, 'building', fs) if icons and isinstance(num_id, int) else None
            bkey = f'building.{o.scope}.{o.name}.{bid}'
            blds.append({
                'id': bid, 'num': num_id if isinstance(num_id, int) else None, 'kind': k,
                'name': ctx.t.get(bkey + '.name', b.get('name')) or bid,
                'desc': ctx.t.get(bkey + '.description', b.get('description')) or '',
                'cost': cost(b.get('cost')), 'requires': sorted(set(_req(b.get('requires')))),
                'upgrades': b.get('upgrades') if isinstance(b.get('upgrades'), str) else None,
                'mode': b.get('mode'), 'icon': icon, 'level': level, 'creature': creature,
                'upgraded': up > 0 or bid.endswith('Upgr'),
            })
        blds.sort(key=lambda x: (x['num'] if x['num'] is not None else 999, x['id']))
        structs = []
        st = t.get('structures') or {}
        for i, (sid, s) in enumerate(st.items()):
            if not isinstance(s, dict) or not s.get('animation') or sid == 'grail':
                continue
            if sid in raw and sid in upgraded_by and upgraded_by[sid] in st:
                continue
            structs.append((num(s.get('z')), i, s['animation'], num(s.get('x')), num(s.get('y'))))
        structs.sort()
        panorama = ctx.art.town(t.get('townBackground'), [(a, x, y) for _, _, a, x, y in structs], fs)
        idx = d.get('index')
        ic = t.get('icons') or {}

        def town_icon(which, size):
            p = (((ic.get(which) or {}).get('normal') or {}).get(size))
            if p:
                return ctx.art.image(p, 'townicon', fs)
            if isinstance(idx, int) and idx < 9:
                if size == 'large':
                    return ctx.art.frame('ITPT', idx * 2 + (0 if which == 'fort' else 18), 0, 'townicon', fs)
                return ctx.art.frame('ITPA', idx * 2 + (2 if which == 'fort' else 20), 0, 'townicon', fs)
            return None
        bg = (d.get('creatureBackground') or {})
        terr = []
        nt = d.get('nativeTerrain')
        for tr in (nt if isinstance(nt, list) else [nt] if isinstance(nt, str) else []):
            tk = ctx.ref('terrains', tr, o.scope)
            if tk:
                to = terrains[tk]
                terr.append(ctx.t.get(f'terrain.{to.scope}.{to.name}.name', to.data.get('text') or to.data.get('name')) or to.name.capitalize())
        rnames = t.get('names') or []
        out[key] = {
            'key': key, 'id': o.name, 'name': tname, 'mod': o.scope, 'modLabel': ctx.mod_label(o.scope),
            'alignment': d.get('alignment') or 'neutral', 'terrain': terr,
            'desc': ctx.text('factions', o, 'description', inline=d.get('description')) or '',
            'classes': classes.get(key, []), 'lineup': lineup, 'buildings': blds,
            'mageGuild': num(t.get('mageGuild')), 'names': [ctx.t.get(f'faction.{o.scope}.{o.name}.randomName.{i}', n) for i, n in enumerate(rnames) if isinstance(n, str)],
            'panorama': panorama, 'background': ctx.art.image(t.get('townBackground'), 'townbg', fs),
            'fort': town_icon('fort', 'large'), 'village': town_icon('village', 'large'),
            'fortSmall': town_icon('fort', 'small'),
            'creatureBg': ctx.art.image(bg.get('130px'), 'crbg', fs) if bg.get('130px') else None,
            'hallBg': None, 'history': ctx.history(o),
        }
    return out
