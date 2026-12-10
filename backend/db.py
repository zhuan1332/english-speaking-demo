import json
from contextlib import contextmanager
import pymysql
from config import settings

def connect():
    s = settings()
    return pymysql.connect(host=s.get('MYSQL_HOST', '127.0.0.1'), port=int(s.get('MYSQL_PORT', 3306)),
        user=s.get('MYSQL_USER', 'speakeasy_demo_app'), password=s.get('MYSQL_PASSWORD', ''),
        database=s.get('MYSQL_DATABASE', 'speakeasy_demo'), charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor, connect_timeout=4, read_timeout=8, write_timeout=8)

@contextmanager
def transaction():
    c = connect()
    try:
        with c.cursor() as cursor:
            yield cursor
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()

def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))

TABLES = {'progress':'video_progress', 'words':'vocabulary', 'events':'learning_events', 'reviews':'reviews', 'chats':'chat_records'}

def read_state(cursor):
    from auth import uid
    user_id=uid()
    result = {}
    for key, table in TABLES.items():
        cursor.execute(f'SELECT id,payload FROM {table} WHERE user_id=%s ORDER BY updated_at DESC,id',(user_id,))
        rows = cursor.fetchall()
        result[key] = {r['id']:json.loads(r['payload']) for r in rows} if key == 'progress' else [json.loads(r['payload']) for r in rows]
    cursor.execute('SELECT payload FROM ai_sessions WHERE user_id=%s',(user_id,))
    authoritative = {c['id']:c for c in [json.loads(r['payload']) for r in cursor.fetchall()]}
    for chat in result['chats']:
        if chat['id'] in authoritative:
            chat.update(authoritative.pop(chat['id']))
    result['chats'] += list(authoritative.values())
    for key in ('words', 'events', 'reviews', 'chats'):
        result[key].sort(key=lambda x:x.get('date',''), reverse=True)
    return result

def write_state(cursor, state):
    from auth import uid
    user_id=uid()
    for key, table in TABLES.items():
        values = state[key].items() if key == 'progress' else ((v['id'], v) for v in state[key])
        pairs = [(user_id, key, encode(value)) for key, value in values]
        # Replace only this user’s records within a revision-checked transaction.
        cursor.execute(f'DELETE FROM {table} WHERE user_id=%s',(user_id,))
        if pairs:
            cursor.executemany(f'INSERT INTO {table} (user_id,id,payload) VALUES (%s,%s,%s)', pairs)
