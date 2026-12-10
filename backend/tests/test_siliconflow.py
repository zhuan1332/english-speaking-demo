import httpx
import ai

def test_siliconflow_request_contract(monkeypatch):
    monkeypatch.setattr(ai,'settings',lambda:{'SILICONFLOW_API_KEY':'test-only','SILICONFLOW_MODEL':'deepseek-ai/DeepSeek-V4-Flash'})
    def post(url,headers,json,timeout,trust_env):
        assert trust_env is False
        assert url=='https://api.siliconflow.cn/v1/chat/completions'
        assert headers['Authorization']=='Bearer test-only'
        assert json['enable_thinking'] is False
        assert 'thinking' not in json
        assert json['model']=='deepseek-ai/DeepSeek-V4-Flash'
        return httpx.Response(200,json={'choices':[{'message':{'content':'Hello!'},'finish_reason':'stop'}],'usage':{'total_tokens':12}})
    monkeypatch.setattr(ai.httpx,'post',post)
    assert ai.model_reply([{'role':'user','content':'Hi'}])==('Hello!',{'total_tokens':12})
