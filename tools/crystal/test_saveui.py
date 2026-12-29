"""The two save lists around the game's screens: switching, signing, boot load, the 1.1 folder.  Game routines faked.
usage: test_saveui.py P100.xbe"""
import sys, struct, json
from test_legacy import *
from unicorn.x86_const import *
xbe = open(sys.argv[1], 'rb').read()
S = json.load(open('save_sym.json'))['sym']
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
ROOT, SS, PAD, STATE, TIMES = 0x2C58F8, 0x320AB0, 0x441058, 0x3C6E38, 0x3C6F60
PAGE, DATA = STACK + 0x20000, STACK + 0x30000
P32 = lambda v: struct.pack('<I', v & 0xFFFFFFFF)

class G:
    def __init__(g, data=0, boxes=None):
        e = g.e = Emu(xbe); g.log = []
        g.boxes = boxes or {'U:\\': {}, 'V:\\54540073\\': {}}           # root -> {slot: (y, m, wd, d, h, mi, s, ms)}
        g.files = {'U:\\TitleMeta.xbx': b'T' * 80, 'U:\\TitleImage.xbx': b'I' * 10240, 'U:\\SaveImage.xbx': b'S' * 4096}
        g.dirs = []; g.open = {}
        e.uc.mem_write(DATA, b'U:\\\0'); e.w32(ROOT, DATA)
        e.w32(SS + 3, (0x8620, 0x8628)[data])
        e.w32(0x28E0A4, KERN + 0x500)
        e.fn[KERN + 0x500] = g.link
        e.fn[0x131345] = g.enumerate
        for a, nm in ((0x185A3B, 'refill load'), (0x186055, 'refill save')):
            e.fn[a] = (lambda nm: lambda e: g.log.append((nm, e.reg(UC_X86_REG_ECX))))(nm)
        e.fn[0x182679] = g.first_used
        for a, nm in ((0x184ED7, 'load update'), (0x185D7C, 'save update'), (0x184FF4, 'load draw'), (0x182E93, 'save draw'),
                      (0x185B12, 'open load'), (0x186019, 'open save'), (0x569ED, 'init'), (0x113705, 'flush')):
            e.fn[a] = (lambda nm: lambda e: g.log.append((nm,)))(nm)
        e.fn[0x19276F] = lambda e: (g.log.append(('sign', g.arg(1), g.arg(2))), e.uc.reg_write(UC_X86_REG_EAX, 0x77))
        e.fn[0x113D9F] = g.text
        e.fn[0x1947FC] = lambda e: g.dirs.append(g.cstr(g.arg(1)))
        e.fn[0x199F73] = g.fopen                                        # fopen; 0x13164C (by save name) runs for real
        e.fn[0x1932CB] = g.create_save
        e.fn[0x130EBA] = lambda e: (g.log.append(('check', g.arg(1), g.arg(2), g.arg(3))), e.uc.reg_write(UC_X86_REG_EAX, 1))
        e.fn[0x8A41D] = g.fread
        e.fn[0x8A435] = g.fwrite
        e.fn[0x17D1D5] = lambda e: g.open.pop(g.arg(1))
        e.fn[0x1311C1] = g.write_slot
        e.w32(0x2C090C, 640); e.w32(0x2C0908, 480); e.uc.mem_write(0x5D4438, struct.pack('<f', 1.0))
    def arg(g, n): return g.e.r32(g.e.reg(UC_X86_REG_ESP) + 4 * n)
    def cstr(g, a): return bytes(g.e.uc.mem_read(a, 64)).split(b'\0')[0].decode()
    def root(g): return g.cstr(g.e.r32(ROOT))
    def link(g, e):
        def astr(a):
            n, m, p = struct.unpack('<HHI', bytes(e.uc.mem_read(a, 8))); return bytes(e.uc.mem_read(p, n)).decode(), m
        g.log.append(('link', astr(g.arg(1)), astr(g.arg(2))))
        esp = e.reg(UC_X86_REG_ESP); e.w32(esp + 8, e.r32(esp)); e.uc.reg_write(UC_X86_REG_ESP, esp + 8)
    def enumerate(g, e):
        g.log.append(('enumerate', g.root()))
        box = g.boxes[g.root()]
        for i in range(8):
            e.w32(STATE + 4 * i, 0 if i in box else 1)
            e.uc.mem_write(TIMES + 16 * i, struct.pack('<8H', *box.get(i, (0,) * 8)))
    def first_used(g, e):
        e.uc.reg_write(UC_X86_REG_EAX, next((i for i in range(8) if e.r32(STATE + 4 * i) == 0), 8))
        g.log.append(('first', e.reg(UC_X86_REG_ECX), g.root()))
    def text(g, e):
        a = e.reg(UC_X86_REG_EAX); out = ''
        while True:
            c, = struct.unpack('<H', bytes(e.uc.mem_read(a, 2)))
            if not c: break
            out += chr(c); a += 2
        g.log.append(('text', out))
    def wstr(g, a):
        out = ''
        while True:
            c, = struct.unpack('<H', bytes(g.e.uc.mem_read(a, 2)))
            if not c: return out
            out += chr(c); a += 2
    def create_save(g, e):
        root, name, how, out = g.cstr(g.arg(1)), g.wstr(g.arg(2)), g.arg(3), g.arg(5)
        g.log.append(('open save', root, name, how))
        e.uc.mem_write(out, (root + name.replace(' ', '') + '\\').encode() + b'\0')
        e.uc.reg_write(UC_X86_REG_EAX, 0)
        esp = e.reg(UC_X86_REG_ESP); e.w32(esp + 24, e.r32(esp)); e.uc.reg_write(UC_X86_REG_ESP, esp + 24)
    def fopen(g, e):
        path, mode = g.cstr(g.arg(1)), g.cstr(g.arg(2))
        h = 0
        if mode == 'wb' or path in g.files:
            h = 100 + len(g.open)
            if mode == 'wb': g.files[path] = b''
            g.open[h] = [path, 0]
        e.uc.reg_write(UC_X86_REG_EAX, h)
    def fread(g, e):
        h, buf, n = g.arg(1), g.arg(2), g.arg(3); path, at = g.open[h]
        b = g.files[path][at:at + n]; g.open[h][1] += len(b)
        if b: e.uc.mem_write(buf, b)
        e.uc.reg_write(UC_X86_REG_EAX, len(b))
    def fwrite(g, e):
        h, buf, n = g.arg(1), g.arg(2), g.arg(3); g.files[g.open[h][0]] += bytes(e.uc.mem_read(buf, n))
    def write_slot(g, e):
        g.log.append(('write slot', g.arg(1), g.arg(2), g.root()))
        esp = e.reg(UC_X86_REG_ESP); e.w32(esp + 8, e.r32(esp)); e.uc.reg_write(UC_X86_REG_ESP, esp + 8)

    def run(g, name, **kw):
        g.log.clear()
        regs = dict(ebx=0x1111, esi=0x2222, edi=0x3333)
        regs.update(kw)
        eip = g.e.call(S[name], max_ins=3000000, **regs)
        assert eip == KERN + 0x300 and g.e.reg(UC_X86_REG_ESP) == STACK + 0x80000, (hex(eip), hex(g.e.reg(UC_X86_REG_ESP)))
        assert (g.e.reg(UC_X86_REG_EBX), g.e.reg(UC_X86_REG_ESI), g.e.reg(UC_X86_REG_EDI)) == (regs['ebx'], regs['esi'], regs['edi'])
        return [l[0] for l in g.log]
    def view(g): return g.e.r8(S['view'])
    def page(g, number=8, active=1, pending=-1, confirm=0):
        e = g.e; e.w8(PAGE + 0x4C, active); e.w32(PAGE + 0x6B0, number); e.w32(PAGE + 0x6B8, pending); e.w8(PAGE + 0x210, confirm)
    def white(g, down): g.e.uc.mem_write(PAD + 0x18 + 10, struct.pack('<h', 255 if down else 0))

# ---- signing
g = G()
for view, title in ((0, 0x5454000F), (1, 0x54540073)):
    g.e.w8(S['view'], view)
    g.run('sign_stub', args=(3,))
    check('list %d is signed for %08X' % (view, title), g.log == [('sign', 3, title)] and g.e.reg(UC_X86_REG_EAX) == 0x77, g.log)

# ---- White on the Load Game page
def keys(stub, refill, **closed):
    g = G()
    g.page(); g.white(False); got = g.run(stub, ecx=PAGE)
    check('%s: nothing without White, the screen still updates' % stub, got == [closed['orig']] and g.view() == 0, got)
    g.white(True); got = g.run(stub, ecx=PAGE)
    check('%s: White shows the 1.1 list' % stub, g.view() == 1 and g.root() == 'V:\\54540073\\'
          and got == ['link', 'enumerate', refill, closed['orig']] and g.log[2] == (refill, PAGE), g.log)
    check('%s: the folder is linked to the save partition' % stub,
          g.log[0] == ('link', ('\\??\\V:', 7), ('\\Device\\Harddisk0\\Partition1\\UDATA', 35)), g.log[0])
    got = g.run(stub, ecx=PAGE)
    check('%s: holding White does nothing more' % stub, g.view() == 1 and got == [closed['orig']], got)
    g.white(False); g.run(stub, ecx=PAGE); g.white(True); got = g.run(stub, ecx=PAGE)
    check('%s: again goes back to 1.0, without linking twice' % stub, g.view() == 0 and g.root() == 'U:\\'
          and got == ['enumerate', refill, closed['orig']], got)
    for why, state in closed['states']:
        g.white(False); g.run(stub, ecx=PAGE); g.page(**state[0]); [g.e.w8(a, v) for a, v in state[1]]
        g.white(True); got = g.run(stub, ecx=PAGE)
        check('%s: ignored %s' % (stub, why), g.view() == 0 and got == [closed['orig']], got)
        g.page(); [g.e.w8(a, 0) for a, v in state[1]]
dialogs = [('with a dialog up (%x)' % a, ({}, ((a, 1),))) for a in (0x52ABBC, 0x52AC4C, 0x52AC78, 0x2CA484)]
keys('loadkeys_stub', 'refill load', orig='load update', states=dialogs + [
    ('on another page', ({'number': 0}, ())), ('once a slot is picked', ({'pending': 2}, ())), ('when the menu is closed', ({'active': 0}, ()))])
keys('savekeys_stub', 'refill save', orig='save update', states=dialogs + [
    ('while confirming', ({'confirm': 1}, ())), ('when the screen is closed', ({'active': 0}, ()))])

# ---- the screens start on the list the game came from
for data, came in ((0, 0), (1, 1)):
    g = G(data); g.run('newgame_stub'); 
    check('new game on 1.%d data belongs to the 1.%d list' % (data, data), g.log == [('init',)] and g.e.r8(S['game_list']) == came)
    g.e.w8(S['view'], 1 - came); got = g.run('loadopen_stub', ecx=PAGE)
    check('1.%d: Load Game opens on that list' % data, g.view() == came and got[-2:] == ['enumerate', 'open load'], got)
    g.page(number=8); g.e.w8(S['view'], 1 - came); got = g.run('loadopen_stub', ecx=PAGE)
    check('1.%d: the menu sending it again at slot 1 keeps the list on screen' % data,
          g.view() == 1 - came and got[-2:] == ['enumerate', 'open load'], (g.view(), got))
    g.e.w8(S['view'], 1 - came); got = g.run('saveopen_stub', eax=PAGE)
    check('1.%d: the save screen opens on that list' % data, g.view() == came and got[-1] == 'open save'
          and g.root() == ('U:\\', 'V:\\54540073\\')[came], got)

# ---- the label
g = G()
for view, text in ((0, '1.0 SAVES    White: show 1.1'), (1, '1.1 SAVES    White: show 1.0')):
    g.e.w8(S['view'], view); g.page()
    g.e.uc.mem_write(0x5185E8, bytes(range(1, 89)))
    got = g.run('loaddraw_stub', ecx=PAGE)
    check('load page names the list (%d), after the page is drawn' % view, got == ['load draw', 'text', 'flush'] and g.log[1][1] == text, g.log)
    check('and leaves the text settings as they were', bytes(g.e.uc.mem_read(0x5185E8, 88)) == bytes(range(1, 89)))
    got = g.run('savedraw_stub', ecx=PAGE)
    check('save screen names it too (%d)' % view, got == ['save draw', 'text', 'flush'] and g.log[1][1] == text, g.log)
g.page(number=0); got = g.run('loaddraw_stub', ecx=PAGE)
check('no label on other menu pages', got == ['load draw'], got)
g.page(); g.e.w8(0x52ABBC, 1); got = g.run('savedraw_stub', ecx=PAGE)
check('no label over a dialog', got == ['save draw'], got)

# ---- start-up: the newest save of both lists
t = lambda d, s=0, ms=0: (2026, 12, 0, d, 10, 0, s, ms)
for name, a, b, data, list_, slot in (
        ('the 1.1 save is newer', {0: t(1)}, {3: t(2)}, 0, 1, 3),
        ('the 1.0 save is newer', {0: t(1), 7: t(9)}, {3: t(2)}, 0, 0, 0),
        ('newer by milliseconds', {1: t(5, 1, 10)}, {2: t(5, 1, 11)}, 0, 1, 2),
        ('only 1.1 saves', {}, {5: t(1)}, 0, 1, 5),
        ('only 1.0 saves', {6: t(1)}, {}, 1, 0, 6),
        ('no saves at all, 1.0 data', {}, {}, 0, 0, 8),
        ('no saves at all, 1.1 data', {}, {}, 1, 1, 8)):
    g = G(data, {'U:\\': a, 'V:\\54540073\\': b})
    g.run('boot_stub', ecx=PAGE)
    check('boot, %s: loads from the %s list' % (name, ('1.0', '1.1')[list_]), g.view() == list_
          and g.e.reg(UC_X86_REG_EAX) == slot and g.log[-1] == ('first', PAGE, ('U:\\', 'V:\\54540073\\')[list_])
          and g.e.reg(UC_X86_REG_ECX) == PAGE, (g.view(), g.e.reg(UC_X86_REG_EAX), g.log[-3:]))

# ---- saving into a new 1.1 folder
g = G()
def save_slot(g):
    g.log.clear()
    sp = STACK + 0x80000
    eip = g.e.call(S['savedir_stub'], args=(4, 5), max_ins=3000000)
    assert eip == KERN + 0x300 and g.e.reg(UC_X86_REG_ESP) == sp
g.e.w8(S['view'], 0); save_slot(g)
check('a 1.0 save makes no folders and writes as before', not g.dirs and g.log == [('write slot', 4, 5, 'U:\\')], g.log)
g.run('saveopen_stub', eax=PAGE); g.e.w8(S['view'], 0); g.white(True); g.page(); g.run('savekeys_stub', ecx=PAGE)
save_slot(g)
check('a 1.1 save makes the 1.1 folder', g.dirs == ['V:\\54540073'] and g.log[-1] == ('write slot', 4, 5, 'V:\\54540073\\'), (g.dirs, g.log))
check('with the title name and pictures copied into it', all(
    g.files.get('V:\\54540073\\' + n) == g.files['U:\\' + n] for n in ('TitleMeta.xbx', 'TitleImage.xbx', 'SaveImage.xbx')) and not g.open)
g.files['V:\\54540073\\TitleMeta.xbx'] = b'the stock 1.1 one'; save_slot(g)
check('files already there are left alone', g.files['V:\\54540073\\TitleMeta.xbx'] == b'the stock 1.1 one' and not g.open)
# ---- each row: the version from the save's own file, the title ID from the list
NAME = DATA + 0x400
g = G(); e = g.e
e.uc.mem_write(NAME, 'In The Beginning'.encode('utf-16le') + b'\0\0')
dates = 0x3C6030
def row(view, slot, size, tag=b'SCR\0'):
    head = bytearray(0x300); head[0x1F8:0x1FC] = tag; head[0x200:0x204] = P32(size)
    root = ('U:\\', 'V:\\54540073\\')[view]
    e.w8(S['view'], view); e.w32(ROOT, DATA if view == 0 else S['ROOT11'])
    g.files = {root + 'InTheBeginning\\Data.b': bytes(head)}
    g.log.clear()
    sp = STACK + 0x80000
    eip = e.call(S['slotcheck_stub'], args=(slot, 0, NAME), max_ins=3000000)
    assert eip == KERN + 0x300 and e.reg(UC_X86_REG_ESP) == sp - 12 and e.reg(UC_X86_REG_EAX) == 1, (hex(eip), hex(e.reg(UC_X86_REG_ESP)))
    assert g.log[0] == ('check', slot, 0, NAME) and g.log[1] == ('open save', root, 'In The Beginning', 3) and not g.open, g.log
    at = dates + 0x8C * slot
    e.uc.mem_write(DATA + 0x500, '%02d %ls'.encode('utf-16le') + b'\0\0')
    e.uc.mem_write(DATA + 0x600, 'December'.encode('utf-16le') + b'\0\0')
    eip = e.call(S['date_stub'], args=(at, DATA + 0x500, 25, DATA + 0x600), max_ins=3000000)
    assert eip == KERN + 0x300 and e.reg(UC_X86_REG_ESP) == sp - 16, (hex(eip), hex(e.reg(UC_X86_REG_ESP)))
    return g.wstr(at)
for view, size, want in ((0, 0x8620, '25 December  v1.0 5454000F'), (1, 0x8628, '25 December  v1.1 54540073'),
                         (0, 0x8628, '25 December  v1.1 5454000F'), (1, 0x9000, '25 December  v? 54540073')):
    for slot in (0, 7):
        got = row(view, slot, size)
        check('row %d, list %d, globals %X: "%s"' % (slot, view, size, want), got == want, got)
got = row(0, 2, 0x8620, b'\0\0\0\0')
check('a file without a script block is marked unknown', got == '25 December  v? 5454000F', got)
# a mod pack: Mod Hub has pointed the root at the pack's folder; there is only that list
MOD = 'U:\\CrystalMods\\Pack\\Assets\\'
for stub, page in (('loadkeys_stub', 8), ('savekeys_stub', 8), ('boot_stub', 8)):
    for data in (0, 1):
        g = G(data, {MOD: {2: (2026, 1, 1, 1, 1, 1, 1, 1)}, 'V:\\54540073\\': {0: (2027, 1, 1, 1, 1, 1, 1, 1)}, 'U:\\': {}})
        g.e.uc.mem_write(DATA, MOD.encode() + b'\0')
        g.page(); g.white(False); g.run(stub, ecx=PAGE); seen = list(g.log)
        if stub != 'boot_stub':
            g.white(True); g.run(stub, ecx=PAGE); seen += g.log
        check('pack, %s, data %d: stays in the pack folder' % (stub, data), g.root() == MOD and g.view() == 0
              and not any(e[0] == 'link' or e[:2] == ('enumerate', 'V:\\54540073\\') for e in seen), (g.root(), g.view(), seen))
print('ALL PASS', n_ok)
