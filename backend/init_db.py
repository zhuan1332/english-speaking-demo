"""One-time provisioning. Root password is supplied in-process, never printed/saved."""
import os
import secrets
from pathlib import Path
import pymysql
from dotenv import dotenv_values

root = Path(__file__).resolve().parent
env_path = root / '.env'
current = dotenv_values(env_path) if env_path.exists() else {}
password = current.get('MYSQL_PASSWORD') or secrets.token_urlsafe(32)
c = pymysql.connect(host='127.0.0.1', port=3306, user='root', password=os.environ['MYSQL_ROOT_PASSWORD'], charset='utf8mb4')
try:
    with c.cursor() as cur:
        for statement in (root / 'schema.sql').read_text(encoding='utf-8').split(';'):
            if statement.strip(): cur.execute(statement)
        cur.execute("SELECT COUNT(*) FROM mysql.user WHERE User='speakeasy_demo_app' AND Host='localhost'")
        exists = cur.fetchone()[0]
        if exists and not current.get('MYSQL_PASSWORD'):
            raise RuntimeError('Application account already exists but local configuration is missing; no password was changed.')
        if not exists:
            cur.execute("CREATE USER 'speakeasy_demo_app'@'localhost' IDENTIFIED BY %s", (password,))
        cur.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON speakeasy_demo.* TO 'speakeasy_demo_app'@'localhost'")
    c.commit()
finally:
    c.close()
values = {'MYSQL_HOST':'127.0.0.1','MYSQL_PORT':'3306','MYSQL_DATABASE':'speakeasy_demo','MYSQL_USER':'speakeasy_demo_app',
          'MYSQL_PASSWORD':password,'SILICONFLOW_API_KEY':'','SILICONFLOW_MODEL':'deepseek-ai/DeepSeek-V4-Flash','AI_DAILY_CALL_LIMIT':'100', **current}
env_path.write_text('\n'.join(f'{k}={v}' for k,v in values.items())+'\n', encoding='utf-8')
print('Created project-only database and limited application account. Secrets were not printed.')
