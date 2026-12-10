"""Common metric for new solver vs old battery: difflib similarity of chosen decryption (letters only) to plaintext >= 0.85.
usage: eval_sim.py new|old split N [lam pen]"""
import sys,os,json,random,difflib,collections
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,os.path.dirname(__file__)); sys.path.insert(1,'/home/frost/agony/src')
which,split,N=sys.argv[1],sys.argv[2],int(sys.argv[3]); lam=float(sys.argv[4]) if len(sys.argv)>4 else 1.0; pen=float(sys.argv[5]) if len(sys.argv)>5 else 3.0
items=[json.loads(l) for l in open(f'data/bench_{split}.jsonl')]; random.Random(7).shuffle(items); items=items[:N]
def sim(a,b): a=''.join(a.split()); b=''.join(b.split()); return difflib.SequenceMatcher(None,a,b,autojunk=False).ratio()
def one(it):
    if which=='new':
        import solve as S; best,_=S.solve(it['ct'],lam,pen,1.0); pt=best['pt']; fam=f"{best['mode']}{best['period']}"
    else:
        import battery as B
        r=B.solve(it['ct'],families=('simple','mono','poly')); p=max(r.values(),key=lambda x:(round(x['word_rate'],3),x['score'])); pt=' '.join(p['words']); fam=p['family']
    return dict(id=it['id'],family=it['family'],noise=it.get('noise',0),sim=round(sim(pt,it['plain']),3),chosen=fam)
if __name__=='__main__':
    out=[]
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(one,items): out.append(r)
    g=collections.defaultdict(lambda:[0,0])
    for r in out:
        for k in (r['family'].split(':')[0],f"noise{r['noise']}",'ALL'): g[k][0]+=r['sim']>=0.85; g[k][1]+=1
    summ={k:f'{a}/{b}' for k,(a,b) in sorted(g.items())}; print(json.dumps(dict(which=which,split=split,N=N,lam=lam,pen=pen,summary=summ)))
    json.dump(dict(summary=summ,rows=out),open(f'results/sim_{which}_{split}_{N}_{lam}_{pen}.json','w'))
