"""Verification per FROZEN.md protocol: survivors of the screen -> C1/C2 with 30 controls (20 letter-shuffled,
10 type-shuffled), solved by the frozen batch solver. usage: verify_new.py screen_files... > verified.jsonl"""
import sys,subprocess,random,json,re,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN=[os.path.join(ROOT,'bin_wordsa_batch'),os.path.join(ROOT,'data/quad_period.f32'),os.path.join(ROOT,'data/words_period.tsv'),'2.0','3.0']
pool={l.split('\t',1)[0]:l.rstrip('\n').split('\t',1)[1] for l in open(os.path.join(ROOT,'data/pool.tsv'))}
def words(t): return [w for w in (re.sub('[^a-z]','',x.lower()) for x in t.split()) if w]
def shuf(t,i):
    ws=words(t); L=list(''.join(ws)); random.Random(1000+i).shuffle(L); it=iter(L); return ' '.join(''.join(next(it) for _ in w) for w in ws)
def tshuf(t,i):
    ws=words(t); ty=list(dict.fromkeys(ws)); L=list(''.join(ty)); random.Random(5000+i).shuffle(L); it=iter(L); m={x:''.join(next(it) for _ in x) for x in ty}; return ' '.join(m[w] for w in ws)
def batch(lines,eff):
    o=subprocess.run(['nice','-n19']+BIN+[str(eff),'8','1'],input=''.join(f'{i}\t{t}\n' for i,t in lines),capture_output=True,text=True).stdout
    out={}
    for l in o.splitlines():
        f=l.split('\t')
        if len(f)>=7: out[f[0]]=dict(family=f[1],score=float(f[2]),sel=float(f[3]),rate=float(f[4]),pt=f[5],key=f[6])
    return out
def identity(t,r):
    if r['family'].startswith('vig') and set(r['key'])<={'A'}: return True
    cw=words(t); pw=r['pt'].split(); return sum(a==b for a,b in zip(cw,pw))>=0.5*len(cw)
def nlet(t): return len(''.join(words(t)))
surv=[]
for f in sys.argv[1:]:
    for l in open(f):
        x=l.rstrip('\n').split('\t')
        if len(x)<7: continue
        r=dict(family=x[1],score=float(x[2]),sel=float(x[3]),rate=float(x[4]),pt=x[5],key=x[6])
        if r['rate']>=0.6 and not identity(pool[x[0]],r): surv.append((x[0],r))
SH,NS=(int(x) for x in os.environ.get('SHARD','0/1').split('/')); surv=surv[SH::NS]
print('survivors (this shard)',len(surv),file=sys.stderr)
for cid,r0 in surv:
    t=pool[cid]; real=batch([('real',t)],1.0).get('real',r0); n=nlet(t)
    rec=dict(id=cid,text=t,family=real['family'],key=real['key'],plaintext=real['pt'],rate=real['rate'],score_pl=round(real['score']/n,4))
    if identity(t,real) or real['rate']<0.6: rec.update(stage='real_fails',passed=False); print(json.dumps(rec),flush=True); continue
    ctrl=batch([(f's{i}',shuf(t,i)) for i in range(20)]+[(f't{i}',tshuf(t,i)) for i in range(10)],0.25)
    cs=max(c['score'] for c in ctrl.values())/n; cr=max(c['rate'] for c in ctrl.values())
    c1=rec['score_pl']-cs>=0.15; c2=real['rate']-cr>=0.3
    rec.update(ctrl_max_score_pl=round(cs,4),ctrl_max_rate=cr,C1=c1,C2=c2,passed=c1 and c2,stage='controls'); print(json.dumps(rec),flush=True)
