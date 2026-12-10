"""Small dependency-free XLSX exporter for the learning app (text cells, no formulas)."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape
import re

def cell(value):
    if value is None:return ''
    if isinstance(value,bool):return '是' if value else '否'
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',str(value))

EXPORT_GROUPS={'events':['学习记录'],'words':['词汇表达','表达语境'],'videos':['视频进度','观看区间'],'dictation':['听写练习'],'questions':['理解问答'],'chats':['对话记录'],'reviews':['表达复习'],'recordings':['录音与识别'],'scenarios':['自定义场景']}

def workbook(state,username,start='',end='',types=None):
    sheets={
      '学习概览':[['项目','内容'],['账号',username],['收藏条目',len(state['words'])],['学习事件',len(state['events'])],['视频进度',len(state['progress'])],['对话次数',len(state['chats'])],['录音说明','音频保存在原浏览器；本表导出录音引用和识别文字，不包含音频文件。']],
      '自定义场景':[['场景编号','标题','情境','用户角色','AI角色','难度','沟通目标','英文开场白','来源视频']]+[[e['id']]+[('；'.join(e['definition'].get(k,[])) if k=='goals' else e['definition'].get(k,'')) for k in ['title','scenario','userRole','aiRole','level','goals','opening','sourceVideo']] for e in state['events'] if e.get('type')=='scenario' and e.get('definition')],
      '学习记录':[['记录编号','时间','类型','学习内容','视频编号']]+[[r.get(k) for k in ['id','date','type','title','lesson']] for r in state['events']],
      '词汇表达':[['条目编号','表达','释义','笔记','类型','标签','收藏时间','复习时间','熟练等级']]+[[r.get(k) for k in ['id','text','meaning','note','type','tags','date','due','level']] for r in state['words']],
      '表达语境':[['条目编号','视频编号','段落编号','英文语境','中文语境','对话编号']]+[[r['id']]+[s.get(k) for k in ['lesson','segment','sentence','zh','chat']] for r in state['words'] for s in r.get('sources',[])],
      '视频进度':[['视频编号','完成遍数','播放秒数','已读原文','观看时间','等待第二遍']]+[[id]+[p.get(k) for k in ['passes','position','viewed','watchedAt','ready']] for id,p in state['progress'].items()],
      '观看区间':[['视频编号','起始秒','结束秒']],
      '听写练习':[['视频编号','段落编号','状态','文本','时间','有辅助']],
      '理解问答':[['视频编号','题目编号','作答次数','回答','反馈','有辅助']],
      '对话记录':[['对话编号','场景','开始时间','已结束','提示次数','角色','内容']],
      '表达复习':[['记录编号','条目编号','时间','结果']]+[[r.get(k) for k in ['id','wordId','date','result']] for r in state['reviews']],
      '录音与识别':[['来源','视频或场景','对话编号','段落编号','录音编号','时间','识别文字']]
    }
    for id,p in state['progress'].items():
        for a,b in p.get('ranges',[]):sheets['观看区间'].append([id,a,b])
        for segment,text in p.get('drafts',{}).items():sheets['听写练习'].append([id,segment,'草稿',text,'',''])
        for segment,rows in p.get('checks',{}).items():
            for r in rows:sheets['听写练习'].append([id,segment,'已校验',r.get('text'),r.get('at'),r.get('assisted')])
        for index,rows in p.get('answers',{}).items():
            for n,r in enumerate(rows):sheets['理解问答'].append([id,index,n+1,r.get('text'),r.get('result'),r.get('assisted')])
        for r in p.get('recordings',[]):sheets['录音与识别'].append(['视频跟读',id,'',r.get('segment'),r.get('id'),r.get('date'),''])
        for segment,r in p.get('shadowTexts',{}).items():sheets['录音与识别'].append(['跟读识别',id,'',segment,'',r.get('date'),r.get('text')])
    for c in state['chats']:
        for m in c.get('messages',[]):sheets['对话记录'].append([c.get(k) for k in ['id','lesson','date','ended','hints']]+[m.get('role'),m.get('text')])
        if c.get('draft'):sheets['对话记录'].append([c.get(k) for k in ['id','lesson','date','ended','hints']]+['未发送草稿',c['draft']])
        for id in c.get('recordings',[]):sheets['录音与识别'].append(['场景对话',c['lesson'],c['id'],'',id,'',''])
    selected=set(types if types is not None else EXPORT_GROUPS)
    def matches(value):
        if not start and not end:return True
        try:
            from datetime import datetime,timezone,timedelta
            dt=datetime.fromisoformat(str(value).replace('Z','+00:00'))
            if dt.tzinfo is None:dt=dt.replace(tzinfo=timezone.utc)
            day=dt.astimezone(timezone(timedelta(hours=8))).date().isoformat()
            return (not start or day>=start) and (not end or day<=end)
        except (ValueError,TypeError):return False
    dates={'学习记录':1,'词汇表达':6,'视频进度':4,'听写练习':4,'理解问答':5,'对话记录':2,'表达复习':2,'录音与识别':6}
    scenario_dates={e['id']:e.get('date') for e in state['events']}
    for name,index in dates.items():
        sheets[name]=[sheets[name][0]]+[r for r in sheets[name][1:] if matches(r[index])]
    sheets['自定义场景']=[sheets['自定义场景'][0]]+[r for r in sheets['自定义场景'][1:] if matches(scenario_dates.get(r[0]))]
    word_ids={r[0] for r in sheets['词汇表达'][1:]};video_ids={r[0] for r in sheets['视频进度'][1:]}
    sheets['表达语境']=[sheets['表达语境'][0]]+[r for r in sheets['表达语境'][1:] if r[0] in word_ids]
    sheets['观看区间']=[sheets['观看区间'][0]]+[r for r in sheets['观看区间'][1:] if r[0] in video_ids]
    allowed={name for key in selected for name in EXPORT_GROUPS[key]}
    sheets={name:rows for name,rows in sheets.items() if name in allowed}
    overview=[['项目','内容'],['账号',username],['开始日期',start or '不限'],['结束日期',end or '不限'],['日期口径','北京时间；含开始与结束当天。词汇按收藏时间，对话按开始时间，视频进度按观看时间，其余按记录时间。'],['数据说明','视频进度为当前累计快照。限定日期时，不包含无时间记录的草稿、录音引用等内容。音频不包含在文件内。']]+[[name+'条数',len(rows)-1] for name,rows in sheets.items()]
    sheets={'学习概览':overview,**sheets}
    ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    output=BytesIO()
    with ZipFile(output,'w',ZIP_DEFLATED) as z:
        types=['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>','<Default Extension="xml" ContentType="application/xml"/>','<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>','<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>']
        relations=[];names=[]
        for n,(name,rows) in enumerate(sheets.items(),1):
            data=[]
            # Split exceptionally long cell values into continuation rows instead of losing data.
            for row in rows:
                values=[cell(x) for x in row]
                for offset in range(0,max(1,max(map(len,values),default=0)),32000):
                    data.append('<row>'+''.join('<c t="inlineStr"><is><t xml:space="preserve">'+escape(v[offset:offset+32000])+'</t></is></c>' for v in values)+'</row>')
            xml=f'<worksheet xmlns="{ns}"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols><col min="1" max="20" width="24" customWidth="1"/></cols><sheetData>'+''.join(data)+'</sheetData></worksheet>'
            z.writestr(f'xl/worksheets/sheet{n}.xml',xml)
            types.append(f'<Override PartName="/xl/worksheets/sheet{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
            names.append(f'<sheet name="{escape(name)}" sheetId="{n}" r:id="rId{n}"/>')
            relations.append(f'<Relationship Id="rId{n}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{n}.xml"/>')
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'+''.join(types)+'</Types>')
        z.writestr('xl/workbook.xml',f'<workbook xmlns="{ns}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'+''.join(names)+'</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(relations)+'</Relationships>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>')
        z.writestr('docProps/core.xml','<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:creator>zhanghuan</dc:creator><cp:lastModifiedBy>zhanghuan</cp:lastModifiedBy></cp:coreProperties>')
    return output.getvalue()
