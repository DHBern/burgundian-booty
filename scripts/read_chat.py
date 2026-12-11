"""Read page images with a chat model (OpenAI-compatible API). One JSON line per page; pages already read are skipped.

  read_chat.py --images DIR --out FILE.jsonl --model ID --prompt FILE [--gemini | GPUSTACK_* in the environment] --max-usd X
"""
import argparse,base64,json,os,sys,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from openai import OpenAI
PRICES={"gemini-4-argon":(4.0,20.0),"gemini-4-carbon":(4.0,20.0),"gemini-3.8-flash":(0.75,3.75)}
a=argparse.ArgumentParser(); [a.add_argument(x) for x in('--images','--out','--model','--prompt','--keys')]
a.add_argument('--gemini',action='store_true'); a.add_argument('--max-usd',type=float,default=0); a.add_argument('--workers',type=int,default=4)
a.add_argument('--max-tokens',type=int,default=8192); a.add_argument('--ledger',help='jsonl files whose usd counts towards the cap',nargs='*',default=[])
a=a.parse_args()
if a.gemini:
    sys.path.insert(0,os.path.expanduser('~/agentic_historian/agentic_historian')); import config
    c=OpenAI(base_url=config.GEMINI_BASE_URL,api_key=config.GEMINI_API_KEY,timeout=300,max_retries=2)
    try:   # Gemini 4 native with cache writes off: from 12.01.2027 a write costs 1.25x input, a page is never read twice
        from gemini_native import NativeGemini; c=NativeGemini(c)
    except ImportError: print('WARNUNG: agentic_historian ohne gemini_native.py (PR #935) - Gemini 4 schreibt Cache, ab 12.01.2027 1.25x',file=sys.stderr)
else: c=OpenAI(base_url=os.environ['GPUSTACK_BASE_URL'],api_key=os.environ['GPUSTACK_API_KEY'],timeout=900,max_retries=2)
out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True); P=Path(a.prompt).read_text().strip()
rows=[json.loads(l) for l in out.read_text().splitlines()] if out.exists() else []
done={r['key'] for r in rows if not r.get('error')}
spent=[sum(r.get('usd',0) for f in {str(out),*a.ledger} if Path(f).exists() for r in map(json.loads,Path(f).read_text().splitlines()))]
lock=threading.Lock(); est=[.05]
want=set(Path(a.keys).read_text().split()) if a.keys else None
todo=[p for p in sorted(Path(a.images).glob('*.jpg')) if p.stem not in done and (want is None or p.stem in want)]
def one(p):
    with lock:
        if a.gemini and spent[0]+est[0]*a.workers>a.max_usd: return 'cap'
    t=time.time(); kw={}
    if a.gemini: kw['reasoning_effort']='low'
    elif 'qwen3.8' in a.model: kw['extra_body']={"chat_template_kwargs":{"enable_thinking":False},"repetition_penalty":1.03}
    try:
        r=c.chat.completions.create(model=a.model,max_tokens=a.max_tokens,messages=[{"role":"user","content":[{"type":"text","text":P},
          {"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+base64.b64encode(p.read_bytes()).decode()}}]}],**({} if a.gemini else {"temperature":0}),**kw)
        u=r.usage; o=max(u.completion_tokens or 0,(u.total_tokens or 0)-(u.prompt_tokens or 0)); pr=PRICES.get(a.model,(0,0))
        rec=dict(key=p.stem,text=(r.choices[0].message.content or '').strip(),finish=r.choices[0].finish_reason,model=a.model,served=r.model,tin=u.prompt_tokens,tout=o,usd=(u.prompt_tokens*pr[0]+o*pr[1])/1e6,s=round(time.time()-t,1))
        if rec['finish']=='length': rec['truncated']=True
    except Exception as e: rec=dict(key=p.stem,error=str(e)[:300])
    with lock:
        spent[0]+=rec.get('usd',0); est[0]=max(est[0],rec.get('usd',0))
        with out.open('a') as f: f.write(json.dumps(rec,ensure_ascii=False)+'\n')
        print(p.stem,rec.get('finish'),len(rec.get('text','')),rec.get('s'),f"{spent[0]:.3f}",rec.get('error','')[:150],flush=True)
with ThreadPoolExecutor(a.workers) as ex: res=list(ex.map(one,todo))
print('done',a.model,len(todo),'capped' if 'cap' in res else '',f'{spent[0]:.3f} USD')
