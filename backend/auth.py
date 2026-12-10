import hashlib,hmac,secrets,time,threading
from contextvars import ContextVar
from datetime import datetime,timedelta,timezone
from pathlib import Path
from fastapi import APIRouter,Request,Response,HTTPException,Depends
from pydantic import BaseModel,Field
from db import transaction

router=APIRouter(prefix='/api')
current_user=ContextVar('user',default=None)
def uid():
    u=current_user.get()
    if not u:raise HTTPException(401,'请先登录。')
    return u['id']
def hash_password(password):
    salt=secrets.token_hex(16)
    return salt+':'+hashlib.scrypt(password.encode(),salt=salt.encode(),n=16384,r=8,p=1).hex()
def verify(password,stored):
    if not stored:return False
    salt,digest=stored.split(':')
    return hmac.compare_digest(digest,hashlib.scrypt(password.encode(),salt=salt.encode(),n=16384,r=8,p=1).hex())
def lookup(request):
    token=request.cookies.get('speakeasy_session','')
    with transaction() as q:
        q.execute('SELECT u.id,u.username,u.role,s.csrf FROM login_sessions s JOIN users u ON u.id=s.user_id WHERE s.id=%s AND s.expires_at>UTC_TIMESTAMP()',(hashlib.sha256(token.encode()).hexdigest(),))
        return q.fetchone()
async def authorized(request:Request):
    u=lookup(request)
    if not u:raise HTTPException(401,'登录已过期，请重新登录。')
    if request.headers.get('x-profile-id')!=str(u['id']):raise HTTPException(401,'账号已切换，请刷新页面重新登录。')
    if not hmac.compare_digest(request.headers.get('x-local-token',''),u['csrf']):raise HTTPException(401,'登录连接已更新，请刷新页面。')
    current_user.set(u)
    return u
async def administrator(u=Depends(authorized)):
    if u['role']!='admin':raise HTTPException(403,'仅管理员可访问后台。')
    return u
class Credentials(BaseModel):
    username:str=Field(pattern=r'^[a-zA-Z0-9_]{3,40}$')
    password:str=Field(min_length=8,max_length=128)
class Setup(Credentials):
    setup_code:str
class NewUser(Credentials):
    role:str=Field(default='user',pattern='^(admin|user)$')
_attempts=[]
_lock=threading.Lock()
def rate_limit():
    with _lock:
        now=time.monotonic();_attempts[:]=[t for t in _attempts if now-t<60]
        if len(_attempts)>=20:raise HTTPException(429,'尝试次数过多，请一分钟后重试。')
        _attempts.append(now)
def login_response(q,u,response):
    token=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(32)
    q.execute('INSERT INTO login_sessions(id,user_id,csrf,expires_at) VALUES(%s,%s,%s,%s)',(hashlib.sha256(token.encode()).hexdigest(),u['id'],csrf,datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(days=7)))
    response.set_cookie('speakeasy_session',token,httponly=True,samesite='strict',max_age=604800,path='/api')
    return {'user':{k:u[k] for k in ('id','username','role')},'token':csrf}
@router.get('/auth/me')
def me(request:Request):
    with transaction() as q:
        q.execute('SELECT password_hash FROM users WHERE id=1');setup=q.fetchone()['password_hash'] is None
    u=lookup(request)
    return {'setupRequired':setup,'user':{k:u[k] for k in ('id','username','role')} if u else None,'token':u['csrf'] if u else ''}
@router.post('/auth/setup')
def setup(body:Setup,response:Response):
    rate_limit()
    f=Path(__file__).parent/'admin-setup.txt'
    if not f.exists() or not hmac.compare_digest(body.setup_code.strip(),f.read_text().strip()):raise HTTPException(403,'初始化码不正确，请查看本机 backend/admin-setup.txt。')
    with transaction() as q:
        q.execute('SELECT * FROM users WHERE id=1 FOR UPDATE');u=q.fetchone()
        if u['password_hash']:raise HTTPException(409,'管理员已设置，请登录。')
        q.execute('UPDATE users SET username=%s,password_hash=%s WHERE id=1',(body.username,hash_password(body.password)))
        u['username']=body.username
        return login_response(q,u,response)
@router.post('/auth/login')
def login(body:Credentials,response:Response):
    rate_limit()
    with transaction() as q:
        q.execute('SELECT * FROM users WHERE username=%s',(body.username,));u=q.fetchone()
        if not u or not verify(body.password,u['password_hash']):raise HTTPException(401,'用户名或密码不正确。')
        return login_response(q,u,response)
@router.post('/auth/logout')
def logout(request:Request,response:Response,u=Depends(authorized)):
    with transaction() as q:q.execute('DELETE FROM login_sessions WHERE id=%s',(hashlib.sha256(request.cookies.get('speakeasy_session','').encode()).hexdigest(),))
    response.delete_cookie('speakeasy_session',path='/api')
    return {'ok':True}
@router.get('/admin/users')
def users(u=Depends(administrator)):
    with transaction() as q:
        q.execute('SELECT id,username,role,created_at FROM users ORDER BY id');return q.fetchall()
@router.post('/admin/users')
def create_user(body:NewUser,u=Depends(administrator)):
    with transaction() as q:
        q.execute('SELECT id FROM users WHERE username=%s',(body.username,))
        if q.fetchone():raise HTTPException(409,'用户名已存在。')
        q.execute('INSERT INTO users(username,password_hash,role) VALUES(%s,%s,%s)',(body.username,hash_password(body.password),body.role));id=q.lastrowid
        q.execute('INSERT INTO app_meta(id,revision) VALUES(%s,0)',(id,))
    return {'id':id,'username':body.username,'role':body.role}
