"""Hero and hero class records."""
from .common import num

LEVELS = {'basic': 1, 'advanced': 2, 'expert': 3}
PRIMARY = ('attack', 'defence', 'spellpower', 'knowledge')


def classes(ctx):
    out = {}
    for key, o in ctx.c.get('heroClasses', {}).items():
        d = o.data
        sec = {}
        for s, v in (d.get('secondarySkills') or {}).items():
            k = ctx.ref('skills', s, o.scope)
            if k and isinstance(v, (int, float)):
                sec[k] = v
        tav = {}
        for f, v in (d.get('tavern') or {}).items():
            k = ctx.ref('factions', f, o.scope)
            if k and isinstance(v, (int, float)):
                tav[k] = v
        out[key] = {
            'key': key, 'id': o.name, 'name': ctx.text('heroClasses', o, 'name', inline=d.get('name')) or o.name,
            'mod': o.scope, 'modLabel': ctx.mod_label(o.scope), 'town': ctx.ref('factions', d.get('faction'), o.scope),
            'affinity': d.get('affinity') or '', 'primary': [num((d.get('primarySkills') or {}).get(p)) for p in PRIMARY],
            'low': [num((d.get('lowLevelChance') or {}).get(p)) for p in PRIMARY],
            'high': [num((d.get('highLevelChance') or {}).get(p)) for p in PRIMARY],
            'skills': sec, 'tavern': tav, 'commander': ctx.ref('creatures', d.get('commander'), o.scope),
            'history': ctx.history(o),
        }
    return out


def specialty(ctx, o, bonuses, names):
    """What the hero specialises in: a creature, a skill, a spell or a set of bonuses."""
    s = o.data.get('specialty') or {}
    out = {}
    if s.get('creature'):
        out['ref'] = ctx.ref('creatures', s['creature'], o.scope)
        out['kind'] = 'creature'
    elif s.get('secondary'):
        out['ref'] = ctx.ref('skills', s['secondary'], o.scope)
        out['kind'] = 'skill'
    for k in ('spellScalingPercentage', 'spellFixedAdditive', 'spell'):
        if isinstance(s.get(k), str) and 'ref' not in out:
            out.update(ref=ctx.ref('spells', s[k], o.scope), kind='spell')
    bl = s.get('bonuses')
    items = list(bl.values() if isinstance(bl, dict) else bl if isinstance(bl, list) else [])
    items += [s['base']] if isinstance(s.get('base'), dict) else []
    for b in items:
        if not isinstance(b, dict):
            continue
        lim = b.get('limiters')
        for L in (lim if isinstance(lim, list) else [lim] if isinstance(lim, dict) else []):
            if isinstance(L, dict) and 'ref' not in out:
                src = {'SPELL_EFFECT': ('spells', 'spell'), 'SECONDARY_SKILL': ('skills', 'skill')}.get(L.get('bonusSourceType'))
                k = src and ctx.ref(src[0], L.get('bonusSourceID'), o.scope)
                if L.get('type') == 'CREATURE_TYPE_LIMITER':
                    src, k = ('creatures', 'creature'), ctx.ref('creatures', L.get('creature'), o.scope)
                if k:
                    out.update(ref=k, kind=src[1])
        cat, key = bonuses.subject(b.get('subtype'))
        if cat == 'spells' and 'ref' not in out:
            out.update(ref=key, kind='spell')
        elif cat == 'creatures' and 'ref' not in out:
            out.update(ref=key, kind='creature')
        if b.get('type') in ('RESOURCES', 'GENERATE_RESOURCE') and 'kind' not in out:
            out['kind'] = 'resource'
    if 'kind' not in out:
        out['kind'] = 'other'
    return out


def heroes(ctx, bonuses, names, cls):
    out = {}
    for key, o in ctx.c.get('heroes', {}).items():
        d = o.data
        tx = d.get('texts') or {}
        sp = tx.get('specialty') or {}
        nm = ctx.text('heroes', o, 'name', inline=tx.get('name') or d.get('name'))
        if not nm and d.get('special'):
            continue
        nm = nm or o.name
        im = d.get('images') or {}
        idx = d.get('index')
        fs = ctx.fs
        portrait = ctx.art.image(im.get('large'), 'hero', fs) if im.get('large') else (
            ctx.art.frame('PortraitsLarge', idx, 0, 'hero', fs) if isinstance(idx, int) else None)
        small = ctx.art.image(im.get('small'), 'herosm', fs) if im.get('small') else (
            ctx.art.frame('PortraitsSmall', idx, 0, 'herosm', fs) if isinstance(idx, int) else None)
        spec_icon = ctx.art.image(im.get('specialtyLarge'), 'spec', fs) if im.get('specialtyLarge') else (
            ctx.art.frame('UN44', idx, 0, 'spec', fs) if isinstance(idx, int) else None)
        ck = ctx.ref('heroClasses', d.get('class'), o.scope)
        skills = []
        for s in d.get('skills') or []:
            if isinstance(s, dict):
                k = ctx.ref('skills', s.get('skill'), o.scope)
                if k:
                    skills.append([k, LEVELS.get(s.get('level'), 1)])
        army = []
        for a in d.get('army') or []:
            if isinstance(a, dict):
                k = ctx.ref('creatures', a.get('creature'), o.scope)
                if k:
                    army.append([k, num(a.get('min')), num(a.get('max'))])
        spec = specialty(ctx, o, bonuses, names)
        spec.update(name=ctx.text('heroes', o, 'specialty', 'name', inline=sp.get('name')) or '',
                    tooltip=ctx.text('heroes', o, 'specialty', 'tooltip', inline=sp.get('tooltip')) or '',
                    desc=ctx.text('heroes', o, 'specialty', 'description', inline=sp.get('description')) or '',
                    icon=spec_icon)
        out[key] = {
            'key': key, 'id': o.name, 'name': nm, 'mod': o.scope, 'modLabel': ctx.mod_label(o.scope),
            'class': ck, 'town': (cls.get(ck) or {}).get('town'), 'female': bool(d.get('female')),
            'portrait': portrait, 'small': small, 'skills': skills,
            'spells': [k for k in (ctx.ref('spells', s, o.scope) for s in d.get('spellbook') or []) if k],
            'army': army, 'specialty': spec, 'special': bool(d.get('special')),
            'bio': ctx.text('heroes', o, 'biography', inline=tx.get('biography') or d.get('biography')) or '',
            'history': ctx.history(o),
        }
    return out
