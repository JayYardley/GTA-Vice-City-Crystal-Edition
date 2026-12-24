"""Rebuild whole .txd files from the CAP: the recorded read results, back to back, are the file."""
import struct, re
from captex import blob
EXT = struct.pack('<III', 3, 0, 0x1400FFFF)         # empty extension chunk: the loader skips these, so no read is recorded
def records(o, total):
    out = bytearray()
    while len(out) < total:
        n = struct.unpack_from('<I', blob, o)[0]
        if not 0 < n <= total - len(out): break
        out += blob[o+4:o+4+n]; o += 4 + n
    short = total - len(out)
    assert short % 12 == 0 and short <= 24, (hex(o), short)
    return bytes(out) + EXT * (short // 12)
def txds():
    for m in re.finditer(rb'\x0c\x00\x00\x00\x16\x00\x00\x00....\xff\xff\x00\x14', blob, re.S):
        size = struct.unpack_from('<I', blob, m.start() + 8)[0]
        try: yield records(m.start(), 12 + size)
        except AssertionError as e: yield None
def names(t):
    return [t[q+8:q+40].split(b'\0')[0].decode('latin1') for q in (m.start()+0 for m in re.finditer(rb'\x05\x00\x00\x00\x02\x11\x00\x00|\x05\x00\x00\x00.\x11\x00\x00', t, re.S))]
