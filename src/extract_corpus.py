"""Stream a Chronicling America bulk-OCR batch (stdin) and write (a) clean English lines (>=90% dictionary tokens, >=6 tokens)
for language-model training, or (b) clean PERSONAL-column ads for benchmark plaintexts. Usage: extract_corpus.py lm|ads OUT MAXCHARS BUDGET_S"""
import sys,os,re,json,tarfile,time
sys.path.insert(0,os.path.dirname(__file__)); import personals as PS
mode,out,MAXC,BUD=sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4])
EN=PS.EN; o=open(out,'w'); n=0; T0=time.time()
def clean(line):
    ws=re.findall(r"[A-Za-z]+",line)
    if len(ws)<6: return False
    return sum(w.lower() in EN for w in ws)/len(ws)>=0.9
tf=tarfile.open(fileobj=sys.stdin.buffer,mode='r|bz2')
for m in tf:
    if n>=MAXC or time.time()-T0>BUD: break
    if not m.isfile() or not m.name.endswith('ocr.txt'): continue
    t=tf.extractfile(m).read().decode('utf-8','ignore')
    if mode=='lm':
        for para in re.split(r'\n\s*\n',t):
            for line in re.split(r'(?<=[.;!?])\s+',re.sub(r'-\n','',para).replace('\n',' ')):
                if clean(line): o.write(line.strip()+'\n'); n+=len(line)
    else:
        for col in PS.columns(t):
            for ad in PS.split_ads(col):
                a=re.sub(r'\s+',' ',ad)
                ws=re.findall(r"[A-Za-z]+",a)
                if 8<=len(ws)<=60 and sum(w.lower() in EN for w in ws)/len(ws)>=0.92: o.write(json.dumps(dict(path=m.name,ad=a))+'\n'); n+=len(a)
print('chars',n)
