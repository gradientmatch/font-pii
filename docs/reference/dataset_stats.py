import pyarrow.parquet as pq, ast, re, collections, csv
R='data/'
def load(s,n=None):
    t=pq.read_table(R+f'nemotron-pii/{s}-00000-of-00001.parquet',columns=['text','spans','locale','document_format'])
    if n: t=t.slice(0,n)
    out=[]
    for r in t.to_pylist():
        sp=r['spans']; sp=ast.literal_eval(sp) if isinstance(sp,str) else sp
        out.append((r['text'],sp,r['locale'],r['document_format']))
    return out
def merged(text,spans):
    n=sorted((s['start'],s['end']) for s in spans if s['label'] in('first_name','last_name'))
    m=[]
    for a,b in n:
        if m and re.fullmatch(r"[ \t]+(?:[A-Z]\.?[ \t]+)?",text[m[-1][1]:a]): m[-1]=(m[-1][0],b)
        else: m.append((a,b))
    return m
if __name__=='__main__':
    te=load('test'); tr=load('train')
    print('rows',len(tr),len(te))
    for name,d in(('test',te),('train',tr)):
        for lab,f in(('first2000',lambda d:d[:2000]),('first2000us',lambda d:[r for r in d if r[2]=='us'][:2000]),('first2000 unstructured',lambda d:[r for r in d if r[3]=='unstructured'][:2000])):
            x=f(d); print(name,lab,'merged names',sum(len(merged(r[0],r[1])) for r in x),'raw',sum(s['label'] in('first_name','last_name') for r in x for s in r[1]))
    c=collections.Counter(s['label'] for r in tr for s in r[1]); print(c.most_common(60))
    print('locale',collections.Counter(r[2] for r in tr),'has name',sum(any(s['label'] in('first_name','last_name') for s in r[1]) for r in tr))
    # vocab coverage
    F=set();L=[]
    for f in('male','female'): F|={l.split()[0].lower() for l in open(R+f'census-1990/dist.{f}.first')}
    L=[l.split()[0].lower() for l in open(R+'census-1990/dist.all.last')]
    q=collections.Counter()
    for f in('filles','garcons'):
        for row in csv.reader(open(R+f'quebec-first-names/{f}.csv',encoding='utf-8-sig')):
            if row[0]=='PRENOMS': continue
            q[row[0].lower()]+=sum(int(x) for x in row[1:] if x.isdigit())
    print('lists: census first',len(F),'last',len(L),'quebec first',len(q),q.most_common(8))
    tef=[s['text'] if 'text' in s else r[0][s['start']:s['end']] for r in te for s in r[1] if s['label']=='first_name']
    tel=[r[0][s['start']:s['end']] for r in te for s in r[1] if s['label']=='last_name']
    print('test first tokens',len(tef),'distinct',len(set(tef)),'last',len(tel),'distinct',len(set(tel)))
    trc=collections.Counter(r[0][s['start']:s['end']].lower() for r in tr for s in r[1] if s['label'] in('first_name','last_name'))
    tec=collections.Counter(x.lower() for x in tef+tel); T=sum(tec.values())
    for k in(500,1000,2000,4000,8000,16000,len(trc)):
        v={w for w,_ in trc.most_common(k)}; print('train top',k,'covers test name tokens %.3f'%(sum(n for w,n in tec.items() if w in v)/T))
    for k in(1000,5000,10000,20000,88799):
        v=set(L[:k])|F; print('census last top',k,'+ first: %.3f'%(sum(n for w,n in tec.items() if w in v)/T))
    print('not lower/upper pattern',sum(not re.fullmatch(r"[A-Z][a-z]+",x) for x in tef+tel)/len(tef+tel),[x for x in tef+tel if not re.fullmatch(r"[A-Z][a-z]+",x)][:40])
