"""Heroes III bitmap fonts (.FNT) packed into tinted atlases for the browser."""
import base64, struct
from .images import Image

GOLD = (242, 219, 126)
WHITE = (242, 238, 226)


def read_fnt(data):
    """Glyphs as {code: (left, width, right, pixels)} plus the font height."""
    height = data[5]
    glyphs = {}
    for c in range(32, 256):
        left, width, right = struct.unpack_from('<iii', data, 32 + c * 12)
        off, = struct.unpack_from('<I', data, 32 + 256 * 12 + c * 4)
        start = 32 + 256 * 16 + off
        if 0 < width < 64:
            glyphs[c] = (left, width, right, data[start:start + width * height])
    return height, glyphs


def atlas(data, colour):
    """One-row atlas PNG tinted with colour, plus metrics keyed by character."""
    height, glyphs = read_fnt(data)
    total = sum(g[1] + 1 for g in glyphs.values())
    img = Image(total, height)
    ink = bytes(colour) + b'\xff'
    metrics, x = {}, 0
    for c, (left, width, right, px) in sorted(glyphs.items()):
        for y in range(height):
            for i in range(width):
                v = px[y * width + i] if y * width + i < len(px) else 0
                if v:
                    p = ((y * total) + x + i) * 4
                    img.px[p:p + 4] = b'\0\0\0\xff' if v == 1 else ink
        metrics[bytes([c]).decode('cp1252', 'replace')] = [x, width, left, right]
        x += width + 1
    return img.png(), metrics, height


def bundle(fonts):
    """fonts: {key: (fnt bytes, colour)} -> JS source registering every atlas."""
    parts = []
    for key, (data, colour) in fonts.items():
        png, metrics, height = atlas(data, colour)
        uri = 'data:image/png;base64,' + base64.b64encode(png).decode()
        parts.append(f'"{key}":{{"h":{height},"src":"{uri}","m":{_json(metrics)}}}')
    return 'window.H3FONTS={' + ','.join(parts) + '};\n'


def _json(o):
    import json
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))
