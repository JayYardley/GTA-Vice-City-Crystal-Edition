import sys, struct, glob, hashlib, hmac, os
exec(open('/tmp/w/save_harness.py').read())
XBE10 = '/tmp/w/P101.xbe'
src = open('/tmp/w/scm/genuine11.b', 'rb').read()
F = lambda b, o: struct.unpack_from('<f', b, o)[0]
def blocks(d):
    o, out = 0, []
    while o < 201824:
        n = U(d, o); out.append(bytearray(d[o + 4:o + 4 + n])); o += 4 + n
    return out
def scr_of(b0): j = b0.find(b'SCR\0'); return j, bytes(b0[j:j + 8 + U(b0, j + 4)])

B = blocks(src); assert len(B) == 24
j, scr11 = scr_of(B[0]); assert j + len(scr11) == len(B[0]) and U(B[0], j - 4) == len(scr11)

# 1. 1.1 -> 1.0 with the same routines the Crystal loader/saver use
scr = bytearray(resave(load(XBE10, 0, 1, scr11), XBE10, 0, 0, 1))
def shift(b, first, count, stride):
    for k in range(count):
        e = U(b, first + stride * k)
        if e and e - 1 > 4506: b[first + stride * k:first + stride * k + 4] = P32(e - 1)
shift(B[9], 4 + 8 + 0x28, 50, 0x34); shift(B[7], 4 + 8, 8, 0x7C)

# 2. story state: hotel, the four lawyer jobs, Cortez's first three, The Chase
V = U(scr, 8); assert V == 0x8620
S = 12
def G(i): return struct.unpack_from('<i', scr, S + 4 * i)[0]
def SG(i, v): struct.pack_into('<i', scr, S + 4 * i, v)
def GF(i): return F(scr, S + 4 * i)
assert G(220) == 1 and all(G(i) == 0 for i in (222, 224, 225, 226, 227, 229, 230, 231, 235, 236))
for i in (222, 224, 225, 226, 227, 229, 230, 231, 235,      # missions passed
          867, 868, 874, 902, 903, 904, 905,
          1156, 1142, 1181,                                 # phone calls already taken
          1277, 1265, 1266, 1270):                          # outfits unlocked
    SG(i, 1)
# $1157 stays 0: the game then makes Diaz's phone call itself, which opens the road and moves the barrier

# radar
rdr = B[11]; assert rdr[4:8] == b'RDR\0'
base = 4 + 8
rec = lambda i: base + 48 * i
FMT = '<IfIifffffH4BhHH'
def blip(i): return list(struct.unpack_from(FMT, rdr, rec(i)))
def put_blip(i, v): struct.pack_into(FMT, rdr, rec(i), *v)
def find(handle):
    i = handle & 0xFFFF
    v = blip(i); assert v[11] == 1 and v[9] == handle >> 16, (handle, v); return i
def remove(handle):
    i = find(handle); v = blip(i)
    put_blip(i, [0, 0, 0, 0, 0, 0, 0, 0, 0, v[9], 0, 0, 0, 0, 0, 0, 0])
    free = next(k for k in range(75) if not blip(k)[11] and k != i)
    return i
def contact(sprite, pos):
    i = next(k for k in range(75) if not blip(k)[11])
    cnt = blip(i)[9] + 1
    late = open(sorted(glob.glob('/tmp/w/scm/sv/5454000f_Rev0/**/Data.b', recursive=True))[0], 'rb').read()
    L = blocks(late)[11]
    t = None
    for k in range(75):
        v = list(struct.unpack_from(FMT, L, base + 48 * k))
        if v[11] and v[2] == 5 and v[16] in (12, 20, 21, 26): t = v; break
    t[4], t[5] = pos[0], pos[1]; t[6], t[7], t[8] = pos; t[9] = cnt; t[16] = sprite
    put_blip(i, t)
    return i | cnt << 16
remove(G(66))
SG(243, contact(G(421), [GF(465), GF(466), GF(467)]))       # Avery
SG(234, contact(G(420), [GF(462), GF(463), GF(464)]))       # Diaz

# outfit pickups, copied from a late-game save of the same game
late = open(sorted(glob.glob('/tmp/w/scm/sv/5454000f_Rev0/**/Data.b', recursive=True))[0], 'rb').read()
LP, P = blocks(late)[8], B[8]
for var, x, y in ((1284, 226.4, -1265.6), (1285, 97.5, -1133.6), (1286, 364.2, 1086.1), (1290, 414.3, 1042.0)):
    src_i = next(k for k in range(336) if abs(F(LP, 4 + 52 * k) - x) < .3 and abs(F(LP, 8 + 52 * k) - y) < .3 and LP[4 + 52 * k + 46])
    free = next(k for k in range(335, -1, -1) if not P[4 + 52 * k + 46])
    e = bytearray(LP[4 + 52 * src_i:4 + 52 * src_i + 52])
    cnt = struct.unpack_from('<H', P, 4 + 52 * free + 36)[0] + 1
    e[16:24] = bytes(8); e[28:32] = bytes(4); struct.pack_into('<H', e, 36, cnt); e[47] = 0; e[48] = 0
    P[4 + 52 * free:4 + 52 * free + 52] = e
    SG(var, free | cnt << 16)

# money and statistics
money = 100 + 200 + 400 + 1000 + 250 + 500 + 1000 + 1000
pl = B[18]
for o in (4, 4 + 15): struct.pack_into('<i', pl, o, struct.unpack_from('<i', pl, o)[0] + money)
st = B[19]
struct.pack_into('<f', st, 4 + 120, F(st, 4 + 120) + 9)     # progress
struct.pack_into('<I', st, 4 + 196, U(st, 4 + 196) + 8)     # missions given
st[4 + 543:4 + 551] = b'COK_1\0\0\0'

# 3. two new running scripts: Phnom Penh '86's trigger and Avery's
j10 = scr.find(b'SCR\0'); assert j10 == 0
tail = 12 + V + 12 + 400 + 160
n = U(scr, tail + 16)
recs = [bytearray(scr[tail + 20 + 0x88 * k:tail + 20 + 0x88 * (k + 1)]) for k in range(n)]
hot = next(r for r in recs if r[8:16].rstrip(b'\0') == b'hot')
new = []
for ip in (47352, 48241):
    r = bytearray(hot); r[8:16] = b'noname\0\0'; r[16:20] = P32(ip); new.append(r)
recs = [r for r in recs if r is not hot]
allr = new + recs
scr[tail + 16:tail + 20] = P32(len(allr))
scr[tail + 20:tail + 20 + 0x88 * n] = b''.join(allr)
scr[4:8] = P32(len(scr) - 8)

# 4. header, assembly, checksum, signature
b0 = B[0]
head = bytearray(b0[:j])
head[j - 4:j] = P32(len(scr))
name = 'The Chase'.encode('utf-16le'); head[0:48] = name + bytes(48 - len(name))
struct.pack_into('<8H', head, 48, 2026, 12, 5, 25, 15, 0, 0, 0)
B[0] = head + scr
out = bytearray()
for b in B[:23]: out += P32(len(b)) + b
pad = 201824 - len(out) - 4
out += P32(pad) + (bytes(B[23]) * 2)[:pad]
assert len(out) == 201824
out += P32(sum(out) & 0xFFFFFFFF)
def sign(body, xbe):
    d = open(xbe, 'rb').read()
    cert = U(d, 0x118) - U(d, 0x104)
    key = hmac.new(bytes.fromhex('5C0733AE0401F7E8BA7993FDCD2F1FE0'), d[cert + 0xC0:cert + 0xD0], hashlib.sha1).digest()[:16]
    return hmac.new(key, body, hashlib.sha1).digest()
assert sign(late[:201824], STOCK[0]) == late[201828:201848] and U(late, 201824) == sum(late[:201824]) & 0xFFFFFFFF
out += sign(bytes(out), STOCK[0])
assert len(out) == len(src) == 201848
def folder(nm):
    h = 0
    for c in nm: h = (h * 0x10000 + ord(c)) % 0xFFFFFFFFFFC5
    return '%012X' % h
title = '1. The Chase'
root = '/tmp/w/pp/out/UDATA/5454000f'
os.makedirs(root + '/' + folder(title), exist_ok=True)
open(root + '/' + folder(title) + '/Data.b', 'wb').write(out)
open(root + '/' + folder(title) + '/SaveMeta.xbx', 'wb').write(b'\xff\xfe' + ('Name=%s\r\n' % title).encode('utf-16le'))
for f in ('TitleImage.xbx', 'TitleMeta.xbx', 'SaveImage.xbx'):
    open(root + '/' + f, 'wb').write(open('/tmp/w/scm/sv/soljahrev0_Rev0/' + f, 'rb').read())

# 5. stock 1.0 reads it back
back = load(STOCK[0], 0, 0, bytes(scr), stock=True)
names = [s[:8].rstrip(b'\0').decode() for s in back['scripts']]
assert len(names) == len(allr) and 'hot' not in names
ips = [U(s, 8) for s in back['scripts']]
assert 47352 in ips and 48241 in ips
print('folder', folder(title), 'scripts', len(names), 'money', money, 'ok')
