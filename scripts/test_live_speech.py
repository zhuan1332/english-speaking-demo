"""Opt-in live ASR -> chat test; all local database writes roll back."""
import sys,json
from pathlib import Path
from contextlib import contextmanager
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
import app,auth,speech,db
from fastapi.testclient import TestClient
c=db.connect()
@contextmanager
def isolated():
    with c.cursor() as q:yield q
app.transaction=auth.transaction=speech.transaction=isolated
try:
    with c.cursor() as q:
        q.execute('UPDATE users SET password_hash=%s WHERE id=1',(auth.hash_password('temporary-test-password'),))
        q.execute('SELECT username FROM users WHERE id=1');name=q.fetchone()['username']
    with TestClient(app.app) as client:
        r=client.post('/api/auth/login',json={'username':name,'password':'temporary-test-password'});assert r.status_code==200,r.text
        client.headers.update({'X-Local-Token':r.json()['token'],'X-Profile-ID':'1'})
        data=(Path(__file__).resolve().parents[1]/'backend/test-artifacts/speech-sample.wav').read_bytes()
        r=client.post('/api/speech/'+str(uuid4()),content=data);assert r.status_code==200,r.text
        transcript=r.json()['text']
        id=str(uuid4());r=client.post('/api/chats',json={'id':id,'lesson':'coffee'});assert r.status_code==200,r.text
        r=client.post('/api/chats/'+id+'/turn',json={'request_id':str(uuid4()),'text':transcript});assert r.status_code==200,r.text
        print(json.dumps({'asr':transcript,'reply':r.json()['chat']['messages'][-1]['text'],'local_test_data':'rolled back'},ensure_ascii=False))
finally:c.rollback();c.close()
