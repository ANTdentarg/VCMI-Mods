"""Shared context for turning loaded content into wiki records."""
import re

RES_ORDER = ('gold', 'wood', 'ore', 'mercury', 'sulfur', 'crystal', 'gems')
LEVEL_NAMES = ('basic', 'advanced', 'expert')
TEXT_CAT = {'creatures': 'creatures', 'factions': 'faction', 'heroes': 'hero', 'heroClasses': 'heroClass',
            'artifacts': 'artifact', 'spells': 'spell', 'skills': 'skill'}


class Ctx:
    def __init__(self, game, content, texts, art, mods, order):
        self.game, self.c, self.t, self.art, self.mods, self.order = game, content, texts, art, mods, order
        self.fs = None
        self.by_name = {}
        for cat, objs in content.items():
            idx = self.by_name.setdefault(cat, {})
            for key, o in objs.items():
                idx.setdefault(o.name.lower(), []).append(key)
                for alias in o.data.get('compatibilityIdentifiers') or []:
                    if isinstance(alias, str):
                        idx.setdefault(alias.lower(), []).append(key)

    def ref(self, cat, ident, scope=None):
        """Resolve an identifier as VCMI does: explicit scope, else own scope, core, then any."""
        if not isinstance(ident, str) or not ident:
            return None
        objs = self.c.get(cat, {})
        if ':' in ident:
            s, n = ident.split(':', 1)
            key = f'{s.lower()}:{n}'
            if key in objs:
                return key
            ident = n
        keys = self.by_name.get(cat, {}).get(ident.lower(), [])
        if not keys:
            return None
        for pref in (scope, 'core'):
            for k in keys:
                if pref and k.split(':')[0] == pref:
                    return k
        if scope:
            for k in keys:
                if k.split(':')[0].split('.')[0] == scope.split('.')[0]:
                    return k
        return keys[0]

    def text(self, cat, o, *field, inline=None):
        key = '.'.join((TEXT_CAT.get(cat, cat), o.scope, o.name) + field)
        return self.t.get(key, inline)

    def mod_label(self, mid):
        if mid in ('core', 'h3'):
            return 'Heroes III'
        m = self.mods.get(mid)
        if not m:
            return mid
        names, cur = [], m
        while cur:
            names.append(cur.name)
            cur = self.mods.get(cur.parent) if cur.parent else None
        return ' · '.join(reversed(names))

    def history(self, o, skip=('h3', 'core')):
        out = []
        for mid, changes in o.history():
            if mid in skip or mid == o.scope:
                continue
            rows = [[p, _short(a), _short(b)] for p, a, b in changes if not _cosmetic(p)]
            if rows:
                out.append({'mod': mid, 'label': self.mod_label(mid), 'changes': rows[:40], 'more': max(0, len(rows) - 40)})
        return out

    def origin(self, o):
        return o.scope.split('.')[0]


_COSMETIC = re.compile(r'^(graphics|sound|animation|images|icons|structures|mapObject|town\.(structures|siege|icons|'
                       r'musicTheme|guildBackground|guildWindow|townBackground|hallBackground|hallSlots|mapObject|'
                       r'buildingsIcons|creatureBackground|tavernVideo|guildSpellPositions|guildWindowPosition)|'
                       r'creatureBackground|puzzleMap|boat|battleEffects|.*\.icon$|.*graphics)')


def _cosmetic(path):
    return bool(_COSMETIC.match(path or ''))


def _short(v):
    if isinstance(v, (dict, list)):
        s = str(v)
        return s if len(s) < 140 else s[:137] + '…'
    return v


def humanize(ident):
    """Readable name for an object the game never names, e.g. fireballAbility -> Fireball."""
    ident = re.sub(r'(?<=[a-z])Ability$', '', ident)
    return re.sub(r'(?<!^)(?=[A-Z])', ' ', ident).capitalize()


def cost(d):
    d = d or {}
    return {r: int(d[r]) for r in RES_ORDER if isinstance(d.get(r), (int, float)) and d.get(r)}


def num(v, default=0):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else default
