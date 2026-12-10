import httpx
from fastapi import HTTPException
from config import settings

def model_reply(messages, max_tokens=240):
    s = settings()
    key = (s.get('SILICONFLOW_API_KEY') or '').strip()
    if not key:
        raise HTTPException(503, '尚未配置 硅基流动 API Key。请在 backend/.env 填写 SILICONFLOW_API_KEY。')
    try:
        response = httpx.post('https://api.siliconflow.cn/v1/chat/completions',
            headers={'Authorization':f'Bearer {key}'},
            json={'model':s.get('SILICONFLOW_MODEL','deepseek-ai/DeepSeek-V4-Flash'), 'messages':messages,
                  'stream':False,'enable_thinking':False,'max_tokens':max_tokens},
            timeout=httpx.Timeout(45, connect=10),trust_env=False)
    except httpx.TimeoutException:
        raise HTTPException(504, 'AI 回复超时。你的输入仍保留，可稍后重试；本次可能已产生上游费用。')
    except httpx.RequestError:
        raise HTTPException(502, '暂时无法连接硅基流动，请检查网络后重试。')
    if response.status_code != 200:
        messages = {401:'硅基流动密钥无效，请检查本机配置。',402:'硅基流动余额不足，请检查账户。',429:'硅基流动请求过于频繁，请稍后重试。'}
        raise HTTPException(502, messages.get(response.status_code, '硅基流动服务暂时不可用，请稍后重试。'))
    try:
        data = response.json()
        choice = data['choices'][0]
        text = choice['message']['content'].strip()
        if not text or choice.get('finish_reason') not in (None,'stop'):
            raise ValueError('empty or truncated')
        return text, data.get('usage', {})
    except (ValueError,KeyError,IndexError,TypeError,AttributeError):
        raise HTTPException(502, 'AI 未返回完整回复，请重试。')
