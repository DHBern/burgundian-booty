"""CER of each reader on the pages with a reference; disagreement between readers on all test pages."""
import json,re,sys,unicodedata,itertools
from pathlib import Path
from rapidfuzz.distance import Levenshtein as L
D=Path(sys.argv[1] if len(sys.argv)>1 else 'docs/test/lesungen')
def fold(t):
    t=re.sub(r'\[\[|\]\]|\(\(|\)\)','',t); t=re.sub(r'-\s*\n\s*','',t)
    t=t.lower().replace('ſ','s').replace('ß','s').replace('℔','lib').replace('₰','d').replace('lb.','lib').replace('uͦ','uo')
    t=re.sub(r'\b(libr?|lb|pfund)\b','lib',t); t=unicodedata.normalize('NFD',t); t=re.sub(r'[̀-ͯ]','',t)
    t=re.sub(r'uo|ue','u',t); t=re.sub(r'oe','o',t); t=re.sub('ae','a',t)
    t=re.sub(r'[vw]','u',t).replace('j','i').replace('y','i'); t=re.sub(r'\b(it|itt)\b\.?','item',t)
    t=re.sub(r'[^a-z0-9 \n]',' ',t); t=re.sub(r'ss+','s',t); t=re.sub(r'(?<![0-9])1(?![0-9])','i',t); return re.sub(r'\s+','',t)
refs={p.stem:fold(p.read_text()) for p in Path(sys.argv[2] if len(sys.argv)>2 else 'docs/test/referenz_abschrift').glob('*.txt')}
R={}
for f in sorted(D.glob('*.jsonl')):
    R[f.stem]={r['key']:r for r in map(json.loads,f.read_text().splitlines()) if not r.get('error')}
if __name__=='__main__':
    ks=sorted(refs); print(f"{'':34}"+' '.join(k[-4:].rjust(6) for k in ks)+'  total  empty/trunc')
    rows=[]
    for m,r in R.items():
        e=n=0; c=[]
        for k in ks:
            t=fold(r.get(k,{}).get('text','')); d=L.distance(t,refs[k]); e+=d; n+=len(refs[k]); c.append(d/len(refs[k]))
        rows.append((e/n,m,c,sum(not x.get('text') for x in r.values()),sum(bool(x.get('truncated')) for x in r.values()),len(r)))
    for t,m,c,em,tr,n in sorted(rows): print(f"{m:34}"+' '.join(f'{x:6.1%}' for x in c)+f'  {t:6.1%}  {em}/{tr} of {n}')
