"""The saved spot in CrystalHD.ini, through the game's ini writer and a restart.   usage: test_spot.py crystal.xbe"""
import sys, struct, json
ARG = sys.argv[1]
from sim_restart import *
S = json.load(open('cheat_sym.json'))
SPOT = 0x668FF0
xbe = open(ARG, 'rb').read()
n = 0
def check(name, cond, detail=''):
    global n
    assert cond, (name, detail); n += 1; print('PASS', name)
def spot(e): return struct.unpack('<3i', bytes(e.uc.mem_read(SPOT, 12)))
def line(c): return [l for l in bytes(c.e.fileb).split(b'\r\n') if l.startswith(b'TeleportSpot=')]

c = Console(xbe); e = c.boot()
check('a new ini has an empty spot', line(c) == [b'TeleportSpot=+00000,+00000,+00000'] and spot(e) == (0, 0, 0), (line(c), spot(e)))
e.uc.mem_write(SPOT, struct.pack('<3i', 2242, -12669, 99))
e.call(S['SAVE_FN'], max_ins=2 * 10**7)
check('saved to the ini', e.reg(UC_X86_REG_EAX) == 1 and line(c) == [b'TeleportSpot=+02242,-12669,+00099'], line(c))
e = c.powercycle()
check('and back after a restart', spot(e) == (2242, -12669, 99), spot(e))
for bad in (b'+02242,-12669', b'abc', b'+1,+2,+3x', b''):
    c.ini = bytes(c.e.fileb).replace(b'+02242,-12669,+00099', bad); e = c.boot()
    check('a bad line %r is ignored' % bad, spot(e) == (0, 0, 0), spot(e))
    e.call(S['SAVE_FN'], max_ins=2 * 10**7)
    c.ini = bytes(c.e.fileb).replace(b'+00000,+00000,+00000', b'+02242,-12669,+00099'); c.e.fileb = bytearray(c.ini)
c.ini = bytes(c.e.fileb).replace(b'+02242,-12669,+00099', b'100, -200, 30'); e = c.boot()
check('spaces after the commas are not accepted', spot(e) == (0, 0, 0), spot(e))
c.ini = bytes(c.e.fileb).replace(b'100, -200, 30', b'100,-200,30'); e = c.boot()
check('a hand-written spot without signs or padding', spot(e) == (100, -200, 30), spot(e))
print(n, 'checks passed')
