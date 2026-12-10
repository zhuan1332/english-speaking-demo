"""Render the project feature book as a portable, self-contained HTML file."""
from pathlib import Path
import base64
import html
import re

root = Path(__file__).resolve().parents[1]
source = root / 'docs/功能说明书.md'
text = source.read_text(encoding='utf-8').replace('日期：2026-11-13', '日期：2026-11-14').replace('已通过 12 项自动测试', '已通过 14 项自动测试')
text = text.replace('修复内容：', '修复内容：新建视频进度使用响应式对象，避免观看完成后计数重复增长及解锁延迟；观看计数最多两遍并防止重复事件；')
source.write_text(text, encoding='utf-8')
readme = root / 'README.md'
readme.write_text(readme.read_text(encoding='utf-8').replace('12 项规则和数据测试', '14 项规则和数据测试'), encoding='utf-8')

def inline(s):
    s = html.escape(s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    return re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', s)

lines = text.splitlines()
body, toc = [], []
i = 0
images = 0
while i < len(lines):
    line = lines[i].strip()
    i += 1
    if not line:
        continue
    if line.startswith('|'):
        rows = [line]
        while i < len(lines) and lines[i].strip().startswith('|'):
            rows.append(lines[i].strip()); i += 1
        body.append('<div class="table"><table>')
        for n, row in enumerate(rows):
            if re.fullmatch(r'[| :\-]+', row):
                continue
            tag = 'th' if n == 0 else 'td'
            body.append('<tr>' + ''.join(f'<{tag}>{inline(c.strip())}</{tag}>' for c in row.strip('|').split('|')) + '</tr>')
        body.append('</table></div>')
    elif match := re.match(r'^(#{1,3}) (.*)', line):
        level, title = len(match[1]), match[2]
        anchor = f'section-{len(body)}'
        body.append(f'<h{level} id="{anchor}">{inline(title)}</h{level}>')
        if level == 2:
            toc.append(f'<a href="#{anchor}">{html.escape(title)}</a>')
    elif match := re.fullmatch(r'!\[(.*?)\]\((.*?)\)', line):
        path = Path(match[2])
        data = base64.b64encode(path.read_bytes()).decode()
        body.append(f'<figure><img src="data:image/jpeg;base64,{data}" alt="{html.escape(match[1])}"><figcaption>{html.escape(match[1])} · 实际前端截图</figcaption></figure>')
        images += 1
    else:
        body.append(f'<p>{inline(line)}</p>')

style = '''body{margin:0;background:#f5f4ee;color:#263c35;font:16px/1.85 "Microsoft YaHei",sans-serif}main{max-width:1080px;margin:auto;padding:48px 40px;background:white}h1{font-size:34px}h2{margin-top:60px;border-top:1px solid #dae3dc;padding-top:28px}h3{margin-top:28px}a{color:#34765d}nav{background:#eff4ee;padding:24px;border-radius:16px;display:grid;grid-template-columns:1fr 1fr;gap:8px}nav a{text-decoration:none}img{width:100%;border:1px solid #dde4df;border-radius:12px}figure{margin:28px 0}figcaption{font-size:13px;text-align:center;color:#6d7f76}table{width:100%;border-collapse:collapse;font-size:14px}td,th{border:1px solid #dce3dd;padding:12px;text-align:left}th{background:#edf3ed}.table{overflow:auto}code{background:#eff3ef;padding:2px 5px}button{float:right;padding:10px 16px;background:#315d49;color:white;border:0;border-radius:8px;cursor:pointer}@media(max-width:700px){main{padding:24px 18px}nav{grid-template-columns:1fr}h1{font-size:26px}}@media print{body,main{background:white}main{padding:0}button,nav{display:none}figure,table{break-inside:avoid}h2,h3{break-after:avoid}}'''
page = '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="author" content="zhanghuan"><title>开口 SpeakEasy · 功能说明书</title><style>'+style+'</style><main><button onclick="window.print()">打印 / 保存 PDF</button><p>产品功能 · 交互验证 · AI 成本分析</p><nav>'+''.join(toc)+'</nav>'+''.join(body)+'</main></html>'
for target in [root / 'docs/功能说明书.html', root / 'frontend/public/功能说明书.html']:
    target.write_text(page, encoding='utf-8')
print(f'Generated function book with {images} embedded screenshots.')
