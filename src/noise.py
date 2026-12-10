"""OCR-noise model for printed ciphertext: per-letter error with probability p; 80% substitution by a visually confusable
letter (table below), 10% random letter, 10% deletion. Case preserved."""
import random
CONF={'a':'eos','b':'hl','c':'eo','d':'cl','e':'ca','f':'t','g':'q','h':'bn','i':'lt','j':'i','k':'h','l':'it','m':'n','n':'um','o':'ce','p':'b','q':'g','r':'n','s':'a','t':'fl','u':'n','v':'y','w':'v','x':'z','y':'v','z':'x'}
def ocr(text,p,rnd):
    out=[]
    for ch in text:
        if ch.isalpha() and rnd.random()<p:
            r=rnd.random(); lo=ch.lower()
            if r<0.8: c=rnd.choice(CONF[lo])
            elif r<0.9: c=rnd.choice('abcdefghijklmnopqrstuvwxyz')
            else: continue
            out.append(c.upper() if ch.isupper() else c)
        else: out.append(ch)
    return ''.join(out)
