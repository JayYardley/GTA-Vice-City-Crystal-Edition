import struct, sys
from PIL import Image
def chunks(d, o, end):
    while o + 12 <= end:
        t, s, v = struct.unpack_from('<III', d, o); yield t, o + 12, s; o += 12 + s
def unswizzle(data, w, h, bpp):
    out = bytearray(w * h * bpp); mx = my = 0; bit = 1; idx = 1
    while bit < w or bit < h:
        if bit < w: mx |= idx; idx <<= 1
        if bit < h: my |= idx; idx <<= 1
        bit <<= 1
    ox = 0; offs_x = []
    for x in range(w): offs_x.append(ox); ox = (ox - mx) & mx
    oy = 0
    for y in range(h):
        for x in range(w):
            s = (offs_x[x] | oy) * bpp; t = (y * w + x) * bpp; out[t:t+bpp] = data[s:s+bpp]
        oy = (oy - my) & my
    return bytes(out)
def decode(path, want=None):
    d = open(path, 'rb').read()
    t, s, _ = struct.unpack_from('<III', d, 0); assert t == 0x16
    res = {}
    for t, o, s in chunks(d, 12, 12 + s):
        if t != 0x15: continue
        _, so, ss = next(chunks(d, o, o + s))
        plat, filt = struct.unpack_from('<II', d, so)
        name = d[so+8:so+40].split(b'\0')[0].decode(); mask = d[so+40:so+72].split(b'\0')[0].decode()
        fmt, alpha, w, h, depth, levels, typ, comp, size = struct.unpack_from('<IIHHBBBBI', d, so+72)
        p = so + 92
        pal = None
        if fmt & 0x2000: pal = d[p:p+1024]; p += 1024
        elif fmt & 0x4000: pal = d[p:p+128]; p += 128
        info = dict(plat=plat, filt=filt, name=name, mask=mask, fmt=fmt, alpha=alpha, w=w, h=h, depth=depth, levels=levels, comp=comp, size=size)
        if comp in (0x0C, 0x0E, 0x0F):
            fourcc = {0x0C: b'DXT1', 0x0E: b'DXT3', 0x0F: b'DXT5'}[comp]
            blk = 8 if comp == 0x0C else 16
            n = max(1, w//4) * max(1, h//4) * blk
            hdr = b'DDS ' + struct.pack('<7I44x', 124, 0x1007, h, w, n, 0, 0) + struct.pack('<II4s5I', 32, 4, fourcc, 0,0,0,0,0) + struct.pack('<5I', 0x1000,0,0,0,0)
            import io
            im = Image.open(io.BytesIO(hdr + d[p:p+n])).convert('RGBA')
        else:
            bpp = depth // 8
            raw = unswizzle(d[p:p + w*h*bpp], w, h, bpp)
            if pal:
                px = bytearray()
                for i in raw: px += pal[i*4:i*4+4]     # RGBA order in RW palette
                im = Image.frombytes('RGBA', (w, h), bytes(px))
            elif bpp == 4: im = Image.frombytes('RGBA', (w, h), raw, 'raw', 'BGRA')
            else:
                im = Image.frombytes('RGBA', (w, h), b''.join(bytes(((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12)*17)) for v in struct.unpack('<%dH'%(w*h), raw)))
        res[name] = (im, info, p, pal is not None)
    return res
if __name__ == '__main__':
    for n, (im, i, p, pal) in decode(sys.argv[1]).items():
        print(n, i['w'], i['h'], 'depth', i['depth'], 'comp', hex(i['comp']), 'fmt', hex(i['fmt']), 'levels', i['levels'], 'filt', hex(i['filt']), 'pal', pal, i['mask'])
