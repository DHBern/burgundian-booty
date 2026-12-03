"""Claude reads the page images through the Claude Code CLI (no API key). Resumable; stops after 4 failures in a row (usage limit).
   read_claude.py IMAGES OUT.jsonl MODEL [--halves] [--keys a,b] [-j 3]"""
import argparse,json,subprocess,shutil,tempfile,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
a=argparse.ArgumentParser(); a.add_argument('img'); a.add_argument('out'); a.add_argument('model'); a.add_argument('--halves',action='store_true'); a.add_argument('--keys'); a.add_argument('-j',type=int,default=3); a=a.parse_args()
out=Path(a.out); P=Path('prompts/stabs_page_v1.md').read_text(); out.parent.mkdir(parents=True,exist_ok=True)
done={json.loads(l)['key'] for l in out.read_text().splitlines()} if out.exists() else set()
lock=threading.Lock(); fails=[0]
def one(p):
    if fails[0]>=6: return
    d=Path(tempfile.mkdtemp(prefix='stabs-'))
    if a.halves:
        im=Image.open(p); w,h=im.size
        b=[(0,0,int(w*.54),h),(int(w*.46),0,w,h)] if w>h else [(0,0,w,int(h*.54)),(0,int(h*.46),w,h)]
        for n,x in zip(('a.jpg','b.jpg'),b): im.crop(x).save(d/n,quality=90)
        shutil.copy(p,d/'page.jpg')
        msg=f"\n\nThe page is {d}/page.jpg; {d}/a.jpg and {d}/b.jpg show its {'left and right' if w>h else 'upper and lower'} half enlarged, with some overlap. Read all three with the Read tool. Transcribe the whole page once, following the enlarged halves; write what appears in both only once. Answer with the transcription only, nothing before or after it. If there is nothing to transcribe, answer only with the word LEER."
    else:
        shutil.copy(p,d/'page.jpg'); msg=f"\n\nThe page image is {d}/page.jpg. Read it with the Read tool, then answer with the transcription only, nothing before or after it. If there is nothing to transcribe, answer only with the word LEER."
    j=None
    for attempt in range(3):
      try:
        r=subprocess.run(['claude','-p','--model',a.model,'--effort','low','--allowedTools','Read','--tools','Read','--strict-mcp-config','--setting-sources','','--no-session-persistence','--system-prompt','You transcribe historical manuscript pages.','--output-format','json'],input=P+msg,capture_output=True,text=True,timeout=170,cwd=d); j=json.loads(r.stdout); break
      except Exception as e: print(p.stem,'retry',type(e).__name__,flush=True)
    shutil.rmtree(d,ignore_errors=True)
    if not j or j.get('is_error') or a.model not in j.get('modelUsage',{}):
        fails[0]+=1; print(p.stem,'FAIL',str((j or {}).get('result'))[:200],flush=True); return
    fails[0]=0; t=j['result'].strip(); t='' if t.strip('. ')=='LEER' else t
    with lock:
        with out.open('a') as f: f.write(json.dumps(dict(key=p.stem,text=t,model=a.model,halves=a.halves,s=j.get('duration_ms',0)/1000),ensure_ascii=False)+'\n')
        u=j['modelUsage'][a.model]; print(p.stem,len(t),j.get('duration_ms'),round(j.get('total_cost_usd',0),3),flush=True)
want=set(a.keys.split(',')) if a.keys else None
with ThreadPoolExecutor(a.j) as ex: list(ex.map(one,[p for p in sorted(Path(a.img).glob('*.jpg')) if p.stem not in done and (want is None or p.stem in want)]))
