import copy
from contextlib import contextmanager
from uuid import uuid4
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
from fastapi.testclient import TestClient
from fastapi import HTTPException
import app as server
import auth
import speech
from db import connect

@pytest.fixture
def client(monkeypatch):
    # Use one uncommitted transaction; all test writes roll back, including DELETEs.
    connection=connect()
    @contextmanager
    def isolated():
        with connection.cursor() as cur: yield cur
    monkeypatch.setattr(server,'transaction',isolated)
    monkeypatch.setattr(auth,'transaction',isolated)
    monkeypatch.setattr(speech,'transaction',isolated)
    auth._attempts.clear()
    with connection.cursor() as q:q.execute('UPDATE users SET password_hash=%s WHERE id=1',(auth.hash_password('test-password-123'),))
    with TestClient(server.app) as client:
        with connection.cursor() as q:q.execute('SELECT username FROM users WHERE id=1');username=q.fetchone()['username']
        r=client.post('/api/auth/login',json={'username':username,'password':'test-password-123'})
        assert r.status_code==200,r.text
        client.headers['X-Local-Token']=r.json()['token']
        client.headers['X-Profile-ID']='1'
        yield client
    connection.rollback()
    connection.close()

def test_mysql_state_roundtrip_and_conflict(client):
    before=client.get('/api/bootstrap').json()
    state=copy.deepcopy(before['state'])
    word_id=str(uuid4())
    word={'id':word_id,'text':'integration test phrase','meaning':'联调测试','note':'中文笔记可保存','type':'词组','tags':'test','date':'2026-11-14T12:00:00Z','due':'2026-11-15T12:00:00Z','level':0,'sources':[]}
    state['words'].append(word)
    state['events'].append({'id':str(uuid4()),'type':'test','title':'数据库测试','date':'2026-11-14T12:00:00Z'})
    state['progress']['work']={'passes':1,'ranges':[[0,12.5]],'ready':False,'position':12.5,'viewed':False,'drafts':{'0':'I need more time.'},'answers':{},'checks':{},'recordings':[]}
    r=client.put('/api/state',json={'revision':before['revision'],'state':state})
    assert r.status_code==200,r.text
    after=client.get('/api/bootstrap').json()
    assert next(w for w in after['state']['words'] if w['id']==word_id)['note']=='中文笔记可保存'
    assert after['state']['progress']['work']['position']==12.5
    assert after['state']['progress']['work']['drafts']['0']=='I need more time.'
    assert len(after['state']['events'])==len(before['state']['events'])+1
    assert client.put('/api/state',json={'revision':before['revision'],'state':before['state']}).status_code==409
    assert client.get('/api/bootstrap').json()['revision']==after['revision']
    state['words']=[w for w in state['words'] if w['id']!=word_id]
    assert client.put('/api/state',json={'revision':after['revision'],'state':state}).status_code==200
    assert not any(w['id']==word_id for w in client.get('/api/bootstrap').json()['state']['words'])

def test_imported_video_progress_and_collection_roundtrip(client):
    before=client.get('/api/bootstrap').json()
    state=copy.deepcopy(before['state'])
    for lesson in ['nasa-food','nasa-eating','nasa-scientist']:
        state['progress'][lesson]={'passes':1,'ranges':[],'ready':True,'viewed':False,'position':80,'drafts':{'0':'My first attempt'},'answers':{},'checks':{},'recordings':[]}
    r=client.put('/api/state',json={'revision':before['revision'],'state':state})
    assert r.status_code==200,r.text
    restored=client.get('/api/bootstrap').json()
    assert all(restored['state']['progress'][l]['passes']==1 for l in ['nasa-food','nasa-eating','nasa-scientist'])
    for lesson in ['nasa-food','nasa-eating','nasa-scientist']:
        state['progress'][lesson].update(passes=2,ready=False,viewed=True)
    word_id=str(uuid4())
    state['words'].append({'id':word_id,'text':'shelf life','meaning':'保质期','note':'真实视频表达','type':'词组','tags':'拓展听力','date':'2026-11-25T00:00:00Z','due':'2026-11-26T00:00:00Z','level':0,'sources':[{'lesson':'nasa-scientist','segment':45,'sentence':'shelf life','zh':'保质期'}]})
    r=client.put('/api/state',json={'revision':restored['revision'],'state':state})
    assert r.status_code==200,r.text
    final=client.get('/api/bootstrap').json()['state']
    assert final['progress']['nasa-scientist']['passes']==2
    assert next(w for w in final['words'] if w['id']==word_id)['sources'][0]['lesson']=='nasa-scientist'
    rows=client.get('/api/admin/records',params={'kind':'progress','q':'nasa-','user_id':1}).json()
    # Existing learners may already have other NASA progress; never assume an empty database.
    assert rows['total']==sum('nasa-' in key for key in state['progress'])

def test_validation_does_not_change_database(client):
    before=client.get('/api/bootstrap').json()
    state=copy.deepcopy(before['state'])
    state['progress']['work']={'passes':99,'ranges':[]}
    assert client.put('/api/state',json={'revision':before['revision'],'state':state}).status_code==422
    assert client.get('/api/bootstrap').json()['revision']==before['revision']

def test_local_token_and_origin(client):
    assert client.put('/api/state',headers={'X-Local-Token':'wrong'},json={}).status_code==401
    assert client.get('/api/bootstrap',headers={'Origin':'https://unrelated.example'}).status_code==403

def test_admin_readonly_lists_and_search(client):
    before=client.get('/api/bootstrap').json()
    for kind,source in [('events','events'),('words','words'),('progress','progress')]:
        r=client.get('/api/admin/records',params={'kind':kind,'page_size':1,'user_id':1}).json()
        assert r['total']==len(before['state'][source])
        assert len(r['items'])<=1
        if r['items']:
            id=r['items'][0]['id']
            found=client.get('/api/admin/records',params={'kind':kind,'q':id}).json()
            assert any(item['id']==id for item in found['items'])
        empty=client.get('/api/admin/records',params={'kind':kind,'q':"no-match-' OR 1=1 --",'page':999}).json()
        assert empty['total']==0 and empty['page']==1
    assert client.get('/api/bootstrap').json()['revision']==before['revision']
    assert client.get('/api/admin/records',params={'kind':'mysql.user'}).status_code==422
    assert client.get('/api/admin/records',params={'page_size':1000}).status_code==422
    assert client.get('/api/admin/records',headers={'X-Local-Token':'wrong'}).status_code==401

def test_admin_all_user_totals_and_ownership(client):
    before=client.get('/api/admin/overview').json()['totals']
    names=['stats_'+uuid4().hex[:12] for _ in range(2)]
    ids=[]
    for name in names:
        r=client.post('/api/admin/users',json={'username':name,'password':'test-password-456','role':'user'})
        assert r.status_code==200,r.text
        ids.append(r.json()['id'])
    with server.transaction() as q:
        for user in ids:
            q.execute('INSERT INTO video_progress (user_id,id,payload) VALUES (%s,%s,%s)',(user,'coffee',server.encode({'passes':2})))
        q.execute('INSERT INTO learning_events (user_id,id,payload) VALUES (%s,%s,%s)',(ids[0],'shared-test',server.encode({'date':'2026-11-24','title':'test'})))
        for n in range(2):
            q.execute('INSERT INTO vocabulary (user_id,id,payload) VALUES (%s,%s,%s)',(ids[0],str(n),server.encode({'text':'test'})))
    result=client.get('/api/admin/overview').json()
    delta={'users':2,'activeUsers':1,'events':1,'words':2,'progress':2,'unlocked':2,'chats':0}
    for key,amount in delta.items():assert result['totals'][key]==before[key]+amount
    filtered=client.get('/api/admin/overview',params={'q':names[1],'page':999}).json()
    assert filtered['page']==1 and filtered['total']==1
    assert filtered['items'][0]['words']==0 and filtered['items'][0]['progress']==1
    assert filtered['totals']==result['totals']
    all_rows=client.get('/api/admin/records',params={'kind':'progress','q':'coffee','page_size':50}).json()['items']
    assert {r['userId'] for r in all_rows}>=set(ids)
    scoped=client.get('/api/admin/records',params={'kind':'progress','user_id':ids[0]}).json()
    assert scoped['total']==1 and scoped['items'][0]['username']==names[0]
    searched=client.get('/api/admin/records',params={'kind':'progress','q':names[1]}).json()
    assert searched['total']==1 and searched['items'][0]['userId']==ids[1]

def test_missing_key_does_not_fake_reply(client,monkeypatch):
    monkeypatch.setattr(server,'settings',lambda:{'SILICONFLOW_API_KEY':''})
    r=client.post('/api/chats',json={'id':str(uuid4()),'lesson':'coffee','mode':'guided'})
    assert r.status_code==503
    assert 'Key' in r.json()['detail']

def test_ai_context_persistence_and_idempotency(client,monkeypatch):
    monkeypatch.setattr(server,'settings',lambda:{'SILICONFLOW_API_KEY':'test-only','AI_DAILY_CALL_LIMIT':'100000'})
    calls=[]
    def model(messages):
        calls.append(messages)
        return 'Certainly. Would you like that to go?',{'prompt_tokens':80,'completion_tokens':12}
    monkeypatch.setattr(server,'model_reply',model)
    id=str(uuid4());request=str(uuid4())
    c=client.post('/api/chats',json={'id':id,'lesson':'coffee','mode':'guided'})
    assert c.status_code==200
    payload={'request_id':request,'text':'A latte with oat milk, please.','hint':False}
    r=client.post(f'/api/chats/{id}/turn',json=payload)
    assert r.status_code==200,r.text
    assert len(r.json()['chat']['messages'])==3
    assert calls[0][0]['role']=='system'
    assert calls[0][-1]['content']==payload['text']
    assert client.post(f'/api/chats/{id}/turn',json=payload).json()==r.json()
    assert len(calls)==1
    assert client.post(f'/api/chats/{id}/turn',json={**payload,'text':'Different text'}).status_code==409
    recovered=next(c for c in client.get('/api/bootstrap').json()['state']['chats'] if c['id']==id)
    assert recovered['messages'][-1]['text']=='Certainly. Would you like that to go?'
    assert client.post(f'/api/chats/{id}/finish').json()['ended']
    assert client.post(f'/api/chats/{id}/turn',json={**payload,'request_id':str(uuid4())}).status_code==409

def test_ai_failure_keeps_history_unchanged(client,monkeypatch):
    monkeypatch.setattr(server,'settings',lambda:{'SILICONFLOW_API_KEY':'test-only','AI_DAILY_CALL_LIMIT':'100000'})
    def fail(messages): raise HTTPException(504,'模拟超时')
    monkeypatch.setattr(server,'model_reply',fail)
    id=str(uuid4())
    client.post('/api/chats',json={'id':id,'lesson':'hotel','mode':'guided'})
    assert client.post(f'/api/chats/{id}/turn',json={'request_id':str(uuid4()),'text':'The room is too warm.'}).status_code==504
    recovered=next(c for c in client.get('/api/bootstrap').json()['state']['chats'] if c['id']==id)
    assert len(recovered['messages'])==1

def test_daily_budget_prevents_provider_call(client,monkeypatch):
    monkeypatch.setattr(server,'settings',lambda:{'SILICONFLOW_API_KEY':'test-only','AI_DAILY_CALL_LIMIT':'0'})
    monkeypatch.setattr(server,'model_reply',lambda _:pytest.fail('Must not call provider'))
    id=str(uuid4());client.post('/api/chats',json={'id':id,'lesson':'hello','mode':'guided'})
    assert client.post(f'/api/chats/{id}/turn',json={'request_id':str(uuid4()),'text':'Hello'}).status_code==429


def test_permissions_and_data_isolation(client):
    original=client.get('/api/bootstrap').json()['state']
    chat_id=str(uuid4())
    assert client.post('/api/chats',json={'id':chat_id,'lesson':'coffee'}).status_code==200
    username='test_'+uuid4().hex[:12]
    r=client.post('/api/admin/users',json={'username':username,'password':'test-password-456','role':'user'})
    assert r.status_code==200,r.text
    user_id=r.json()['id']
    r=client.post('/api/auth/login',json={'username':username,'password':'test-password-456'})
    # Cookie changed: a tab still holding the old profile must be rejected.
    assert client.get('/api/bootstrap').status_code==401
    client.headers['X-Local-Token']=r.json()['token'];client.headers['X-Profile-ID']=str(user_id)
    assert client.get('/api/admin/records').status_code==403
    assert client.get('/api/admin/overview').status_code==403
    assert client.get('/api/admin/users').status_code==403
    assert client.post('/api/admin/users',json={'username':'attacker','password':'long-password','role':'admin'}).status_code==403
    assert client.post(f'/api/chats/{chat_id}/finish').status_code==404
    assert client.post(f'/api/chats/{chat_id}/turn',json={'request_id':str(uuid4()),'text':'attempt'}).status_code==404
    assert client.get('/api/bootstrap',headers={'X-Profile-ID':'1'}).status_code==401
    assert client.get('/api/bootstrap?user_id=1').json()['state']['words']==[]
    before=client.get('/api/bootstrap').json()
    assert before['state']=={'progress':{},'words':[],'events':[],'reviews':[],'chats':[]}
    assert client.put('/api/state',json={'revision':0,'state':before['state']}).status_code==200
    with server.transaction() as q:
        q.execute('SELECT COUNT(*) AS n FROM vocabulary WHERE user_id=1')
        assert q.fetchone()['n']==len(original['words'])
    assert client.post('/api/auth/logout').status_code==200
    assert client.get('/api/bootstrap').status_code==401

def wav_audio(silent=False):
    import io,wave,struct,math
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000)
        w.writeframes(b''.join(struct.pack('<h',0 if silent else int(1000*math.sin(i/10))) for i in range(16000)))
    return out.getvalue()

def test_translation_auth_cache_and_failure(client,monkeypatch):
    import translation
    translation._cache.clear();translation._usage.clear()
    calls=[]
    monkeypatch.setattr(translation,'model_reply',lambda messages:(calls.append(messages) or '顺便说一下',{}))
    body={'text':'by the way','context':'By the way, are you free?'}
    assert client.post('/api/translate',json=body).json()['meaning']=='顺便说一下'
    assert client.post('/api/translate',json=body).status_code==200
    assert len(calls)==1
    assert client.post('/api/translate',json={'text':'   '}).status_code==422
    monkeypatch.setattr(translation,'model_reply',lambda _:('',{}))
    assert client.post('/api/translate',json={'text':'another phrase'}).status_code==502
    assert client.post('/api/translate',json={'text':'x'*301}).status_code==422
    client.cookies.clear()
    assert client.post('/api/translate',json=body).status_code==401

def test_excel_endpoint_requires_login_and_does_not_change_state(client):
    import base64,io,zipfile
    before=client.get('/api/bootstrap').json()
    response=client.post('/api/export',json={'revision':0,'state':before['state']})
    assert response.status_code==200,response.text
    assert response.json()['filename'].endswith('.xlsx')
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(response.json()['content']))) as z:
        assert 'xl/workbook.xml' in z.namelist()
    assert client.get('/api/bootstrap').json()['state']==before['state']
    client.cookies.clear()
    assert client.post('/api/export',json={'revision':0,'state':before['state']}).status_code==401

def test_speech_validation_cache_and_failure(client,monkeypatch):
    calls=[]
    monkeypatch.setattr(speech,'transcribe',lambda data:calls.append(data) or 'A small latte, please.')
    data=wav_audio();path='/api/speech/'+str(uuid4())
    r=client.post(path,content=data);assert r.status_code==200,r.text
    assert r.json()['text']=='A small latte, please.'
    assert client.post(path,content=data).json()==r.json()
    assert len(calls)==1
    assert client.post('/api/speech/'+str(uuid4()),content=b'not audio').status_code==422
    assert client.post('/api/speech/'+str(uuid4()),content=wav_audio(True)).status_code==422
    assert len(calls)==1
    def fail(data):raise HTTPException(504,'provider timeout')
    monkeypatch.setattr(speech,'transcribe',fail)
    path='/api/speech/'+str(uuid4())
    assert client.post(path,content=data).status_code==504
    assert client.post(path,content=data).status_code==409

def test_login_and_setup_cannot_be_bypassed(client):
    assert client.post('/api/auth/setup',json={'username':'evil','password':'long-password','setup_code':'wrong'}).status_code==403
    assert client.post('/api/auth/login',json={'username':'admin','password':'wrong-password'}).status_code==401
    client.cookies.clear()
    assert client.get('/api/bootstrap').status_code==401
    assert client.post('/api/speech/'+str(uuid4()),content=wav_audio()).status_code==401


def test_first_admin_setup_is_one_time(client):
    with server.transaction() as q:q.execute('UPDATE users SET password_hash=NULL WHERE id=1')
    client.cookies.clear()
    assert client.get('/api/auth/me').json()['setupRequired']
    code=(Path(auth.__file__).parent/'admin-setup.txt').read_text().strip()
    body={'username':'setup_test_admin','password':'unique-test-password','setup_code':code}
    r=client.post('/api/auth/setup',json=body)
    assert r.status_code==200,r.text
    assert r.json()['user']['id']==1 and r.json()['user']['role']=='admin'
    assert not client.get('/api/auth/me').json()['setupRequired']
    assert client.post('/api/auth/setup',json=body).status_code==409


def scenario_fixture():
    return {'title':'租房沟通','scenario':'向房东询问房间、租金与入住时间。','userRole':'租客','aiRole':'房东','goals':['询问租金','确认入住时间'],'level':'B1','opening':'Hi! What would you like to know about the apartment?'}

def test_custom_scenario_save_chat_and_ownership(client,monkeypatch):
    monkeypatch.setattr(server,'settings',lambda:{'SILICONFLOW_API_KEY':'test','AI_DAILY_CALL_LIMIT':'100000'})
    sid='custom-'+str(uuid4());definition=scenario_fixture()
    before=client.get('/api/bootstrap').json();data=before['state']
    data['events'].append({'id':sid,'date':'2026-11-27T00:00:00Z','type':'scenario','title':'创建场景','definition':definition})
    assert client.put('/api/state',json={'revision':before['revision'],'state':data}).status_code==200
    assert next(e for e in client.get('/api/bootstrap').json()['state']['events'] if e['id']==sid)['definition']==definition
    chat_id=str(uuid4());r=client.post('/api/chats',json={'id':chat_id,'lesson':sid});assert r.status_code==200,r.text
    assert r.json()['messages'][0]['text']==definition['opening']
    seen=[]
    monkeypatch.setattr(server,'model_reply',lambda messages:(seen.append(messages) or 'The rent is eight hundred dollars.',{}))
    r=client.post('/api/chats/'+chat_id+'/turn',json={'request_id':str(uuid4()),'text':'How much is the rent?'})
    assert r.status_code==200,r.text
    assert '租客' in seen[0][0]['content'] and '房东' in seen[0][0]['content']
    assert client.post('/api/chats/'+chat_id+'/finish').status_code==200
    monkeypatch.setattr(server,'uid',lambda:999999999)
    assert client.post('/api/chats',json={'id':str(uuid4()),'lesson':sid}).status_code==404

def test_generate_scenario_gate_validation_and_context(client,monkeypatch):
    server._GENERATION_COUNTS.clear()
    with server.transaction() as q:q.execute('DELETE FROM video_progress WHERE user_id=%s AND id=%s',(1,'coffee'))
    seen=[]
    def generate(messages,**kwargs):
        seen.append(messages);return server.encode(scenario_fixture()),{}
    monkeypatch.setattr(server,'model_reply',generate)
    r=client.post('/api/scenarios/generate',json={'video':'coffee','preference':'换成租房交流'})
    assert r.status_code==200,r.text
    assert r.json()['sourceVideo']=='coffee'
    assert 'oat milk' in seen[0][1]['content']
    monkeypatch.setattr(server,'model_reply',lambda *a,**k:('not json',{}))
    assert client.post('/api/scenarios/generate',json={'video':'coffee'}).status_code==502
    assert client.post('/api/scenarios/generate',json={'video':'not-found'}).status_code==404


@pytest.mark.skipif(__import__('os').environ.get('SPEAKEASY_LIVE_SCENARIO')!='1',reason='Opt-in paid provider smoke test')
def test_live_generated_scenario_and_turn(client):
    with server.transaction() as q:
        q.execute('DELETE FROM video_progress WHERE user_id=%s AND id=%s',(1,'coffee'))
        q.execute('INSERT INTO video_progress(user_id,id,payload) VALUES(%s,%s,%s)',(1,'coffee',server.encode({'passes':2})))
    r=client.post('/api/scenarios/generate',json={'video':'coffee','preference':'在面包店买早餐，A2 难度'})
    assert r.status_code==200,r.text
    definition=r.json();sid='custom-'+str(uuid4())
    before=client.get('/api/bootstrap').json();before['state']['events'].append({'id':sid,'type':'scenario','title':definition['title'],'date':'2026-11-27T00:00:00Z','definition':definition})
    # Restore the complete progress shape before saving through the public API.
    before['state']['progress']['coffee'].update({'ranges':[],'ready':False,'viewed':False,'drafts':{},'answers':{},'checks':{},'recordings':[]})
    assert client.put('/api/state',json={'revision':before['revision'],'state':before['state']}).status_code==200
    cid=str(uuid4());r=client.post('/api/chats',json={'id':cid,'lesson':sid});assert r.status_code==200,r.text
    r=client.post('/api/chats/'+cid+'/turn',json={'request_id':str(uuid4()),'text':'I would like some bread for breakfast, please.'})
    assert r.status_code==200,r.text
    assert r.json()['chat']['messages'][-1]['text']


def test_filtered_excel_export(client):
    from zipfile import ZipFile
    from io import BytesIO
    import base64
    data={'progress':{},'words':[],'events':[{'id':'inside','date':'2026-11-28T16:00:00Z','title':'included','type':'watch'},{'id':'outside','date':'2026-11-29T16:00:00Z','title':'excluded','type':'watch'}],'reviews':[],'chats':[]}
    body={'revision':0,'state':data,'start':'2026-11-29','end':'2026-11-29','types':['events']}
    r=client.post('/api/export',json=body);assert r.status_code==200,r.text
    with ZipFile(BytesIO(base64.b64decode(r.json()['content']))) as z:
        book=z.read('xl/workbook.xml').decode();rows=z.read('xl/worksheets/sheet2.xml').decode()
        assert '学习记录' in book and '词汇表达' not in book
        assert 'included' in rows and 'excluded' not in rows
    body['types']=[];assert client.post('/api/export',json=body).status_code==422
    body['types']=['words'];body['start']='2026-12-01';assert client.post('/api/export',json=body).status_code==422


def test_learning_interests_roundtrip_validation_and_scope(client,monkeypatch):
    before=client.get('/api/bootstrap').json();data=before['state']
    data['events']=[e for e in data['events'] if e['id']!='learning-interests']
    data['events'].append({'id':'learning-interests','type':'preferences','date':'2026-12-10T00:00:00Z','title':'学习兴趣','interests':['拓展听力','工作交流']})
    r=client.put('/api/state',json={'revision':before['revision'],'state':data});assert r.status_code==200,r.text
    result=client.get('/api/bootstrap').json()
    assert next(e for e in result['state']['events'] if e['id']=='learning-interests')['interests']==['拓展听力','工作交流']
    data['events'][-1]['interests']=['invalid']
    assert client.put('/api/state',json={'revision':result['revision'],'state':data}).status_code==422
    monkeypatch.setattr(auth,'uid',lambda:999999999)
    from db import read_state
    with server.transaction() as cur:assert not any(e['id']=='learning-interests' for e in read_state(cur)['events'])
