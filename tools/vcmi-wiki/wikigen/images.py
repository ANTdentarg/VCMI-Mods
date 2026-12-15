"""Decoders for Heroes III DEF/PCX, BMP and PNG, and a plain RGBA image with a PNG encoder."""
import struct, zlib

SPECIAL = {(0, 255, 255): (0, 0, 0, 0), (255, 150, 255): (0, 0, 0, 64), (255, 100, 255): (0, 0, 0, 64),
           (255, 50, 255): (0, 0, 0, 128), (255, 0, 255): (0, 0, 0, 128), (255, 255, 0): (0, 0, 0, 0),
           (180, 0, 255): (0, 0, 0, 128), (0, 255, 0): (0, 0, 0, 64)}


class Image:
    """RGBA pixels, row-major."""

    def __init__(self, w, h, px=None):
        self.w, self.h = w, h
        self.px = px if px is not None else bytearray(w * h * 4)

    def crop(self, x, y, w, h):
        out = Image(w, h)
        for row in range(h):
            sy = y + row
            if 0 <= sy < self.h:
                x0, x1 = max(x, 0), min(x + w, self.w)
                if x1 > x0:
                    s = (sy * self.w + x0) * 4
                    d = (row * w + x0 - x) * 4
                    out.px[d:d + (x1 - x0) * 4] = self.px[s:s + (x1 - x0) * 4]
        return out

    def bbox(self, threshold=1):
        """Smallest box holding pixels with alpha above threshold, ignoring faint shadow."""
        a = self.px[3::4]
        rows = [y for y in range(self.h) if max(a[y * self.w:(y + 1) * self.w], default=0) > threshold]
        if not rows:
            return None
        xs = [x for x in range(self.w) if max(a[x::self.w], default=0) > threshold]
        return xs[0], rows[0], xs[-1] - xs[0] + 1, rows[-1] - rows[0] + 1

    def trimmed(self, threshold=150, pad=2):
        b = self.bbox(threshold)
        if not b:
            return self
        x, y, w, h = b
        return self.crop(x - pad, y - pad, w + 2 * pad, h + 2 * pad)

    def png(self):
        raw = b''.join(b'\0' + bytes(self.px[y * self.w * 4:(y + 1) * self.w * 4]) for y in range(self.h))
        chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
        return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', self.w, self.h, 8, 6, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def _palette(raw, special):
    pal = [tuple(raw[i * 3:i * 3 + 3]) + (255,) for i in range(256)]
    if special:
        for i in range(8):
            if pal[i][:3] in SPECIAL:
                pal[i] = SPECIAL[pal[i][:3]]
    return [bytes(c) for c in pal]


def _indexed(w, h, idx, pal):
    return Image(w, h, bytearray(b''.join(pal[i] for i in idx)))


class Def:
    """A DEF animation: groups of palette frames."""

    def __init__(self, data):
        self.data = data
        self.type, self.w, self.h, blocks = struct.unpack_from('<IIII', data, 0)
        self.pal = _palette(data[16:784], True)
        self.groups = {}
        it = 784
        for _ in range(blocks):
            gid, count = struct.unpack_from('<II', data, it)
            it += 16 + 13 * count
            self.groups[gid] = list(struct.unpack_from(f'<{count}I', data, it))
            it += 4 * count

    def frame(self, group=0, index=0, full=True):
        """Decode one frame; full=True places it on the DEF's full canvas."""
        offs = self.groups.get(group) or []
        if index >= len(offs):
            return None
        d, o = self.data, offs[index]
        size, fmt, fw, fh, w, h, lm, tm = struct.unpack_from('<IIIIIIii', d, o)
        base = o + 32
        if fmt == 1 and w > fw and h > fh:
            lm = tm = 0
            w, h = fw, fh
            base -= 16
        idx = bytearray(w * h)
        if fmt == 0:
            idx[:] = d[base:base + w * h]
        elif fmt == 1:
            lines = struct.unpack_from(f'<{h}I', d, base)
            for y in range(h):
                p, x, row = base + lines[y], 0, y * w
                while x < w:
                    code, n = d[p], d[p + 1] + 1
                    p += 2
                    if code == 0xFF:
                        idx[row + x:row + x + n] = d[p:p + n]
                        p += n
                    else:
                        idx[row + x:row + x + n] = bytes([code]) * n
                    x += n
        elif fmt in (2, 3):
            p = base + struct.unpack_from('<H', d, base)[0]
            for y in range(h):
                if fmt == 3:
                    p = base + struct.unpack_from('<H', d, base + y * 2 * (w // 32))[0]
                x, row = 0, y * w
                while x < w:
                    seg = d[p]
                    p += 1
                    code, n = seg >> 5, (seg & 31) + 1
                    if code == 7:
                        idx[row + x:row + x + n] = d[p:p + n]
                        p += n
                    else:
                        idx[row + x:row + x + n] = bytes([code]) * n
                    x += n
        img = _indexed(w, h, idx[:w * h], self.pal)
        if not full:
            return img
        canvas = Image(fw, fh)
        for y in range(h):
            if 0 <= tm + y < fh:
                x0, x1 = max(lm, 0), min(lm + w, fw)
                if x1 > x0:
                    s = (y * w + x0 - lm) * 4
                    t = ((tm + y) * fw + x0) * 4
                    canvas.px[t:t + (x1 - x0) * 4] = img.px[s:s + (x1 - x0) * 4]
        return canvas

    def count(self, group=0):
        return len(self.groups.get(group) or [])


def pcx(data):
    """Heroes III bitmap: 8-bit with trailing palette or 24-bit BGR."""
    size, w, h = struct.unpack_from('<III', data, 0)
    if size == w * h and len(data) >= 12 + size + 768:
        pal = _palette(data[12 + size:12 + size + 768], False)
        return _indexed(w, h, data[12:12 + size], pal)
    if size == w * h * 3:
        src = data[12:12 + size]
        px = bytearray(w * h * 4)
        px[0::4], px[1::4], px[2::4], px[3::4] = src[2::3], src[1::3], src[0::3], b'\xff' * (w * h)
        return Image(w, h, px)
    return None


def bmp(data):
    """Uncompressed 8/24/32-bit Windows bitmap."""
    off, = struct.unpack_from('<I', data, 10)
    hs, w, h, _, bpp, comp = struct.unpack_from('<IiiHHI', data, 14)
    if comp not in (0, 3) or bpp not in (8, 24, 32):
        return None
    flip, h = h > 0, abs(h)
    stride = ((w * bpp + 31) // 32) * 4
    pal = None
    if bpp == 8:
        p = 14 + hs
        pal = [bytes((data[p + i * 4 + 2], data[p + i * 4 + 1], data[p + i * 4], 255)) for i in range(256)]
    img = Image(w, h)
    for y in range(h):
        s = off + (h - 1 - y if flip else y) * stride
        row = data[s:s + stride]
        d = y * w * 4
        if bpp == 8:
            img.px[d:d + w * 4] = b''.join(pal[i] for i in row[:w])
        else:
            n = bpp // 8
            seg = bytearray(w * 4)
            seg[0::4], seg[1::4], seg[2::4] = row[2:w * n:n], row[1:w * n:n], row[0:w * n:n]
            seg[3::4] = row[3:w * n:n] if n == 4 else b'\xff' * w
            img.px[d:d + w * 4] = seg
    return img


def png(data):
    """Decode a non-interlaced 8-bit PNG (gray, RGB, palette, gray+alpha, RGBA)."""
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    p, idat, pal, trns = 8, b'', None, None
    while p < len(data):
        n, = struct.unpack_from('>I', data, p)
        t, body = data[p + 4:p + 8], data[p + 8:p + 8 + n]
        if t == b'IHDR':
            w, h, depth, ctype, _, _, inter = struct.unpack('>IIBBBBB', body)
        elif t == b'PLTE':
            pal = body
        elif t == b'tRNS':
            trns = body
        elif t == b'IDAT':
            idat += body
        p += 12 + n
    if depth != 8 or inter:
        return None
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw, stride = zlib.decompress(idat), w * ch
    out, prev = bytearray(), bytearray(stride)
    for y in range(h):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - ch] if i >= ch else 0
            b, c = prev[i], prev[i - ch] if i >= ch else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out += line
        prev = line
    px = bytearray(w * h * 4)
    if ctype == 6:
        px[:] = out
    elif ctype == 2:
        px[0::4], px[1::4], px[2::4], px[3::4] = out[0::3], out[1::3], out[2::3], b'\xff' * (w * h)
    elif ctype == 0:
        px[0::4] = px[1::4] = px[2::4] = out
        px[3::4] = b'\xff' * (w * h)
    elif ctype == 4:
        px[0::4] = px[1::4] = px[2::4] = out[0::2]
        px[3::4] = out[1::2]
    else:
        alpha = (trns or b'') + b'\xff' * 256
        table = [pal[i * 3:i * 3 + 3] + bytes([alpha[i]]) if i * 3 < len(pal) else b'\0\0\0\0' for i in range(256)]
        if not trns:
            table[:8] = [bytes(SPECIAL.get(tuple(c[:3]), tuple(c))) for c in table[:8]]
        px = bytearray(b''.join(table[i] for i in out))
    return Image(w, h, px)


def _key_cyan(img):
    if img:
        px = img.px
        i = px.find(b'\x00\xff\xff\xff')
        while i >= 0:
            if i % 4 == 0:
                px[i + 3] = 0
            i = px.find(b'\x00\xff\xff\xff', i + 1)
    return img


def decode(data, ext):
    """Any still image by extension; DEF gives its first frame. Cyan is the H3 colour key."""
    ext = ext.upper()
    try:
        if ext == '.PNG':
            return png(data)
        if ext == '.DEF':
            return Def(data).frame()
        if data[:2] == b'BM':
            return _key_cyan(bmp(data))
        if data[:8] == b'\x89PNG\r\n\x1a\n':
            return png(data)
        return _key_cyan(pcx(data))
    except (struct.error, zlib.error, KeyError, IndexError, ValueError, UnboundLocalError):
        return None
