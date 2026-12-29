# Can word-level rules skip over the letters inside words? Letters become GDEF marks, rules use IgnoreMarks.
import subprocess
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib.tables._g_l_y_f import Glyph
f=TTFont('vendor/ibm-plex-mono/IBMPlexMono-Regular.ttf')
o=subset.Options(); o.layout_features=[]; o.hinting=False; o.glyph_names=True; o.drop_tables+=['meta']
s=subset.Subsetter(o); s.populate(unicodes=range(0x20,0x7f)); s.subset(f)
for t in('GSUB','GPOS','GDEF','DSIG'):
    if t in f: del f[t]
import string
A=list(string.ascii_letters); new=[a+'.m' for a in A]+[a+'.w' for a in A]+[a+'.N' for a in A]+['space.m']
order=list(f.getGlyphOrder())
for g in new: f['glyf'][g]=Glyph(); f['hmtx'][g]=(600,0)
f.setGlyphOrder(order+[g for g in new if g not in order])
c=lambda x,s='':'['+' '.join(g+s for g in x)+']'
fea=f'''languagesystem DFLT dflt; languagesystem latn dflt;
@L={c(A)}; @M={c(A,'.m')}; @W={c(A,'.w')}; @N={c(A,'.N')};
table GDEF {{ GlyphClassDef [{' '.join(order[1:])} @W @N], , [@M space.m], ; }} GDEF;
lookup toM {{ sub @L by @M; }} toM; lookup toN {{ sub @W by @N; }} toN; lookup MtoN {{ sub @M by @N; }} MtoN;
feature calt {{
 lookup start {{ ignore sub [@L @W] @L'; sub @L' by @W; }} start;
 lookup inner {{ sub @L by @M; }} inner;
 lookup sp {{ sub space by space.m; }} sp;
 lookup word {{ lookupflag IgnoreMarks; sub D.w' [M.w S.w]' lookup toN [M.w S.w]' lookup toN; sub D.w' [M.w S.w]' lookup toN; }} word;
 lookup spread {{ sub [@N] @M' lookup un; }} spread;
}} calt;'''
fea=fea.replace("lookup spread { sub [@N] @M' lookup un; } spread;","lookup spread { lookupflag 0; sub [@N] @M' lookup MtoN; } spread;\n lookup back { lookupflag 0; sub @W by @L; sub @M by @L; sub space.m by space; } back;")
addOpenTypeFeaturesFromString(f,fea); f.save('marks.ttf')
open('m.txt','w').write('Dear Mister Smith called\nDear Smithson, hi\nhello Dear  Maya\n')
for sh in('ot','coretext'): print(sh,subprocess.run(['hb-shape','--shaper='+sh,'--no-clusters','--text-file=m.txt','marks.ttf'],capture_output=True,text=True).stdout)
