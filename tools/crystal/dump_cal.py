import sys, pickle, glob
ini = open(sys.argv[2], 'rb').read()
xbe = sys.argv[1]
sys.argv = [sys.argv[0], xbe]
exec(open('/tmp/w/sim_restart.py').read())
c = Console(open(xbe,'rb').read(), 1280, 720)
c.ini = ini; c.boot(); e = c.e
mem = bytes(e.uc.mem_read(0x5D4000, 0x1000))
pickle.dump(mem, open('/tmp/w/cal.pkl','wb'))
print('mode', e.r32(0x5D408C), 'calib flag', e.r32(0x5D4FF0), 'globals', mem[0xD40:0xD54].hex())
import struct
for m in range(8):
    row = struct.unpack_from('<12h', mem, 0xE30 + m*0x18)
    print(m, row)
