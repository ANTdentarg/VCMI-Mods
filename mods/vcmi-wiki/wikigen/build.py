"""Generate the wiki for one preset: load its mods in VCMI's order, export art, write the site."""
import json, shutil, sys, time
from pathlib import Path
from . import art, content, jsonv, model, mods, texts, ui

STATIC = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent)) / 'web'
SELF = 'vcmi-wiki'


def _short(v):
    s = v if not isinstance(v, (dict, list)) else str(v)
    return s if not isinstance(s, str) or len(s) < 140 else s[:137] + '…'


def _mod_record(m, counts):
    desc = m.get('description') or ''
    cl = m.get('changelog') or {}
    log = list(cl.items())[-6:][::-1] if isinstance(cl, dict) else []
    return {
        'id': m.id, 'name': m.name, 'type': m.mod_type, 'version': str(m.get('version') or ''),
        'author': m.get('author') or '', 'desc': desc if isinstance(desc, str) else '', 'contact': m.get('contact') or '',
        'license': m.get('licenseName') or '', 'parent': m.parent, 'gameplay': m.gameplay(), 'counts': counts,
        'depends': [d for d in (m.get('depends') or []) if isinstance(d, str)],
        'changelog': [[k, v if isinstance(v, list) else [str(v)]] for k, v in log],
    }


def _why(m, found, order):
    need = sorted(d for d in m.deps() if d not in order)
    clash = sorted(c for c in order if c in m.ids('conflicts') or (c in found and m.id in found[c].ids('conflicts')))
    return m.id + (f' needs {", ".join(need)}' if need else '') + (f' conflicts with {", ".join(clash)}' if clash else '')


def run(data_dir, install_dir, out_dir, preset=None, log=print):
    t0 = time.time()
    data_dir, install_dir, out_dir = Path(data_dir), Path(install_dir), Path(out_dir)
    found = mods.discover([install_dir / 'Mods', data_dir / 'Mods'])
    found.pop(SELF, None)
    presets, active_name = mods.read_presets(data_dir / 'config' / 'modSettings.json')
    preset = preset or active_name
    if preset not in presets:
        raise SystemExit(f'Preset "{preset}" not found. Presets: {", ".join(presets)}')
    order, broken = mods.load_order(found, presets[preset])
    log(f'Preset "{preset}": {len(order) - 1} active mods and submods.')
    if broken:
        skipped = [_why(found[b], found, order) for b in broken if found[b].mod_type not in ('Compatibility', 'Translation')]
        if skipped:
            log('Not loaded, as in VCMI: ' + '; '.join(skipped))
    game = content.Game(data_dir, install_dir, found)
    game.activate(order)
    loaded = game.load(order)
    tx = texts.Texts(game, order)
    img = out_dir / 'img'
    store = art.Art(img, game.vfs, {k: str(m.get('version') or '') for k, m in found.items()})
    library = jsonv.loads((install_dir / 'config' / 'buildingsLibrary.json').read_bytes()) or {}
    db = model.build(model.Ctx(game, loaded, tx, store, found, order), library)

    recs = {mid: _mod_record(found[mid], {c: n for c, n in ((c, sum(1 for r in v.values() if r['mod'] == mid)) for c, v in db.items()) if n})
            for mid in order if mid in found}
    for cat, objs in loaded.items():
        for key, o in objs.items():
            for smid, diff in o.history():
                if smid in recs and smid != o.scope and diff:
                    recs[smid].setdefault('changes', []).append({'cat': cat, 'key': key, 'rows': [[p, _short(a), _short(b)] for p, a, b in diff][:30]})
    for mid, rec in recs.items():
        rec['submods'] = sorted(k for k in recs if k.rpartition('.')[0] == mid)

    rules = [{'mod': mid, 'rows': [[p, _short(a), _short(b)] for p, a, b in diff]} for mid, diff in game.setting_changes if diff]
    man, fonts_js = ui.export(game.vfs, img / 'ui')
    meta = {'preset': preset, 'generated': time.strftime('%Y-%m-%d %H:%M'), 'order': order, 'rules': rules, 'ui': man,
            'counts': {k: len(v) for k, v in db.items()}}
    write(out_dir, db, recs, meta, fonts_js)
    used = store.used | {v[4:] for v in man.values()}
    for p in img.rglob('*.png'):
        if p.relative_to(img).as_posix() not in used:
            p.unlink()
    log('Content: ' + ', '.join(f'{len(v)} {k}' for k, v in db.items()))
    log(f'Wiki written to {out_dir / "index.html"} in {time.time() - t0:.0f}s.')
    return out_dir / 'index.html'


def write(out_dir, db, recs, meta, fonts_js):
    out_dir.mkdir(parents=True, exist_ok=True)
    text = json.dumps({'meta': meta, 'mods': recs, **db}, ensure_ascii=False, separators=(',', ':'), default=str)
    (out_dir / 'data.js').write_text('window.WIKI=' + text.replace('</', '<\\/') + ';\n', encoding='utf-8')
    (out_dir / 'fonts.js').write_text(fonts_js, encoding='utf-8')
    for f in STATIC.iterdir():
        if f.is_file():
            shutil.copyfile(f, out_dir / f.name)
