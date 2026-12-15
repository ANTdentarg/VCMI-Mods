"""VCMI's layered resource filesystem: H3 archives, loose folders, mod content dirs and zips."""
import os, zipfile
from pathlib import Path
from .lod import Lod

IMAGE = ('.PNG', '.PCX', '.BMP', '.TGA', '.JPG', '.GIF')
ANIM = ('.DEF',)


KNOWN = {'.PNG', '.PCX', '.BMP', '.TGA', '.JPG', '.JPEG', '.GIF', '.DDS', '.WEBP', '.DEF', '.JSON', '.TXT', '.MSK', '.MSG',
         '.FNT', '.TTF', '.PAL', '.WAV', '.MP3', '.OGG', '.FLAC', '.BIK', '.SMK', '.WEBM', '.OGV', '.H3M', '.H3C', '.VMAP',
         '.VCMP', '.LOD', '.VID', '.SND', '.ZIP', '.LUA', '.ERM', '.MD'}


def split(path):
    """'Sprites/Foo/Bar.png' -> ('SPRITES/FOO/BAR', '.PNG'); like VCMI, only known extensions are split off."""
    p = path.replace('\\', '/').strip('/').upper()
    stem, dot, ext = p.rpartition('.')
    return (stem, '.' + ext) if dot and '.' + ext in KNOWN else (p, '')


class Entry:
    __slots__ = ('ext', 'read', 'origin', 'where')

    def __init__(self, ext, read, origin, where):
        self.ext, self.read, self.origin, self.where = ext, read, origin, where


class VFS:
    """Name -> stack of entries; later layers win, like VCMI's load order."""

    def __init__(self):
        self.files = {}

    def add(self, key, ext, read, origin, where):
        self.files.setdefault(key, []).append(Entry(ext, read, origin, where))

    def add_lod(self, path, prefix, origin='core'):
        lod = Lod(path)
        for name in lod.entries:
            key, ext = split(prefix + name)
            self.add(key, ext, lambda n=name: lod.read(n), origin, f'{Path(path).name}:{name}')

    def add_dir(self, root, origin, prefix=''):
        root = Path(root)
        if not root.is_dir():
            return
        for base, _, names in os.walk(root):
            rel = Path(base).relative_to(root).as_posix()
            for n in names:
                key, ext = split(f'{prefix}{rel}/{n}' if rel != '.' else prefix + n)
                full = os.path.join(base, n)
                self.add(key, ext, lambda p=full: Path(p).read_bytes(), origin, full)

    def add_zip(self, path_or_file, origin, prefix=''):
        zf = zipfile.ZipFile(path_or_file)
        for info in zf.infolist():
            if not info.is_dir():
                key, ext = split(prefix + info.filename)
                self.add(key, ext, lambda n=info.filename: zf.read(n), origin, f'{origin}:{info.filename}')

    def find(self, name, exts=None, prefixes=('',)):
        """Latest entry for name under any prefix, restricted to extensions."""
        stem, ext = split(name)
        want = (ext,) if ext and not exts else exts
        for pre in prefixes:
            for e in reversed(self.files.get(pre + stem, [])):
                if not want or e.ext in want or (ext and e.ext == ext):
                    return e
        return None

    def find_all(self, name, exts):
        stem, _ = split(name)
        return [e for e in self.files.get(stem, []) if e.ext in exts]

    def image(self, name):
        stem, _ = split(name)
        return self.find(stem, IMAGE, ('DATA/', 'SPRITES/', ''))

    def anim(self, name):
        stem, _ = split(name)
        stem = stem[8:] if stem.startswith('SPRITES/') else stem
        return self.find(stem, ANIM, ('SPRITES/',)), self.find_all('SPRITES/' + stem, ('.JSON',))

    def text(self, name):
        return self.find(name, ('.TXT',), ('DATA/', ''))

    def json(self, name):
        stem, _ = split(name)
        return self.find(stem, ('.JSON',), ('',))
