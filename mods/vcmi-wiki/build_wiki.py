"""Build the local Heroes III wiki from a VCMI install, its data folder and the active mod preset.

Run from anywhere. Installed as a mod (data/Mods/vcmi-wiki), its site and settings go to data/VCMI Wiki instead,
so launcher updates don't wipe them.
Also ships as build_wiki.exe, which waits for Enter after an error so double-clicking shows it.
Usage: python build_wiki.py [--data DIR] [--install DIR] [--preset NAME] [--out DIR] [--no-open]
"""
import argparse, json, os, sys, traceback, webbrowser
from pathlib import Path

FROZEN = getattr(sys, 'frozen', False)
HERE = Path(sys.executable if FROZEN else __file__).resolve().parent
HOME = HERE.parents[1] / 'VCMI Wiki' if HERE.parent.name.lower() == 'mods' else HERE
SAVED = HOME / 'wiki_settings.json'
sys.path.insert(0, str(HERE))


def is_data(p):
    return p and (Path(p) / 'config' / 'modSettings.json').is_file() and (Path(p) / 'Mods').is_dir()


def is_install(p):
    return p and (Path(p) / 'config' / 'gameConfig.json').is_file()


def choose(label, options):
    if len(options) == 1:
        return options[0]
    for i, p in enumerate(options, 1):
        print(f'{i}. {p}')
    return options[int(input(f'Which {label}? ')) - 1]


def candidates_data(saved):
    c = [saved, *HERE.parents[:2]]
    env = os.environ
    if env.get('LOCALAPPDATA'):
        c.append(Path(env['LOCALAPPDATA']) / 'vcmi')
    c += [Path.home() / 'Documents' / 'My Games' / 'vcmi', Path.home() / '.local' / 'share' / 'vcmi',
          Path.home() / 'Library' / 'Application Support' / 'vcmi']
    seen, out = set(), []
    for p in c:
        if p and is_data(p) and Path(p).resolve() not in seen:
            seen.add(Path(p).resolve())
            out.append(Path(p))
    return out


def candidates_install(saved, data):
    c = [saved]
    old = data / 'creature_ledger.json'
    if old.is_file():
        try:
            c.append(json.loads(old.read_text()).get('install'))
        except ValueError:
            pass
    for v in ('ProgramFiles', 'ProgramFiles(x86)', 'ProgramW6432'):
        if os.environ.get(v):
            c += sorted(Path(os.environ[v]).glob('VCMI*'))
    c += [Path('/usr/share/vcmi'), Path('/usr/local/share/vcmi')]
    seen, out = set(), []
    for p in c:
        if p and is_install(p) and Path(p).resolve() not in seen:
            seen.add(Path(p).resolve())
            out.append(Path(p))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--data', help='VCMI data folder (holds config/ and Mods/)')
    ap.add_argument('--install', help='VCMI program folder (holds config/gameConfig.json)')
    ap.add_argument('--preset', help='mod preset to document (default: the active one)')
    ap.add_argument('--out', help='where to write the site (default: site/ in the wiki folder)')
    ap.add_argument('--no-open', action='store_true', help='do not open the wiki when done')
    a = ap.parse_args()
    saved = json.loads(SAVED.read_text()) if SAVED.is_file() else {}
    if a.data and not is_data(a.data):
        raise SystemExit(f'{a.data} is not a VCMI data folder (needs config/modSettings.json and Mods/).')
    data = Path(a.data) if a.data else next((Path(p) for p in (saved.get('data'), *HERE.parents[:2]) if is_data(p)), None)
    if not data:
        opts = candidates_data(saved.get('data'))
        if not opts:
            raise SystemExit('No VCMI data folder found. Run with --data "<folder with config and Mods>".')
        data = choose('data folder', opts)
    if a.install and not is_install(a.install):
        raise SystemExit(f'No config/gameConfig.json under {a.install}.')
    install = Path(a.install) if a.install else None
    if not install:
        opts = candidates_install(saved.get('install'), data)
        if not opts:
            raise SystemExit('VCMI program folder not found. Run with --install "<folder>".')
        install = choose('VCMI install matches this data folder', opts)
    HOME.mkdir(parents=True, exist_ok=True)
    SAVED.write_text(json.dumps({'data': str(data), 'install': str(install)}, indent=1))
    from wikigen import build
    page = build.run(data, install, Path(a.out) if a.out else HOME / 'site', a.preset)
    if not a.no_open:
        webbrowser.open(page.resolve().as_uri())


if __name__ == '__main__':
    try:
        main()
    except (Exception, SystemExit) as e:
        if not FROZEN or isinstance(e, SystemExit) and e.code in (None, 0):
            raise
        print(e.code if isinstance(e, SystemExit) else traceback.format_exc())
        input('Press Enter to close.')
        sys.exit(1)
