import sys, struct
from menu_harness import *
def default_ini(xbe, **kw):                  # the first-run image's block (now the last copy in the file)
    i = xbe.rfind(b'[Crystal]\r\n'); t = xbe[i:xbe.index(b'DeadzoneFix=1\r\n', i) + 15]
    for k, v in kw.items():
        a = t.index(b'\n' + k.encode() + b'=') + len(k) + 2
        b = t.index(b'\r', a); t = t[:a] + v.encode() + t[b:]
    return b'\0' * 0x1FAA + t
xbe = open(sys.argv[1], 'rb').read()
ok = [0]
def check(n, c, d=''):
    print(('PASS  ' if c else 'FAIL  ') + n + ('  ' + str(d) if d != '' else '')); assert c, n; ok[0] += 1

FLG, SPDB, FOVB, FOLB, RDB, PDB, TDB = (0x600F40 + i for i in range(7))
TPL_LEN = None
i = xbe.rfind(b'[Crystal]\r\n'); TPL = xbe[i:xbe.index(b'DeadzoneFix=1\r\n', i) + 15]; TPL_LEN = len(TPL)
check('template carries TrafficDensity=100 and ends with DeadzoneFix', b'\r\nTrafficDensity=100\r\n' in TPL and TPL.endswith(b'DeadzoneFix=1\r\n'), TPL_LEN)
def fl(e, a): return struct.unpack('<f', bytes(e.uc.mem_read(a, 4)))[0]
def traffic(e): return bytes(e.uc.mem_read(0x2C2FA0, 4)), e.r32(0x2BFFFC)
STOCK_TRAFFIC = (struct.pack('<f', 0.6), 12)
BASE_INI = default_ini(xbe)

e = boot(xbe, None); check('no ini: traffic values are bit-for-bit stock', traffic(e) == STOCK_TRAFFIC)
e = boot(xbe, BASE_INI); check('default ini: traffic values are bit-for-bit stock', traffic(e) == STOCK_TRAFFIC)
for v, cars in ((0, 0), (50, 6), (75, 9), (125, 15), (150, 18), (200, 24)):
    e = boot(xbe, default_ini(xbe, TrafficDensity='%03d' % v))
    check('ini TrafficDensity %d applied' % v, abs(fl(e, 0x2C2FA0) - 0.006 * v) < 1e-6 and e.r32(0x2BFFFC) == cars and e.r8(TDB) == v)
# all three at their ends, through the ini: nothing on the streets, and twice as much
G4 = (0x2C2EF8, 0x2C2F9C, 0x2C34C4, 0x2C34C8)
e = boot(xbe, default_ini(xbe, PedDensity='000', TrafficDensity='000', RenderDistance='200'))
check('densities at 0 and render distance at 200 apply', abs(fl(e, G4[0]) - 2.0) < 1e-6 and fl(e, G4[1]) == 0.0 and e.r32(G4[2]) == 0 and e.r32(G4[3]) == 0
      and fl(e, 0x2C2FA0) == 0.0 and e.r32(0x2BFFFC) == 0, (fl(e, G4[0]), fl(e, G4[1]), e.r32(G4[2]), e.r32(G4[3]), e.r32(0x2BFFFC)))
for bad in ('201', '256', 'abc', ''):
    e = boot(xbe, default_ini(xbe, TrafficDensity=bad)); check('invalid TrafficDensity %r -> stock' % bad, traffic(e) == STOCK_TRAFFIC)

# ---- the menu's input, through the game's own popup input routine ----
saved, opens = [], []
def game(ini=BASE_INI, **kw):
    e = boot(xbe, ini, **kw)
    saved.clear(); opens.clear()
    def disk(e):                          # the game's file read/write helper
        esp = e.reg(UC_X86_REG_ESP)
        ln, wr, off, buf = e.r32(esp + 4), e.r32(esp + 8), e.reg(UC_X86_REG_ECX), e.reg(UC_X86_REG_EDX)
        if wr == 0: e.uc.mem_write(buf, e.ini[off:off + ln].ljust(ln, b'\0'))
        elif ln == TPL_LEN:
            assert off == 0x1FAA
            saved.append(bytes(e.uc.mem_read(buf, ln)))
        e.uc.reg_write(UC_X86_REG_EAX, 1)
    e.fn[0x5DECDB] = disk
    e.uc.hook_add(UC_HOOK_CODE, lambda uc, a, s, _: opens.append(1), begin=KERN + 0x100, end=KERN + 0x100)
    return e
def press(e, ev):
    e.fake.setdefault(0x19982D, 600)     # the millisecond clock: a tab change reads it
    eip = e.call(0x5D8617, args=(ST, ev), stop=[0x5DAA0F], max_ins=2000000)
    return 'CAL' if eip == 0x5DAA0F else e.reg(UC_X86_REG_EAX)
def at(e, tab, row): e.w8(TAB, tab); e.w8(SEL, row)
def quiet(e):
    e.uc.mem_write(0x2E5AC, b'\xc2\x04\x00')
    return e
def key(block, k): return block.split(b'\r\n' + k + b'=')[1].split(b'\r\n')[0]

ROWS = (10, 8, 6, 11)  # settings + Mod Hub + Restart
for tab, n in enumerate(ROWS):
    e = quiet(game()); at(e, tab, 0); seen = []
    for _ in range(n): press(e, 1); seen.append(e.r8(SEL))
    press(e, 0)
    check('tab %d: down walks %d rows and wraps, up wraps back' % (tab, n), seen == list(range(1, n)) + [0] and e.r8(SEL) == n - 1 and e.r32(ST + 4) == 0, seen)
e = quiet(game()); at(e, 0, 3); seq = []
for ev in (7, 7, 7, 7, 7, 8, 8, 8, 8, 8):
    press(e, ev); seq.append((e.r8(TAB), e.r8(SEL)))
check('RT and LT change page (wrapping) and go to its first row', seq == [(1, 0), (2, 0), (3, 0), (4, 0), (0, 0), (4, 0), (3, 0), (2, 0), (1, 0), (0, 0)], seq)
check('changing page writes nothing', not opens)

def stepping(tab, row, mem, values, start, name, inikey=None, fmt=None):
    e = quiet(game()); at(e, tab, row)
    check('%s starts at %s' % (name, start), e.r8(mem) == start, e.r8(mem))
    for _ in range(len(values) + 2): press(e, 3)
    check('%s: right stops at %s' % (name, values[-1]), e.r8(mem) == values[-1], e.r8(mem))
    n = len(opens); press(e, 3); check('%s: at the end nothing is written' % name, len(opens) == n)
    seq = [e.r8(mem)]
    for _ in range(len(values) + 2):
        press(e, 2)
        if e.r8(mem) != seq[-1]: seq.append(e.r8(mem))
    check('%s: left walks every step down' % name, seq == values[::-1], seq)
    if inikey:
        check('%s: saved to the ini' % name, key(saved[-1], inikey) == fmt(values[0]), key(saved[-1], inikey))
    n = len(opens); press(e, 4); check('%s: A does nothing on a slider' % name, e.r8(mem) == values[0] and len(opens) == n)
    f = quiet(game()); at(f, tab, row); f.ini = None; press(f, 3)
    check('%s: failed save puts the value back' % name, f.r8(mem) == start and f.r8(FAIL_) == 1, f.r8(mem))
    return e
stepping(3, 3, SPDB, list(range(3, 28)), 10, 'camera speed', b'CameraSpeed', lambda v: b'%03d' % (v * 10))
stepping(3, 4, FOLB, list(range(1, 11)), 6, 'camera follow', b'CameraFollow', lambda v: b'%02d' % v)
stepping(3, 5, FOVB, [70, 75, 80, 85, 90], 70, 'FOV', b'Fov', lambda v: b'%02d' % v)
stepping(2, 0, RDB, list(range(100, 201, 10)), 100, 'render distance', b'RenderDistance', lambda v: b'%03d' % v)
stepping(2, 1, PDB, list(range(0, 201, 25)), 100, 'ped density', b'PedDensity', lambda v: b'%03d' % v)
stepping(2, 2, TDB, list(range(0, 201, 25)), 100, 'traffic density', b'TrafficDensity', lambda v: b'%03d' % v)

e = quiet(game()); at(e, 2, 2); press(e, 3)
check('traffic change applies to the game at once', e.r32(0x2BFFFC) == 15 and abs(fl(e, 0x2C2FA0) - 0.75) < 1e-6)
press(e, 2); check('back to 100 restores exact stock values', traffic(e) == STOCK_TRAFFIC)
press(e, 3); block = saved[-1]
f = boot(xbe, b'\0' * 0x1FAA + block)
check('the saved block loads back the same', f.r8(TDB) == 125 and f.r8(RDB) == 100 and f.r8(FLG) == 0x1E and f.r8(SPDB) == 10, key(block, b'TrafficDensity'))

for tab, row, name, bit, inikey, right_is_set in ((3, 0, 'camera mode', 4, b'ModernCamera', True), (1, 0, 'frame rate', 2, b'Fps60', True),
                                                  (4, 0, 'deadzone fix', 8, b'DeadzoneFix', True)):
    e = quiet(game()); at(e, tab, row)
    to_clear, to_set = (2, 3) if right_is_set else (3, 2)
    press(e, to_set); check('%s: already selected side does nothing' % name, e.r8(FLG) == 0x1E and not opens)
    press(e, to_clear); check('%s: other side selects it and saves' % name, e.r8(FLG) == 0x1E & ~bit and key(saved[-1], inikey) == b'0', hex(e.r8(FLG)))
    press(e, to_clear); check('%s: stops at the end' % name, e.r8(FLG) == 0x1E & ~bit and len(saved) == 1)
    press(e, 4); check('%s: A steps to the next button' % name, e.r8(FLG) == 0x1E and key(saved[-1], inikey) == b'1')
    f = quiet(game()); at(f, tab, row); f.ini = None; press(f, to_clear)
    check('%s: failed save puts it back' % name, f.r8(FLG) == 0x1E and f.r8(FAIL_) == 1)

e = quiet(game()); at(e, 1, 3); e.w8(0x2C5258, 0); press(e, 3)
check('trails changed elsewhere: choosing On still turns them on', e.r8(0x2C5258) == 1 and e.r8(FLG) & 16)
for row, name, mems in ((3, 'HUD', (0x440E7A, 0x5A4BF8)), (6, 'subtitles', (0x5A4BDC, 0x440E90))):
    e = quiet(game()); at(e, 0, row)
    press(e, 2); a = [e.r8(m) for m in mems]; press(e, 2); b = [e.r8(m) for m in mems]; press(e, 3); c = [e.r8(m) for m in mems]
    check('%s: left = Off, right = On, both copies follow' % name, a == b == [0, 0] and c == [1, 1], (a, b, c))
e = quiet(game()); at(e, 0, 7); seq = []
for ev in (2, 2, 2, 3, 3, 4, 4, 4): press(e, ev); seq.append(e.r8(0x5D4C7F))
check('cutscene bars: ends stop, A cycles', seq == [0, 2, 2, 0, 1, 2, 0, 1], seq)
check('cutscene bars saved through the game routine', e.calls and set(e.calls) == {2}, e.calls)
e = quiet(game()); at(e, 0, 1); press(e, 3); a = e.r8(0x5D4017); press(e, 3); b = e.r8(0x5D4017); press(e, 2)
check('resolution: Auto SD / Auto 720p', (a, b, e.r8(0x5D4017)) == (1, 1, 0) and e.calls == [3, 3], e.calls)
e = quiet(game(can720=0)); at(e, 0, 1)
for ev in (2, 3, 4): press(e, ev)
check('no 720p output: resolution cannot be changed', e.r8(0x5D4017) == 0 and not e.calls)

# brightness goes through the same steps as the stock slider
e = quiet(game()); at(e, 0, 2); got = []
e.uc.mem_write(0x183A0D, b'\xc3')
e.uc.hook_add(UC_HOOK_CODE, lambda uc, a, s, _: got.append(e.reg(UC_X86_REG_ECX)), begin=0x183A0D, end=0x183A0D)
for ev in (3, 3, 3, 2): press(e, ev)
check('brightness steps by 32, stops at 256, applies it', e.r32(0x5A4BE0) == 224 and got == [256, 224], got)

# radar: the popup asks the frame hook to do the change (return code 5)
e = quiet(game()); at(e, 0, 4); r = press(e, 2)
check('radar: left requests Blips', (r, e.r32(ST + 0x18), e.r32(ST + 8)) == (5, 1, 1), r)
r = press(e, 2); check('radar: no input while the change is pending', r == 0 and e.r32(ST + 0x18) == 1)
for frm, v in ((0, 2), (2, 1), (1, 0)):      # the frame hook must be able to finish the request, or every button goes dead
    e = quiet(game()); R = 0x5D4240; w = {}          # the frame hook works on the game's own popup struct
    e.uc.mem_write(R, bytes(0xF8)); e.w32(R, 1); e.w32(R + 0x10, 1); e.w32(R + 0x14, frm); e.w32(0x440E7C, frm); at(e, 0, 4)
    e.fn[0x1840C9] = lambda e: w.__setitem__('v', e.r32(e.reg(UC_X86_REG_ESP) + 4))
    e.fn[0x1B04C0] = lambda e: e.uc.reg_write(UC_X86_REG_EAX, w['v'])
    go = lambda ev: (e.call(0x5D8617, args=(R, ev), stop=[0x5DAA0F], max_ins=2000000), e.reg(UC_X86_REG_EAX))[1]
    r = go(4); e.call(0x5D5F46, eax=r, ebx=1, stop=0x5D5FB1); go(1)
    got = (r, e.r32(R + 8), e.r32(0x440E7C), e.r8(SEL))
    check('radar %d -> %d completes and the menu still responds' % (frm, v), got == (5, 0, v, 5), got)
e = quiet(game()); at(e, 0, 4); r = press(e, 3); check('radar: right of the last button does nothing', r == 0 and e.r32(ST + 8) == 0)
e.w32(ST + 0x10, 0); r = press(e, 2); check('radar unavailable: ignored', r == 0 and e.r32(ST + 8) == 0)

# actions
e = quiet(game()); at(e, 0, 0); e.fake[0x5D8046] = 1
r = press(e, 4); check('Screen Calibration opens the stock calibration path', r == 'CAL', r)
e = quiet(game()); at(e, 0, 0); r = press(e, 3); check('left/right on an action row does nothing', r == 0 and e.r32(ST) == 1)
for tab in range(4):
    e = quiet(game()); at(e, tab, ROWS[tab] - 1); hit = []
    e.fn[0x5E0B75] = lambda e: hit.append(1)
    for ev in (2, 3): press(e, ev)
    check('tab %d: left/right never restarts' % tab, not hit)
    press(e, 4); check('tab %d: A on Restart Game restarts' % tab, hit == [1])
e = quiet(game()); r = press(e, 5); check('B closes the menu', r == 4 and e.r32(ST) == 0, r)

# mod hub
def hub(packs, sel_saved=0):
    e = quiet(game()); e.w32(0x5ED004, len(packs)); e.w32(0x5ED00C, sel_saved); e.w32(0x5ED008, sel_saved); e.w32(0x5ED010, 0)
    for k, p in enumerate(packs, 1): e.uc.mem_write(0x5ED0A2 + k * 0x2B, p + b'\0')
    names = []
    e.fn[0x5E2208] = lambda e: (names.append(cstr(e, e.reg(UC_X86_REG_EAX))), e.uc.reg_write(UC_X86_REG_EAX, e.hooks.get('hub_ok', 1)))
    at(e, 0, 8)
    return e, names
e, names = hub([b'Rad Mod', b'Liberty City'])
press(e, 4); check('A on Mod Hub opens the pack list on the current choice', e.r8(HUB) == 1 and e.r8(HSEL) == 0)
press(e, 1); press(e, 1); r = press(e, 4)
check('A on a pack saves it, without restarting', names == ['Liberty City'] and e.r32(0x5ED00C) == 2 and r == 0 and e.r8(PICKED) == 1, names)
press(e, 4); check('A on the chosen pack again does nothing', names == ['Liberty City'])
press(e, 1); check('list wraps to Vanilla', e.r8(HSEL) == 0)
press(e, 4); check('Vanilla can be chosen again', e.r32(0x5ED00C) == 0 and len(names) == 2, names)
press(e, 7); press(e, 3); check('page and left/right buttons do nothing in the list', e.r8(TAB) == 0 and e.r8(HUB) == 1)
r = press(e, 5); check('B returns to the menu, not out of it', e.r8(HUB) == 0 and r == 0 and e.r32(ST) == 1 and e.r8(SEL) == 8)
e, names = hub([b'Rad Mod']); e.hooks['hub_ok'] = 0; press(e, 4); press(e, 1); press(e, 4)
check('a choice that cannot be saved is not applied', e.r32(0x5ED00C) == 0 and e.r8(FAIL_) == 1)
e, names = hub([b'Rad Mod', b'Liberty City'], 2); e.w32(0x5ED010, 0); press(e, 4); press(e, 4)
check('A on the pack in use writes it again for the next start', names == ['Liberty City'] and e.r8(PICKED) == 1, names)
e, names = hub([b'Rad Mod'], 1); e.w32(0x5ED010, 0); at(e, 0, 9); hit = []; e.fn[0x5E0B75] = lambda e: hit.append(1)
press(e, 4); check('Restart Game keeps the pack in use', names == ['Rad Mod'] and hit == [1], (names, hit))
e, names = hub([b'Rad Mod'], 1); e.w32(0x5ED010, 0); e.hooks['hub_ok'] = 0; at(e, 0, 9); hit = []; e.fn[0x5E0B75] = lambda e: hit.append(1)
press(e, 4); check('if the pack cannot be written, say so and stay', not hit and e.r8(FAIL_) == 1, hit)
e, names = hub([b'Rad Mod'], 0); at(e, 0, 9); hit = []; e.fn[0x5E0B75] = lambda e: hit.append(1)
press(e, 4); check('Restart Game in Vanilla writes no pack', not names and hit == [1], (names, hit))
e, names = hub([]); press(e, 4); press(e, 1); press(e, 4); check('no packs: nothing to save', not names and e.r8(HSEL) == 0)

# ---- hooks ----
def target(a):
    e = new(xbe); return int(next(cs.disasm(bytes(e.uc.mem_read(a, 5)), a)).op_str, 16)
e = new(xbe)
def pad(mask, popup=1):
    e.w32(0x5D4240, popup); e.w32(STACK + 0x41000, 2); e.w32(STACK + 0x41010, 99)
    r = e.call(0x5D7E1C, args=(STACK + 0x41000, mask, 0, 1, STACK + 0x41010))
    return e.reg(UC_X86_REG_EAX), e.r32(STACK + 0x41010)
for mask, ev in ((1, 0), (2, 1), (4, 2), (8, 3), (0x10, 4), (0x20, 5), (0x40, 6), (0x100, 7), (0x80, 8)):
    check('button mask %#x -> event %d' % (mask, ev), pad(mask) == (1, ev), pad(mask))
check('LT is left alone in screen calibration', pad(0x80, popup=2) == (0, 99))
e = new(xbe); e.w32(TAB, 0x01040102); e.w32(FAIL_, 0x0101)
e.fake[0x19982D] = 600
e.call(target(0x5D5E90), args=(ST, 0), max_ins=100)
check('opening the menu starts on Display, first row', bytes(e.uc.mem_read(TAB, 6)) == bytes(6))
for mode, want in ((2, 0x5DCCEA),):
    e = new(xbe); e.w32(ST, mode); e.w32(0x5D4FFC, 0)
    eip = e.call(0x5D95ED, args=(ST, STACK + 0x48000), stop=[0x5DCCEA])
    check('screen calibration still draws with the stock routine', eip == 0x5DCCEA)

# ---- drawing ----
for W, H in ((640, 480), (720, 480), (1280, 720), (720, 576), (1920, 1080)):
    for tab in range(4):
        for sel in range(ROWS[tab]):
            e = boot(xbe, BASE_INI, W, H); at(e, tab, sel); ops = draw(e)
            for o in ops:
                if o[0] == 'r':
                    assert 0 <= o[1] < o[3] <= W and 0 <= o[2] < o[4] <= H, (W, H, o)
                elif o[0] == 'q':
                    assert all(-2 <= x <= W + 2 and -2 <= y <= H + 2 for x, y, _ in o[1]), (W, H, o)
                else:
                    wd = sum(glyphs()[1].get(ord(c), (0, 0, 10, 0))[2] - glyphs()[1].get(ord(c), (0, 0, 10, 0))[0] for c in o[7]) * 1.34 * o[3] / 30
                    assert o[1] >= 0 and o[1] + wd <= W and o[2] <= H and len(o[7]) < 48 and ' ' not in o[7] and 'R' not in o[7] and 'M' not in o[7] and 'L' not in o[7] and o[6] == 0, (W, H, o, wd)
    check('%dx%d: every page and row draws inside the screen' % (W, H), True)
words = lambda ops: ' '.join(o[7] for o in ops if o[0] == 't').lower()
e = boot(xbe, BASE_INI); at(e, 1, 0); w = words(draw(e))
check('Graphics page lists every setting', all(x in w for x in ('frame rate', 'anti-aliasing', 'rich lighting', 'colour boost', 'motion blur', 'mod hub', 'restart game')), w)
e = boot(xbe, BASE_INI); at(e, 2, 0); w = words(draw(e))
check('World page lists every setting', all(x in w for x in ('render distance', 'ped density', 'traffic density', 'cheat menu', '100%')), w)
e = boot(xbe, BASE_INI); at(e, 0, 0); e.w8(FAIL_, 1); check('a failed save is reported', 'could not save' in words(draw(e)))
print('ALL PASS', ok[0])
