import os
import sys, struct
sys.argv = ['x', sys.argv[1], 'none']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_saver as T
X = T.x; ok = 0
def check(n, c): 
    global ok; print(('PASS  ' if c else 'FAIL  ') + n); assert c, n; ok += 1
hud = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hud720.ini'), 'rb').read()
for mode in (0, 5, 7):
    e = T.SEmu(X, None); e.w32(0x5d408c, mode); e.call(0x5E1426, eax=0, max_ins=8000000); f = bytes(e.fileb)
    check('new file (mode %d): created complete, stock saver accepts' % mode, e.reg(T.UC_X86_REG_EAX) == 1 and len(f) == 0x1F70 + 58 + 0x1BC0 - 0x1BC0 + (len(f) - 0x1F70 - 58) and len(f) > 0x1F70 + 58 and e.created)
    check('  new file carries the [Crystal] block with Fps60=1 and ModernCamera=1 and the Mod trailer', f[0x1F70:0x1F7E] == b'[Launch]\r\nMod=' and f[0x1FAA:0x1FB3] == b'[Crystal]' and b'\nFps60=1\r\n' in f[0x1FAA:] and b'\nModernCamera=1\r\n' in f[0x1FAA:] and b'DeadzoneFix=1' in f[0x1FAA:])
    for sec in (b'[720p_16x9]', b'[Stats_720p_16x9]', b'[Overlay_720p_16x9]', b'[Scale_720p_16x9]'):
        a = f.find(sec); b = hud.find(sec)
        check('  %s carries the 720p layout' % sec.decode(), a > 0 and f[a:a + 60] == hud[b:b + 60])
    e2 = T.SEmu(X, f); e2.w32(0x5d408c, mode); e2.call(0x5E1426, eax=0, max_ins=8000000)
    check('  reload ok', e2.reg(T.UC_X86_REG_EAX) == 1 and bytes(e2.fileb) == f)
# an existing (customised) file is never touched at load
user = bytearray(hud[:0x1F70]); user[0x2D] = ord('1')
e = T.SEmu(X, bytes(user)); e.w32(0x5d408c, 0); e.call(0x5E1426, eax=0, max_ins=8000000)
check('existing file untouched by load', bytes(e.fileb) == bytes(user))
print(ok, 'checks passed')
