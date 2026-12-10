"""One-time, restartable migration. Does not change application DB grants."""
import os,json,secrets
from pathlib import Path
import pymysql
from config import settings
s=settings()
c=pymysql.connect(host=s.get('MYSQL_HOST','127.0.0.1'),user='root',password=os.environ['MYSQL_ROOT_PASSWORD'],database='speakeasy_demo',charset='utf8mb4',cursorclass=pymysql.cursors.DictCursor)
root=Path(__file__).parent
with c.cursor() as q:
    backup={}
    for table in ['app_meta','video_progress','vocabulary','learning_events','reviews','chat_records','ai_sessions','ai_requests']:
        q.execute('SELECT * FROM '+table);backup[table]=q.fetchall()
    folder=root/'backups';folder.mkdir(exist_ok=True)
    (folder/('before-users-'+secrets.token_hex(4)+'.json')).write_text(json.dumps(backup,ensure_ascii=False,default=str),encoding='utf-8')
    q.execute("CREATE TABLE IF NOT EXISTS users (id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(40) UNIQUE NOT NULL, password_hash VARCHAR(256) NULL, role VARCHAR(10) NOT NULL DEFAULT 'user', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    q.execute("INSERT IGNORE INTO users(id,username,role) VALUES(1,'admin','admin')")
    q.execute("CREATE TABLE IF NOT EXISTS login_sessions (id CHAR(64) PRIMARY KEY,user_id INT NOT NULL,csrf VARCHAR(64) NOT NULL,expires_at DATETIME NOT NULL,INDEX(user_id))")
    for table in ['video_progress','vocabulary','learning_events','reviews','chat_records','ai_sessions','ai_requests']:
        q.execute("SELECT COUNT(*) AS n FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name=%s AND column_name='user_id'",(table,))
        if not q.fetchone()['n']:
            q.execute('ALTER TABLE '+table+' ADD user_id INT NOT NULL DEFAULT 1, DROP PRIMARY KEY, ADD PRIMARY KEY(user_id,id)')
    q.execute("CREATE TABLE IF NOT EXISTS asr_requests (user_id INT NOT NULL,id VARCHAR(100) NOT NULL,fingerprint CHAR(64) NOT NULL,status VARCHAR(20) NOT NULL,result JSON NULL,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(user_id,id))")
c.commit();c.close()
f=root/'admin-setup.txt'
if not f.exists():f.write_text(secrets.token_urlsafe(24),encoding='utf-8')
print('User migration complete; original records assigned to administrator 1. Backup saved.')
