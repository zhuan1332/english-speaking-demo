import sys,io
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from excel_export import workbook

def test_export_preserves_unicode_and_treats_formulas_as_text():
    state={'words':[{'id':'w','text':'=HYPERLINK("bad")','meaning':'中文 & <表达>','sources':[]}], 'events':[], 'reviews':[], 'chats':[], 'progress':{'nasa-food':{'passes':2,'drafts':{'0':'x'*33000},'answers':{},'checks':{},'recordings':[]}}}
    with ZipFile(io.BytesIO(workbook(state,'learner'))) as z:
        assert z.testzip() is None
        for name in z.namelist():ET.fromstring(z.read(name))
        core=z.read('docProps/core.xml').decode()
        assert core.count('zhanghuan')==2
        ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        sheet=ET.fromstring(z.read('xl/worksheets/sheet3.xml'))
        assert not sheet.findall('.//s:f',ns)
        values=[t.text for t in sheet.findall('.//s:t',ns)]
        assert '=HYPERLINK("bad")' in values and '中文 & <表达>' in values
        sheet=ET.fromstring(z.read('xl/worksheets/sheet7.xml'))
        values=[t.text or '' for t in sheet.findall('.//s:t',ns)]
        assert sum(len(t) for t in values if t.startswith('xxx'))==33000
        assert len(ET.fromstring(z.read('xl/workbook.xml')).findall('.//s:sheet',ns))==11
