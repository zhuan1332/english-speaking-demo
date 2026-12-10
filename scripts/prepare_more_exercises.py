"""Build cached exercises grounded in the downloaded public transcripts."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from config import settings
import httpx
slugs=['nasa-year','nasa-career','nasa-daily','nasa-station','nasa-suit','nasa-moon']
cfg=settings()
for slug in slugs:
    target=ROOT/'resources/video-library'/f'{slug}-exercises.json'
    if target.exists():continue
    rows=json.loads((target.parent/f'{slug}-segments.json').read_text(encoding='utf-8'))
    prompt='Create English listening exercises based ONLY on the supplied transcript. Return a JSON object with title (short Chinese title), subtitle (English title), relatedScenario (work), questions (4 objects each q Chinese question, answer Chinese answer, keys array of 5 short English/Chinese alternative keywords), expressions (6 arrays [exact contiguous English phrase from transcript, Chinese meaning]). Expressions should be useful conversational phrases, not science terms. Questions must ask what the video says, not assert current facts. Every answer must be supported by transcript. Return only JSON.'
    with httpx.Client(trust_env=False,timeout=120) as client:
        r=client.post('https://api.siliconflow.cn/v1/chat/completions',headers={'Authorization':'Bearer '+cfg['SILICONFLOW_API_KEY']},json={'model':cfg.get('SILICONFLOW_MODEL','deepseek-ai/DeepSeek-V4-Flash'),'messages':[{'role':'system','content':prompt},{'role':'user','content':json.dumps(rows,ensure_ascii=False)}],'enable_thinking':False,'max_tokens':4000})
    r.raise_for_status();raw=r.json()['choices'][0]['message']['content'].strip()
    if raw.startswith('```'):raw='\n'.join(raw.splitlines()[1:-1])
    data=json.loads(raw)
    assert len(data['questions'])==4 and len(data['expressions'])==6
    for phrase,meaning in data['expressions']:assert meaning and any(phrase.lower() in row['en'].lower() for row in rows),phrase
    target.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(slug,'exercises prepared',flush=True)
