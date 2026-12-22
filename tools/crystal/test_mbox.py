"""Run the game's own METRICS1 line loop (patched XBE) over the real stock RwFont.met and read back the glyph boxes."""
import sys, os, struct, re, zipfile, tempfile
_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
STOCK = os.path.join(_ROOT, 'source', 'Rev0', '34903733.xbe')
_TMP = tempfile.mkdtemp()
_Z = zipfile.ZipFile(os.path.join(_ROOT, 'source', 'Rev0', 'neo.zip'))
def _font(name):
    n = next(n for n in _Z.namelist() if n.lower().endswith('fonts/' + name.lower()))
    return _Z.extract(n, _TMP)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xbelib import *
from unicorn import *
from unicorn.x86_const import *

def run(xbe, met):
    d,S = load(xbe)
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(0x10000, 0x700000)
    for name,va,vs,ro,rs,fl in S:
        mu.mem_write(va, d[ro:ro+min(rs,vs)])
    E, FONT, GLY, LINE, SCANF, EXT, IO, GETS = 0x880000, 0x900000, 0x910000, 0x920000, 0x930000, 0x940000, 0x950000, 0x960000
    mu.mem_map(0x800000, 0x200000)
    mu.mem_write(SCANF, b'\xc3'); mu.mem_write(GETS, b'\xc3')
    mu.mem_write(0x5ac3f0, struct.pack('<I', SCANF))
    mu.mem_write(0x5ab328, struct.pack('<I', 0x100))      # table large enough, no realloc
    mu.mem_write(IO+0x14, struct.pack('<I', GETS))
    W = lambda o,v: mu.mem_write(E+o, struct.pack('<I', v))
    lines = [l for l in open(met).read().split('\n')[3:] if l.strip()]
    mu.mem_write(E+0x4c, struct.pack('<f', 1/256)); mu.mem_write(E+0x50, struct.pack('<f', 1/256))
    W(0x18, 0x100); W(0x1c, EXT); W(0x60, IO); W(0x68, 0)
    out = {}
    state = {'i':0}
    def hook(mu, a, size, u):
        sp = mu.reg_read(UC_X86_REG_ESP)
        if a == SCANF:
            args = struct.unpack('<8I', mu.mem_read(sp, 32))   # ret, line, fmt, 5 pointers
            vals = [int(x) for x in lines[state['i']].split()]
            for p,v in zip(args[3:8], vals): mu.mem_write(p, struct.pack('<i', v))
            mu.reg_write(UC_X86_REG_EAX, len(vals))
    mu.hook_add(UC_HOOK_CODE, hook, begin=SCANF, end=SCANF)
    for i in range(len(lines)):
        state['i'] = i
        W(0x20, i)
        mu.reg_write(UC_X86_REG_ESP, E); mu.reg_write(UC_X86_REG_EDI, LINE); mu.reg_write(UC_X86_REG_ESI, FONT)
        mu.reg_write(UC_X86_REG_EBX, GLY); mu.reg_write(UC_X86_REG_EBP, i*32)
        mu.emu_start(0x1A6196, 0x1A64AD, count=2000)
        assert mu.reg_read(UC_X86_REG_EIP) == 0x1A64AD and mu.reg_read(UC_X86_REG_ESP) == E
        adv,_,u0,v0,u1,v1 = struct.unpack('<fI4f', mu.mem_read(GLY+i*32, 24))
        gid = int(lines[i].split()[0])
        out[gid] = (round(u0*256), round(v0*256), round(u1*256), round(v1*256), round(adv*30, 2))
    return out

if __name__ == '__main__':
    met = _font('RwFont.met')
    a = run(STOCK, met); b = run(sys.argv[1], met)
    diff = {k:(a[k], b[k]) for k in a if a[k] != b[k]}
    print(len(a), 'glyphs parsed; changed:', diff)
    assert diff == {77: ((112,60,134,90,22.0), (115,60,134,90,19.0))}
    other = run(sys.argv[1], _font('RWSFArborcrestHeavy.met'))
    assert other == run(STOCK, _font('RWSFArborcrestHeavy.met'))
    print('second font unchanged: PASS')
