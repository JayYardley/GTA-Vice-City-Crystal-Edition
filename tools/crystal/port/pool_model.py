import os,glob
def find(root,p):
    p=p.replace('\\','/').split('/'); cur=root
    for part in p[1:]:
        cur=os.path.join(cur,next(x for x in os.listdir(cur) if x.lower()==part.lower()))
    return cur
def pool(rev, base='/tmp/w/scm/'):
    rev = base + rev
    root=rev+'/data'; objs={l.replace(',',' ').split()[0].lower() for l in open(root+'/object.dat',errors='replace') if l.strip() and l[0] not in ';*'}
    models={}; ipls=[]
    for l in open(root+'/gta_vc.dat'):
        w=l.split()
        if len(w)>1 and w[0]=='IDE':
            sec=None
            for r in open(find(root,w[1]),errors='replace'):
                t=r.strip().rstrip(',')
                if t in('objs','tobj','weap','hier','cars','peds','path','2dfx','txdp','extra'): sec=t; continue
                if t=='end': sec=None; continue
                if sec in('objs','tobj','weap','hier') and t and t[0].isdigit():
                    f=[x.strip() for x in t.split(',')]; models[int(f[0])]=f[1].lower()
        if len(w)>1 and w[0]=='IPL': ipls.append(w[1])
    out=[]
    for p in ipls:
        if not p.lower().endswith('.ipl'): continue
        sec=None
        for r in open(find(root,p),errors='replace'):
            t=r.strip()
            if t=='inst': sec=t; continue
            if t=='end': sec=None; continue
            if sec=='inst' and t:
                f=[x.strip() for x in t.split(',')]; m=int(f[0])
                if m in models and models[m] not in objs: out.append((m,models[m],p.split('\\')[-1]))
    return out
