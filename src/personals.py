"""Extract ads from PERSONAL columns of a page's OCR and flag non-English ads (candidate ciphers).
flag: >=6 alphabetic tokens, >=30 letters, exact English-word rate (tokens >=3 letters) <= 0.30 within the ad's longest
non-English run, and run length >= 6 tokens. Context-only detector; family-agnostic (battery decides)."""
import re,json,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EN=set(json.load(open(os.path.join(ROOT,'data/langmodels.json')))['english_words'])
HEAD=re.compile(r'(?mi)^.{0,15}P\W?[EBR]\W?[RKB]\W?[S5\$]\W?[O0Q]\W?[NH]\W?[A4]\W?[L1I]\W?[S5]?\b.{0,15}$')
NEXT=re.compile(r'(?m)^\W{0,3}(MATRIMONIAL|LOST AND FOUND|SPECIAL NOTICES|BOARDERS WANTED|HELP WANTED|SITUATIONS WANTED|AMUSEMENTS|DRY GOODS|REAL ESTATE|SALES AT AUCTION)\W{0,4}$')
def columns(text):
    out=[]
    for m in HEAD.finditer(text):
        s=m.end(); n=NEXT.search(text,s); e=min(n.start() if n else len(text),s+25000); out.append(text[s:e])
    return out
def split_ads(col):
    return [a.strip() for a in re.split(r'\n(?=[A-Z][A-Za-z0-9 .,&\'*]{0,30}\.?\s*[-—?]{1,2})',col) if a.strip()]
def tok(a): return [(t,re.sub('[^a-z]','',t.lower())) for t in re.findall(r'\S+',re.sub(r'[-—]+',' ',a))]
def flag(ad):
    ts=[(raw,w) for raw,w in tok(ad) if w and re.fullmatch(r"[\"'(]?[A-Za-z]+[.,;:!?'\")]*",raw)]
    best=[];cur=[]
    for raw,w in ts:
        if len(w)>=3 and w in EN and not (raw.isupper() and len(w)<=2):
            if len(cur)>len(best): best=cur
            cur=[]
        else: cur.append((raw,w))
    if len(cur)>len(best): best=cur
    # windows [i,j): >=6 tokens, <=80 tokens, >=5 big tokens, English rate <=0.30, >=30 letters; pick longest (first on ties)
    ws=[w for _,w in ts]; n=len(ws); bestw=None
    cb=[0];ce=[0];cl=[0]
    for w in ws:
        b=len(w)>=3; cb.append(cb[-1]+b); ce.append(ce[-1]+(b and w in EN)); cl.append(cl[-1]+len(w))
    for i in range(n):
        for j in range(min(n,i+80),i+5,-1):
            if bestw is not None and j-i<=bestw[1]-bestw[0]: break
            nb=cb[j]-cb[i]
            if nb<5: continue
            r=(ce[j]-ce[i])/nb
            if r<=0.30 and cl[j]-cl[i]>=30: bestw=(i,j,r); break
    if not bestw: return None
    i,j,r=bestw; return dict(text=' '.join(raw for raw,_ in ts[i:j]),rate=round(r,3),n_tokens=j-i)
def scan(text):
    out=[]
    for col in columns(text):
        for ad in split_ads(col):
            f=flag(ad)
            if f: f['ad']=ad[:600]; out.append(f)
    return out

# v2 (heading-free): every short block (ad-sized) on the page; flag if the non-English window covers >=50% of block tokens
def blocks(text):
    return [b.strip() for b in re.split(r'\n(?=[A-Z][A-Za-z0-9 .,&\'*]{0,30}\.?\s*[-—?]{1,2})|\n\s*\n',text) if b.strip()]
def scan2(text,max_tokens=120,min_cover=0.5):
    out=[]
    for b in blocks(text):
        nt=len(re.findall(r'\S+',b))
        if nt>max_tokens or nt<6: continue
        f=flag(b)
        if f and f['n_tokens']/nt>=min_cover: f['ad']=b[:600]; f['cover']=round(f['n_tokens']/nt,2); out.append(f)
    return out

# A2 candidate rule (FIRST_DECRYPTIONS_PREREG.md amendment A2): union of column rule and block rule with token-cleanliness filter
def _fz(t):
    import confirm as C
    ws=[re.sub('[^a-z]','',w.lower()) for w in t.split()]; return C.fuzzy_rate([w for w in ws if len(w)>=3])[0]
def _clean(t):
    ws=[re.sub(r"[^A-Za-z]","",w) for w in t.split()]; ws=[w for w in ws if w]
    if not ws: return 1,1
    return sum(1 for w in ws if not (w.isupper() or w.islower() or (w[0].isupper() and w[1:].islower())))/len(ws), sum(1 for w in ws if len(w)==1)/len(ws)
def scan_a2(text):
    out={}; 
    for rule,hs,fzmax,cov in (('col',scan(text),0.4,0.0),('blk',scan2(text),0.3,0.7)):
        for h in hs:
            if h.get('cover',1.0)<cov: continue
            m,s=_clean(h['text'])
            if m>0.1 or s>0.3: continue
            fz=_fz(h['text'])
            if fz>fzmax: continue
            h.update(rule=rule,fuzzy=round(fz,3)); out.setdefault(h['text'],h)
    return list(out.values())
