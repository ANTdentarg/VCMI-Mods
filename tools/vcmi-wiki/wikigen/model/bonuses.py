"""Bonus (ability) text and icons, the way VCMI's bonusToString describes them."""
import re


BUILTIN = {'SPECIFIC_SPELL_POWER': '{${subtype.spell} power}\nCasts ${subtype.spell} with a power of ${val}.',
           'CREATURE_SPELL_POWER': '{Spell power}\nCasts its spells with a power of ${val} per creature in the stack.',
           'CREATURE_ENCHANT_POWER': '{Spell duration}\nSpells it casts last ${val} rounds.',
           'CASTS': '{Casts per battle}\nNumber of casts each battle: ${val}.'}


def split_title(text):
    m = re.match(r'\s*\{([^{}|]*)\}\s*\n?(.*)', text or '', re.S)
    return (m.group(1).strip(), m.group(2).strip()) if m else ('', (text or '').strip())


def human(t):
    return t.replace('_', ' ').capitalize()


class Bonuses:
    def __init__(self, ctx):
        self.ctx = ctx
        self.types = {}
        for key, o in ctx.c.get('bonuses', {}).items():
            self.types[o.name] = o.data
        self.scripts = {}
        for mid in ['core'] + [m for m in ctx.order if m != 'core']:
            for name, spec in (ctx.game.assemble(mid, 'scripts') or {}).items():
                if isinstance(spec, dict):
                    text = spec.get('description') if isinstance(spec.get('description'), str) else ''
                    self.scripts[name.split(':')[-1]] = text.strip() or self._lua_doc(spec.get('script'))

    def _lua_doc(self, path):
        """The module comment at the top of a battle script, when it has one."""
        if not isinstance(path, str):
            return ''
        e = self.ctx.game.vfs.find('SCRIPTS/' + path, ('.LUA',))
        lines = e.read().decode('utf-8', 'replace').splitlines() if e else []
        for i, line in enumerate(lines):
            if line.startswith('---'):
                nxt = lines[i + 1].strip() if i + 1 < len(lines) else ''
                return line[3:].strip() if nxt in ('', '---') else ''
            if line.strip().startswith(('function', 'local function')):
                break
        return ''

    def subject(self, sub):
        """Readable name for a bonus subtype (creature, spell, skill...)."""
        if not isinstance(sub, str) or not sub:
            return None, None
        s = sub.split(':')[-1]
        for prefix, cat in (('spell.', 'spells'), ('creature.', 'creatures'), ('secondarySkill.', 'skills'),
                            ('skill.', 'skills'), ('artifact.', 'artifacts'), ('faction.', 'factions')):
            if s.startswith(prefix):
                key = self.ctx.ref(cat, sub.replace(prefix, '', 1))
                return (cat, key) if key else (None, None)
        for cat in ('spells', 'creatures', 'skills'):
            key = self.ctx.ref(cat, sub)
            if key:
                return cat, key
        return None, None

    def describe(self, b, names, owner=None):
        """{type, title, text, icon} for one bonus; None when the game itself has nothing to show for it."""
        if not isinstance(b, dict) or not b.get('type'):
            return None
        t = b['type']
        cfg = self.types.get(t) or {}
        if cfg.get('hidden'):
            return None
        val = b.get('val', 0) if isinstance(b.get('val', 0), (int, float)) else 0
        sub = b.get('subtype')
        cat, key = self.subject(sub) if t != 'BATTLE_EVENT_TRIGGER' else (None, None)
        info = b.get('addInfo') if isinstance(b.get('addInfo'), dict) else {}
        if t == 'BATTLE_EVENT_TRIGGER' and isinstance(info.get('spell'), str):
            cat, key = self.subject(info['spell'])
        subj = names.get(key) if key else None
        own = self.ctx.t.raw(owner) if owner else ''
        if not own and isinstance(b.get('description'), str):
            own = self.ctx.t.get(None, b['description'])
        own = '' if own.strip() == 'PLACEHOLDER' else own
        if t == 'BATTLE_EVENT_TRIGGER':
            name = str(sub or '').split(':')[-1]
            text = (self.ctx.t.raw(f'core.script.{name}.description') or self.ctx.t.suffix(f'.script.{name}.description')
                    or self.scripts.get(name, ''))
            for k, v in info.items():
                ref = self.subject(v)[1] if isinstance(v, str) else None
                text = text.replace('${' + k + '}', names.get(ref) or str(v))
            label = re.sub(r'(?<!^)(?=[A-Z])', ' ', re.sub(r'^stackExperience', '', name)).strip().capitalize()
            if not text and not own:
                text = '{' + label + '}' + (f'\n{subj}' if subj else '')
            elif text and '{' not in text and not own:
                text = '{' + label + '}\n' + text
        elif t == 'SPELL_LIKE_ATTACK' and key:
            reach = self.spell_range(key)
            if reach in ('', '0'):
                return None
            text = '{Area attack}\nAttacks hit the target and every unit within ' + (
                'one hex of it' if reach == '0-1' else f'{reach.split("-")[-1]} hexes of it') + ', like ${subtype.spell}.'
        else:
            text = self._type_text(t, cfg, sub, val) or BUILTIN.get(t, '')
        if own and ('{' in own or not text):
            text = own
        text = text.replace('${val}', f'{val:g}')
        if subj:
            text = text.replace('${subtype.creature}', subj).replace('${subtype.spell}', subj)
        text = re.sub(r'\$\{[^}]*\}', '', text)
        title, body = split_title(text)
        if not title and t == 'BATTLE_EVENT_TRIGGER':
            m = re.match(r'([^:.]{3,40}):\s+(.+)', body, re.S)
            title, body = (m.group(1), m.group(2)[:1].upper() + m.group(2)[1:]) if m else (body, '')
        if not title and not body:
            return None
        g = cfg.get('graphics') or {}
        path = b.get('icon') or g.get('icon')
        if isinstance(g.get('subtypeIcons'), dict) and isinstance(sub, str):
            path = g['subtypeIcons'].get(sub, path)
        out = {'type': t, 'title': title or human(t), 'text': body,
               'icon': self.ctx.art.image(path, 'bonus', self.ctx.fs) if isinstance(path, str) else None}
        if val:
            out['val'] = val
        if key:
            out['ref'] = key
        return out

    def spell_range(self, key):
        o = self.ctx.c.get('spells', {}).get(key)
        lv = (o.data.get('levels') or {}) if o else {}
        for n in ('none', 'base'):
            r = (lv.get(n) or {}).get('range')
            if r is not None:
                return str(r).replace(' ', '')
        return ''

    def _type_text(self, t, cfg, sub, val):
        base = f'core.bonus.{t}.description'
        if isinstance(sub, str):
            for k, v in (cfg.get('subtypeDescriptions') or {}).items():
                if k == sub or k.endswith('.' + sub.split(':')[-1]):
                    return self.ctx.t.raw(f'{base}.{k}') or (v if isinstance(v, str) else '')
        vd = cfg.get('valueDescriptions') or {}
        if f'{val:g}' in vd:
            v = vd[f'{val:g}']
            return self.ctx.t.raw(f'{base}.{val:g}') or (v if isinstance(v, str) else '')
        return self.ctx.t.raw(base) or (cfg.get('description') if isinstance(cfg.get('description'), str) else '')

    def list(self, bonuses, names, prefix=None):
        items = bonuses.items() if isinstance(bonuses, dict) else enumerate(bonuses or [])
        out, seen = [], set()
        for k, b in items:
            d = self.describe(b, names, f'{prefix}.{k}' if prefix else None)
            if d and (d['title'], d['text']) not in seen:
                seen.add((d['title'], d['text']))
                out.append(d)
        return out
