"""Cipher-ad detector for OCR newspaper text. Parameters are fixed in PREREG (see PREREGISTRATION.md).
Pipeline per page:
  q = page OCR quality = share of tokens (len>=3) that are English words.  Page skipped if q < Q_MIN.
  Windows of W consecutive alphabetic tokens; a window is 'opaque' if at most MAX_DICT of its len>=3 tokens are
  English words. Overlapping opaque windows are merged into segments (extended token-wise while opaque).
  Segment kept if: letters >= MIN_LETTERS; IC >= IC_MIN; best per-char trigram log-prob over 9 languages <= LANG_MAX;
  mean token length in [2.5, 9]; share of tokens with digits/mixed junk <= 0.1 (computed on raw tokens)."""
import re,json,math,collections
PREREG=dict(Q_MIN=0.45,W=6,MAX_DICT=1,MIN_LETTERS=40,IC_MIN=0.050,LANG_MAX=-7.7319)   # LANG_MAX set by calibration
LM=json.load(open('data/langmodels.json')); PEN=json.load(open('data/english_letter_freq.json')); TRI=LM['trigram']; EN=set(LM['english_words'])
def tri_score(words,lang):
    m=TRI[lang]; fl=m['__floor__']; s=0; n=0
    for w in words:
        t=f' {w} '
        for i in range(len(t)-2): s+=m.get(t[i:i+3],fl); n+=1
    return s/max(1,n)
def best_lang(words): return max((tri_score(words,l),l) for l in TRI)
def ic(s):
    c=collections.Counter(s); n=len(s); return sum(v*(v-1) for v in c.values())/(n*(n-1)) if n>1 else 0
def segments(text,P=PREREG):
    raw=re.findall(r"\S+",text)
    toks=[(i,re.sub(r'[^A-Za-z]','',t).lower(),t) for i,t in enumerate(raw)]
    TOK=re.compile(r"^[\"'(\[]?[A-Za-z]+[.,;:!?'\")\]]*$")
    alpha=[x for x in toks if x[1] and TOK.match(x[2])]   # v2: letters with only leading/trailing punctuation
    big=[w for _,w,_ in toks if len(w)>=3]
    q=sum(w in EN for w in big)/max(1,len(big))
    if q<P['Q_MIN']: return q,[]
    W=P['W']; opaque=[False]*len(alpha)
    for s in range(0,len(alpha)-W+1):
        win=alpha[s:s+W]
        if sum(1 for _,w,_ in win if len(w)>=3 and w in EN)<=P['MAX_DICT']:
            for k in range(s,s+W): opaque[k]=True
    segs=[];cur=[]
    for k,x in enumerate(alpha):
        contiguous = cur and x[0]-cur[-1][0]<=2
        if opaque[k] and (not cur or contiguous): cur.append(x)
        else:
            if len(cur)>=W: segs.append(cur)
            cur=[x] if opaque[k] else []
    if len(cur)>=W: segs.append(cur)
    out=[]
    for sg in segs:
        words=[w for _,w,_ in sg]; letters=''.join(words)
        if len(letters)<P['MIN_LETTERS']: continue
        if sum(1 for w in words if len(w)==1)>0.2*len(words): continue            # v2: initials / abbreviations
        lo,hi=sg[0][0],sg[-1][0]; ctx=[w for i,w,_ in toks if (lo-40<=i<lo or hi<i<=hi+40) and len(w)>=3]
        lq=sum(w in EN for w in ctx)/max(1,len(ctx))
        if lq<0.6: continue                                                        # v2: local OCR quality
        f=dict(text=' '.join(r for _,_,r in sg),words=words,letters=len(letters),ic=ic(letters),
               mean_len=sum(map(len,words))/len(words),lang=best_lang(words),page_q=q,local_q=lq)
        out.append(f)
    return q,out
def profile_dist(words):
    s=''.join(words); c=collections.Counter(s); n=len(s); return sum(abs(c[k]/n-PEN[k]) for k in PEN)
def accept(f,P=PREREG):
    return (profile_dist(f['words'])>0.7821 and f['ic']>=P['IC_MIN'] and f['lang'][0]<=P['LANG_MAX'] and 2.5<=f['mean_len']<=9)
