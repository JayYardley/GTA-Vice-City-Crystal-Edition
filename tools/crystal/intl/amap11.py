# the 1.1 -> target address map (amap.py with 1.1 as the starting build)
import sys, pickle
sys.path.insert(0, '/tmp/w/port')
import amap
amap.x0 = amap.XBE(open('/tmp/w/repo/source/Rev1/47A47B2B.xbe', 'rb').read())
code, data = amap.build()
pickle.dump((dict(code), dict(data)), open(amap.AMAP, 'wb'))
print('code', len(code), 'data', len(data))
