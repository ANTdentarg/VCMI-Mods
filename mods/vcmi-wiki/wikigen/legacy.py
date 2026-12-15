"""Heroes III text tables (CRTRAITS.TXT and friends) turned into VCMI-shaped JSON, as VCMI's loaders do."""
RES = ('wood', 'mercury', 'ore', 'sulfur', 'crystal', 'gems', 'gold')
FACTIONS = ('castle', 'rampart', 'tower', 'inferno', 'necropolis', 'dungeon', 'stronghold', 'fortress', 'conflux')
PRIMARY = ('attack', 'defence', 'spellpower', 'knowledge')
SECONDARY = ('pathfinding', 'archery', 'logistics', 'scouting', 'diplomacy', 'navigation', 'leadership', 'wisdom',
             'mysticism', 'luck', 'ballistics', 'eagleEye', 'necromancy', 'estates', 'fireMagic', 'airMagic',
             'waterMagic', 'earthMagic', 'scholar', 'tactics', 'artillery', 'learning', 'offence', 'armorer',
             'intelligence', 'sorcery', 'resistance', 'firstAid')
SLOTS = ('SPELLBOOK', 'MACH4', 'MACH3', 'MACH2', 'MACH1', 'MISC5', 'MISC4', 'MISC3', 'MISC2', 'MISC1', 'FEET',
         'LEFT_RING', 'RIGHT_RING', 'TORSO', 'LEFT_HAND', 'RIGHT_HAND', 'NECK', 'SHOULDERS', 'HEAD')
BUILDINGS = ('mageGuild1', 'mageGuild2', 'mageGuild3', 'mageGuild4', 'mageGuild5', 'tavern', 'shipyard', 'fort',
             'citadel', 'castle', 'villageHall', 'townHall', 'cityHall', 'capitol', 'marketplace', 'resourceSilo',
             'blacksmith', 'special1', 'horde1', 'horde1Upgr', 'ship', 'special2', 'special3', 'special4', 'horde2',
             'horde2Upgr', 'grail', 'extraTownHall', 'extraCityHall', 'extraCapitol', 'dwellingLvl1', 'dwellingLvl2',
             'dwellingLvl3', 'dwellingLvl4', 'dwellingLvl5', 'dwellingLvl6', 'dwellingLvl7', 'dwellingUpLvl1',
             'dwellingUpLvl2', 'dwellingUpLvl3', 'dwellingUpLvl4', 'dwellingUpLvl5', 'dwellingUpLvl6',
             'dwellingUpLvl7', 'dwellingLvl8', 'dwellingUpLvl8')
LEVELS = ('none', 'basic', 'advanced', 'expert')
ART_CLASS = {'S': 'SPECIAL', 'T': 'TREASURE', 'N': 'MINOR', 'J': 'MAJOR', 'R': 'RELIC'}


def _unquote(t):
    if t.startswith('"'):
        t = t[1:]
        s = t.rstrip(' ')
        if s.endswith('"'):
            t = s[:-1]
    while '""' in t:
        t = t.replace('""', '"')
    return t


def _trim_tabs(t):
    end = len(t.rstrip('\t '))
    tab = t.find('\t', end)
    return t[:tab] if tab >= 0 else t


class Parser:
    """CLegacyConfigParser: rows split on CR, then on tabs (sheet) or joined quoted lines (text)."""

    def __init__(self, data, sheet=True):
        text = data.decode('cp1252', 'replace') if isinstance(data, bytes) else data
        lines, b = [], 0
        while b < len(text):
            e = text.find('\r', b)
            e = len(text) if e < 0 else e
            lines.append(text[b:e])
            b = e + 2
        if sheet:
            self.rows = [[_unquote(c) for c in ln.split('\t')] for ln in lines]
        else:
            self.rows, i = [], 0
            while i < len(lines):
                t = _trim_tabs(lines[i])
                last = i
                if t.startswith('"') and not t.rstrip(' ').endswith('"'):
                    n = i + 1
                    while n < len(lines) and '"' not in lines[n]:
                        n += 1
                    if n < len(lines):
                        c = _trim_tabs(lines[n])
                        if c.endswith('"') and c.count('"') % 2:
                            last = n
                while i < last:
                    i += 1
                    t += '\n' + lines[i]
                self.rows.append([_unquote(_trim_tabs(t))])
                i += 1
        self.row = self.col = 0

    def s(self):
        if self.row >= len(self.rows) or self.col >= len(self.rows[self.row]):
            return ''
        self.col += 1
        return self.rows[self.row][self.col - 1]

    def n(self):
        v = self.s().strip().replace(',', '.')
        try:
            return float(v)
        except ValueError:
            return 0.0

    def empty(self):
        r = self.rows[self.row] if self.row < len(self.rows) else []
        return self.col >= len(r) or not r[self.col].strip(' ')

    def end(self):
        self.col = 0
        self.row += 1
        return self.row < len(self.rows)


def _num(v):
    return int(v) if float(v).is_integer() else v


def creatures(data, count):
    p = Parser(data)
    p.end()
    p.s(), p.s()
    names = 3 if p.s() == 'Plural2' else 2
    p.end()
    out = []
    for _ in range(count):
        while p.empty() and p.end():
            pass
        d = {'name': {'singular': p.s()}}
        if names == 3:
            p.s()
        d['name']['plural'] = p.s()
        d['cost'] = {r: _num(p.n()) for r in RES}
        for k in ('fightValue', 'aiValue', 'growth', 'horde', 'hitPoints', 'speed', 'attack', 'defense'):
            d[k] = _num(p.n())
        d['damage'] = {'min': _num(p.n()), 'max': _num(p.n())}
        shots, spells = p.n(), p.n()
        if shots:
            d['shots'] = _num(shots)
        if spells:
            d['spellPoints'] = _num(spells)
        d['advMapAmount'] = {'min': _num(p.n()), 'max': _num(p.n())}
        d['_abilityText'] = p.s()
        p.end()
        out.append(d)
    return out


def artifacts(data, events, count):
    p, ev = Parser(data), Parser(events, False)
    p.end()
    for _ in range(7):
        p.s()
    roe = p.s() != 'Misc 5'
    p.end()
    slots = [s for i, s in enumerate(SLOTS) if not (roe and i == 5)]
    out = []
    for _ in range(count):
        d = {'text': {'name': p.s(), 'event': ev.s()}, 'value': _num(p.n())}
        d['slot'] = [s for s in slots if p.s() == 'x']
        cls = p.s()[:1]
        d['class'] = ART_CLASS.get(cls, 'SPECIAL')
        d['text']['description'] = p.s()
        p.end()
        ev.end()
        out.append(d)
    return out


def spells(data):
    p = Parser(data)
    out = []

    def read(kind):
        while True:
            d = {'index': len(out), 'type': kind, 'name': p.s()}
            p.s()
            d['level'] = int(p.n())
            d['school'] = {s: True for s in ('earth', 'water', 'fire', 'air') if p.s() == 'x'}
            costs = [p.n() for _ in range(4)]
            d['power'] = int(p.n())
            powers = [p.n() for _ in range(4)]
            d['gainChance'] = {f: int(p.n()) for f in FACTIONS}
            [p.n() for _ in range(4)]
            desc = [p.s() for _ in range(4)]
            d['levels'] = {LEVELS[i]: {'description': desc[i], 'cost': int(costs[i]), 'power': int(powers[i])} for i in range(4)}
            out.append(d)
            if not (p.end() and not p.empty()):
                break

    for _ in range(5):
        p.end()
    read('adventure')
    for _ in range(3):
        p.end()
    read('combat')
    for _ in range(3):
        p.end()
    read('ability')
    return out


def heroes(traits, specs, bios, count=156):
    p, sp, bio = Parser(traits), Parser(specs), Parser(bios, False)
    p.end(), p.end(), sp.end(), sp.end()
    out = []
    for _ in range(count):
        d = {'texts': {'name': p.s(), 'biography': bio.s(),
                       'specialty': {'name': sp.s(), 'tooltip': sp.s(), 'description': sp.s()}}}
        d['army'] = []
        for _ in range(3):
            lo, hi, cr = p.n(), p.n(), p.s().replace(' ', '')
            cr = cr[:1].lower() + cr[1:]
            d['army'].append({'min': int(lo), 'max': int(hi), 'creature': cr})
        p.end(), sp.end(), bio.end()
        out.append(d)
    return out


def hero_classes(data, count):
    p = Parser(data)
    p.end(), p.end()
    out = []
    for _ in range(count):
        d = {'name': p.s()}
        p.n()
        d['primarySkills'] = {k: int(p.n()) for k in PRIMARY}
        d['lowLevelChance'] = {k: int(p.n()) for k in PRIMARY}
        d['highLevelChance'] = {k: int(p.n()) for k in PRIMARY}
        d['secondarySkills'] = {k: int(p.n()) for k in SECONDARY}
        d['tavern'] = {k: int(p.n()) for k in FACTIONS}
        p.end()
        out.append(d)
    return out


def skills(data):
    p = Parser(data)
    p.end(), p.end()
    out = []
    while True:
        name = p.s()
        desc = [p.s() for _ in range(3)]
        if name:
            out.append({'name': name, **{LEVELS[i + 1]: {'description': desc[i]} for i in range(3)}})
        if not p.end():
            break
    return out[:28]


def factions(files, count):
    """files: dict of BUILDING, BLDGNEUT, BLDGSPEC, DWELLING, TOWNTYPE, TOWNNAME text bytes."""
    dest = [{'town': {'buildings': {}}} for _ in range(count)]

    def b(t, i):
        return dest[t]['town']['buildings'].setdefault(BUILDINGS[i], {})

    def cost(p):
        c = {r: _num(p.n()) for r in RES}
        p.end()
        return {'cost': c}

    if files.get('BUILDING'):
        p = Parser(files['BUILDING'])
        p.end(), p.end()
        for t in range(count):
            p.end(), p.end()
            i = 17
            while True:
                b(t, i).update(cost(p))
                i += 1
                if p.empty():
                    break
        p.end(), p.end(), p.end()
        i = 0
        while True:
            c = cost(p)
            for t in range(count):
                b(t, i).update(c)
            i += 1
            if p.empty():
                break
        p.end(), p.end()
        for t in range(count):
            p.end(), p.end()
            for i in range(14):
                b(t, 30 + i).update(cost(p))
    if files.get('BLDGNEUT'):
        p = Parser(files['BLDGNEUT'])
        for i in range(15):
            n, d = p.s(), p.s()
            p.end()
            for t in range(count):
                b(t, i).update(name=n, description=d)
        p.end(), p.end(), p.end()
        n, d = p.s(), p.s()
        p.end()
        for t in range(count):
            b(t, 20).update(name=n, description=d)
        for t in range(count):
            b(t, 16).update(name=p.s(), description=p.s())
            p.end()
    if files.get('BLDGSPEC'):
        p = Parser(files['BLDGSPEC'])
        for t in range(count):
            for i in range(9):
                b(t, 17 + i).update(name=p.s(), description=p.s())
                p.end()
            b(t, 26).update(name=p.s(), description=p.s())
            p.end()
            b(t, 15).update(name=p.s(), description=p.s())
            p.end()
    if files.get('DWELLING'):
        p = Parser(files['DWELLING'])
        for t in range(count):
            for i in range(14):
                b(t, 30 + i).update(name=p.s(), description=p.s())
                p.end()
    if files.get('TOWNTYPE'):
        tp = Parser(files['TOWNTYPE'], False)
        np = Parser(files['TOWNNAME']) if files.get('TOWNNAME') else None
        t = 0
        while t < count:
            dest[t]['name'] = tp.s()
            if np:
                names = []
                for _ in range(16):
                    names.append(np.s())
                    np.end()
                dest[t]['town']['names'] = names
            t += 1
            if not tp.end():
                break
    return dest


def strings(data, sheet=False, skip=0):
    """Plain line tables like GENRLTXT.TXT as a list."""
    p = Parser(data, sheet)
    for _ in range(skip):
        p.end()
    out = []
    while True:
        out.append(p.s())
        if not p.end():
            break
    return out
