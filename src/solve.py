"""Solve one word-divided ciphertext with wordsa across families; select by penalised score.
families: mono (26 params), vig/beau periods 1..8 (period params). select = argmax(score - PEN_PARAM*params)."""
import subprocess,os,tempfile,re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q=os.path.join(ROOT,'data/quad_period.f32'); WD=os.path.join(ROOT,'data/words_period.tsv'); BIN=os.path.join(ROOT,'bin_wordsa')
def run(ct,mode,per,lam,restarts,sweeps,seed):
    with tempfile.NamedTemporaryFile('w',suffix='.txt',delete=False) as f: f.write(ct); fn=f.name
    try: o=subprocess.run(['nice','-n19',BIN,Q,WD,fn,mode,str(per),str(lam),str(restarts),str(sweeps),str(seed)],capture_output=True,text=True,timeout=900).stdout.strip().split('\t')
    finally: os.unlink(fn)
    return dict(mode=mode,period=per,score=float(o[0]),pt=o[2],key=o[3])
def norm(ct): return ' '.join(w for w in (re.sub('[^a-z]','',x.lower()) for x in ct.split()) if w)
def solve(ct,lam=0.5,pen=1.0,effort=1.0,seed=1,families=('mono','vig','beau'),maxper=8):
    ct=norm(ct); res=[]
    if 'mono' in families: res.append(run(ct,'mono',0,lam,max(1,int(4*effort)),int(600*effort),seed))
    for m in ('vig','beau'):
        if m in families:
            for p in range(1,maxper+1):
                if len(ct.replace(' ',''))<5*p: break
                res.append(run(ct,m,p,lam,max(1,int(2*effort)),int(300*effort),seed))
    for r in res: r['params']=26 if r['mode']=='mono' else r['period']; r['sel']=r['score']-pen*r['params']
    return max(res,key=lambda r:r['sel']),res
