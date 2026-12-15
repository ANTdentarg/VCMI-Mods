"""Installed mods, presets and VCMI's load order."""
from pathlib import Path
from . import jsonv

GAMEPLAY_TYPES = {'Town', 'Creatures', 'Artifacts', 'Spells', 'Heroes', 'Mechanics', 'Expansion', 'Skills',
                  'Objects', 'AI', 'Resources'}
CONTENT_KEYS = ('factions', 'creatures', 'heroes', 'heroClasses', 'artifacts', 'spells', 'skills', 'objects',
                'bonuses', 'spellSchools', 'terrains', 'templates', 'battlefields', 'obstacles', 'rivers', 'roads',
                'battleActions', 'rumors', 'scripts')
RULE_KEYS = ('factions', 'creatures', 'heroes', 'heroClasses', 'artifacts', 'spells', 'skills', 'objects', 'bonuses',
             'battleActions', 'scripts')


class Mod:
    def __init__(self, mid, meta, path=None):
        self.id, self.meta, self.path = mid, meta or {}, path
        self.parent = mid.rpartition('.')[0] or None
        self.top = mid.split('.')[0]

    def get(self, key, default=None):
        """mod.json value, with its English block taking precedence."""
        eng = self.meta.get('english') if isinstance(self.meta.get('english'), dict) else {}
        for src in (eng, self.meta):
            if key in src and src[key] not in (None, ''):
                return src[key]
        return default

    @property
    def name(self):
        return self.get('name') or self.id

    @property
    def mod_type(self):
        return self.get('modType') or 'Other'

    def ids(self, key):
        v = self.get(key) or []
        return [x.lower() for x in (v if isinstance(v, list) else [v]) if isinstance(x, str)]

    def deps(self):
        d = set(self.ids('depends'))
        if self.id != 'core':
            d.add('core')
        if self.parent:
            d |= {self.parent, self.top}
        return d

    def has_content(self):
        return any(self.meta.get(k) for k in RULE_KEYS) or bool(self.meta.get('settings'))

    def gameplay(self):
        """Whether this mod changes play rather than looks, sounds or maps."""
        if self.mod_type in ('Translation', 'Graphical', 'Sounds', 'Music', 'Interface', 'Maps', 'Campaigns'):
            return self.has_content()
        return self.mod_type in GAMEPLAY_TYPES or self.has_content()


def _child(d, name):
    if d and d.is_dir():
        return next((p for p in d.iterdir() if p.name.lower() == name.lower()), None)
    return None


def discover(roots):
    """Every mod and submod found under the given Mods folders; later roots win."""
    found = {}

    def walk(d, mid):
        mj = _child(d, 'mod.json')
        if not mj or not mj.is_file():
            return
        meta = jsonv.loads(mj.read_bytes())
        if not isinstance(meta, dict):
            return
        desc = _child(d, 'description.md')
        if desc and desc.is_file() and 'description' not in meta:
            meta['description'] = desc.read_text(encoding='utf-8', errors='replace')
        found[mid] = Mod(mid, meta, d)
        sub = _child(d, 'mods')
        for s in sorted(sub.iterdir()) if sub and sub.is_dir() else []:
            if s.is_dir() and '.' not in s.name:
                walk(s, f'{mid}.{s.name.lower()}')

    for root in roots:
        root = Path(root)
        if root.is_dir():
            for d in sorted(root.iterdir()):
                if d.is_dir() and '.' not in d.name:
                    walk(d, d.name.lower())
    return found


def read_presets(path):
    ms = jsonv.loads(Path(path).read_bytes()) if Path(path).is_file() else None
    if not isinstance(ms, dict) or 'presets' not in ms:
        return {}, None
    return ms['presets'], ms.get('activePreset')


def wanted(mods, preset):
    """Mods the preset asks for: active roots plus their switched-on submods, as VCMI expands them."""
    roots = [m.lower() for m in preset.get('mods', []) if m.lower() in mods]
    sets = {k.lower(): {s.lower(): v for s, v in (v or {}).items()} for k, v in (preset.get('settings') or {}).items()}
    out = []
    for r in roots:
        out.append(r)
        for mid, m in mods.items():
            if m.top != r or mid == r:
                continue
            rel = mid[len(r) + 1:]
            on = sets.get(r, {}).get(rel, not m.get('keepDisabled', False))
            if on or m.mod_type == 'Compatibility':
                out.append(mid)
    return out


def resolve(candidates, mods, language='english'):
    """ModDependenciesResolver: level-by-level topological order; returns (active, broken)."""
    todo = sorted(set(candidates))
    pending, active, broken = set(todo), ['core'], []

    def status(m):
        if m.mod_type == 'Translation' and (m.get('language') or 'english') != language:
            return 'broken'
        for d in m.deps():
            if d in active:
                continue
            return 'wait' if d in pending else 'broken'
        if any(d in pending for d in m.ids('softDepends')):
            return 'wait'
        if any(c in active for c in m.ids('conflicts')) or any(m.id in mods[a].ids('conflicts') for a in active if a in mods):
            return 'broken'
        return 'ok'

    while True:
        done = set()
        for mid in list(todo):
            s = status(mods[mid])
            if s != 'wait':
                done.add(mid)
                todo.remove(mid)
                (active if s == 'ok' else broken).append(mid)
        if not done:
            break
        pending -= done
    return active, broken + todo


def load_order(mods, preset):
    cands = wanted(mods, preset)
    active, broken = resolve(cands, mods)
    return active, broken
