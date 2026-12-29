"""Controller mapping, end to end: the game's own button lookup, the patched pad update hook, the menu, and the ini.
usage: test_controls.py <xbe>"""
import sys, struct
ARG = sys.argv[1]
from sim_restart import *
import controls_gen as g
xbe = open(ARG, 'rb').read()
ok = [0]; bad = []
def check(n, c, d=''):
    if c: ok[0] += 1; print('PASS  ' + n)
    else: bad.append(n); print('FAIL  ' + n + '  ' + str(d))

ACT = {}
for l in open('/tmp/w/pad/actions.txt'):
    f = l.split()
    if len(f) >= 2: ACT[f[1]] = int(f[0])
CTL = ('LEFT_STICK_X LEFT_STICK_Y RIGHT_STICK_X RIGHT_STICK_Y LEFT_TRIGGER BUTTON_WHITE RIGHT_TRIGGER BUTTON_BLACK DPAD_UP DPAD_DOWN '
       'DPAD_LEFT DPAD_RIGHT DPAD_X DPAD_Y BUTTON_START BUTTON_BACK BUTTON_X BUTTON_Y BUTTON_A BUTTON_B BUTTON_LEFT_THUMBSTICK '
       'BUTTON_RIGHT_THUMBSTICK TRIGGER_X UNKNOWN_CONTROL').split()
A, B, X, Y, BLACK, WHITE, LT, RT, UP, DOWN, LEFT, RIGHT, LS, RS, BACK, START = 18, 19, 16, 17, 7, 5, 4, 6, 8, 9, 10, 11, 20, 21, 15, 14
OBJ, ALIAS = 0x52A4B8, STACK + 0x20000

def preset(n):
    table, alias = {}, {}
    for l in open('/tmp/w/neo/neo/ControlMapping%d.txt' % n):
        f = l.split('#')[0].split()
        if len(f) < 2 or f[0] not in ACT: continue
        if f[1].startswith('@'): alias[ACT[f[0]]] = ACT[f[1][1:]]
        else: table[ACT[f[0]]] = CTL.index(f[1])
    return table, alias
def load(e, n):
    table, alias = preset(n)
    for a in range(145): e.w32(OBJ + 4 * a, table.get(a, 23))
    for i, (a, b) in enumerate(sorted(alias.items())): e.w32(ALIAS + 8 * i, a); e.w32(ALIAS + 8 * i + 4, b)
    e.w32(OBJ + 0x250, ALIAS); e.w32(OBJ + 0x254, ALIAS + 8 * len(alias))
    return table, alias

def lookup(e, a, obj=OBJ):
    e.call(0x1788F4, edx=a, esi=obj, max_ins=10**5); return e.reg(UC_X86_REG_EAX)
def expect(n, over):                       # over: {row key: control}
    table, alias = preset(n); want = {a: table.get(a, 23) for a in range(145)}
    for s, key, label, grp, acts in g.ROWS:
        if key in over:
            for i, a in enumerate(acts):
                if not i or table.get(a, 23) == table.get(acts[0], 23): want[a] = over[key]
    for a, b in alias.items(): want[a] = want[b]
    return want
def all_match(e, n, over, frame=True):
    load(e, n)
    if frame: pad_update(e, {})
    want = expect(n, over)
    return [(a, lookup(e, a), want[a]) for a in range(145) if lookup(e, a) != want[a]]

PAD = 0x441058
def w16(e, a, v): e.uc.mem_write(a, struct.pack('<h', v))
def r16(e, a): return struct.unpack('<h', bytes(e.uc.mem_read(a, 2)))[0]
def set_pad(e, held):
    for c in range(24): w16(e, PAD + 0x18 + 2 * c, held.get(c, 0))
def pad_update(e, held):
    """the tail of CPad::Update through the patched call; 0x93EA6 itself is faked"""
    set_pad(e, held); seen = []
    e.fn[0x93EA6] = lambda e: seen.append((e.reg(UC_X86_REG_EAX), e.reg(UC_X86_REG_EBX), e.reg(UC_X86_REG_ESI)))
    e.call(0x93B94, ebx=PAD, esi=0x1234, stop=0x93B9B, max_ins=10**6)
    del e.fn[0x93EA6]
    assert seen == [(PAD, PAD, 0x1234)], seen
    return {c: r16(e, PAD + 0x18 + 2 * c) for c in range(24) if r16(e, PAD + 0x18 + 2 * c)}

def section(ini):
    i = ini.index(b'[Controls]\r\n'); return ini[i:]
def value(ini, key):
    s = section(ini); a = s.index(b'\r\n' + key.encode() + b'=') + len(key) + 3; return s[a:s.index(b'\r', a)].decode().strip()

def vanilla(ini): return bytes(ini).replace(b'ModernCamera=1', b'ModernCamera=0')
class C(Console):
    now = 5000; fail = False
    def boot(s):
        e = super().boot()
        def ticks(e): e.uc.reg_write(UC_X86_REG_EAX, s.now)
        e.fn[0x19982D] = ticks
        e.w8(0x600F40, e.uc.mem_read(0x600F40, 1)[0] & ~4)      # Vanilla camera: every row is listed (test_aim has Modern)
        return e

TAB, SEL, FAIL_ = M.TAB, M.SEL, M.FAIL_
def words(ops): return ' '.join(o[7] for o in ops if o[0] == 't').lower()
def frame(c): return words(M.draw(c.e))
def nav(c, set_, row):
    """to the Controls page, list set_, cursor row (0 = the list selector)"""
    c.open(); set_pad(c.e, {})
    for _ in range(4): c.press(7)
    assert c.e.r8(TAB) == 4, c.e.r8(TAB)
    c.press(1)                                        # past Deadzone Fix, onto the list selector
    for _ in range(set_): c.press(3)
    for _ in range(row): c.press(1)
    assert c.e.r8(SEL) == row + 1
def rowno(key):
    s = [r for r in g.ROWS if r[1] == key][0]
    return s[0], 1 + [r[1] for r in g.ROWS if r[0] == s[0]].index(key)
def capture(c, key, button, hold_a=True):
    """A on the row, then press a button the way a player would; the menu draws every frame"""
    nav(c, *rowno(key))
    set_pad(c.e, {A: 255}); c.press(4); frame(c)
    set_pad(c.e, {}); frame(c)
    set_pad(c.e, {button: 255 if button in (A, B, X, Y, BLACK, WHITE, LT, RT) else 1}); w = frame(c)
    ev = {A: 4, B: 5, BACK: 5, X: 6, LT: 8, RT: 7, UP: 0, DOWN: 1, LEFT: 2, RIGHT: 3}.get(button)
    r = c.press(ev) if ev is not None else 0          # the same press also reaches the menu's input
    set_pad(c.e, {}); frame(c)
    return r

# ---------------------------------------------------------------- first run
c = C(xbe); c.boot()
ini = bytes(c.e.fileb)
tpl = g.template()[0]
check('first run: the new CrystalHD.ini ends with the [Controls] section, all Default', ini.endswith(tpl) and len(ini) == 0x1FAA + 1391 + len(tpl), (len(ini), len(tpl)))
for n in (1, 2):
    d = all_match(c.e, n, {})
    check('preset %d, nothing changed: all 145 actions return exactly the game\'s own button' % n, not d, d[:5])

# ---------------------------------------------------------------- values from the file
def with_values(**kw):
    s = bytearray(ini)
    for k, v in kw.items():
        a = s.index(b'\r\n' + k.encode() + b'=') + len(k) + 3; b = s.index(b'\r', a); s[a:b] = v.encode()
    return bytes(s)
c.ini = with_values(FootJump='B', CarAccelerate='up', FootFire='Banana', FootAim='  rt ', AirRockets='Start', CarHorn='x', FootNextWeapon='Black', SniperZoomIn='')
c.boot()
over = {'FootJump': B, 'CarAccelerate': UP, 'FootAim': RT, 'CarHorn': X, 'FootNextWeapon': BLACK}
for n in (1, 2):
    d = all_match(c.e, n, over)
    check('preset %d: edited ini applies to exactly those actions (aliases follow; bad values ignored)' % n, not d, d[:5])
check('loading writes nothing', bytes(c.e.fileb) == c.ini)
load(c.e, 1)
check('another mapping object is left alone', (c.e.w32(STACK + 0x30000 + 4 * 25, 9), c.e.w32(STACK + 0x30000 + 0x250, 0), c.e.w32(STACK + 0x30000 + 0x254, 0), lookup(c.e, 25, STACK + 0x30000))[-1] == 9)

# ---------------------------------------------------------------- pressure for 0/1 buttons
load(c.e, 1)
v = pad_update(c.e, {UP: 1, DOWN: 1, A: 200})
check('throttle on D-pad up reports full pressure; other buttons untouched', v == {UP: 255, DOWN: 1, A: 200}, v)
c.ini = ini; c.boot(); load(c.e, 1)
v = pad_update(c.e, {UP: 1, LS: 1, START: 1, BACK: 1})
check('with nothing changed the pad state is not touched', v == {UP: 1, LS: 1, START: 1, BACK: 1}, v)

# ---------------------------------------------------------------- the menu
c.ini = ini; c.boot(); load(c.e, 1)
c.open(); seq = []
for ev in (7, 7, 7, 7, 7, 8, 8, 8, 8, 8):
    c.press(ev); seq.append(c.e.r8(TAB))
check('LT/RT walk five pages and wrap', seq == [1, 2, 3, 4, 0, 4, 3, 2, 1, 0], seq)
for set_, n in enumerate((16, 9, 6)):
    nav(c, set_, 0); seen = []
    for _ in range(n + 3): c.press(1); seen.append(c.e.r8(SEL))
    check('%s: down walks %d rows and wraps' % (g.SETS[set_], n + 3), seen == list(range(2, n + 3)) + [0, 1], seen)
nav(c, 0, 0); names = []
for ev in (3, 3, 3, 2, 2, 2, 4, 4, 4):
    c.press(ev); w = frame(c); names.append('fire / attack' if 'fire / attack' in w else 'accelerate' if 'accelerate' in w else 'throttle' if 'throttle' in w else w)
check('left/right (stopping at the ends) and A change the list', names == ['accelerate', 'throttle', 'throttle', 'accelerate', 'fire / attack', 'fire / attack', 'accelerate', 'throttle', 'fire / attack'], names)

before = bytes(c.e.fileb)
nav(c, *rowno('FootJump'))
set_pad(c.e, {A: 255}); c.press(4)
w = frame(c); check('A on a row asks for a button', 'press a button... 3' in w, w)
c.now += 10000; w = frame(c); check('the 3 seconds only start once A is let go', 'press a button... 3' in w, w)
set_pad(c.e, {}); frame(c)
c.now += 1100; w = frame(c); check('countdown shows 2', 'press a button... 2' in w, w)
c.now += 1000; w = frame(c); check('countdown shows 1', 'press a button... 1' in w, w)
for ev in (0, 1, 2, 3, 5, 7, 8): c.press(ev)
check('menu buttons do nothing while waiting', (c.e.r8(TAB), c.e.r8(SEL), c.e.r32(ST)) == (4, rowno('FootJump')[1] + 1, 1))
c.now += 1000; w = frame(c); check('after 3 seconds it gives up and nothing changes', 'press a button' not in w and bytes(c.e.fileb) == before and not all_match(c.e, 1, {}), w)

capture(c, 'FootJump', Y)
check('mapping is live on the next lookup (jump on Y, enter/exit takes X)', not all_match(c.e, 1, {'FootJump': Y, 'FootEnterExit': X}, frame=False))
check('and saved to CrystalHD.ini', (value(c.e.fileb, 'FootJump'), value(c.e.fileb, 'FootEnterExit'), value(c.e.fileb, 'FootFire')) == ('Y', 'X', 'Default'), section(bytes(c.e.fileb))[:600])
w = frame(c); check('the help line says what swapped', 'swapped: enter / exit vehicle is now x.' in w, w)
check('the rest of the file is unchanged', bytes(c.e.fileb)[:0x1FAA] == before[:0x1FAA] and len(c.e.fileb) == len(before))
capture(c, 'FootJump', X)
check('mapping it back returns both to Default', (value(c.e.fileb, 'FootJump'), value(c.e.fileb, 'FootEnterExit')) == ('Default', 'Default') and vanilla(c.e.fileb) == vanilla(before))     # the save also records the camera

r = capture(c, 'FootCrouch', B)
check('B can be mapped without closing the menu', r != 4 and c.e.r32(ST) == 1 and value(c.e.fileb, 'FootCrouch') == 'B', (r, c.e.r32(ST)))
capture(c, 'CarHandbrake', A)
check('A can be mapped (no second capture starts)', value(c.e.fileb, 'CarHandbrake') == 'A' and 'press a button' not in frame(c))
capture(c, 'CarAccelerate', BACK)
check('Back can be mapped', value(c.e.fileb, 'CarAccelerate') == 'Back')
keep = bytes(c.e.fileb)
capture(c, 'CarBrake', START)
check('Start cancels', bytes(c.e.fileb) == keep and 'press a button' not in frame(c))
capture(c, 'CarBrake', A)
check('a button already used in the same list is swapped', (value(c.e.fileb, 'CarBrake'), value(c.e.fileb, 'CarHandbrake')) == ('A', 'LT'), (value(c.e.fileb, 'CarBrake'), value(c.e.fileb, 'CarHandbrake')))
want = {'FootCrouch': B, 'CarHandbrake': LT, 'CarAccelerate': BACK, 'CarBrake': A}
d = all_match(c.e, 1, want, frame=False)
check('lookups match the menu', not d, d[:5])

# other settings and a power cycle keep the mapping
was = bytes(c.e.fileb)
c.open(); c.press(7); c.press(2 if b'ModernCamera=1' in was else 3)
check('changing another setting leaves the mapping in place', bytes(c.e.fileb) != was and section(bytes(c.e.fileb)) == section(was), section(bytes(c.e.fileb))[:300])
c.powercycle(); load(c.e, 1); d = all_match(c.e, 1, want)
check('after a power cycle the mapping is back', not d, d[:5])
nav(c, *rowno('CarAccelerate')); check('and the menu shows it', 'back' in frame(c))

# failure to save
nav(c, *rowno('FootSprint'))
e = c.e; real = bytes(e.fileb)
type(e)._code_orig = type(e)._code
def patched(s, uc, addr, size, ud):
    if addr == KERN + 0x100 and c.fail:
        uc.reg_write(UC_X86_REG_EAX, 0xC0000022); s._ret(0x24); return
    type(s)._code_orig(s, uc, addr, size, ud)
type(e)._code = patched
c.powercycle(); load(c.e, 1); c.fail = True
capture(c, 'FootSprint', B)
w = frame(c)
check('a save that fails says so and leaves the mapping as it was', 'could not save' in w and bytes(c.e.fileb) == real and not all_match(c.e, 1, want, frame=False), w)
c.fail = False

# reset
nav(c, 0, 17); c.press(4)
d = all_match(c.e, 1, {}, frame=False)
check('Reset to Default puts all three lists back', not d and all(value(c.e.fileb, r[1]) == 'Default' for r in g.ROWS), d[:5])
load(c.e, 2); pad_update(c.e, {}); nav(c, *rowno('CarAccelerate')); w = frame(c)
check('Default rows show the active preset (Classic: accelerate on A)', ' a ' in w.split('accelerate')[1][:6], w)

# every screen draws inside the picture
for W, H in ((640, 480), (720, 480), (1280, 720), (720, 576), (1920, 1080)):
    cc = C(xbe, W, H); cc.boot(); load(cc.e, 1); n_bad = 0
    for set_, n in enumerate((16, 9, 6)):
        nav(cc, set_, 0)
        for sel in range(n + 3):
            for o in M.draw(cc.e):
                if o[0] == 'r' and not (0 <= o[1] < o[3] <= W and 0 <= o[2] < o[4] <= H): n_bad += 1
                if o[0] == 't' and not (o[1] >= 0 and o[1] < W and o[2] <= H and len(o[7]) < 48): n_bad += 1
            cc.press(1)
    check('%dx%d: every row of every list draws inside the screen' % (W, H), n_bad == 0, n_bad)
print('%d passed, %d failed' % (ok[0], len(bad)))
