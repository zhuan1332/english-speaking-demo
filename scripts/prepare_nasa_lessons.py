"""One-time translation of public NASA captions; cached, never called by learners."""
from pathlib import Path
import re,json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from config import settings
import httpx
def seconds(t):
    h,m,s=t.replace(',','.').split(':');return int(h)*3600+int(m)*60+float(s)
def segments(path):
    result=[];current=None
    for block in re.split(r'\n\s*\n',path.read_text(encoding='utf-8-sig').strip()):
        lines=block.splitlines();times=lines[1].split(' --> ')
        text=' '.join(lines[2:]).replace('>> ','').strip()
        start,end=map(seconds,times)
        if current and start-current['end']>2:
            result.append(current);current=None
        if current:current['en']+=' '+text;current['end']=end
        else:current={'en':text,'start':start,'end':end}
        if re.search(r'[.!?]["”]?$' ,text) or end-current['start']>18:
            result.append(current);current=None
    if current:result.append(current)
    return result
def main():
    cfg=settings();root=ROOT/'resources/video-library'
    for slug in (sys.argv[1:] or ['nasa-food','nasa-eating','nasa-scientist']):
        if (root/(slug+'-segments.json')).exists():
            print(slug,'existing edited segments preserved',flush=True);continue
        rows=segments(root/(slug+'.srt'))
        for start in range(0,len(rows),20):
            chunk=rows[start:start+20];cache=root/f'{slug}-translation-{start}.json'
            if cache.exists():zh=json.loads(cache.read_text(encoding='utf-8'))
            else:
                prompt='Translate these consecutive English video transcript segments into natural Simplified Chinese. Preserve all meaning and numbers. Some segments contain spoken disfluencies or unfinished sentences; translate in context without inventing facts. Return ONLY a JSON object mapping each input string ID to its Chinese translation string. Keep every input ID exactly once. Do not rewrite English or include explanations.'
                r=httpx.Client(trust_env=False).post('https://api.siliconflow.cn/v1/chat/completions',headers={'Authorization':'Bearer '+cfg['SILICONFLOW_API_KEY']},json={'model':cfg.get('SILICONFLOW_MODEL','deepseek-ai/DeepSeek-V4-Flash'),'messages':[{'role':'system','content':prompt},{'role':'user','content':json.dumps({str(i):x['en'] for i,x in enumerate(chunk)})}],'enable_thinking':False,'max_tokens':5000,'stream':False},timeout=90)
                if r.status_code!=200:raise RuntimeError('Translation provider HTTP '+str(r.status_code))
                data=r.json();choice=data['choices'][0]
                if choice['finish_reason']!='stop':raise RuntimeError('Truncated translation')
                text=choice['message']['content'].strip();text=re.sub(r'^```(?:json)?\s*|\s*```$','',text)
                parsed=json.loads(text)
                zh=[parsed[str(i)] for i in range(len(chunk))] if isinstance(parsed,dict) else parsed
                if len(zh)!=len(chunk) or not all(isinstance(x,str) and x.strip() for x in zh):raise RuntimeError('Translation count mismatch')
                cache.write_text(json.dumps(zh,ensure_ascii=False,indent=2),encoding='utf-8')
            for row,translation in zip(chunk,zh):row['zh']=translation
            print(slug,start,len(chunk),'translated',flush=True)
        (root/(slug+'-segments.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
