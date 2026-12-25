# every game address Crystal uses whose counterpart was not unanimous, or breaks ranks with its neighbours
import sys, io, contextlib, os, bisect
sys.argv = ['x', '/tmp/w/P103.xbe', '/tmp/w/intl/_v.xbe']; sys.path.insert(0, '/tmp/w/port')
src = open('/tmp/w/port/build11.py').read()
with contextlib.redirect_stdout(io.StringIO()):
    g = {'__name__': 'b'}; exec(compile(src, 'build11.py', 'exec'), g)
import port
keys = sorted(port.data)
for t, (n, how) in sorted(port.USED.items()):
    if how != 'data': continue
    c = port.data[t]
    lo = [k for k in keys[max(0, bisect.bisect_left(keys, t) - 6):bisect.bisect_left(keys, t)] if t - k < 0x200 and len(port.data[k]) == 1]
    hi = [k for k in keys[bisect.bisect_right(keys, t):bisect.bisect_right(keys, t) + 6] if k - t < 0x200 and len(port.data[k]) == 1]
    near = [port.data[k].most_common(1)[0][0] - k for k in lo + hi]
    odd = near and (n - t) not in near
    if len(c) > 1 or odd:
        print('  %x -> %x %s%s' % (t, n, {hex(k): v for k, v in c.items()}, '  ODD (neighbours shift %s)' % sorted({hex(d) for d in near}) if odd else ''))
