from download_library import download
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json
root=Path(__file__).resolve().parents[1]/'resources/video-library'
candidates=json.loads((root/'ask-nasa-candidates.json').read_text(encoding='utf-8'))
selected=[('nasa-year',5),('nasa-career',21),('nasa-daily',29),('nasa-station',20),('nasa-suit',7),('nasa-moon',4)]
items=[(slug,candidates[i]['data'][0]['nasa_id']) for slug,i in selected]
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(download,items))
