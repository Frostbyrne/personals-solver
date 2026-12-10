"""Evaluate solver on a benchmark split: recall = >=80% plaintext words exactly right. usage: evaluate.py split N lam pen effort [old]"""
import sys,os,json,random,collections
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,os.path.dirname(__file__)); import solve as S
split,N,lam,pen,eff=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5])
items=[json.loads(l) for l in open(f'data/bench_{split}.jsonl')]; random.Random(7).shuffle(items); items=items[:N]
def acc(pt,plain):
    a=pt.split(); b=plain.split(); return sum(x==y for x,y in zip(a,b))/len(b)
AB='abcdefghijklmnopqrstuvwxyz'
def apply_key(best,ct):
    s=''.join(ct.split()); k=best['key'].lower()
    if best['mode']=='mono': return ''.join(k[AB.index(c)] for c in s)
    p=best['period']; ks=[AB.index(c) for c in k]
    if best['mode']=='vig': return ''.join(AB[(AB.index(c)-ks[i%p])%26] for i,c in enumerate(s))
    return ''.join(AB[(ks[i%p]-AB.index(c))%26] for i,c in enumerate(s))
def one(it):
    best,_=S.solve(it['ct'],lam,pen,eff)
    dec=apply_key(best,it['ct_clean']); pl=''.join(it['plain'].split())
    kacc=sum(a==b for a,b in zip(dec,pl))/len(pl)
    return dict(id=it['id'],family=it['family'],noise=it['noise'],letters=it['letters'],acc=round(kacc,3),word_acc=round(acc(best['pt'],it['plain']),3),chosen=f"{best['mode']}{best['period']}")
if __name__=='__main__':
    out=[]
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(one,items): out.append(r)
    g=collections.defaultdict(lambda:[0,0])
    for r in out:
        for k in (r['family'],f"noise{r['noise']}",'len<80' if r['letters']<80 else 'len80-140' if r['letters']<140 else 'len140+','ALL'): g[k][0]+=r['acc']>=0.9; g[k][1]+=1
    summ={k:f'{a}/{b}' for k,(a,b) in sorted(g.items())}; print(json.dumps(dict(split=split,N=N,lam=lam,pen=pen,effort=eff,summary=summ)))
    json.dump(dict(summary=summ,rows=out),open(f'results/eval_{split}_{N}_{lam}_{pen}_{eff}.json','w'))
