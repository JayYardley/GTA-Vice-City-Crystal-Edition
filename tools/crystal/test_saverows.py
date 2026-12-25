"""The game's own save listing, on each version with its own addresses, with the row details added.
Only the XDK's file calls are faked.  usage: test_saverows.py P101.xbe port/P101-rev1.xbe"""
import sys, struct, json, glob
from test_legacy import *
from unicorn.x86_const import *
S = json.load(open('save_sym.json'))['sym']
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
P32 = lambda v: struct.pack('<I', v & 0xFFFFFFFF)
A = {0: dict(slot=0x130E7B, enum=0x131345, chk=0x130EBA, first=0x1935FE, nxt=0x193708, close=0x19374F, create=0x1932CB, fopen=0x199F73,
             fread=0x8A41D, fclose=0x17D1D5, text=0x132FD4, datefmt=0x1937A5, root=0x2C58F8, U=0x2B04C4,
             dates=0x3C6030, names=0x3C6638, state=0x3C6E38, mount=None),
     1: dict(slot=0x131465, enum=0x131936, chk=0x1314A4, first=0x193F74, nxt=0x19407E, close=0x1940C5, create=0x193C41, fopen=0x19A943,
             fread=0x8A437, fclose=0x17DA46, text=0x133666, datefmt=0x19477F, root=0x2C5EB8, U=0x2B09F8,
             dates=0x3C6B38, names=0x3C7140, state=0x3C7940, mount=(0x19455F, 0x194722))}
HEAD10 = open(sorted(glob.glob('/tmp/w/scm/sv/**/Data.b', recursive=True))[0], 'rb').read()[:0x300]
HEAD11 = open('/tmp/w/scm/genuine11.b', 'rb').read()[:0x300]
DATA = STACK + 0x30000

def run(path, ver, view, saves):
    a = A[ver]; e = Emu(open(path, 'rb').read()); log = []; files = {}; opened = {}
    root = ('U:\\', 'V:\\54540073\\')[view]
    def arg(n): return e.r32(e.reg(UC_X86_REG_ESP) + 4 * n)
    def cstr(p): return bytes(e.uc.mem_read(p, 128)).split(b'\0')[0].decode()
    def wstr(p): return bytes(e.uc.mem_read(p, 256)).decode('utf-16le', 'replace').split('\0')[0]
    def ret(v, pop=0):                      # fakes return through Emu's own _ret; move the return address up first
        e.uc.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF)
        if pop:
            esp = e.reg(UC_X86_REG_ESP); e.w32(esp + pop, e.r32(esp)); e.uc.reg_write(UC_X86_REG_ESP, esp + pop)
    todo = list(saves)
    def give(buf):                          # XGAME_FIND_DATA: the save's name is at +0x244
        name, data = todo.pop(0)
        e.uc.mem_write(buf + 0x244, name.encode('utf-16le') + b'\0\0')
        files[root + name.replace(' ', '') + '\\Data.b'] = data
    def first(e_):
        log.append(('list', cstr(arg(1))))
        if arg(1) and cstr(arg(1)) == root and todo: give(arg(2)); ret(7, 8)
        else: ret(-1, 8)
    def nxt(e_):
        if todo: give(arg(2)); ret(1, 8)
        else: ret(0, 8)
    def create(e_):
        rt, name, out = cstr(arg(1)), wstr(arg(2)), arg(5)
        path = rt + name.replace(' ', '') + '\\'
        if path + 'Data.b' not in files: ret(2, 24); return
        log.append(('folder', name, arg(3))); e.uc.mem_write(out, path.encode() + b'\0'); ret(0, 24)
    def fopen(e_):
        p, mode = cstr(arg(1)), cstr(arg(2))
        if p not in files: ret(0); return
        h = 100 + len(opened); opened[h] = [p, 0]; ret(h)
    def open_by_name(e_): raise AssertionError('not faked')
    def fread(e_):
        h, buf, n = arg(1), arg(2), arg(3); p, at = opened[h]
        b = files[p][at:at + n]; opened[h][1] += len(b); e.uc.mem_write(buf, b); ret(len(b))
    # the game's check of a slot: (slot, 0, name) on 1.0, (slot, 0, name, root) on 1.1
    def chk(e_):
        log.append(('check', arg(1), arg(2), wstr(arg(3))) + ((cstr(arg(4)),) if ver else ())); ret(1)
    e.fn[a['first']] = first; e.fn[a['nxt']] = nxt; e.fn[a['close']] = lambda e_: ret(1, 4)
    e.fn[a['create']] = create; e.fn[a['fopen']] = fopen; e.fn[a['fread']] = fread
    e.fn[a['fclose']] = lambda e_: (opened.pop(arg(1)), ret(0))
    e.fn[a['chk']] = chk
    e.fn[a['slot']] = lambda e_: ret(int(wstr(arg(1)).split('.')[0]) - 1)     # "3. Name" -> slot 2 (CRT sscanf)
    e.uc.mem_write(DATA, 'December'.encode('utf-16le') + b'\0\0')
    e.fn[a['text']] = lambda e_: ret(DATA, 4)
    e.fn[a['datefmt']] = lambda e_: ret(0)
    if a['mount']:
        e.fn[a['mount'][0]] = lambda e_: ret(2, 12)
        e.fn[a['mount'][1]] = lambda e_: ret(0, 4)
    e.w8(S['view'], view)
    e.w32(a['root'], S['ROOT11'] if view else a['U'])
    # the slot files are opened by name by the listing itself: that routine runs for real, down to fopen
    real_first = list(todo)
    for name, data in real_first: files[root + name.replace(' ', '') + '\\Data.b'] = data
    sp = STACK + 0x80000
    try: eip = e.call(a['enum'], max_ins=8000000)
    except Exception:
        print('AT', ver, hex(e.reg(UC_X86_REG_EIP)), hex(e.reg(UC_X86_REG_EAX)), hex(e.reg(UC_X86_REG_ECX)), [hex(e.r32(e.reg(UC_X86_REG_ESP)+4*i)) for i in range(8)], log); raise
    assert eip == KERN + 0x300 and e.reg(UC_X86_REG_ESP) == sp, (hex(eip), hex(e.reg(UC_X86_REG_ESP)))
    state = [e.r32(a['state'] + 4 * i) for i in range(8)]
    rows = [wstr(a['dates'] + 0x8C * i) for i in range(8)]
    names = [wstr(a['names'] + 0x100 * i) for i in range(8)]
    return state, names, rows, log, opened

for ver, path in ((0, sys.argv[1]), (1, sys.argv[2])):
    for view, title in ((0, '5454000F'), (1, '54540073')):
        saves = [('1. In The Beginning...', HEAD10), ('3. Phnom Penh \'86', HEAD11), ('8. A third one', HEAD10[:0x100] + bytes(0x200))]
        state, names, rows, log, opened = run(path, ver, view, saves)
        tag = '1.%d build, %s list' % (ver, ('1.0', '1.1')[view])
        check(tag + ': the game lists the three saves in their slots', state == [0, 1, 0, 1, 1, 1, 1, 0]
              and names[0].startswith('1.') and names[2].startswith('3.'), (state, names, log))
        for slot, version in ((0, 'v1.0'), (2, 'v1.1'), (7, 'v?')):
            check('%s: slot %d reads "... %s %s"' % (tag, slot + 1, version, title),
                  rows[slot].endswith('  %s %s' % (version, title)) and 'December' in rows[slot], rows[slot])
        print('   ', rows[0])
        checks = [l for l in log if l[0] == 'check']
        root = ('U:\\', 'V:\\54540073\\')[view]
        check(tag + ': the game\'s own check still gets its arguments', len(checks) == 3 and all(
            c[1] == slot and c[2] == 0 and c[3].startswith('%d.' % (slot + 1)) and (not ver or c[4] == root)
            for c, slot in zip(checks, (0, 2, 7))), checks)
        check(tag + ': empty slots get no details and nothing is left open', all('v1' not in rows[i] for i in (1, 3, 4, 5, 6)) and not opened, (rows, opened))
print('ALL PASS', n_ok)
