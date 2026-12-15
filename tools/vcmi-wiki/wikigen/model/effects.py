"""Plain-language summaries of what a spell does, read from its battle effects and target rules."""
import re
from .bonuses import human

PRIMARY = {'attack': 'Attack', 'defence': 'Defense', 'spellpower': 'Spell Power', 'knowledge': 'Knowledge'}
STAT = {'STACK_HEALTH': 'Health', 'STACKS_SPEED': 'Speed', 'MORALE': 'Morale', 'LUCK': 'Luck', 'SHOTS': 'Shots',
        'GENERAL_DAMAGE_REDUCTION': 'Damage reduction', 'GENERAL_ATTACK_REDUCTION': 'Attack damage reduction',
        'GENERAL_DAMAGE_PREMY': 'Damage dealt', 'MAGIC_RESISTANCE': 'Magic resistance', 'SPELL_DAMAGE_REDUCTION': 'Spell damage reduction'}
PERCENT = {'GENERAL_DAMAGE_REDUCTION', 'GENERAL_ATTACK_REDUCTION', 'GENERAL_DAMAGE_PREMY', 'MAGIC_RESISTANCE', 'SPELL_DAMAGE_REDUCTION'}
FLAGS = {'NOT_ACTIVE': 'Cannot act', 'NO_RETALIATION': 'Cannot retaliate', 'BLOCKS_RETALIATION': 'Enemies cannot retaliate',
         'FLYING': 'Flies', 'NO_MORALE': 'Ignores morale', 'NO_LUCK': 'Ignores luck', 'FORGETFULL': 'Forgets how to shoot',
         'BIND_EFFECT': 'Cannot move', 'HYPNOTIZED': 'Controlled by the caster', 'SIEGE_WEAPON': 'Counts as a war machine',
         'ALWAYS_MAXIMUM_DAMAGE': 'Always deals maximum damage', 'ALWAYS_MINIMUM_DAMAGE': 'Always deals minimum damage'}
KINDS = {'attachSelfCastAbility': 'Gives the target a spell it can cast on itself', 'hotaRepair': 'Repairs a war machine',
         'heatStroke': 'Heat stroke', 'dunesQuicksand': 'Quicksand trap on dunes terrain', 'removeObstacle': 'Removes obstacles', 'obstacle': 'Places obstacles', 'teleport': 'Teleports a unit',
         'clone': 'Creates a copy of the target', 'sacrifice': 'Sacrifices a unit to raise another', 'catapult': 'Damages walls',
         'demonSummon': 'Raises demons from corpses', 'moat': 'Moat damage'}
CONDITION = {'NON_LIVING': 'non-living', 'UNDEAD': 'undead', 'MECHANICAL': 'mechanical', 'GARGOYLE': 'gargoyles',
             'SIEGE_WEAPON': 'war machines', 'MIND_IMMUNITY': 'mind-immune', 'DRAGON_NATURE': 'dragons', 'KING': 'kings',
             'SHOOTER': 'shooters', 'FLYING': 'flyers', 'LIVING': 'living'}


def _num(b):
    v = b.get('val', 0) if isinstance(b.get('val', 0), (int, float)) else 0
    vt = str(b.get('valueType', ''))
    if 'MOST' in vt or vt.endswith('_MIN'):
        return f'set to at most {v:g}'
    if 'LEAST' in vt or vt.endswith('_MAX'):
        return f'set to at least {v:g}'
    if not v:
        return '(scales with spell power)'
    pct = '%' if 'PERCENT' in vt or b.get('type') in PERCENT else ''
    return f'{"+" if v > 0 else "−"}{abs(v):g}{pct}'


def _signed(v, pct=''):
    return f'{"+" if v > 0 else "−"}{abs(v):g}{pct}'


DAMAGE_KIND = {'damageTypeRanged': 'Ranged damage', 'damageTypeMelee': 'Melee damage'}
TEMPLATES = {
    'LEVEL_SPELL_IMMUNITY': lambda v, s: f'Immune to spells of level 1–{v:g}',
    'MAGIC_MIRROR': lambda v, s: f'{v:g}% chance to reflect enemy spells',
    'SLAYER': lambda v, s: f'Attack +{v:g} against King creatures',
    'KING': lambda v, s: 'Counts as a King (takes extra damage from Slayer)',
    'IN_FRENZY': lambda v, s: f'Attack raised by {v:g}% of Defense, Defense drops to 0',
    'ADDITIONAL_RETALIATION': lambda v, s: f'Retaliations {_signed(v)}',
    'ADDITIONAL_ATTACK': lambda v, s: f'Attacks per turn {_signed(v)}' if v > 0 else 'Attacks only once',
    'PERCENTAGE_DAMAGE_BOOST': lambda v, s: f'{DAMAGE_KIND.get(s, "Damage")} dealt {_signed(v, "%")}',
    'GENERAL_DAMAGE_REDUCTION': lambda v, s: f'{DAMAGE_KIND.get(s, "Damage")} taken {_signed(-v, "%")}',
    'GENERAL_ATTACK_REDUCTION': lambda v, s: f'Damage dealt {_signed(-v, "%")}',
    'SPELL_DAMAGE_REDUCTION': lambda v, s: f'{(s or "").split(".")[-1].capitalize() + " s" if s and s != "any" else "S"}pell damage taken {_signed(-v, "%")}',
    'CREATURE_DAMAGE': lambda v, s: f'Damage dealt {_signed(v, "%")}',
    'POISON': lambda v, s: f'Poisoned: Health loss can reach {v:g}%',
    'BATTLE_CAN_FLEE': lambda v, s: 'Its side cannot flee' if v < 0 else 'Its side can flee',
    'BATTLE_CAN_SURRENDER': lambda v, s: 'Its side cannot surrender' if v < 0 else 'Its side can surrender',
    'NEGATIVE_EFFECTS_IMMUNITY': lambda v, s: 'Immune to harmful spells',
    'INVINCIBLE': lambda v, s: 'Cannot be harmed',
    'DISINTEGRATE': lambda v, s: 'Leaves no corpse',
    'DRAGON_NATURE': lambda v, s: 'Counts as a dragon',
    'TWO_HEX_ATTACK_BREATH': lambda v, s: 'Breath attack (hits the unit behind the target)',
    'FIRST_STRIKE': lambda v, s: 'Retaliates before being hit',
    'CREATURE_SPELL_POWER': lambda v, s: f'Spell power {_signed(v)}',
    'CREATURE_ENCHANT_POWER': lambda v, s: f'Its spells last {v:g} rounds',
}
SPELL_TEMPLATES = {
    'SPELL_AFTER_ATTACK': lambda v, n: f'{v:g}% chance to cast {n} after attacking',
    'SPELL_BEFORE_ATTACK': lambda v, n: f'{v:g}% chance to cast {n} before attacking',
    'SPELL': lambda v, n: f'Gains {n}',
    'SPECIFIC_SPELL_DAMAGE': lambda v, n: f'{n} damage {_signed(v)}' if v else f'Affected by {n}',
    'SPELL_IMMUNITY': lambda v, n: f'Immune to {n}',
}
TRIGGERS = {'fireShield': lambda v, n: f'Reflects {v:g}% of melee damage back at the attacker',
            'enchanted': lambda v, n: f'Casts {n} on itself every round'}


def bonus_text(b, bonuses, names):
    """(label, detail) for one bonus a spell applies; detail is merged when several share a label."""
    t = b.get('type', '')
    v = b.get('val', 0) if isinstance(b.get('val', 0), (int, float)) else 0
    sub = b.get('subtype') if isinstance(b.get('subtype'), str) else None
    if t == 'PRIMARY_SKILL':
        return f'{PRIMARY.get(sub, "Primary skills")} {_num(b)}', None
    if t in TEMPLATES:
        return TEMPLATES[t](v, sub), None
    if t in STAT:
        return f'{STAT[t]} {_num(b)}', None
    if t == 'HP_REGENERATION':
        return f'Regenerates {v:g} HP each round', None
    if t in FLAGS:
        return FLAGS[t], None
    if t == 'SPELL_IMMUNITY':
        key = bonuses.subject(sub)[1]
        return 'Immune to', names.get(key, sub)
    if t in SPELL_TEMPLATES:
        key = bonuses.subject(sub)[1]
        return SPELL_TEMPLATES[t](v, names.get(key) or human(str(sub or 'a spell'))), None
    if t == 'BATTLE_EVENT_TRIGGER':
        name = str(sub or '').split(':')[-1]
        info = b.get('addInfo') if isinstance(b.get('addInfo'), dict) else {}
        key = bonuses.subject(info.get('spell'))[1] if isinstance(info.get('spell'), str) else None
        if name in TRIGGERS:
            return TRIGGERS[name](v, names.get(key, 'a spell')), None
    if not t:
        return None, None
    d = bonuses.describe(b, names)
    label = d['title'] if d else human(t)
    return label + (f' {_num(b)}' if v else ''), None


def bonus_lines(bl, bonuses, names):
    """Readable lines for a bonus list, with same-label entries merged (e.g. 'Immune to: A, B')."""
    groups = {}
    for b in ((bl or {}).values() if isinstance(bl, dict) else bl or []):
        if isinstance(b, dict):
            label, detail = bonus_text(b, bonuses, names)
            if not label:
                continue
            groups.setdefault(label, [])
            if detail and detail not in groups[label]:
                groups[label].append(detail)
    return [k + (': ' + ', '.join(v) if v else '') for k, v in groups.items()]


def _formula(coef, power, what):
    if coef and power:
        return f'{what} {coef:g} × Spell Power + {power:g}'
    if coef:
        return f'{what} {coef:g} × Spell Power'
    return f'{what} {power:g}' if power else ''


def summarize(level, bonuses, names, ctx, coef=0):
    """Short lines describing one spell level's battle effects; coef is the spell's power-per-Spell-Power."""
    out = []
    power = level.get('power') if isinstance(level.get('power'), (int, float)) else 0
    eff = level.get('battleEffects') or {}
    for e in (eff.values() if isinstance(eff, dict) else eff):
        if not isinstance(e, dict):
            continue
        t = str(e.get('type', '')).split(':')[-1]
        if t == 'damage':
            kill = e.get('killByPercentage') and 'Kills a share of the target' or e.get('killByCount') and 'Kills a number of creatures'
            out.append((kill or _formula(coef, power, 'Damage:') or 'Direct damage') + (', ignoring immunities' if e.get('ignoreImmunity') else ''))
        elif t == 'timed':
            parts = bonus_lines(e.get('bonus'), bonuses, names)
            if parts:
                out.append('; '.join(parts) + (' (stacks)' if e.get('cumulative') else ''))
        elif t == 'heal':
            lvl = str(e.get('healLevel', 'heal'))
            amount = _formula(coef, power, '')
            out.append({'heal': 'Heals', 'resurrect': 'Heals and resurrects', 'overHeal': 'Heals beyond full health'}.get(lvl, 'Heals')
                       + (f' up to{amount} HP' if amount else '') + (' (lasting)' if e.get('healPower') == 'permanent' else ' (for this battle)' if e.get('healPower') == 'oneBattle' else ''))
        elif t == 'summon':
            k = ctx.ref('creatures', e.get('id') or e.get('creature'))
            hp = ctx.c.get('creatures', {})[k].data.get('hitPoints') if k else 0
            if e.get('summonByHealth'):
                each = f'{power / hp:.2g} × Spell Power ' if power and isinstance(hp, (int, float)) and hp else ''
            else:
                each = f'{power:g} × Spell Power ' if power else ''
            out.append(f'Summons {each}' + (names.get(k) or str(e.get('id') or 'creatures')))
        elif t == 'dispel':
            out.append('Removes ' + ('helpful ' if e.get('dispelPositive') and not e.get('dispelNegative') else
                                     'harmful ' if e.get('dispelNegative') and not e.get('dispelPositive') else '') + 'spell effects')
        elif t:
            out.append(KINDS.get(t) or re.sub(r'(?<!^)([A-Z])', r' \1', t).capitalize())
    return out


def conditions(spell, ctx, names):
    """Who a spell cannot target, from its target condition."""
    tc = spell.get('targetCondition') or {}
    bad = []
    for k in (tc.get('noneOf') or {}):
        head, _, name = k.split(':')[-1].partition('.')
        if head == 'bonus':
            bad.append(CONDITION.get(name, name.replace('_', ' ').lower()))
        elif head == 'creature':
            ref = ctx.ref('creatures', name)
            bad.append(names.get(ref, name) if ref else name)
    return bad
