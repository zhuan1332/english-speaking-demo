"""Download public NASA learning candidates; never import into active lessons."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import httpx,json
ROOT=Path(__file__).resolve().parents[1]/'resources/video-library'
ITEMS=[('nasa-food','What Do Astronauts Eat In Space'),('nasa-scientist','SS_SpaceFoodScientist_Final_Social'),('nasa-eating','jsc2025m000036_How_To_Eat_In_Space_251124')]
def download(item):
    slug,id=item
    with httpx.Client(trust_env=False,timeout=45,follow_redirects=True) as c:
        r=c.get('https://images-api.nasa.gov/asset/'+id);r.raise_for_status()
        urls=[x['href'].replace('http:','https:',1) for x in r.json()['collection']['items']]
        url=next(u for u in urls if u.endswith('~small.mp4'))
        for u,name in [(url,slug+'-original.mp4')]+[(u,slug+'.srt') for u in urls if u.endswith('.srt')][:1]:
            target=ROOT/name
            if target.exists():continue
            with c.stream('GET',u) as response:
                response.raise_for_status()
                with target.with_suffix('.part').open('wb') as f:
                    for chunk in response.iter_bytes():f.write(chunk)
            target.with_suffix('.part').replace(target)
        metadata={'id':slug,'nasaId':id,'source':'https://images.nasa.gov/details/'+id,'downloadUrl':url,'status':'downloaded-awaiting-visual-review','imported':False}
        (ROOT/(slug+'-source.json')).write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
        print(slug,'downloaded',flush=True)
ROOT.mkdir(parents=True,exist_ok=True)
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(download,ITEMS))
