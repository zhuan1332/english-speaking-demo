"""Build original illustrated listening clips from Windows TTS, no subtitles."""
import json, wave, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'frontend/public/media'
lessons=json.loads((ROOT/'scripts/content.json').read_text(encoding='utf-8-sig'))
timing={}
for lesson in lessons:
    name=lesson['id']; image=Image.new('RGB',(960,540),lesson['color']); d=ImageDraw.Draw(image)
    d.ellipse((560,-120,1080,400), fill='#e9eadb')
    d.rounded_rectangle((560,45,840,315),radius=130,fill='#f9f0d9')
    d.line((700,45,700,315),fill='#afbda8',width=10);d.line((560,180,840,180),fill='#afbda8',width=10)
    d.rounded_rectangle((65,100,270,280),radius=12,fill='#526f61')
    for yy,xx in [(145,230),(180,190),(215,215)]:d.line((100,yy,xx,yy),fill='#c3d4ba',width=5)
    d.ellipse((310,160,440,290),fill='#d9ab88');d.pieslice((300,122,452,264),180,360,fill='#3c4540')
    d.rounded_rectangle((270,283,480,490),radius=65,fill='#587667');d.polygon([(342,285),(373,332),(410,285),(441,467),(312,467)],fill='#dfcaa6')
    d.rectangle((0,416,960,540),fill='#b88d6c');d.rectangle((0,416,960,432),fill='#d7b18a')
    d.polygon([(526,331),(621,331),(608,414),(539,414)],fill='#fff9e8');d.rounded_rectangle((520,321,627,339),radius=6,fill='#677f65')
    if name not in ('coffee','meal'):
        d.ellipse((640,173,760,293),fill='#ecc3a0');d.pieslice((631,144,770,266),180,360,fill='#624b3e');d.rounded_rectangle((603,288,800,415),radius=50,fill='#ad7057')
    d.line((141,416,141,328),fill='#456b4d',width=7);d.ellipse((91,317,141,367),fill='#537a53');d.ellipse((141,285,183,344),fill='#537a53')
    image.save(OUT/f'{name}.png')
    frames=[]; segments=[]; cursor=0; channels=1; width=2; rate=22050
    for i,seg in enumerate(lesson['segments']):
        with wave.open(str(OUT/f'{name}-{i}.wav'),'rb') as w:
            channels,width,rate=w.getnchannels(),w.getsampwidth(),w.getframerate(); raw=w.readframes(w.getnframes()); duration=len(raw)/(channels*width*rate)
        start=cursor; frames.append(raw); gap=b'\x00'*int(rate*.7)*channels*width; frames.append(gap);cursor+=duration+.7
        segments.append({'start':round(start,3),'end':round(cursor,3)})
    with wave.open(str(OUT/f'{name}.wav'),'wb') as w:w.setnchannels(channels);w.setsampwidth(width);w.setframerate(rate);w.writeframes(b''.join(frames))
    subprocess.run(['ffmpeg','-y','-loglevel','error','-loop','1','-i',str(OUT/f'{name}.png'),'-i',str(OUT/f'{name}.wav'),'-c:v','libx264','-tune','stillimage','-preset','ultrafast','-r','12','-pix_fmt','yuv420p','-c:a','aac','-b:a','96k','-shortest','-movflags','+faststart',str(OUT/f'{name}.mp4')],check=True)
    timing[name]={'duration':round(cursor,3),'segments':segments}
(OUT/'timing.json').write_text(json.dumps(timing),encoding='utf-8')
print('Created',len(timing),'original illustrated audio clips.')
