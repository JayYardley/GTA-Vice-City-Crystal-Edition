# Runs the real loader code (boot scan + file lookup) against a fake disc built from pack file lists.
import sys, re, glob, struct as st
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xbelib import load
from unicorn import *
from unicorn.x86_const import *
XBE = sys.argv[1]
ATT = os.path.join(sys.argv[2], '')   # folder holding the bundler's pack lists and CrystalFiles.txt
d, S = load(XBE)
ok = [0]
def check(n, c, extra=''):
    print(('PASS  ' if c else 'FAIL  ') + n + ('  ' + extra if extra else ''))
    if not c: sys.exit(1)
    ok[0] += 1
STOCK = [l.strip() for l in open(ATT + 'CrystalFiles.txt', encoding='latin1') if l.strip()]
def pack_files(path):
    files, mode = {}, False
    for l in open(path, encoding='latin1'):
        if re.match(r'(CHANGED|NEW) \(', l): mode = True; continue
        if re.match(r'(IN STOCK|SKIPPED|Not in)', l): mode = False; continue
        m = re.match(r'  \\(.+?)\s+(\d+) bytes', l)
        if mode and m: files[m.group(1)] = int(m.group(2))
    return files

class FS:
    def __init__(self):
        self.files, self.dirs = {}, {'d:\\': set()}
    def add(self, p, size=2048):
        parts = p.split('\\')
        for i in range(1, len(parts)):
            par = ('\\'.join(parts[:i]) + ('\\' if i == 1 else '')).lower()
            self.dirs.setdefault(par, set())
            full = '\\'.join(parts[:i + 1])
            self.dirs[par].add((parts[i], i < len(parts) - 1))
        self.files[p.lower()] = size
    def key(self, p):
        p = p.lower()
        return p.rstrip('\\') if len(p) > 3 else p

STUB = 0x800000
class Emu:
    def __init__(self, fs):
        self.fs = fs; self.handles = {}; self.next = 0x100; self.finds = {}; self.opens = 0
        u = self.uc = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0x10000, 0x6F0000)
        for n, va, vs, ro, rs, fl in S:
            u.mem_write(va, d[ro:ro + rs])
        u.mem_map(STUB, 0x10000); u.mem_map(0x900000, 0x100000)
        u.mem_write(0x28df6c, st.pack('<I', STUB + 0x10))      # NtClose
        u.mem_write(0x28df68, st.pack('<I', STUB + 0x20))      # NtCreateFile (manifest writes): refuse
        u.mem_write(0x28df60, st.pack('<I', STUB + 0x30))
        u.mem_write(0x28df70, st.pack('<I', STUB + 0x30))
        for a in (0x5de9f6, 0x5dea6c, 0x5e0394, 0x194461, 0x19456e, STUB + 0x10, STUB + 0x20, STUB + 0x30):
            u.hook_add(UC_HOOK_CODE, self.hook, None, a, a)
    def r(self, reg): return self.uc.reg_read(reg)
    def u32(self, a): return st.unpack('<I', self.uc.mem_read(a, 4))[0]
    def w32(self, a, v): self.uc.mem_write(a, st.pack('<I', v & 0xffffffff))
    def cstr(self, a): return bytes(self.uc.mem_read(a, 300)).split(b'\0')[0].decode('latin1')
    def ret(self, val, args=0):
        sp = self.r(UC_X86_REG_ESP)
        ra = self.u32(sp)
        self.uc.reg_write(UC_X86_REG_EAX, val & 0xffffffff)
        self.uc.reg_write(UC_X86_REG_ESP, sp + 4 + 4 * args)
        self.uc.reg_write(UC_X86_REG_EIP, ra)
    def finddata(self, a, name, isdir, size):
        b = bytearray(0x140)
        st.pack_into('<I', b, 0, 0x10 if isdir else 0x80); st.pack_into('<I', b, 0x20, size)
        n = name.encode('latin1'); b[0x2c:0x2c + len(n)] = n
        self.uc.mem_write(a, bytes(b))
    def hook(self, uc, addr, size, _):
        sp = self.r(UC_X86_REG_ESP)
        arg = lambda i: self.u32(sp + 4 + 4 * i)
        if addr == 0x5de9f6:
            p = self.cstr(self.r(UC_X86_REG_EAX)).lower(); self.opens += 1
            if p in self.fs.files:
                h = self.next = self.next + 4; self.handles[h] = p
                self.w32(self.r(UC_X86_REG_EDX), h); return self.ret(1)
            return self.ret(0)
        if addr == 0x5dea6c: return self.ret(0)
        if addr == 0x5e0394: return self.ret(1)
        if addr == STUB + 0x10: return self.ret(0, 1)
        if addr == STUB + 0x20: return self.ret(0xC0000001, 9)
        if addr == STUB + 0x30: return self.ret(0xC0000001, 8)
        if addr == 0x194461:
            p = self.cstr(arg(0))
            if p.endswith('\\*'):
                base = p[:-2].lower(); base += '\\' if len(base) == 2 else ''
                if base not in self.fs.dirs: return self.ret(-1, 2)
                ents = [(n, isd, self.fs.files.get((base.rstrip('\\') + '\\' + n).lower(), 0)) for n, isd in sorted(self.fs.dirs[base])]
            else:
                key = p.lower(); par, _, leaf = key.rpartition('\\'); par += '\\' if len(par) == 2 else ''
                ents = [(n, isd, self.fs.files.get(key, 0)) for n, isd in self.fs.dirs.get(par, ()) if n.lower() == leaf]
            if not ents: return self.ret(-1, 2)
            h = self.next = self.next + 4; self.finds[h] = ents[1:]
            self.finddata(arg(1), *ents[0]); return self.ret(h, 2)
        if addr == 0x19456e:
            rest = self.finds[arg(0)]
            if not rest: return self.ret(0, 2)
            self.finddata(arg(1), *rest.pop(0)); return self.ret(1, 2)
    def call(self, fn, eax=0, edx=0, ecx=0, ebx=0, stack=(), ebp=0x9F0000, stop=None):
        u = self.uc; sp = 0x9E0000
        for v in reversed((STUB,) + tuple(stack)): sp -= 4; self.w32(sp, v)
        for reg, v in ((UC_X86_REG_ESP, sp), (UC_X86_REG_EAX, eax), (UC_X86_REG_EDX, edx), (UC_X86_REG_ECX, ecx), (UC_X86_REG_EBX, ebx), (UC_X86_REG_EBP, ebp)):
            u.reg_write(reg, v)
        u.emu_start(fn, stop or STUB, count=200_000_000)
        assert u.reg_read(UC_X86_REG_EIP) == (stop or STUB), hex(u.reg_read(UC_X86_REG_EIP))
        return u.reg_read(UC_X86_REG_EAX)

    def boot(self, pack):
        self.uc.mem_write(0x5ed0cd, pack.encode() + b'\0'); self.w32(0x5ed004, 1); self.uc.mem_write(0x901000, pack.encode() + b'\0')
        rc = self.call(0x5e2d44, eax=0x901000, edx=1, ecx=0)
        if rc == 0:
            ebp = 0x9F0000; self.w32(ebp - 0x54, 0)
            self.call(0x5e83ef, ebx=1, ebp=ebp, stop=0x5e84a8)
        return rc
    def open_(self, path, site):
        self.uc.mem_write(0x902000, path.encode('latin1') + b'\0' * 8)
        r = self.call(site, stack=(0x902000,))
        return self.cstr(0x902000) if r else None

def resolver_of(xbe_bytes_at):
    n, va, vs, ro, rs, fl = [s for s in S if s[0] == '.crcode'][0]
    o = ro + (xbe_bytes_at - va)
    return (xbe_bytes_at + 5 + st.unpack('<i', d[o + 1:o + 5])[0]) & 0xffffffff
RES = resolver_of(0x5E82A8)

def run(name, listfile):
    files = pack_files(ATT + listfile)
    fs = FS()
    for p in STOCK: fs.add('D:\\' + p, 4096)
    for p, sz in files.items():
        if p.lower().endswith('gta3.dir'): sz = 0
        fs.add('D:\\modpacks\\%s\\%s' % (name, p), sz)
    # archive pairs are only size-checked here; leave them out of the boot scan's pair test
    e = Emu(fs)
    e.uc.hook_add(UC_HOOK_CODE, lambda uc, a, s, _: uc.reg_write(UC_X86_REG_EIP, 0x5e34c7), None, 0x5e32e7, 0x5e32e7)
    rc = e.boot(name)
    mapped, active = e.u32(0x5f4014), e.u32(0x5ed000)
    print('%s: %d files, boot code %d, %d in table, %d active' % (name, len(files), rc, mapped, active))
    return e, files, fs, rc, active

stock_low = {p.lower() for p in STOCK}
for name, lst in (('Liberty_City', 'Liberty_City-pack-files.txt'), ('Biohazard', 'Biohazard-pack-files.txt'),
                  ('Myriad_Island', 'Myriad_Island-pack-files.txt'), ('Anniversary', '10th_Anniversary_V2-pack-files.txt')):
    e, files, fs, rc, active = run(name, lst)
    check(name + ': pack accepted and active', rc == 0 and active > 0)
    root = 'D:\\modpacks\\%s\\' % name
    low_ = {p.lower() for p in files}
    stale = [p for p in files if re.search(r'compressed_[^\\]*\.anm$', p, re.I) and re.sub('compressed_', '', p, flags=re.I).lower() not in low_]
    check(name + ': pack menu caches without a source are not served (%d)' % len(stale), not any(e.open_('D:\\' + p, RES) for p in stale))
    miss = [p for p in files if p not in stale and len(p) <= 89 and (e.open_('D:\\' + p, RES) or '').lower() != (root + p).lower()]
    check(name + ': every pack file is served from the pack (%d)' % len(files), not miss, str(miss[:5]))
    low = {p.lower() for p in files}
    wrong = []
    for p in STOCK:
        if p.lower() in low or p.lower().startswith(('mods\\', 'modpacks\\')): continue
        r = e.open_('D:\\' + p, RES)
        if r: wrong.append((p, r))
    check(name + ': no stock file replaced by a differently-placed pack file', not wrong, str(wrong[:4]))
    if 'data\\main.scm' in low:
        check(name + ': the pack script is used', e.open_('D:\\data\\main.scm', RES) == root + 'data\\main.scm')
    check(name + ': doubled slashes and .\\ still match', (e.open_('D:\\\\neo\\UserInterface\\\\models\\.\\R3_Menu_602.dds', RES) or '').lower() == (root + 'neo\\userinterface\\models\\r3_menu_602.dds').lower() if 'neo\\userinterface\\models\\r3_menu_602.dds' in low else True)
    check(name + ': unknown file is left alone', e.open_('D:\\data\\nothing.dat', RES) is None)
    check(name + ': saves drive untouched', e.open_('U:\\save.b', RES) is None)

# a pack that ships its own menu and the matching cache keeps both
fs = FS()
for p in STOCK: fs.add('D:\\' + p, 4096)
M = 'neo\\UserInterface\\models\\'
for p in ('R3_Menu.anm', 'compressed_R3_Menu.anm'): fs.add('D:\\modpacks\\Own\\' + M + p)
fs.add('D:\\modpacks\\Own\\data\\default.ide')
e = Emu(fs); e.boot('Own')
for p in ('R3_Menu.anm', 'compressed_R3_Menu.anm', 'compressed_r3_menu.anm'):
    check('own menu pack: %s served' % p, (e.open_('D:\\' + M + p, RES) or '').lower() == ('D:\\modpacks\\Own\\' + M + p).lower())

# a flat pack (files dropped in one folder) must still be matched by file name
fs = FS()
for p in STOCK: fs.add('D:\\' + p, 4096)
fs.add('D:\\modpacks\\Flat\\hud.txd'); fs.add('D:\\modpacks\\Flat\\MyMod\\particle.txd')
e = Emu(fs); rc = e.boot('Flat')
check('flat pack: accepted', rc == 0)
check('flat pack: loose hud.txd matched by name', e.open_('D:\\models\\hud.txd', RES) == 'D:\\modpacks\\Flat\\hud.txd')
check('wrapper folder: particle.txd matched by name', e.open_('D:\\models\\particle.txd', RES) == 'D:\\modpacks\\Flat\\MyMod\\particle.txd')
e2 = Emu(fs)
check('no pack active: nothing redirected', e2.open_('D:\\models\\hud.txd', RES) is None)
print('ALL PASS', ok[0])
