import subprocess,time,os,random,string,sys
sys.path.insert(0,'.')
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib.tables._g_l_y_f import Glyph
R='data/census-1990/dist.all.last'
names=[l.split()[0].lower() for l in open(R)]; names=[n for n in names if 3<=len(n)<=14]
A=list(string.ascii_letters)
def make(k,out):
    f=TTFont('vendor/ibm-plex-mono/IBMPlexMono-Regular.ttf')
    o=subset.Options(); o.layout_features=[]; o.hinting=False; o.glyph_names=True; o.drop_tables+=['meta']
    s=subset.Subsetter(o); s.populate(unicodes=range(0x20,0x7f)); s.subset(f)
    for t in('GSUB','GPOS','GDEF','DSIG'):
        if t in f: del f[t]
    order=list(f.getGlyphOrder()); new=[a+x for x in('.w','.z','.N') for a in A]
    for g in new: f['glyf'][g]=Glyph(); f['hmtx'][g]=(600,0)
    f.setGlyphOrder(order+new)
    c=lambda x,s='':'['+' '.join(g+s for g in x)+']'
    rules='\n'.join("sub %s.w' lookup toN %s %s.z';"%(n[0].upper(),' '.join(ch+"'" for ch in n[1:-1]),n[-1]) for n in sorted(names[:k]))
    fea=f'''languagesystem DFLT dflt; languagesystem latn dflt; @L={c(A)}; @W={c(A,'.w')}; @N={c(A,'.N')}; @Z={c(A,'.z')};
lookup toN {{ sub @W by @N; }} toN;
feature calt {{ lookup start {{ ignore sub [@L @W] @L'; sub @L' by @W; }} start;
lookup end {{ ignore sub @L' @L; sub @L' by @Z; }} end;
lookup names {{ {rules} }} names; lookup back {{ sub @W by @L; sub @Z by @L; }} back; }} calt;'''
    addOpenTypeFeaturesFromString(f,fea if k else ''); f.save(out+'.ttf'); f.flavor='woff2'; f.save(out+'.woff2'); return os.path.getsize(out+'.woff2')
base=make(0,'d0'); print('base',base)
random.seed(1); txt=' '.join(random.choice(['the','office','called','Smith','Johnson','and','Zyq','order','about']) for _ in range(1000)); open('w.txt','w').write((txt+'\n')*50)
def t(font,sh):
    s=time.time(); subprocess.run(['hb-shape','--shaper='+sh,'--no-positions','--no-clusters','--text-file=w.txt',font],stdout=subprocess.DEVNULL); return (time.time()-s)/50*1000
b={sh:t('d0.ttf',sh) for sh in('ot','coretext')}
for k in(2000,8000,16000):
    sz=make(k,f'd{k}'); print(k,'names',sz-base,'bytes, %.1f per name'%((sz-base)/k),{sh:'%.2f ms/1000 words extra'%(t(f'd{k}.ttf',sh)-b[sh]) for sh in b})
