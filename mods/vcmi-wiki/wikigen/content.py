"""Game content as VCMI assembles it: H3 legacy data, core config, then every mod's objects and patches."""
from pathlib import Path
from . import jsonv, legacy
from .vfs import VFS, split

CATEGORIES = ('factions', 'creatures', 'heroes', 'heroClasses', 'artifacts', 'spells', 'skills', 'bonuses',
              'spellSchools', 'terrains', 'objects', 'resources')
LEGACY = {'creatures': 'creature', 'artifacts': 'artifact', 'heroes': 'hero', 'heroClasses': 'heroClass',
          'factions': 'faction', 'spells': 'spell', 'skills': None}


def _ci(d, name):
    if d and Path(d).is_dir():
        return next((p for p in Path(d).iterdir() if p.name.lower() == name.lower()), None)
    return None


def mod_layers(mod):
    """(kind, path) content layers of a local mod: Content.zip first, then the Content folder."""
    if mod.path is None:
        return []
    out = []
    z = _ci(mod.path, 'content.zip')
    if z and z.is_file():
        out.append(('zip', z))
    d = _ci(mod.path, 'content')
    if d and d.is_dir():
        out.append(('dir', d))
    return out


class ModFS:
    """One mod's own files, keyed like the VFS; also registered into a shared VFS."""

    def __init__(self, mod):
        self.mod, self.vfs = mod, VFS()
        for kind, path in mod_layers(mod):
            (self.vfs.add_zip if kind == 'zip' else self.vfs.add_dir)(path, mod.id)

    def json(self, rel):
        stem, _ = split(rel)
        e = self.vfs.find(stem, ('.JSON',))
        return jsonv.loads(e.read()) if e else None

    def into(self, vfs):
        for key, entries in self.vfs.files.items():
            vfs.files.setdefault(key, []).extend(entries)


class Game:
    """Everything needed to rebuild the active game library."""

    def __init__(self, data_dir, install_dir, mods):
        self.data, self.install, self.mods = Path(data_dir), Path(install_dir), mods
        self.vfs = VFS()
        self.modfs = {}
        self.config = jsonv.loads((self.install / 'config' / 'gameConfig.json').read_bytes())
        self._core_vfs()

    def _core_vfs(self):
        roots = [self.install, self.data]
        for prefix, lods in (('DATA/', ('H3ab_bmp.lod', 'h3abp_bm.lod', 'H3bitmap.lod', 'H3pbitma.lod')),
                             ('SPRITES/', ('H3ab_spr.lod', 'h3abp_sp.lod', 'H3sprite.lod'))):
            for name in lods:
                for r in roots:
                    p = _ci(_ci(r, 'Data'), name)
                    if p and p.is_file() and p.stat().st_size:
                        self.vfs.add_lod(p, prefix)
            for r in roots:
                d = _ci(r, prefix[:-1])
                if d:
                    self.vfs.add_dir(d, 'core', prefix)
        self.vfs.add_dir(self.install / 'config', 'core', 'CONFIG/')
        self.vfs.add_dir(self.install / 'scripts', 'core', 'SCRIPTS/')

    def mount(self, mid):
        if mid not in self.modfs:
            self.modfs[mid] = ModFS(self.mods[mid])
        return self.modfs[mid]

    def activate(self, order):
        """Register active mods' files into the shared VFS in load order (once)."""
        self.order = order
        self.rules, self.setting_changes = self.settings(order)
        self.legacy_data = self.legacy(self.rules)
        for mid in order:
            if mid != 'core' and mid in self.mods:
                self.mount(mid).into(self.vfs)

    def assemble(self, mid, cat):
        """All objects one mod lists for a category, files merged in listed order."""
        if mid == 'core':
            out = {}
            for f in self.config.get(cat) or []:
                p = self.install / f
                if p.is_file():
                    data = jsonv.loads(p.read_bytes())
                    if isinstance(data, dict):
                        out = jsonv.merge(out, data)
            return out
        mod = self.mods[mid]
        spec = mod.meta.get(cat)
        if isinstance(spec, dict):
            return spec
        out, fs = {}, self.mount(mid)
        for f in spec or []:
            if isinstance(f, str):
                data = fs.json(f if f.lower().endswith('.json') else f + '.json')
                if isinstance(data, dict):
                    out = jsonv.merge(out, data)
        return out

    def settings(self, order):
        s = self.config.get('settings') or {}
        changes = []
        for mid in order:
            if mid in self.mods and isinstance(self.mods[mid].meta.get('settings'), dict):
                new = jsonv.merge(s, self.mods[mid].meta['settings'])
                changes.append((mid, jsonv.diff(s, new)))
                s = new
        return s, changes

    def text_file(self, name):
        e = self.vfs.text(name)
        return e.read() if e else None

    def legacy(self, settings):
        """H3 text data per category, indexed like the original game."""
        n = settings.get('textData') or {}
        t = self.text_file
        out = {}
        if t('CRTRAITS'):
            out['creatures'] = legacy.creatures(t('CRTRAITS'), n.get('creature', 150))
        if t('ARTRAITS') and t('ARTEVENT'):
            out['artifacts'] = legacy.artifacts(t('ARTRAITS'), t('ARTEVENT'), n.get('artifact', 144))
        if t('SPTRAITS'):
            out['spells'] = legacy.spells(t('SPTRAITS'))
        if t('HOTRAITS') and t('HEROSPEC') and t('HEROBIOS'):
            out['heroes'] = legacy.heroes(t('HOTRAITS'), t('HEROSPEC'), t('HEROBIOS'), n.get('hero', 156))
        if t('HCTRAITS'):
            out['heroClasses'] = legacy.hero_classes(t('HCTRAITS'), n.get('heroClass', 18))
        if t('SSTRAITS'):
            out['skills'] = legacy.skills(t('SSTRAITS'))
        names = ('BUILDING', 'BLDGNEUT', 'BLDGSPEC', 'DWELLING', 'TOWNTYPE', 'TOWNNAME')
        out['factions'] = legacy.factions({k: t(k) for k in names}, n.get('faction', 9))
        return out

    def load(self, order, cats=CATEGORIES):
        """{cat: {key: Obj}} for the given load order; activate() must have run first."""
        old = self.legacy_data
        result = {}
        for cat in cats:
            local, patches = {}, {}
            for mid in order:
                for k, v in self.assemble(mid, cat).items():
                    if ':' in k:
                        scope, name = k.split(':', 1)
                        patches.setdefault(scope.lower(), {}).setdefault(name, []).append((mid, v))
                    else:
                        local.setdefault(mid, {})[k] = (jsonv.merge(local[mid][k], v) if k in local.get(mid, {}) and isinstance(v, dict) else v)
            objs = {}
            for mid in order:
                for name, data in (local.get(mid) or {}).items():
                    if not isinstance(data, dict):
                        continue
                    stages = []
                    base = {}
                    idx = data.get('index')
                    if mid == 'core' and isinstance(idx, int) and cat in old and idx < len(old[cat]):
                        base = old[cat][idx]
                        stages.append(('h3', {}, base))
                    cur = jsonv.merge(base, data)
                    stages.append((mid, base, cur))
                    for pmid, p in (patches.get(mid) or {}).get(name, []):
                        if p is None:
                            cur = None
                            break
                        new = jsonv.merge(cur, p) if isinstance(p, dict) else p
                        stages.append((pmid, cur, new))
                        cur = new
                    if isinstance(cur, dict):
                        objs[f'{mid}:{name}'] = Obj(cat, mid, name, cur, stages)
            result[cat] = objs
        return result


class Obj:
    __slots__ = ('cat', 'scope', 'name', 'data', 'stages', 'key')

    def __init__(self, cat, scope, name, data, stages):
        self.cat, self.scope, self.name, self.data, self.stages = cat, scope, name, data, stages
        self.key = f'{scope}:{name}'

    def history(self):
        """[(mod id, [(path, old, new)])] for every stage that changed something."""
        out = []
        for mid, before, after in self.stages:
            d = jsonv.diff(before, after) if mid != 'h3' else []
            if mid == 'h3' or d:
                out.append((mid, d))
        return out
