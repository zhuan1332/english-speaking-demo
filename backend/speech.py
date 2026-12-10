import hashlib,io,json,re,threading,wave,array,sys
from uuid import UUID
import httpx
from fastapi import APIRouter,Depends,HTTPException,Request
from auth import authorized,uid
from db import transaction,encode
from config import settings
router=APIRouter(prefix='/api')
_lock=threading.Lock()
def validate_audio(data):
    if len(data)>3_900_000:raise HTTPException(413,'录音超过 120 秒，请分段练习。')
    try:
        with wave.open(io.BytesIO(data)) as w:
            if w.getnchannels()!=1 or w.getsampwidth()!=2 or w.getframerate()!=16000:raise ValueError()
            duration=w.getnframes()/16000
            if not .3<=duration<=120:raise ValueError()
            raw=w.readframes(w.getnframes())
            if len(raw)!=w.getnframes()*2:raise ValueError()
        samples=array.array('h',raw)
        if sys.byteorder!='little':samples.byteswap()
        if sum(x*x for x in samples)/len(samples)<25:raise HTTPException(422,'没有检测到有效声音，请靠近麦克风重录。')
        return duration
    except (wave.Error,EOFError,ValueError):raise HTTPException(422,'请录制 0.3–120 秒的有效英语音频。')
def transcribe(data):
    s=settings();key=s.get('SILICONFLOW_API_KEY','').strip()
    if not key:raise HTTPException(503,'请先配置硅基流动 API Key。')
    try:
        r=httpx.post('https://api.siliconflow.cn/v1/audio/transcriptions',headers={'Authorization':'Bearer '+key},data={'model':s.get('SILICONFLOW_ASR_MODEL','FunAudioLLM/SenseVoiceSmall')},files={'file':('recording.wav',data,'audio/wav')},timeout=httpx.Timeout(50,connect=10),trust_env=False)
    except httpx.TimeoutException:raise HTTPException(504,'语音识别超时，录音已保存在本机，可以重试。')
    except httpx.RequestError:raise HTTPException(502,'无法连接语音识别服务，请稍后重试。')
    if r.status_code!=200:raise HTTPException(502,{401:'语音识别密钥无效。',402:'硅基流动余额不足。',429:'语音识别请求过多，请稍后重试。'}.get(r.status_code,'语音识别服务暂时不可用，请检查模型配置。'))
    try:text=re.sub(r'<\|[^>]*\|>','',r.json()['text']).strip()
    except (ValueError,KeyError,TypeError):raise HTTPException(502,'语音识别返回格式异常。')
    if not text or not re.search('[a-zA-Z]',text):raise HTTPException(422,'未识别到英语内容，请回听并重新录制。')
    if len(text)>1000:raise HTTPException(422,'识别内容过长，请把录音分成更短的句子。')
    return text
@router.post('/speech/{request_id}',dependencies=[Depends(authorized)])
async def speech(request_id:UUID,request:Request):
    # Read asynchronously; execute network/DB work in a thread so other learners can use the app.
    data=await request.body()
    from starlette.concurrency import run_in_threadpool
    return await run_in_threadpool(process,str(request_id),data)
def process(id,data):
    duration=validate_audio(data);fingerprint=hashlib.sha256(data).hexdigest()
    if not _lock.acquire(False):raise HTTPException(409,'另一段语音正在识别，请稍后重试。')
    reserved=False
    try:
        with transaction() as q:
            q.execute('SELECT * FROM asr_requests WHERE user_id=%s AND id=%s',(uid(),id));old=q.fetchone()
            if old:
                if old['fingerprint']!=fingerprint:raise HTTPException(409,'录音编号已被其他内容使用。')
                if old['status']=='complete':return json.loads(old['result'])
                raise HTTPException(409,'上次识别未完成，请重新发起识别。')
            q.execute('SELECT COUNT(*) AS n FROM asr_requests WHERE created_at>=CURRENT_DATE')
            if q.fetchone()['n']>=int(settings().get('ASR_DAILY_CALL_LIMIT',100)):raise HTTPException(429,'已达到今日语音识别上限。')
            q.execute("INSERT INTO asr_requests(user_id,id,fingerprint,status) VALUES(%s,%s,%s,'pending')",(uid(),id,fingerprint));reserved=True
        result={'text':transcribe(data),'duration':round(duration,2)}
        with transaction() as q:q.execute("UPDATE asr_requests SET status='complete',result=%s WHERE user_id=%s AND id=%s",(encode(result),uid(),id))
        return result
    except Exception:
        if reserved:
            with transaction() as q:q.execute("UPDATE asr_requests SET status='failed' WHERE user_id=%s AND id=%s",(uid(),id))
        raise
    finally:_lock.release()
