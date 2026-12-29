import struct, zlib, re, sys
d = open(sys.argv[1], 'rb').read()
o = 0; z = zlib.decompressobj(); parts = []; sizes = []
while o + 4 <= len(d):
    n = struct.unpack_from('<I', d, o)[0]
    if not n or o + 4 + n > len(d): break
    try: out = z.decompress(d[o+4:o+4+n])
    except zlib.error as e:
        z = zlib.decompressobj()                     # a new stream starts here
        try: out = z.decompress(d[o+4:o+4+n])
        except zlib.error as e: print('stop at', hex(o), e); break
    parts.append(out); sizes.append(len(out)); o += 4 + n
    if z.eof: z = zlib.decompressobj()
blob = b''.join(parts)
open('cap.bin', 'wb').write(blob)
print(len(parts), 'blocks, used', o, 'of', len(d), '-> unpacked', len(blob))
for pat in (rb'(?i)hud\.txd', rb'(?i)fonts\.txd', rb'radardisc', rb'font1\0', rb'font2\0', rb'pager\0', rb'siteM16', rb'radar_centre'):
    print(pat, [hex(m.start()) for m in re.finditer(pat, blob)][:8])
