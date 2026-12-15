"""Exports game art referenced by content into the wiki's image folder, cached between runs."""
import hashlib, re
from pathlib import Path
from . import images, jsonv


class Art:
    def __init__(self, out_dir, vfs, versions=None):
        self.out = Path(out_dir)
        self.vfs = vfs
        self.versions = versions or {}
        self.done = {}
        self.defs = {}
        self.used = set()

    def _name(self, kind, entry, extra=''):
        tag = f'{entry.where}|{self.versions.get(entry.origin, "")}|{extra}'
        h = hashlib.sha1(tag.encode('utf-8', 'replace')).hexdigest()[:14]
        return f'{kind}/{h}.png'

    def _write(self, rel, make):
        if rel in self.done:
            return self.done[rel]
        p = self.out / rel
        url = None
        if p.exists():
            url = rel
        else:
            data = make()
            if data:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
                url = rel
        self.done[rel] = url
        if url:
            self.used.add(rel)
        return url

    def _def(self, entry):
        k = entry.where
        if k not in self.defs:
            try:
                self.defs[k] = images.Def(entry.read())
            except Exception:
                self.defs[k] = None
        return self.defs[k]

    def image(self, path, kind='img', fs=None, trim=False):
        """Export a still image by VCMI image path (also accepts 'anim.def:group:frame')."""
        if not path or not isinstance(path, str):
            return None
        if ':' in path and path.split(':')[0].lower().endswith(('.def', '.json')):
            parts = path.split(':')
            return self.frame(parts[0], int(parts[2]) if len(parts) > 2 else 0, int(parts[1]) if len(parts) > 1 else 0, kind, fs)
        fs = fs or self.vfs
        e = fs.image(path)
        if not e:
            d, j = fs.anim(path)
            return self.frame(path, 0, 0, kind, fs) if d or j else None
        if e.ext == '.PNG' and not trim:
            return self._write(self._name(kind, e), lambda: _png_keyed(e.read()))

        def make():
            im = images.decode(e.read(), e.ext)
            return (im.trimmed() if trim else im).png() if im else None
        return self._write(self._name(kind, e, f't{trim}'), make)

    def frame(self, anim, index, group=0, kind='img', fs=None, trim=False, full=True):
        """One frame of an animation, honouring JSON overrides of individual frames."""
        fs = fs or self.vfs
        d, jsons = fs.anim(anim)
        for j in reversed(jsons):
            cfg = jsonv.loads(j.read()) or {}
            base = cfg.get('basepath') or ''
            for s in cfg.get('sequences') or []:
                if s.get('group', 0) == group and index < len(s.get('frames') or []):
                    return self.image(base + s['frames'][index], kind, fs, trim)
            for im in cfg.get('images') or []:
                if im.get('group', 0) == group and im.get('frame') == index:
                    if im.get('file'):
                        return self.image(base + im['file'], kind, fs, trim)
                    if im.get('defFile'):
                        return self.frame(base + im['defFile'], im.get('defFrame', 0), im.get('defGroup', 0), kind, fs, trim)
        if not d:
            return None

        def make():
            df = self._def(d)
            im = df.frame(group, index, full) if df else None
            return (im.trimmed() if trim else im).png() if im else None
        return self._write(self._name(kind, d, f'{group}.{index}.{trim}.{full}'), make)

    def battle(self, anim, fs=None):
        """Standing pose of a creature, trimmed to the figure."""
        for g in (2, 0, 1):
            u = self.frame(anim, 0, g, 'battle', fs, trim=True)
            if u:
                return u
        return None

    def town(self, background, structures, fs=None):
        """Town screen with every top-tier building drawn, like a fully built town."""
        fs = fs or self.vfs
        e = fs.image(background) if background else None
        if not e:
            return None
        key = '|'.join(f'{s[0]}{s[1]}{s[2]}' for s in structures)
        rel = self._name('town', e, hashlib.sha1(key.encode()).hexdigest())

        def make():
            bg = images.decode(e.read(), e.ext)
            if not bg:
                return None
            for anim, x, y in structures:
                img = self._still(anim, fs)
                if img:
                    _blend(bg, img, x, y)
            return bg.png()
        return self._write(rel, make)

    def _still(self, anim, fs):
        d, jsons = fs.anim(anim)
        for j in reversed(jsons):
            cfg = jsonv.loads(j.read()) or {}
            base = cfg.get('basepath') or ''
            for s in cfg.get('sequences') or []:
                if s.get('group', 0) == 0 and s.get('frames'):
                    e = fs.image(base + s['frames'][0])
                    return images.decode(e.read(), e.ext) if e else None
            for im in cfg.get('images') or []:
                if im.get('group', 0) == 0 and im.get('frame', 0) == 0 and im.get('file'):
                    e = fs.image(base + im['file'])
                    return images.decode(e.read(), e.ext) if e else None
        if d:
            df = self._def(d)
            return df.frame(0, 0) if df else None
        e = fs.image(anim)
        return images.decode(e.read(), e.ext) if e else None


def _png_keyed(data):
    """PNG as-is, unless it has no alpha channel: then H3's cyan colour key becomes transparent."""
    if len(data) > 25 and data[25] in (2, 3):
        im = images.decode(data, '.PNG')
        if im:
            return images._key_cyan(im).png()
    return data


_RUN = re.compile(rb'[\x01-\xff]+')


def _blend(dst, src, x, y):
    """Alpha-blend src onto dst at x, y; opaque runs are copied whole."""
    x0, x1 = max(0, -x), min(src.w, dst.w - x)
    if x1 <= x0:
        return
    for row in range(max(0, -y), min(src.h, dst.h - y)):
        base = row * src.w
        alpha = bytes(src.px[(base + x0) * 4 + 3:(base + x1) * 4:4])
        drow = ((y + row) * dst.w + x) * 4
        for m in _RUN.finditer(alpha):
            a0, a1 = m.start() + x0, m.end() + x0
            run = m.group(0)
            s, d = (base + a0) * 4, drow + a0 * 4
            if run.count(255) == len(run):
                dst.px[d:d + (a1 - a0) * 4] = src.px[s:s + (a1 - a0) * 4]
                continue
            for i, a in enumerate(run):
                p, q = s + i * 4, d + i * 4
                if a == 255:
                    dst.px[q:q + 3] = src.px[p:p + 3]
                else:
                    for c in range(3):
                        dst.px[q + c] = (src.px[p + c] * a + dst.px[q + c] * (255 - a)) // 255
