from pathlib import Path
import html,re
source=Path('docs/开口SpeakEasy_PRD_V1.0.md').read_text(encoding='utf-8-sig')
def inline(s):
    s=html.escape(s)
    s=re.sub(r'`([^`]+)`',r'<code>\1</code>',s)
    return re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',s)
lines=source.splitlines();parts=[];toc=[];i=0
while i<len(lines):
    line=lines[i].strip()
    if not line:i+=1;continue
    if line.startswith('#'):
        level=len(line)-len(line.lstrip('#'));title=line[level:].strip();anchor='section-'+str(len(parts));parts.append(f'<h{level} id="{anchor}">{inline(title)}</h{level}>')
        if level==2:toc.append(f'<a href="#{anchor}">{inline(title)}</a>')
        i+=1
    elif line.startswith('|'):
        rows=[]
        while i<len(lines) and lines[i].strip().startswith('|'):
            cells=[x.strip() for x in lines[i].strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-+:?',x) for x in cells):rows.append(cells)
            i+=1
        parts.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+inline(c)+'</th>' for c in rows[0])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+inline(c)+'</td>' for c in row)+'</tr>' for row in rows[1:])+'</tbody></table></div>')
    elif line.startswith('- '):
        items=[]
        while i<len(lines) and lines[i].strip().startswith('- '):items.append('<li>'+inline(lines[i].strip()[2:])+'</li>');i+=1
        parts.append('<ul>'+''.join(items)+'</ul>')
    else:
        paragraph=[]
        while i<len(lines) and lines[i].strip() and not lines[i].lstrip().startswith(('#','|','- ')):
            paragraph.append(inline(lines[i].strip()));i+=1
        parts.append('<p>'+'<br>'.join(paragraph)+'</p>')
page='''<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SpeakEasy 完整 PRD V1.0</title><style>
*{box-sizing:border-box}body{margin:0;color:#253b32;background:#f4f6f1;font:16px/1.85 "Microsoft YaHei",sans-serif}nav{position:fixed;top:0;bottom:0;width:260px;overflow:auto;padding:26px;background:#e9efe5}nav a{display:block;color:#345e4b;font-size:13px;padding:5px;text-decoration:none}main{margin-left:260px;max-width:1180px;padding:40px 55px;background:white}h1{font-size:32px}h2{font-size:24px;border-bottom:2px solid #d9e3d4;padding:22px 0 8px;scroll-margin:20px}h3{font-size:19px}table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #d6dfd4;padding:11px;vertical-align:top;text-align:left}th{background:#edf3e8}.table-wrap{overflow:auto;margin:20px 0}code{background:#edf1ea;padding:2px 5px;overflow-wrap:anywhere}button{padding:10px 20px;border:0;border-radius:6px;background:#375f4c;color:white;cursor:pointer}@media(max-width:850px){nav{position:static;width:100%;max-height:220px}main{margin:0;padding:24px}}@media print{nav,button{display:none}body,main{background:white}main{margin:0;max-width:none;padding:0;font-size:11pt}h2,h3{break-after:avoid}tr{break-inside:avoid}thead{display:table-header-group}.table-wrap{overflow:visible}}
</style><nav><strong>SpeakEasy · 产品需求</strong>'''+''.join(toc)+'''</nav><main><button onclick="window.print()">打印 / 保存为 PDF</button>'''+''.join(parts)+'</main></html>'
Path('docs/开口SpeakEasy_PRD_V1.0.html').write_text(page,encoding='utf-8')
Path('frontend/public/prd.html').write_text(page,encoding='utf-8')
print('PRD generated:',len(source),'characters;',len(toc),'sections')
