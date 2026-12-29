import sys, random, struct, re
ARGS = sys.argv[1:]
from sim_restart import *
xbe = open(ARGS[0], 'rb').read()
SEEDS = int(ARGS[2]) if len(ARGS) > 2 else 40
ok = [0]; bad = []
def check(n, c, d=''):
    if c: ok[0] += 1
    else: bad.append(n); print('FAIL  ' + n + ('  ' + str(d) if d != '' else ''))
SET = {   # key: (tab, row, values left to right)
    'resolution': (0, 1, [0, 1]), 'brightness': (0, 2, list(range(0, 257, 32))), 'radar': (0, 4, [2, 1, 0]), 'hud': (0, 3, [0, 1]),
    'subtitles': (0, 6, [0, 1]), 'cutbars': (0, 7, [2, 0, 1]), 'camera': (3, 0, [0, 1]), 'shoulder': (3, 1, [0, 1]), 'speed': (3, 3, list(range(3, 28))),
    'follow': (3, 4, list(range(1, 11))), 'fov': (3, 5, [70, 75, 80, 85, 90]), 'aimsens': (3, 6, list(range(3, 28))), 'aimsmooth': (3, 7, list(range(0, 11))), 'aimaccel': (3, 8, list(range(0, 11))), 'fps': (1, 0, [0, 1]), 'counter': (1, 1, [0, 1, 2]), 'aa': (1, 2, [0, 1]), 'render': (2, 0, list(range(100, 201, 10))),
    'ped': (2, 1, list(range(0, 201, 25))), 'traffic': (2, 2, list(range(0, 201, 25))), 'trails': (None, None, [1, 0]), 'deadzone': (4, 0, [0, 1]),
    'lighting': (1, 3, [0, 1]), 'colour': (1, 4, [0, 1]), 'blur': (1, 5, [0, 1]), 'raw0': (None, None, [1, 0]), 'raw1': (None, None, [1, 0]), 'raw2': (None, None, [1, 0])}
INIKEY = dict(counter=(b'Counter', 1), aimsens=(b'AimSensitivity', 10), aimsmooth=(b'AimSmoothing', 1), aimaccel=(b'AimAcceleration', 1), shoulder=(b'ShoulderCamera', 1), aa=(b'AntiAliasing', 1), fps=(b'Fps60', 1), camera=(b'ModernCamera', 1), speed=(b'CameraSpeed', 10), follow=(b'CameraFollow', 1), fov=(b'Fov', 1),
              render=(b'RenderDistance', 1), ped=(b'PedDensity', 1), traffic=(b'TrafficDensity', 1), trails=(b'Trails', 1), deadzone=(b'DeadzoneFix', 1),
              hud=(b'Hud', 1), radar=(b'Radar', 1),
              raw0=(b'TrailsLighting', 1), raw1=(b'TrailsColour', 1), raw2=(b'TrailsBlur', 1))
NOT_RELOADED = {}                        # P72: HUD and radar come back from CrystalHD.ini

def setv(c, key, val):
    tab, row, vals = SET[key]
    if key == 'trails':                       # the master switch: the game's own Trails toggle
        if c.state()[key] != val: c.e.call(0x185542, max_ins=10**6, edx=0x5A4B68)
        assert c.state()[key] == val; c.open(); return
    c.goto(tab, row)
    for _ in range(40):
        cur = c.state()[key]
        if cur == val: return
        c.press(3 if vals.index(val) > vals.index(cur) else 2)
    raise AssertionError('could not set %s=%r (at %r)' % (key, val, c.state()[key]))
def screens(c):
    def key(o):      # the last decimals of the drawn shapes depend on the FPU's precision setting: compare to 1/10 pixel
        if o[0] == 'q': return ('q', tuple((round(x, 1), round(y, 1), col) for x, y, col in o[1]))
        return tuple(round(v, 1) if isinstance(v, float) else v for v in o)
    c.goto(4, 1); c.press(2); c.press(2)       # the Controls list selector is not a saved setting: show the same list
    out = [[key(o) for o in c.draw(t, 0)] for t in range(5)]
    c.draw(0, 0)
    return out
def restart(c, via='menu'):
    if via == 'menu':
        c.goto(0, 9); n = len(c.e.restarts); c.press(4); assert len(c.e.restarts) == n + 1
    else:
        c.press(5); c.resume()
    c.powercycle()
def ini_matches(c, tag):
    f = bytes(c.e.fileb); st = c.state(); blk = f[0x1FAA:]
    miss = [(k, st[k]) for k, (nm, mul) in INIKEY.items() if int(re.search(rb'\n' + nm + rb'=(\d+)\r', blk).group(1)) != st[k] * mul]
    m1 = int(re.search(rb'CutsceneBars=(\d)', f).group(1)); m2 = int(re.search(rb'Resolution=(\d)', f).group(1))
    check(tag + ': ini text equals what the game is using', not miss and m1 == st['cutbars'] and m2 == st['resolution'], (miss, m1, m2))
def skeleton(f):                          # the file with every value blanked: comments, sections and layout must survive
    f = re.sub(rb'(\r\n(?:AntiAliasing|ShoulderCamera|Fps60|ModernCamera|CameraSpeed|CameraFollow|Fov|RenderDistance|PedDensity|TrafficDensity|Trails|TrailsLighting|TrailsColour|TrailsBlur|Hud|Radar|DeadzoneFix|CutsceneBars|Resolution|CheatMenu|Counter|AimSensitivity|AimSmoothing|AimAcceleration)=)\d+', rb'\1#', f)
    return re.sub(rb'\r\nMod=[^\r\n]*\r\n.*?(?=\[Crystal\])', b'\r\nMod=#\r\n', f, count=1, flags=re.S)
def cycle(c, tag, via='menu'):
    want = c.state(); before = screens(c); f = bytes(c.e.fileb)
    queued = re.search(rb'\r\nMod=([^\r\n]*)', f).group(1).strip()        # a pack written for the next start
    restart(c, via)
    got = c.state(); exp = dict(want, **NOT_RELOADED)
    if via != 'menu':                       # power off without Restart Game: only a freshly chosen pack is queued
        exp['pack'] = c.packs.index(queued.decode()) + 1 if queued else 0
    diff = {k: (exp[k], got[k]) for k in exp if exp[k] != got[k]}
    check(tag + ': values after restart', not diff, diff)
    blank = re.sub(rb'(\r\nMod=)([^\r\n]*)', lambda m: m.group(1) + b' ' * len(m.group(2)), f, count=1)
    check(tag + ': the only thing booting writes is blanking the pack line', bytes(c.e.fileb) in (f, blank))
    if got['pack'] == want['pack']:
        check(tag + ': all three menu pages look identical after restart', screens(c) == before)
    ini_matches(c, tag)

def fresh(packs=('Rad Mod', 'Liberty City'), size=(1280, 720)):
    c = Console(xbe, *size, packs=packs); c.boot(); return c

part = ARGS[1] if len(ARGS) > 1 else 'all'
if part in ('all', 'each'):
    c = fresh(); first = bytes(c.e.fileb); base = c.state(); SK = skeleton(first)
    check('first boot creates a full ini', len(first) == 9497 + len(__import__('controls_gen').template()[0]), len(first)); ini_matches(c, 'first boot')
    for k in range(3): cycle(c, 'untouched restart %d' % (k + 1))
    check('three restarts without changes: file byte-identical', bytes(c.e.fileb) == first)
    for key, (tab, row, vals) in SET.items():
        if key.startswith('raw'): continue
        for v in vals + [base[key]]:
            setv(c, key, v); cycle(c, '%s=%s' % (key, v))
        check('%s: layout and comments intact' % key, skeleton(bytes(c.e.fileb)) == SK)
    print('each value of each setting:', c.boots, 'boots')
if part in ('all', 'random'):
    boots = changes = 0
    for seed in range(SEEDS):
        r = random.Random(seed); c = fresh(size=((1280, 720), (640, 480), (720, 576))[seed % 3]); SK = skeleton(bytes(c.e.fileb)); pack = 0
        for session in range(6):
            names = [k for k in SET if not k.startswith('raw')]
            keys = r.sample(names, r.randint(1, len(names)))
            for key in keys:
                setv(c, key, r.choice(SET[key][2])); changes += 1
            for _ in range(r.randint(0, 15)):              # button mashing: any menu input except restart / calibration
                ev = r.choice((0, 1, 2, 3, 7, 8, 4))
                t, s = c.e.r8(M.TAB), c.e.r8(M.SEL)
                if ev == 4 and (t == 4 or s >= (8, 5, 3, 9)[t] or (t, s) == (0, 0)): continue
                c.press(ev)
            if r.random() < 0.5:                             # choose a mod pack in Mod Hub
                pack = r.randrange(3); c.goto(0, 8); c.press(4)
                while c.e.r8(M.HSEL) != pack: c.press(1)
                c.press(4); c.press(5)
                check('seed %d: pack choice taken' % seed, c.e.r32(0x5ED00C) == pack and not c.e.r8(M.FAIL_), c.e.r32(0x5ED00C))
            via = 'menu' if r.random() < 0.7 else 'resume'
            queued = bool(re.search(rb'\r\nMod=[^\r\n ]', bytes(c.e.fileb)))
            cycle(c, 'seed %d session %d' % (seed, session), via)
            if via == 'resume' and not queued: pack = 0
            check('seed %d session %d: expected pack in use' % (seed, session), c.state()['pack'] == pack, (pack, c.state()['pack']))
            check('seed %d session %d: comments and layout intact' % (seed, session), skeleton(bytes(c.e.fileb)) == SK)
        boots += c.boots
    print('random sessions:', boots, 'boots,', changes, 'targeted changes')
if part in ('all', 'edit'):
    # values typed into the file by hand show up in the menu, survive restarts, and are not rewritten by booting
    for n in range(25):
        r = random.Random(1000 + n); c = fresh(); f = bytearray(c.e.fileb); want = {}
        for key, (nm, mul) in INIKEY.items():
            v = r.choice(SET[key][2]); want[key] = v
            m = re.search(rb'\n' + nm + rb'=(\d+)\r', bytes(f)); f[m.start(1):m.end(1)] = str(v * mul).zfill(len(m.group(1))).encode()
        c.ini = bytes(f); c.boot(); got = c.state()
        check('hand edit %d: menu has the typed values' % n, all(got[k] == want[k] for k in want), {k: (want[k], got[k]) for k in want if got[k] != want[k]})
        check('hand edit %d: file untouched' % n, bytes(c.e.fileb) == bytes(f))
        cycle(c, 'hand edit %d' % n)
    print('hand edits: 25 files')
if part in ('all', 'packs'):
    for i, name in ((1, 'Rad Mod'), (2, 'Liberty City')):
        c = fresh(); c.goto(0, 8); c.press(4)
        while c.e.r8(M.HSEL) != i: c.press(1)
        c.press(4); c.press(5)
        for k in range(15):
            restart(c)
            check('%s still in use after Restart Game #%d' % (name, k + 1), c.state()['pack'] == i, c.state()['pack'])
        c.press(5); c.resume(); c.powercycle()
        check('%s: switching the console off instead goes back to Vanilla (the game\'s own design)' % name, c.state()['pack'] == 0)
    c = fresh(); c.goto(0, 8); c.press(4); c.press(1); c.press(4); c.press(5); restart(c)
    c.goto(0, 8); c.press(4); c.press(0); c.press(4); c.press(5); restart(c)
    check('choosing Vanilla again sticks', c.state()['pack'] == 0 and c.e.r32(0x5ED00C) == 0)
    print('mod pack restarts done')
if part in ('all', 'small'):
    # changes made outside the full menu: the small Crystal page's toggles and the game's own radar toggle
    MENU = 0x5A4B68
    def small(c, what):
        e = c.e
        addr, reg = {'trails': (0x185542, 'edx'), 'hud': (0x1855A1, 'edx'), 'radar': (0x18557D, 'esi')}[what]
        e.widget['v'] = (c.state()['radar'] + 1) % 3          # what the on-screen selector would hold after the press
        e.call(addr, max_ins=10**6, **{reg: MENU})
    for n in range(60):
        r = random.Random(5000 + n); c = fresh(); SK = skeleton(bytes(c.e.fileb))
        for session in range(4):
            for _ in range(r.randint(1, 8)):
                what = r.choice(('trails', 'hud', 'radar')); old = c.state()[what]; small(c, what)
                check('small %d: %s toggled' % (n, what), c.state()[what] != old)
                ini_matches(c, 'small %d after %s' % (n, what))
            c.open()                                   # the popup reads the radar value when it opens
            if r.random() < 0.5:                       # then mix in a change from the full menu
                key = r.choice(('trails', 'hud', 'radar', 'brightness', 'render')); setv(c, key, r.choice(SET[key][2]))
            cycle(c, 'small %d session %d' % (n, session), 'menu' if r.random() < 0.5 else 'resume')
            check('small %d: layout intact' % n, skeleton(bytes(c.e.fileb)) == SK)
    print('small-page sessions done')
if part in ('all', 'order'):
    # the two load orders: the preferences file may be read before or after CrystalHD.ini
    for n, (hud, radar, trails) in enumerate((h, r_, t) for h in (0, 1) for r_ in (0, 1, 2) for t in (0, 1)):
        c = fresh(); setv(c, 'hud', hud); setv(c, 'radar', radar); setv(c, 'trails', trails); restart(c)
        e = c.e
        e.call(0x1838F9, args=(PREF,), max_ins=10**7)              # read Preferences.cfg again, after the ini
        st = c.state()
        check('order %d: a later preferences load keeps the ini values' % n, (st['hud'], st['radar'], st['trails']) == (hud, radar, trails) and (e.r8(PREF + 0x1C), e.r32(PREF + 0x18)) == (hud, radar), (st['hud'], st['radar'], st['trails']))
        # a stale preferences file (e.g. saved by an older build) must not override the ini
        stale = bytearray(c.prefs); stale[20 + 0x1C] ^= 1; stale[20 + 0x18] = (stale[20 + 0x18] + 1) % 3; c.prefs = bytes(stale)
        c.powercycle(); st = c.state()
        check('order %d: a stale preferences file does not win' % n, (st['hud'], st['radar']) == (hud, radar), (st['hud'], st['radar']))
    # an ini from an older build, without the new keys, starts at HUD on / full radar and gains them on the next change
    c = fresh(); f = bytes(c.e.fileb); old = re.sub(rb'; HUD\..*?Radar=0\r\n', b'', f, flags=re.S)
    c.ini = old; c.boot()
    check('old ini: defaults to HUD on and full radar', (c.state()['hud'], c.state()['radar']) == (1, 0) and bytes(c.e.fileb) == old)
    setv(c, 'hud', 0); restart(c); check('old ini: new keys written by the first change', c.state()['hud'] == 0 and b'\nHud=0\r' in bytes(c.e.fileb) and b'\nRadar=0\r' in bytes(c.e.fileb))
    print('load-order checks done')
print(ok[0], 'passed,', len(bad), 'failed')
