"""Benchmark generator: plaintexts = clean Herald PERSONAL ads (batch held out from LM training), enciphered by family,
then OCR noise applied to the ciphertext. Writes data/bench_{dev,test}.jsonl (split by ad index, fixed seed)."""
import gzip,json,random,re,string,sys,os
sys.path.insert(0,os.path.dirname(__file__)); import noise as N
AB=string.ascii_lowercase
ads=[json.loads(l)['ad'] for l in gzip.open(sys.argv[1],'rt')]
rnd=random.Random(2026); rnd.shuffle(ads)
def words(a): return re.findall(r'[A-Za-z]+',a)
def enc(fam,ws,rnd):
    P=''.join(ws).lower(); key={}
    if fam=='caesar': k=rnd.randrange(1,26); c=P.translate(str.maketrans(AB,AB[k:]+AB[:k])); key=k
    elif fam=='atbash': c=P.translate(str.maketrans(AB,AB[::-1])); key='atbash'
    elif fam=='mono': k=list(AB); rnd.shuffle(k); c=P.translate(str.maketrans(AB,''.join(k))); key=''.join(k)
    else:
        per=rnd.randint(2,6); k=[rnd.randrange(26) for _ in range(per)]
        c=''.join(AB[(AB.index(ch)+k[i%per])%26] if fam=='vig' else AB[(k[i%per]-AB.index(ch))%26] for i,ch in enumerate(P)); key=dict(period=per,k=k)
    it=iter(c); return ' '.join(''.join(next(it) for _ in w) for w in ws),key
out={'dev':[], 'test':[]}; i=0
for split,rng in (('dev',range(0,150)),('test',range(150,len(ads)))):
    for j in rng:
        ws=[w.lower() for w in words(ads[j])]; L=sum(map(len,ws))
        if not 40<=L<=200: continue
        for fam in ('caesar','atbash','mono','vig','beau'):
            for p in (0.0,0.03,0.06):
                ct,key=enc(fam,ws,rnd); out[split].append(dict(id=f'{j}:{fam}:{p}',family=fam,noise=p,letters=L,plain=' '.join(ws),ct=N.ocr(ct,p,rnd),ct_clean=ct,key=key))
for s,v in out.items():
    with open(f'data/bench_{s}.jsonl','w') as o:
        for r in v: o.write(json.dumps(r)+'\n')
    print(s,len(v))
