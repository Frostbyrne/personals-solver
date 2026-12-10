"""Clay (1881) real cipher ads with known readings -> data/bench_clay.jsonl. Readings: v7 simple-key decryptions with
rate>=0.8 (agony-ciphers results/clay_eval_v7.json) and the Fanny reciprocal series (key published, cyphersolver #1403)."""
import json,re
v7=json.load(open('/home/frost/agony/results/clay_eval_v7.json'))['detected']
t=open('data/clay/clay.txt',encoding='utf-8',errors='ignore').read()
parts=re.split(r'\n(\d{1,4})\.--_([^_]+)_\.?\n',t); ads={int(parts[i]):parts[i+2].strip() for i in range(1,len(parts)-2,3)}
out=[]
for n,h in v7.items():
    if h['rate']>=0.8: out.append(dict(id=f'clay{n}',family='simple:'+h['key'],ct=h['text'],plain=h['decryption']))
tb=str.maketrans('abcdefghijklmnopqrstuvwxyz','hijklmnabcdefguvwxyzopqrst')
for n in (466,467,520,539,753):
    cw=[re.sub('[^A-Za-z]','',w) for w in re.findall(r"[A-Za-z']+",ads[n]) if w not in ('THIRTEEN','THIRTEENTH')]; cw=[w for w in cw if w]
    out.append(dict(id=f'clay{n}',family='reciprocal-mono',ct=' '.join(cw),plain=' '.join(w.lower().translate(tb) for w in cw)))
with open('data/bench_clay.jsonl','w') as o:
    for r in out: o.write(json.dumps(r)+'\n')
print(len(out))
