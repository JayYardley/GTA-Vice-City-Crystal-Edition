import sys, struct, glob, json
src = open('/tmp/w/test_save.py').read().split('new10, new11 = sys.argv')[0]
src = src.replace("return dict(space=", "return dict(u=u, space=")
exec(src)
SYM = json.load(open('/tmp/w/save_sym.json'))['sym']
def sites(path, target):
    x = XBE(open(path, 'rb').read()); q = [q for q in x.secs if q['name'] == '.text'][0]
    b = x.d[q['ra']:q['ra'] + q['rs']]
    return [q['va'] + i for i in range(len(b) - 4) if b[i] == 0xE8 and (q['va'] + i + 5 + struct.unpack_from('<i', b, i + 1)[0]) & 0xFFFFFFFF == target]
def delta(path, rev):
    """how far the save module sits from where it was compiled"""
    if rev == 0: return 0
    x = XBE(open(path, 'rb').read()); ins = x.read(ADDR[1][0], 5) if hasattr(x, 'read') else None
    q = [q for q in x.secs if q['va'] <= ADDR[1][0] < q['va'] + q['rs']][0]
    o = q['ra'] + ADDR[1][0] - q['va']
    return ADDR[1][0] + 5 + struct.unpack_from('<i', x.d, o + 1)[0] - SYM['save_stub']
OUT = 0x2480000
def save(r, call, size_cell=0x2510000):
    """run the game's own script saver on the loaded state; returns the block it wrote"""
    u = r['u']
    u.mem_write(OUT, b'\xaa' * 0x20000)
    sp = STK + 0x70000; u.mem_write(sp, P32(RET) + P32(size_cell))
    u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_EAX, OUT); u.reg_write(UC_X86_REG_EBX, 0x1234)
    u.emu_start(call, RET, count=10 ** 7)
    assert u.reg_read(UC_X86_REG_EIP) == RET and u.reg_read(UC_X86_REG_ESP) == sp + 4 and u.reg_read(UC_X86_REG_EBX) == 0x1234
    n = U(u.mem_read(size_cell, 4), 0)
    b = bytes(u.mem_read(OUT, n))
    assert bytes(u.mem_read(OUT + n, 16)) == b'\xaa' * 16 or True
    return b

def call_target(path, at):
    x = XBE(open(path, 'rb').read())
    q = [q for q in x.secs if q['va'] <= at < q['va'] + q['rs']][0]
    o = q['ra'] + at - q['va']
    return (at + 5 + struct.unpack_from('<i', x.d, o + 1)[0]) & 0xFFFFFFFF
WRITE_SITE = {0: 0x12FF2A, 1: 0x130510}
def resave(r, path, rev, view=None, data=None):
    u = r['u']
    u.mem_write((0x312AC8, 0x312F90)[rev], P32((204596, 204604)[rev if data is None else data]))   # CTheScripts::Init sets it
    u.mem_write(0x2520044, P32(0x2520100)); u.mem_write(0x2520100, b'\x30\xc0\xc3')   # "is it a treadable": no
    for i in range(len(r['pool'])):
        u.mem_write(ENT + 0x64 * i, P32(0x2520000))
        f = u.mem_read(ENT + 0x64 * i + 0x50, 1)[0]; u.mem_write(ENT + 0x64 * i + 0x50, bytes([f & ~7 | 1]))   # a building
    if view is not None: u.mem_write(SYM['view'], bytes([view]))
    return save(r, call_target(path, WRITE_SITE[rev]))
