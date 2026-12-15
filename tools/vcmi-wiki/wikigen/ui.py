"""Interface art for the wiki itself: textures, player-coloured dialog borders, small icons and fonts."""
from pathlib import Path
from . import images, fonts

PLAYERS = ('red', 'blue', 'tan', 'green', 'orange', 'purple', 'teal', 'pink')


def _read(vfs, name):
    e = vfs.image(name)
    return images.decode(e.read(), e.ext) if e else None


def _def(vfs, name):
    d, _ = vfs.anim(name)
    try:
        return images.Def(d.read()) if d else None
    except Exception:
        return None


def _paste(dst, src, x, y):
    for row in range(src.h):
        if 0 <= y + row < dst.h:
            s = row * src.w * 4
            d = ((y + row) * dst.w + x) * 4
            w = min(src.w, dst.w - x)
            dst.px[d:d + w * 4] = src.px[s:s + w * 4]


def border(dlg, pal):
    """3x3 nine-slice (64px cells) from DIALGBOX frames, recoloured to a player's palette."""
    if pal:
        dlg.pal[224:256] = pal
    f = [dlg.frame(0, i, full=False) for i in range(8)]
    img = images.Image(192, 192)
    _paste(img, f[0], 0, 0)
    _paste(img, f[1], 128, 0)
    _paste(img, f[2], 0, 128)
    _paste(img, f[3], 128, 128)
    for i in range(0, 64, f[6].w):
        _paste(img, f[6].crop(0, 0, min(f[6].w, 64 - i), f[6].h), 64 + i, 0)
        _paste(img, f[7].crop(0, 0, min(f[7].w, 64 - i), f[7].h), 64 + i, 192 - f[7].h)
    for i in range(0, 64, f[4].h):
        _paste(img, f[4].crop(0, 0, f[4].w, min(f[4].h, 64 - i)), 0, 64 + i)
        _paste(img, f[5].crop(0, 0, f[5].w, min(f[5].h, 64 - i)), 192 - f[5].w, 64 + i)
    return img


def export(vfs, out):
    """Write img/ui/*.png and return (ui manifest, fonts.js text)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    man = {}

    def save(name, img):
        if img:
            (out / f'{name}.png').write_bytes(img.png())
            man[name] = f'img/ui/{name}.png'

    save('bg', _read(vfs, 'DIBOXBCK'))
    for name, src in (('menu', 'GAMSELB0'), ('menu2', 'GAMSELB1')):
        im = _read(vfs, src)
        save(name, im.crop(0, 0, min(im.w, 420), im.h) if im else None)
    save('mage', _read(vfs, 'TPMAGE'))
    save('neutralbg', _read(vfs, 'CRBKGNEU'))
    info = _read(vfs, 'TPCAINFO')
    if info:
        h = info.h // 6
        for i, n in enumerate(('attack', 'defense', 'damage', 'health', 'speed', 'growth')):
            save(f'stat_{n}', info.crop(0, i * h, info.w, h))
    pals = vfs.find('PLAYERS', ('.PAL',), ('DATA/',))
    dlg_entry, _ = vfs.anim('DIALGBOX')
    if dlg_entry:
        raw = pals.read() if pals else b''
        for i, p in enumerate(PLAYERS):
            pal = [bytes(raw[24 + (i * 32 + j) * 4:24 + (i * 32 + j) * 4 + 3]) + b'\xff' for j in range(32)] if len(raw) >= 24 + 8 * 128 else None
            save(f'border_{p}', border(images.Def(dlg_entry.read()), pal))
    for name, frames, labels in (('RESOURCE', range(7), ('wood', 'mercury', 'ore', 'sulfur', 'crystal', 'gems', 'gold')),
                                 ('SMALRES', range(7), ('s_wood', 's_mercury', 's_ore', 's_sulfur', 's_crystal', 's_gems', 's_gold')),
                                 ('PSKILL', range(4), ('attack', 'defence', 'spellpower', 'knowledge')),
                                 ('PSKIL32', range(4), ('p32_attack', 'p32_defence', 'p32_spellpower', 'p32_knowledge')),
                                 ('SCHOOLS', range(4), ('school_air', 'school_fire', 'school_water', 'school_earth')),
                                 ('IMRL42', (5,), ('morale',)), ('ILCK42', (5,), ('luck',))):
        d = _def(vfs, name)
        for i, lab in zip(frames, labels):
            if d and i < d.count(0):
                save(lab, d.frame(0, i))
    fnt = {}
    for key, name, colour in (('big', 'BIGFONT', fonts.GOLD), ('med', 'MEDFONT', fonts.GOLD),
                              ('medw', 'MEDFONT', fonts.WHITE), ('small', 'SMALFONT', fonts.GOLD),
                              ('smallw', 'SMALFONT', fonts.WHITE), ('calli', 'CALLI10R', fonts.GOLD),
                              ('hi', 'HISCORE', fonts.GOLD)):
        e = vfs.find(name, ('.FNT',), ('DATA/',))
        if e:
            fnt[key] = (e.read(), colour)
    return man, fonts.bundle(fnt)
