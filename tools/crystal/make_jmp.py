#!/usr/bin/env python3
"""make_jmp.py <stock.xbe> <patched.xbe> <out.JMP> <version line> <notes>
Offset records (0x120:AABB) for the changed bytes, then one APPEND: record."""
import sys, zlib, hashlib
stock, new = (open(p, 'rb').read() for p in sys.argv[1:3])
out, version, notes = sys.argv[3], sys.argv[4], sys.argv[5]
n = len(stock); assert len(new) > n
GAP = 16                                    # changed runs closer than this share a record
spans = []
for i in (i for i in range(n) if stock[i] != new[i]):
    if spans and i - spans[-1][1] <= GAP: spans[-1][1] = i + 1
    else: spans.append([i, i + 1])

lines = ["#Jay's Magic Patcher (www.jayxbox.com)", 'system=Xbox', 'game-title=Grand Theft Auto - Vice City',
         'region=All Regions', 'version=%s {%08X}' % (version, zlib.crc32(stock)), 'author=Jay', 'notes=' + notes]
for lo, hi in spans:
    lines += ['#Crystal Edition', '0x%X:%s' % (lo, new[lo:hi].hex().upper())]
lines += ['#Injected code', 'APPEND:' + new[n:].hex().upper()]
open(out, 'w', newline='\n').write('\n'.join(lines))

# apply the file we just wrote and compare
d, body = bytearray(stock), open(out, newline='').read().split('\n')[7:]
assert len(body) % 2 == 0
for i in range(0, len(body), 2):
    title, rec = body[i], body[i + 1]
    assert title[0] == '#' and '[-]' not in title
    where, data = rec.split(':'); data = bytes.fromhex(data)
    if where == 'APPEND':
        assert i == len(body) - 2 and title == '#Injected code'; d += data
    else:
        p = int(where, 16); assert p + len(data) <= n; d[p:p + len(data)] = data
assert bytes(d) == new
print('%s: %d offset records + 1 append (%d bytes), file %d bytes; applied to stock %s -> md5 %s (matches)' % (
    out, len(spans), len(new) - n, len(open(out, 'rb').read()), hashlib.md5(stock).hexdigest()[:8], hashlib.md5(d).hexdigest()))
