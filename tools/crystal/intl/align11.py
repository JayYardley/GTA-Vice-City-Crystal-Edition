# align stock 1.1 with another build:  align.py <target.xbe> <out.pkl>
import sys, pickle
sys.path.insert(0, '/tmp/w/r1')
src = open('/tmp/w/r1/align.py').read()
T = sys.argv[1]
src = src.replace("'../repo/source/Rev1/47A47B2B.xbe'", repr(T)).replace("'../repo/source/Rev0/34903733.xbe'", repr('/tmp/w/repo/source/Rev1/47A47B2B.xbe'))
src = src.split("if __name__=='__main__':")[0]
g = {'__name__': 'al'}; exec(src, g)
res = {}
for n in ('.text', 'D3D', 'XPP', 'DSOUND', 'XGRPH', 'D3DX'):
    A, B, a, b, pairs = g['run']([n])
    res[n] = (A, B, pairs)
    print(n, len(a), len(b), len(pairs), '%.2f%% / %.2f%%' % (100*len(pairs)/len(a), 100*len(pairs)/len(b)), flush=True)
pickle.dump(res, open(sys.argv[2], 'wb'))
