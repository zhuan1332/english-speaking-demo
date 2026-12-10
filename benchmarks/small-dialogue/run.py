"""Opt-in live evaluation. Uses synthetic inputs; no MySQL or user records."""
import argparse,json,sys,time,hashlib
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'backend'))
from scenarios import system_prompt
from ai import model_reply
from config import settings
p=argparse.ArgumentParser();p.add_argument('--label',required=True);p.add_argument('--suffix');p.add_argument('--split',choices=['dev','holdout','all'],default='dev');args=p.parse_args()
if not args.label.replace('-','').replace('_','').isalnum():raise SystemExit('Invalid label')
output=ROOT/(args.label+'.json')
if output.exists():raise SystemExit('Use a fresh label to preserve previous results')
cases=[c for c in json.loads((ROOT/'cases.json').read_text(encoding='utf-8')) if args.split=='all' or c['split']==args.split]
suffix=Path(args.suffix).read_text(encoding='utf-8') if args.suffix else ''
result={'label':args.label,'time':datetime.now(timezone.utc).isoformat(),'model':settings().get('SILICONFLOW_MODEL','deepseek-ai/DeepSeek-V4-Flash'),'split':args.split,'temperature':'provider default (not set)','max_tokens':240,'cases_sha256':hashlib.sha256((ROOT/'cases.json').read_bytes()).hexdigest(),'results':[]}
for case in cases:
 prompt=system_prompt(case['scene'])+suffix
 start=time.perf_counter()
 row={'id':case['id'],'system_prompt':prompt,'input':case['input'],'history':case['history']}
 try:
  response,usage=model_reply([{'role':'system','content':prompt}]+case['history']+[{'role':'user','content':case['input']}])
  row.update(output=response,usage=usage)
 except Exception as e:row['error']=str(getattr(e,'detail',type(e).__name__))
 row['seconds']=round(time.perf_counter()-start,3);result['results'].append(row)
 output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print(case['id'],json.dumps({k:v for k,v in row.items() if k in ['output','error','seconds']},ensure_ascii=True),flush=True)
