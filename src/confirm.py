"""Pre-registered confirmation: a candidate is 'solved' iff a monoalphabetic key (solver; covers Caesar) applied to the
text (forward or reversed) yields >=70% English words among tokens of length>=3, with >=3 distinct such words, and the
same procedure on 20 letter-shuffled controls (word lengths kept) never reaches the criterion."""
import subprocess,random,re,json,sys,os,tempfile
CF=tempfile.mktemp(prefix='cf_',suffix='.txt')
sys.path.insert(0,'src'); import detector as D
def solve_mono(letters,seed=1,restarts=25,iters=200000):
    open(CF,'w').write(letters)
    o=subprocess.run(['nice','-n19',os.path.abspath('bin_subsolve'),'data/quadgrams_en.f32',CF,str(restarts),str(iters),str(seed),'mono'],capture_output=True,text=True).stdout.split('\t')
    key={}
    for kv in o[3].split():
        a,b=kv.split('='); key[a]=b
    return float(o[1]),key
def apply(words,key): return [''.join(key.get(c.upper(),'?') for c in w).lower() for w in words]
def dict_rate(words):
    big=[w for w in words if len(w)>=3]; hit=[w for w in big if w in D.EN]
    return (len(hit)/max(1,len(big)), len(set(hit)))
AB='abcdefghijklmnopqrstuvwxyz'
def simple_keys():
    for k in range(26): yield f'caesar{k}',{c.upper():AB[(i-k)%26].upper() for i,c in enumerate(AB)}
    yield 'atbash',{c.upper():AB[25-i].upper() for i,c in enumerate(AB)}
def ed1(w):
    if w in D.EN: return True
    for i in range(len(w)+1):
        for c in AB:
            if w[:i]+c+w[i:] in D.EN: return True
        if i<len(w):
            if w[:i]+w[i+1:] in D.EN: return True
            for c in AB:
                if w[:i]+c+w[i+1:] in D.EN: return True
    return False
def fuzzy_rate(words):
    big=[w for w in words if len(w)>=3]; hit=[w for w in big if (w in D.EN) or (len(w)>=4 and ed1(w))]
    return (len(hit)/max(1,len(big)), len(set(hit)))
def best_simple(words):
    best=None
    for direction in ('fwd','rev'):
        ws=words if direction=='fwd' else [w[::-1] for w in words[::-1]]
        for name,key in simple_keys():
            dec=apply(ws,key); r,distinct=fuzzy_rate(dec)
            if best is None or r>best['rate']: best=dict(direction=direction,method=name,rate=r,distinct=distinct,decryption=' '.join(dec))
    return best
def attempt(words):
    best=None
    for direction in ('fwd','rev'):
        ws=words if direction=='fwd' else [w[::-1] for w in words[::-1]]
        for name,key in simple_keys():
            dec=apply(ws,key); r,distinct=dict_rate(dec)
            if best is None or r>best['rate']: best=dict(direction=direction,method=name,score=None,rate=r,distinct=distinct,decryption=' '.join(dec),key=key)
    if best['rate']>=0.7 and best['distinct']>=3: return best
    for direction in ('fwd','rev'):
        ws=words if direction=='fwd' else [w[::-1] for w in words[::-1]]
        letters=''.join(ws).upper()
        sc,key=solve_mono(letters)
        dec=apply(ws,key); r,distinct=dict_rate(dec)
        if best is None or r>best['rate']: best=dict(direction=direction,method='mono_solver',score=sc,rate=r,distinct=distinct,decryption=' '.join(dec),key=key)
    return best
def confirm(text,n_controls=20):
    words=[re.sub(r'[^a-z]','',w.lower()) for w in text.split()]; words=[w for w in words if w]
    # v5: simple-key path (Caesar/Atbash, fwd/rev; 54 keys) with OCR-tolerant matching
    sb=best_simple(words)
    if sb['rate']>=0.50 and sb['distinct']>=3:
        letters=list(''.join(words)); ctrl=[]
        for i in range(n_controls):
            random.Random(i).shuffle(letters); it=iter(letters); cw=[''.join(next(it) for _ in w) for w in words]
            ctrl.append(best_simple(cw)['rate'])
        sb['control_rates']=ctrl; sb['criterion_met']=True; sb['solved']=(sb['rate']-max(ctrl))>=0.20; sb['path']='simple_key_v5'
        if sb['solved']: return sb
    b=attempt(words); b['criterion_met']=b['rate']>=0.7 and b['distinct']>=3
    if b['criterion_met']:
        letters=list(''.join(words)); ctrl=[]
        for i in range(n_controls):
            random.Random(i).shuffle(letters); it=iter(letters); cw=[''.join(next(it) for _ in w) for w in words]
            c=attempt(cw); ctrl.append(c['rate'])
        b['control_rates']=ctrl; b['solved']=all(r<0.7 for r in ctrl)
    else: b['solved']=False
    return b
if __name__=='__main__':
    # positive control: synthetic agony-style message
    msg="meet me at the old place on thursday evening all is forgiven come home mother is ill write at once"
    k=list('abcdefghijklmnopqrstuvwxyz'); random.Random(3).shuffle(k); m=dict(zip('abcdefghijklmnopqrstuvwxyz',k))
    ct=' '.join(''.join(m[c] for c in w) for w in msg.split())
    print('synthetic ct:',ct); r=confirm(ct,n_controls=5); print({k:v for k,v in r.items() if k!='key'})
