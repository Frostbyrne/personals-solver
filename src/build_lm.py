"""Build period-newspaper LMs from clean Herald OCR lines: quadgram log10 probs (26^4 float32, add-0.01 smoothing,
word-boundary-free letter stream) and word log10 frequencies (words with count>=2). usage: build_lm.py corpus.gz OUTDIR"""
import gzip,sys,re,numpy as np,collections,os
src,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
C=np.zeros(26**4,dtype=np.float64); wc=collections.Counter(); prev=[]
for line in gzip.open(src,'rt',errors='ignore'):
    ws=re.findall(r'[a-z]+',line.lower()); wc.update(ws)
    s=np.frombuffer(''.join(ws).encode(),dtype=np.uint8).astype(np.int64)-97
    if len(s)>=4: np.add.at(C,((s[:-3]*26+s[1:-2])*26+s[2:-1])*26+s[3:],1)
P=np.log10((C+0.01)/(C.sum()+0.01*26**4)).astype(np.float32); P.tofile(f'{out}/quad_period.f32')
N=sum(wc.values()); keep={w:c for w,c in wc.items() if c>=2 and len(w)<=30}
with open(f'{out}/words_period.tsv','w') as o:
    for w,c in sorted(keep.items(),key=lambda x:-x[1]): o.write(f'{w}\t{np.log10(c/N):.4f}\n')
print('letters',int(C.sum()),'tokens',N,'vocab kept',len(keep))
