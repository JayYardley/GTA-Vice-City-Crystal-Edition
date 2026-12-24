"""Textures recorded in GTA_VC.CAP.Final (Xbox native RW textures, each read stored as [u32 length][bytes])."""
import struct, re, io
from PIL import Image
from txd import unswizzle
blob = open('/tmp/w/cap/cap.bin', 'rb').read()
def textures():
    for m in re.finditer(rb'\x48\x00\x00\x00\x05\x00\x00\x00', blob):
        q = m.start() + 4
        name = blob[q+8:q+40].split(b'\0')[0].decode('latin1')
        if blob[q+72:q+76] != b'\x14\x00\x00\x00': continue
        fmt, alpha, w, h, depth, levels, typ, comp, size = struct.unpack_from('<IIHHBBBBI', blob, q+76)
        p = q + 96; pal = None
        if fmt & 0x6000:
            n = struct.unpack_from('<I', blob, p)[0]; pal = blob[p+4:p+4+n]; p += 4 + n
        n = struct.unpack_from('<I', blob, p)[0]; data = blob[p+4:p+4+n]
        yield name, dict(w=w, h=h, depth=depth, levels=levels, comp=comp, size=size, fmt=fmt, pal=pal, off=p+4, n=n), data
def image(i, data):
    w, h = i['w'], i['h']
    if i['comp'] in (0x0C, 0x0E, 0x0F):
        cc = {0x0C: b'DXT1', 0x0E: b'DXT3', 0x0F: b'DXT5'}[i['comp']]
        n = max(1, w//4) * max(1, h//4) * (8 if cc == b'DXT1' else 16)
        hdr = b'DDS ' + struct.pack('<7I44x', 124, 0x1007, h, w, n, 0, 0) + struct.pack('<II4s5I', 32, 4, cc, 0,0,0,0,0) + struct.pack('<5I', 0x1000,0,0,0,0)
        return Image.open(io.BytesIO(hdr + data[:n])).convert('RGBA')
    bpp = i['depth'] // 8 or 1
    raw = unswizzle(data[:w*h*bpp], w, h, bpp)
    if i['pal']:
        px = b''.join(i['pal'][c*4:c*4+4] for c in raw); return Image.frombytes('RGBA', (w, h), px)
    if bpp == 4: return Image.frombytes('RGBA', (w, h), raw, 'raw', 'BGRA')
    return None
