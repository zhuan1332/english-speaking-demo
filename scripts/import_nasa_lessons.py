"""Publish reviewed bilingual captions and copy original media into this demo."""
from pathlib import Path
import json,shutil,subprocess
ROOT=Path(__file__).resolve().parents[1];library=ROOT/'resources/video-library'
def question(q,answer,keys):return dict(q=q,answer=answer,keys=keys)
CONFIG={
 'nasa-food':dict(title='宇航员在太空吃什么？',subtitle='What do astronauts eat in space?',relatedScenario='meal',questions=[
  question('为什么空间站经常用薄饼代替面包？','薄饼不容易掉渣，也耐储存；面包碎屑在失重环境中会带来问题。',['crumb','碎屑','掉渣','面包屑']),
  question('宇航员喜欢用什么给食物增加风味？','辣酱、咖喱等味道较浓的食物或调味品。',['hot sauce','curry','curries','辣酱','咖喱']),
  question('面向更远的月球和火星任务，食物至少要稳定储存多久？','至少五年，同时仍然安全、有营养且好吃。',['five','5','五年']),
  question('NASA 为什么会请地面的人试吃研发中的食品？','确保食物好吃，让乘员在长期任务中仍愿意持续食用。',['taste','tasty','eat','口味','好吃','愿意','长期'])],expressions=[('it turns out','结果发现；事实证明'),('spice things up','增添趣味或风味'),('a daily staple','日常必备；主食'),('last up to','最长可保存／持续'),('a limited supply of','数量有限的……'),('can only do so much','能起的作用也有限')]),
 'nasa-eating':dict(title='如何在太空吃饭',subtitle='How to eat in space',relatedScenario='meal',questions=[
  question('宇航员去食品实验室主要做什么？','试吃太空食品，并对自己的喜好进行评价。',['sample','try','taste','试吃','品尝','评价']),
  question('食品除了提供营养，还对乘员有什么作用？','提升士气；一起吃饭也能增进团队联系和团聚感。',['morale','together','士气','联系','团聚']),
  question('猎户座飞船上怎样把食物加热？','使用公文包式食物加热器，让食品袋接触中央加热板；需要复水的食物先加饮用水。',['warmer','heater','加热器','加热板','加水']),
  question('他们为什么觉得一起吃饭有意义？','一起分享食物像家人团聚，代表陪伴与共同生活的联系。',['family','together','share','家人','一起','分享','陪伴'])],expressions=[('warm this stuff up','把这些东西加热'),('meet the needs of','满足……的需要'),('well balanced diet','均衡饮食'),('on your own','自己独立地'),('break bread together','一起吃饭；共享一餐'),('out of the ordinary','不同寻常的')]),
 'nasa-scientist':dict(title='走近太空食品科学家',subtitle='Surprisingly STEM: Space Food Scientist',relatedScenario='work',questions=[
  question('太空食物需要满足哪些基本要求？','安全、营养、好吃，并适应微重力环境和长期储存。',['safe','nutrition','microgravity','安全','营养','微重力','好吃']),
  question('冻干处理为什么有用？吃之前需要做什么？','去除大部分水分使食物变轻；吃之前加水复原，必要时加热或等待吸水。',['water','light','hydrate','水','轻','复原','加热']),
  question('视频中，空间站和火星任务分别以多长保质期为目标？','空间站目标为三年，火星任务为五到七年。',['three','3','三年','five','seven','五到七','5','7']),
  question('为什么要把盐溶在水中再送到太空？','干燥颗粒会漂浮并干扰设备，液体盐更适合微重力环境。',['float','equipment','漂浮','设备','颗粒']),
  question('科学家给对 STEM 领域缺乏信心的人什么建议？','找到真正兴趣，坚持努力，勇于尝试，不要过早怀疑自己的潜力。',['try','passion','hard','兴趣','努力','尝试','潜力'])],expressions=[('ready to eat','可以直接食用的；即食的'),('heat it up','把它加热'),('shelf life','保质期'),('too good to be true','好得令人难以置信'),('Give it a shot','试试看'),('true potential','真正的潜力')])
}
def main():
    for path in library.glob('*-exercises.json'):
        CONFIG[path.name.removesuffix('-exercises.json')]=json.loads(path.read_text(encoding='utf-8'))
    manifest=json.loads((library/'manifest.json').read_text(encoding='utf-8'));items=[]
    for m in manifest:
        slug=m['id'];cfg=CONFIG[slug];rows=json.loads((library/(slug+'-segments.json')).read_text(encoding='utf-8'))
        expressions=[]
        for text,meaning in cfg['expressions']:
            index=next(i for i,s in enumerate(rows) if text.lower() in s['en'].lower())
            expressions.append(dict(text=text,meaning=meaning,segment=index))
        item=dict(id=slug,title=cfg['title'],subtitle=cfg['subtitle'],category='拓展听力',level='B1–B2',color='#c9d5e5',icon='meal' if slug!='nasa-scientist' else 'work',duration=m['durationSeconds'],segments=rows,questions=cfg['questions'],scenario='在已有生活场景中练习相关表达。',goals=['听懂主旨','复现关键内容','积累可迁移表达'],turns=[],relatedScenario=cfg['relatedScenario'],sourceUrl=m['source'],poster=f'/media/{slug}.png',expressions=expressions)
        assert all(s['en'] and s['zh'] and 0<=s['start']<s['end']<=item['duration'] for s in rows)
        items.append(item)
        target=ROOT/'frontend/public/media';target.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(library/m['file'],target/(slug+'.mp4'))
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss','12','-i',str(target/(slug+'.mp4')),'-frames:v','1',str(target/(slug+'.png'))],check=True)
        m.update(imported=True,status='imported',importDate='2026-11-25',translationStatus='完整中译已生成并编辑核对',segmentCount=len(rows),questionCount=len(cfg['questions']),expressionCount=len(expressions))
    (ROOT/'shared/nasa-lessons.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
    (library/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print([(x['id'],len(x['segments'])) for x in items])
if __name__=='__main__':main()
