"""Artifact, spell and secondary skill records."""
import re
from .. import jsonv
from . import effects
from .common import num, humanize

SCHOOLS = ('air', 'earth', 'fire', 'water')
SPELL_LEVELS = ('none', 'basic', 'advanced', 'expert')


def artifacts(ctx, bonuses, names):
    out = {}
    objs = ctx.c.get('artifacts', {})
    part_of = {}
    for key, o in objs.items():
        for c in o.data.get('components') or []:
            ck = ctx.ref('artifacts', c, o.scope)
            if ck:
                part_of.setdefault(ck, []).append(key)
    for key, o in objs.items():
        d = o.data
        tx = d.get('text') or {}
        g = d.get('graphics') or {}
        idx = d.get('index')
        icon = ctx.art.image(g.get('image'), 'artifact', ctx.fs) if g.get('image') else (
            ctx.art.frame('ARTIFACT', idx, 0, 'artifact', ctx.fs) if isinstance(idx, int) else None)
        slots = d.get('slot')
        out[key] = {
            'key': key, 'id': o.name, 'mod': o.scope, 'modLabel': ctx.mod_label(o.scope),
            'name': ctx.text('artifacts', o, 'name', inline=tx.get('name') or d.get('name')) or o.name,
            'desc': ctx.text('artifacts', o, 'description', inline=tx.get('description') or d.get('description')) or '',
            'event': ctx.text('artifacts', o, 'event', inline=tx.get('event') or d.get('event')) or '',
            'class': d.get('class') or 'SPECIAL', 'slots': slots if isinstance(slots, list) else [slots] if slots else [],
            'value': num(d.get('value')), 'icon': icon,
            'bonuses': bonuses.list(d.get('bonuses') or {}, names),
            'components': [k for k in (ctx.ref('artifacts', c, o.scope) for c in d.get('components') or []) if k],
            'partOf': part_of.get(key, []), 'type': d.get('type') or [],
            'warMachine': ctx.ref('creatures', d.get('warMachine'), o.scope),
            'charged': bool(d.get('charged')), 'history': ctx.history(o),
        }
    return out


def _placeholder(path):
    return re.match(r'scratch\d*$', path.replace('\\', '/').rsplit('/', 1)[-1].rsplit('.', 1)[0], re.I) is not None


def spells(ctx, bonuses, names):
    out = {}
    for key, o in ctx.c.get('spells', {}).items():
        d = o.data
        g = d.get('graphics') or {}
        idx = d.get('index')
        fs = ctx.fs
        ability = d.get('type') == 'ability'
        book = ctx.art.image(g.get('iconBook'), 'spell', fs) if g.get('iconBook') else (
            ctx.art.frame('SPELLS', idx, 0, 'spell', fs) if isinstance(idx, int) else None)
        if ability:
            eff = g.get('iconEffect')
            book = ctx.art.image(eff, 'spell', fs) if eff and not _placeholder(eff) else (
                ctx.art.frame('SPELLINT', idx + 1, 0, 'spell', fs) if isinstance(idx, int) else None)
        scroll = ctx.art.image(g.get('iconScroll'), 'scroll', fs) if g.get('iconScroll') else (
            ctx.art.frame('SPELLSCR', idx, 0, 'scroll', fs) if isinstance(idx, int) else None)
        lv = d.get('levels') or {}
        levels = []
        for i, n in enumerate(SPELL_LEVELS):
            L = jsonv.merge(lv.get('base') or {}, lv.get(n) or {})
            desc = ctx.text('spells', o, 'description', n, inline=L.get('description'))
            levels.append({'cost': num(L.get('cost')), 'power': num(L.get('power')), 'effects': effects.summarize(L, bonuses, names, ctx, num(d.get('power'))),
                           'desc': desc or (levels[0]['desc'] if levels else '')})
        chance = {}
        for f, v in (d.get('gainChance') or {}).items():
            fk = ctx.ref('factions', f, o.scope)
            if fk and isinstance(v, (int, float)):
                chance[fk] = v
        sch = d.get('school') or {}
        out[key] = {
            'key': key, 'id': o.name, 'mod': o.scope, 'modLabel': ctx.mod_label(o.scope),
            'name': ctx.text('spells', o, 'name', inline=d.get('name')) or humanize(o.name),
            'level': num(d.get('level')), 'type': d.get('type') or 'combat',
            'schools': [s for s in SCHOOLS if sch.get(s)] if isinstance(sch, dict) else [],
            'levels': levels, 'chance': chance, 'target': d.get('targetType') or '',
            'special': bool(d.get('special') or (d.get('flags') or {}).get('special')), 'icon': book,
            'scroll': None if ability else scroll,
            'power': num(d.get('power')), 'flags': sorted(k for k, v in (d.get('flags') or {}).items() if v),
            'cannotTarget': effects.conditions(d, ctx, names),
            'history': ctx.history(o),
        }
    return out


def skills(ctx, bonuses, names):
    out = {}
    for key, o in ctx.c.get('skills', {}).items():
        d = o.data
        idx = d.get('index')
        levels = []
        for i, n in enumerate(('basic', 'advanced', 'expert'), 1):
            L = d.get(n) or {}
            im = (L.get('images') or {})
            icon = ctx.art.image(im.get('medium'), 'skill', ctx.fs) if im.get('medium') else (
                ctx.art.frame('SECSKILL', 2 + i + 3 * idx, 0, 'skill', ctx.fs) if isinstance(idx, int) else None)
            levels.append({'desc': ctx.text('skills', o, 'description', n, inline=L.get('description')) or '', 'icon': icon})
        gc = d.get('gainChance')
        out[key] = {
            'key': key, 'id': o.name, 'mod': o.scope, 'modLabel': ctx.mod_label(o.scope),
            'name': ctx.text('skills', o, 'name', inline=d.get('name')) or o.name,
            'levels': levels, 'chance': gc if isinstance(gc, dict) else {},
            'special': bool(d.get('special')),
            'history': ctx.history(o),
        }
    return out
