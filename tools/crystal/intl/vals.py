# constants and variables Crystal reads must hold the same initial value at the address chosen on the target
import sys, io, contextlib, struct
sys.argv = ['x', '/tmp/w/P103.xbe', '/tmp/w/intl/_v.xbe']; sys.path.insert(0, '/tmp/w/port')
with contextlib.redirect_stdout(io.StringIO()):
    g = {'__name__': 'b'}; exec(compile(open('/tmp/w/port/build11.py').read(), 'build11.py', 'exec'), g)
import port
x0, x1 = port.x0, port.x1
n = bad = 0
for t, (u, how) in sorted(port.USED.items()):
    s0, s1 = x0.sec(t), x1.sec(u)
    if how in ('code', 'kernel ordinal') or s0['name'] == '.text': continue
    a = x0.bytes(t, 4) if x0.off(t) is not None else b'\0' * 4
    b = x1.bytes(u, 4) if s1 and x1.off(u) is not None else b'\0' * 4
    n += 1
    ptr = lambda v, x: bool(x.sec(struct.unpack('<I', v)[0]))
    if a != b and not (ptr(a, x0) and ptr(b, x1)):
        print("  %x -> %x [%s] %s -> %s %s" % (t, u, how, a.hex(), b.hex(), s1 and s1["name"]))
    if s1 and s0["name"] != s1["name"]: print('  SECTION %x %s -> %x %s [%s]' % (t, s0['name'], u, s1['name'], how))
print('  checked', n)
