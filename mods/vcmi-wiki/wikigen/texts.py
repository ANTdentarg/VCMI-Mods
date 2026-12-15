"""Translated strings: H3 tables, inline JSON text, and each active mod's English translations."""
from . import legacy

TABLES = {'GENRLTXT': ('core.genrltxt', 1), 'ARRAYTXT': ('core.arraytxt', 0), 'SKILLLEV': ('core.skilllev', 0),
          'PRISKILL': ('core.priskill', 0), 'RESTYPES': ('core.restypes', 0), 'TCOMMAND': ('core.tcommand', 0),
          'XTRAINFO': ('core.xtrainfo', 0), 'HEROSCRN': ('core.heroscrn', 0), 'ADVEVENT': ('core.advevent', 0)}


class Texts:
    def __init__(self, game, order, language='english'):
        self.tr = {}
        self.base = {}
        for name, (key, skip) in TABLES.items():
            data = game.text_file(name)
            if data:
                for i, s in enumerate(legacy.strings(data, skip=skip)):
                    self.base[f'{key}.{i}'] = s
        help_ = game.text_file('HELP')
        if help_:
            p = legacy.Parser(help_)
            i = 0
            while True:
                self.base[f'core.help.{i}.hover'], self.base[f'core.help.{i}.help'] = p.s(), p.s()
                i += 1
                if not p.end():
                    break
        for mid in order:
            mod = game.mods.get(mid)
            if not mod:
                continue
            files = []
            if (mod.meta.get('language') or 'english') == language:
                files += mod.meta.get('translations') or []
            block = mod.meta.get(language)
            if isinstance(block, dict):
                files += block.get('translations') or []
            fs = game.mount(mid)
            for f in files:
                data = fs.json(f) if isinstance(f, str) else None
                if isinstance(data, dict):
                    self.tr.update({k: v for k, v in data.items() if isinstance(v, str)})

    def get(self, key, inline=None):
        """Translation for key, else the inline value (following @references), else ''."""
        if key and key in self.tr:
            return self.tr[key]
        v = inline
        if isinstance(v, str) and v.startswith('@'):
            ref = v[1:]
            return self.tr.get(ref) or self.base.get(ref) or ''
        return v if isinstance(v, str) else (self.base.get(key, '') if key else '')

    def suffix(self, end):
        """First translation whose key ends with end, for scoped keys whose scope is unknown."""
        return next((v for k, v in self.tr.items() if k.endswith(end)), '')

    def raw(self, key):
        return self.tr.get(key) or self.base.get(key) or ''
