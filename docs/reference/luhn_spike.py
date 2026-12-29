import random, subprocess, sys
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib.tables._g_l_y_f import Glyph
SRC='vendor/ibm-plex-mono/IBMPlexMono-Regular.ttf'
f=TTFont(SRC)
o=subset.Options(); o.layout_features=[]; o.hinting=False; o.glyph_names=True; o.notdef_outline=True
s=subset.Subsetter(o); s.populate(unicodes=range(0x20,0x7f)); s.subset(f)
for t in('GSUB','GPOS','GDEF','DSIG','meta'):
    if t in f: del f[t]
D='zero one two three four five six seven eight nine'.split()
new=[f'{d}.a' for d in D]+[f'{d}.b' for d in D]+[f'{d}.s{k}' for d in D for k in range(10)]+[f'{d}.T' for d in D]+['hyphen.c','space.c','hyphen.T','space.T']
order=f.getGlyphOrder()
for g in new:
    f['glyf'][g]=Glyph(); f['hmtx'][g]=(600,0)
f.setGlyphOrder(order+[g for g in new if g not in order])
dbl=lambda n:(2*n-9 if 2*n>9 else 2*n)
L=[]
A=L.append
A('languagesystem DFLT dflt; languagesystem latn dflt;')
A('@D=[%s]; @A=[%s]; @B=[%s]; @SEP=[hyphen space]; @SEPC=[hyphen.c space.c]; @T=[%s hyphen.T space.T];'%(' '.join(D),' '.join(d+'.a' for d in D),' '.join(d+'.b' for d in D),' '.join(d+'.T' for d in D)))
for k in range(10): A(f'@S{k}=[%s];'%' '.join(f'{d}.s{k}' for d in D))
A('@SALL=[%s];'%' '.join(f'@S{k}' for k in range(10)))
A('lookup toA {sub @D by @A;} toA; lookup toB {sub @D by @B;} toB; lookup sepc {sub @SEP by @SEPC;} sepc;')
for k in range(10):
    A(f'lookup add{k} {{')
    for i,d in enumerate(D):
        A(f'sub {d}.a by {d}.s{(k+i)%10}; sub {d}.b by {d}.s{(k+dbl(i))%10};')
    A(f'}} add{k};')
A('lookup toT {'); 
for d in D:
    for k in range(10): A(f'sub {d}.s{k} by {d}.T;')
A('sub hyphen.c by hyphen.T; sub space.c by space.T;} toT;')
def patt(sep):
    out=[]; 
    for i in range(9):
        if sep and i in(3,6): out.append(f"{sep}' lookup sepc")
        out.append("@D' lookup "+('toB' if i%2 else 'toA'))
    return ' '.join(out)
A('feature calt {')
A('lookup cand {')
for sep in('hyphen','space',None):
    plain=' '.join(x.split(' ')[0] for x in patt(sep).split("' lookup ") ) if 0 else None
    seq=[]
    for i in range(9):
        if sep and i in(3,6): seq.append(sep+"'")
        seq.append("@D'")
    seq=' '.join(seq)
    A(f'ignore sub @D {seq}; ignore sub {seq} @D;')
    A(f'sub {patt(sep)};')
A('} cand;')
A('lookup luhn {')
for k in range(10):
    A(f"sub @S{k} [@A @B]' lookup add{k}; sub @S{k} @SEPC [@A @B]' lookup add{k};")
A("sub [@A @B]' lookup add0;")
A('} luhn;')
A('lookup accept {')
A("sub @S0' lookup toT;")  if 0 else None
def full(sep,last):
    seq=[]
    for i in range(9):
        if sep and i in(3,6): seq.append("@SEPC' lookup toT")
        seq.append((last if i==8 else '@SALL')+"' lookup toT")
    return ' '.join(seq)
A('sub '+full(True,'@S0')+';'); A('sub '+full(False,'@S0')+';')
A('} accept;')
A('lookup clean {')
for d in D:
    for k in range(10): A(f'sub {d}.s{k} by {d};')
A('sub hyphen.c by hyphen; sub space.c by space;} clean;')
A('} calt;')
addOpenTypeFeaturesFromString(f,'\n'.join(x for x in L if x))
f.save('spike.ttf'); f.flavor='woff2'; f.save('spike.woff2')

def ok(ds): return sum(dbl(int(c)) if i%2 else int(c) for i,c in enumerate(ds))%10==0
random.seed(1); lines=[];want=[]
for n in range(3000):
    ds=[random.randint(0,9) for _ in range(9)]
    if n%2:
        t=sum(dbl(x) if i%2 else x for i,x in enumerate(ds[:8])); ds[8]=(-t)%10
    ds=''.join(map(str,ds)); sep=random.choice(['-',' ',''])
    t=sep.join((ds[:3],ds[3:6],ds[6:])); pre,post=random.choice([('',''),('SIN ',' ok'),('(',')'),('7',''),('','4'),('a','b')])
    lines.append(pre+t+post); v=ok(ds) and pre!='7' and post!='4'
    want.append('.'*len(pre)+('X' if v else '.')*len(t)+'.'*len(post))
open('t.txt','w').write('\n'.join(lines)+'\n')
for sh in('ot','coretext'):
    out=subprocess.run(['hb-shape','--shaper='+sh,'--no-positions','--no-clusters','--text-file=t.txt','spike.ttf'],capture_output=True,text=True)
    got=[''.join('X' if g.endswith('.T') else ('.' if '.' not in g else '?') for g in l.strip('[]').split('|')) for l in out.stdout.splitlines()]
    bad=[(l,w,g) for l,w,g in zip(lines,want,got) if w!=g]
    print(sh,len(got),'lines',len(bad),'mismatches; positives',sum('X' in w for w in want),bad[:4],out.stderr[:200])
import os; print({x:os.path.getsize(x) for x in('spike.ttf','spike.woff2')})
