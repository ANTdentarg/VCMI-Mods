"""Builds every wiki record from loaded content."""
from . import creatures, towns, heroes, items
from .bonuses import Bonuses
from .common import Ctx, humanize

__all__ = ['Ctx', 'build']


def names_of(ctx):
    out = {}
    for key, o in ctx.c.get('creatures', {}).items():
        out[key] = creatures.name(ctx, o)[1]
    for cat, field in (('spells', 'name'), ('skills', 'name'), ('factions', 'name')):
        for key, o in ctx.c.get(cat, {}).items():
            out[key] = ctx.text(cat, o, 'name', inline=o.data.get('name')) or humanize(o.name)
    for key, o in ctx.c.get('artifacts', {}).items():
        out[key] = ctx.text('artifacts', o, 'name', inline=(o.data.get('text') or {}).get('name')) or o.name
    return out


def build(ctx, library):
    names = names_of(ctx)
    bon = Bonuses(ctx)
    db = {'towns': towns.build(ctx, library, names), 'creatures': creatures.build(ctx, bon, names)}
    db['classes'] = heroes.classes(ctx)
    db['heroes'] = heroes.heroes(ctx, bon, names, db['classes'])
    db['artifacts'] = items.artifacts(ctx, bon, names)
    db['spells'] = items.spells(ctx, bon, names)
    db['skills'] = items.skills(ctx, bon, names)
    return db
