"""Whole restart cycle: only CrystalHD.ini and Preferences.cfg survive; every boot is a fresh console image that runs the
game's own loaders, then the patched menu.  usage: import with XBE path set via Console(xbe)."""
import sys, struct, hashlib
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EAX
sys.argv = sys.argv[:1] + [sys.argv[1], 'none'] + sys.argv[2:]
sys.path.insert(0, '/tmp/w')
import test_saver as T
import menu_harness as M
from unicorn.x86_const import *
STACK, KERN = T.STACK, T.KERN
ST = M.ST = 0x5D4240
PREF = 0x5A4BDC                                   # settings block the game keeps in T:\Preferences.cfg

from unicorn import Uc, UC_HOOK_CODE
class Fast(T.SEmu):
    """same behaviour, but only the addresses that are faked or stopped at call back into Python"""
    def __init__(s, xbe, ini):
        orig, got = Uc.hook_add, []
        def grab(uc, *a, **k):
            h = orig(uc, *a, **k); got.append(h); return h
        Uc.hook_add = grab
        try: super().__init__(xbe, ini)
        finally: Uc.hook_add = orig
        for h in got: s.uc.hook_del(h)
        s.hooked = set(); s.handles = {}; s.other = {}; s.log = []
        for a in (KERN + 0x100, KERN + 0x200, KERN + 0x400, 0x5DECDB): s.watch(a)
    def _code(s, uc, addr, size, _):
        """files are told apart by name: CrystalHD.ini is s.fileb, anything else the game writes goes in s.other"""
        esp = uc.reg_read(UC_X86_REG_ESP)
        if addr == KERN + 0x100:
            oa = s.r32(esp + 4 + 8); ans = s.r32(oa + 4)
            name = bytes(uc.mem_read(s.r32(ans + 4), struct.unpack('<H', bytes(uc.mem_read(ans, 2)))[0])).decode('latin1')
            disp = s.r32(esp + 4 + 28); iosb = s.r32(esp + 4 + 12)
            s.log.append(name)
            main = name.lower().endswith('crystalhd.ini')
            exists = (s.fileb is not None) if main else name in s.other
            if not exists and disp not in (0, 2, 3, 5):
                uc.reg_write(UC_X86_REG_EAX, 0xC0000034); s._ret(0x24); return
            if not exists or disp in (0, 4, 5):           # create / overwrite
                if main: s.fileb = bytearray()
                else: s.other[name] = bytearray()
            h = 0x1000 + 4 * len(s.handles); s.handles[h] = None if main else name
            s.w32(s.r32(esp + 4), h); s.w32(iosb, 0); s.w32(iosb + 4, 1 if exists else 2)
            uc.reg_write(UC_X86_REG_EAX, 0); s._ret(0x24); return
        if addr in (0x5DECDB, KERN + 0x400):
            h = uc.reg_read(UC_X86_REG_EAX) if addr == 0x5DECDB else s.r32(esp + 4)
            name = s.handles[h]
            if name is not None:
                keep, s.fileb = s.fileb, s.other[name]
                super()._code(uc, addr, size, _)
                s.other[name], s.fileb = s.fileb, keep
                return
        super()._code(uc, addr, size, _)
    def watch(s, a):
        if a not in s.hooked:
            s.hooked.add(a); s.uc.hook_add(UC_HOOK_CODE, s._code, begin=a, end=a)
    def call(s, addr, *a, **k):
        stop = k.get('stop')
        for x in [KERN + 0x300] + ([stop] if isinstance(stop, int) else list(stop or ())) + list(s.fn) + list(s.fake): s.watch(x)
        return super().call(addr, *a, **k)

def target(e, a): return int(next(M.cs.disasm(bytes(e.uc.mem_read(a, 5)), a)).op_str, 16)

class Console:
    def __init__(s, xbe, W=1280, H=720, packs=()):
        s.xbe, s.W, s.H, s.packs = xbe, W, H, list(packs)
        s.ini = None; s.prefs = None; s.boots = 0

    # ---------------------------------------------------------------- fakes for the console around the game code
    def _fakes(s, e):
        u = e.uc
        def ret(v): u.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF)
        def arg(k): return e.r32(e.reg(UC_X86_REG_ESP) + 4 + 4 * k)
        def std(n, fn):
            def h(e):
                ret(fn())
                sp = e.reg(UC_X86_REG_ESP); ra = e.r32(sp); sp += n; e.w32(sp, ra); u.reg_write(UC_X86_REG_ESP, sp)
            return h
        # C runtime file calls used for Preferences.cfg
        f = {}
        def fopen(e):
            name = M.cstr(e, arg(0)); mode = M.cstr(e, arg(1))
            assert name.endswith('Preferences.cfg'), name
            if mode[0] == 'r' and s.prefs is None: return ret(0)
            f.update(pos=0, buf=bytearray(s.prefs) if mode[0] == 'r' else bytearray(), w=mode[0] == 'w'); ret(0x1111)
        def fread(e):
            n = e.reg(UC_X86_REG_EAX); d = bytes(f['buf'][f['pos']:f['pos'] + n])
            if len(d) == n: u.mem_write(arg(0), d); f['pos'] += n; ret(1)
            else: ret(0)
        def fwrite(e):
            f['buf'] += bytes(u.mem_read(arg(0), arg(1) * arg(2))); ret(arg(2))
        def fseek(e):
            if not arg(0): return ret(-1)
            f['pos'] = {0: 0, 1: f['pos'], 2: len(f['buf'])}[arg(2)] + arg(1); ret(0)
        def ftell(e): ret(f['pos'] if arg(0) else -1)
        def fclose(e):
            if f.get('w'): s.prefs = bytes(f['buf']); s.pref_writes += 1
            f.clear(); ret(0)
        e.fn.update({0x17D108: fopen, 0x17D321: fread, 0x17D544: fwrite, 0x17D623: fseek, 0x17D58E: ftell, 0x17D1D5: fclose,
                     0x18BC31: lambda e: ret(1)})
        sig = bytearray()
        def sbegin(): sig.clear(); return 7
        def supdate(): sig.extend(bytes(u.mem_read(arg(1), arg(2)))); return 0
        def send(): u.mem_write(arg(1), hashlib.sha1(bytes(sig)).digest()); return 0
        e.fn.update({0x1927B0: std(4, sbegin), 0x1927C4: std(12, supdate), 0x192812: std(8, send)})
        # sound / language / brightness hardware
        e.bright = []; e.found = []
        for a in (0x2D525, 0x1818BF, 0x181A91, 0x2EB6B, 0x1922E2, 0x1937FD): e.fn[a] = lambda e: ret(0)
        e.fn[0x19982D] = lambda e: ret(600)        # the millisecond clock (read when the menu opens)
        e.fn[0x183A0D] = lambda e: e.bright.append(e.reg(UC_X86_REG_ECX))
        e.fn[0x2E5AC] = std(4, lambda: 0)
        # mod pack folders on D:
        it = {'i': 0}
        def put(out):
            u.mem_write(out, struct.pack('<I', 0x10)); u.mem_write(out + 0x2C, s.packs[it['i']].encode() + b'\0'); it['i'] += 1
        def first():
            path = M.cstr(e, arg(0)); out = arg(1); e.found.append(path)
            if path.lower().rstrip('*').rstrip('\\') not in ('d:\\mods', 'd:\\modpacks'): return -1
            if it['i'] or not s.packs: return -1
            put(out); return 0x2222
        def nxt():
            if it['i'] >= len(s.packs): return 0
            put(arg(1)); return 1
        e.fn.update({0x194461: std(8, first), 0x19456E: std(8, nxt), 0x5DF3C2: lambda e: ret(0)})
        # reading the chosen pack's own files is not simulated: report that it loaded (status 0)
        e.fn.update({0x5E2D44: lambda e: ret(0), 0x5E0394: lambda e: ret(1)})
        # widgets the radar change goes through
        w = e.widget = {}
        e.fn[0x1840C9] = lambda e: w.__setitem__('v', arg(0))
        e.fn[0x1B04C0] = lambda e: ret(w.get('v', 0))
        # restart = XLaunchNewImage through 0x5E0B75
        e.restarts = []
        e.fn[0x5E0B75] = lambda e: e.restarts.append(1)

    def boot(s):
        e = Fast(s.xbe, s.ini)
        e.pref_writes0 = 0; s.pref_writes = getattr(s, 'pref_writes', 0)
        s._fakes(e)
        e.w32(0x2C090C, s.W); e.w32(0x2C0908, s.H); e.w8(0x3CFC61, 1); e.w8(0x5D401F, 2)
        e.call(0x183795, eax=PREF, max_ins=10**6)                     # game defaults
        e.w8(PREF + 0x1F, 1)                                          # 'save allowed' flag, set by the menu object's constructor
        e.w8(0x440E7A, 1); e.w32(0x440E7C, 0)                       # assumed start-up HUD on / full radar: set outside this emulation
        e.call(0x1838F9, args=(PREF,), max_ins=10**7)                 # load Preferences.cfg
        e.call(0x5E399D, max_ins=2 * 10**7)                           # load / create CrystalHD.ini
        e.call(0x5E82F5, max_ins=2 * 10**7)                           # mod pack list + saved choice
        e.call(target(e, 0x5DA8EE), ebp=STACK + 0x90000, stop=0x175208, max_ins=2 * 10**7)
        s.boots += 1; s.e = e
        s.open()
        return e

    def open(s):
        e = s.e
        e.uc.mem_write(ST, bytes(0xF8)); e.w32(ST, 1)               # the small page hands over a fresh popup in mode 1
        e.call(target(e, 0x5D5E90), args=(ST, e.r32(0x440E7C)), max_ins=10**6)
        assert e.r32(ST) == 1, e.r32(ST)

    def press(s, ev):
        e = s.e
        eip = e.call(0x5D8617, args=(ST, ev), stop=[0x5DAA0F], max_ins=2 * 10**7)
        r = e.reg(UC_X86_REG_EAX)
        if r == 5:                                                   # the frame hook applies the radar change
            e.call(0x5D5F46, eax=5, ebx=1, stop=0x5D5FB1, max_ins=10**6)
        return r

    def powercycle(s):
        s.ini = bytes(s.e.fileb) if s.e.fileb is not None else None
        return s.boot()

    def resume(s):
        """B out of everything: the stock front end writes Preferences.cfg as it closes"""
        s.e.call(0x183851, args=(PREF,), max_ins=10**7)

    def draw(s, tab, row=0):
        e = s.e
        e.w8(M.TAB, tab); e.w8(M.SEL, row); e.w8(M.FAIL_, 0); e.w8(M.PICKED, 0)
        return M.draw(e)

    def goto(s, tab, row):
        for _ in range(4):
            if s.e.r8(M.TAB) != tab: s.press(7)
        for _ in range(12):
            if s.e.r8(M.SEL) != row: s.press(1)
        assert (s.e.r8(M.TAB), s.e.r8(M.SEL)) == (tab, row), ('menu stuck', tab, row, s.e.r8(M.TAB), s.e.r8(M.SEL), [s.e.r32(ST + 4 * i) for i in range(12)])

    def state(s):
        e = s.e
        return dict(aa=e.r8(0x600F4E), shoulder=e.r8(0x600F4F), fps=e.r8(0x600F40) >> 1 & 1, camera=e.r8(0x600F40) >> 2 & 1, deadzone=e.r8(0x600F40) >> 3 & 1,
                    trails=e.r8(0x2C5258), lighting=e.r8(0x2C5258) & (e.r8(0x600F54) ^ 1), colour=e.r8(0x2C5258) & (e.r8(0x600F55) ^ 1), blur=e.r8(0x2C5258) & (e.r8(0x600F56) ^ 1),
                    raw0=e.r8(0x600F54) ^ 1, raw1=e.r8(0x600F55) ^ 1, raw2=e.r8(0x600F56) ^ 1, speed=e.r8(0x600F41), fov=e.r8(0x600F42), follow=e.r8(0x600F43),
                    render=e.r8(0x600F44), ped=e.r8(0x600F45), traffic=e.r8(0x600F46),
                    brightness=e.r32(0x5A4BE0), subtitles=e.r8(0x5A4BDC), hud=e.r8(0x440E7A), radar=e.r32(0x440E7C),
                    aimsens=e.r8(0x600FD0), aimsmooth=e.r8(0x600FD1), aimaccel=e.r8(0x600FD2),
                    cutbars=e.r8(0x5D4C7F), counter=e.r8(0x609FF4), resolution=e.r8(0x5D4017), pack=e.r32(0x5ED00C))
