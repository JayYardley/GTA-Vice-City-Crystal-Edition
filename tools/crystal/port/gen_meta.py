#!/usr/bin/env python3
"""Refresh port/funcs.pkl and port/asm.pkl for the build in /tmp/w.   gen_meta.py <Crystal-P38-HUD.xbe>"""
import sys, pickle, subprocess, hashlib
sys.path.insert(0, '/tmp/w')
import keystone
asm_seen, funcs = {}, set()
_asm = keystone.Ks.asm
def asm(self, code, addr=0, *a, **k):
    enc, n = _asm(self, code, addr, *a, **k)
    if enc and 0x11000 <= addr < 0x62E000: asm_seen[addr] = len(enc)
    return enc, n
keystone.Ks.asm = asm
# code symbols = those the compiler put in a .text section of the object (tables and strings land in .rodata)
code_names = set()
_call = subprocess.check_call
def check_call(cmd, *a, **k):
    r = _call(cmd, *a, **k)
    if cmd[0] == 'gcc' and '-c' in cmd:
        o = cmd[cmd.index('-o') + 1]
        code_names.clear()
        for l in _out(['objdump', '-t', o], text=True).splitlines():
            f = l.split()
            if len(f) >= 4 and f[-3].startswith('.text') and not f[-1].startswith('.'): code_names.add(f[-1])
    return r
_out = subprocess.check_output
def check_output(cmd, *a, **k):
    r = _out(cmd, *a, **k)
    if cmd[0] == 'nm':
        for l in r.splitlines():
            f = l.split()
            if len(f) == 3 and f[2] in code_names: funcs.add(int(f[0], 16))
    return r
subprocess.check_output = check_output
subprocess.check_call = check_call
import build_crystal
out = build_crystal.build(open(sys.argv[1], 'rb').read())
print('build md5', hashlib.md5(out).hexdigest(), '| functions', len(funcs), '| assembled blobs', len(asm_seen))
old = pickle.load(open('/tmp/w/port/funcs.pkl', 'rb'))
print('functions new %d, gone %d' % (len(funcs - old), len(old - funcs)))
pickle.dump(funcs, open('/tmp/w/port/funcs.pkl', 'wb'))
prev = pickle.load(open('/tmp/w/port/asm.pkl', 'rb'))
print('blobs new', [hex(a) for a in sorted(set(asm_seen) - set(prev))][:12], 'gone', len(set(prev) - set(asm_seen)))
pickle.dump(asm_seen, open('/tmp/w/port/asm.pkl', 'wb'))
