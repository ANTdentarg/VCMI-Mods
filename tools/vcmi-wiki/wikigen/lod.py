"""Heroes III .lod archives."""
import struct, zlib


class Lod:
    """Read-only view of one LOD archive; names are upper-case with extension."""

    def __init__(self, path):
        self.path = path
        self.entries = {}
        with open(path, 'rb') as f:
            head = f.read(12)
            if len(head) < 12 or head[:3] != b'LOD':
                return
            count = struct.unpack_from('<I', head, 8)[0]
            f.seek(92)
            table = f.read(32 * count)
        for i in range(count):
            e = table[i * 32:(i + 1) * 32]
            name = e[:16].split(b'\0')[0].decode('latin1').upper()
            off, size, _, csize = struct.unpack_from('<IIII', e, 16)
            if name:
                self.entries[name] = (off, size, csize)

    def read(self, name):
        off, size, csize = self.entries[name]
        with open(self.path, 'rb') as f:
            f.seek(off)
            raw = f.read(csize or size)
        return zlib.decompress(raw) if csize else raw
