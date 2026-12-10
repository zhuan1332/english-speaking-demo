from pathlib import Path
import json,hashlib,subprocess,re,html
root=Path(__file__).resolve().parents[1]/'resources/video-library'
titles={'nasa-food':'宇航员在太空吃什么？','nasa-eating':'如何在太空吃饭','nasa-scientist':'走近太空食品科学家'}
items=[]
titles.update({'nasa-year':'在太空生活一年','nasa-career':'如何成为宇航员','nasa-daily':'太空中的日常生活','nasa-station':'认识国际空间站','nasa-suit':'下一代航天服','nasa-moon':'探索月球任务'})
existing={i['id']:i for i in json.loads((root/'manifest.json').read_text(encoding='utf-8'))} if (root/'manifest.json').exists() else {}
for source in sorted(root.glob('*-source.json')):
    item=json.loads(source.read_text(encoding='utf-8'));slug=item['id'];video=root/(slug+'-original.mp4')
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_type,width,height','-of','json',str(video)]))
    stream=next(s for s in probe['streams'] if s['codec_type']=='video')
    item.update(titleZh=titles[slug],file=video.name,transcriptFile=slug+'.srt',language='en',estimatedLevel='B1–B2（编辑估计）',durationSeconds=round(float(probe['format']['duration']),2),width=stream['width'],height=stream['height'],bytes=video.stat().st_size,sha256=hashlib.sha256(video.read_bytes()).hexdigest(),downloadDate='2026-11-24',status='staged-not-imported',attribution='NASA',usageGuidelines='https://www.nasa.gov/nasa-brand-center/images-and-media/',subtitleReview='无字幕轨；全片每 5–10 秒抽帧未见烧录对话字幕，保留片名、人名、提问卡片和实物标签。非逐帧保证，正式发布前需完整人工复核。',decodeCheck='ffmpeg 完整音视频解码通过',translationStatus='中文翻译待制作',imported=False)
    srt=(root/(slug+'.srt')).read_text(encoding='utf-8-sig')
    lines=[l.strip() for l in srt.splitlines() if l.strip() and not l.strip().isdigit() and '-->' not in l]
    (root/(slug+'-transcript-en.txt')).write_text('\n'.join(lines),encoding='utf-8')
    for key in ['imported','status','importDate','translationStatus','segmentCount','questionCount','expressionCount']:
        if key in existing.get(slug,{}):item[key]=existing[slug][key]
    items.append(item)
(root/'manifest.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
intro='九个真实英文视频已导入网站的视频精练首页，完整中英文本、理解问题与核心表达已配置。网站内每条视频独立完成两遍观看后解锁原文；本文件是管理员资源预览，不是学习入口。无外挂字幕加载，保留片名、人名等画面文字。'
parts=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SpeakEasy 视频资源库</title><style>body{font:16px/1.8 system-ui;background:#f5f6ef;color:#253b30;max-width:1000px;margin:40px auto;padding:0 20px}article{background:white;padding:24px;margin:24px 0;border-radius:16px}video{width:100%;max-height:500px;background:#111}a{color:#355e46}small{color:#687369}</style><h1>视频资源库</h1><p>'+intro+'</p>']
for i in items:
    seconds=int(i['durationSeconds']);parts.append(f'<article><h2>{html.escape(i["titleZh"])}</h2><p>{seconds//60}:{seconds%60:02d} · {i["width"]}×{i["height"]} · 英语 · B1–B2 估计</p><video controls preload="metadata" src="{i["file"]}"></video><p><a href="{i["file"]}">原始 MP4</a> · <a href="{i["id"]}-transcript-en.txt">英文原文</a> · <a href="{i["transcriptFile"]}">独立时间轴 SRT</a> · <a href="{html.escape(i["source"],quote=True)}">NASA 来源页</a></p><small>{i["subtitleReview"]}</small></article>')
parts.append('<p>素材来源：NASA。按 <a href="https://www.nasa.gov/nasa-brand-center/images-and-media/">NASA 媒体使用指南</a>用于本机教育 Demo；不表示 NASA 为本产品背书。正式公开发布前核对第三方素材及人物肖像使用条件。</p></html>')
(root/'index.html').write_text('\n'.join(parts),encoding='utf-8')
(root/'README.md').write_text('# 视频库\n\n'+intro+'\n\n打开 index.html 可逐条预览；manifest.json 保留来源、时长、大小、SHA256、审核和导入状态。原视频未裁剪、未改音轨、未擦除画面标记。\n\n'+ '\n'.join(f'- {i["titleZh"]}：{i["durationSeconds"]} 秒，{i["file"]}，来源 {i["source"]}' for i in items)+'\n\nVOA 日常会话视频列为后续候选：官方视频下载返回 403，未保存、不伪称下载成功。NASA 素材下载成功。独立英文字幕仅供后续后台文稿制作，不应在前两遍观看中展示。\n',encoding='utf-8')
print(json.dumps([{'title':i['titleZh'],'seconds':i['durationSeconds'],'MB':round(i['bytes']/1e6,1)} for i in items],ensure_ascii=False))
