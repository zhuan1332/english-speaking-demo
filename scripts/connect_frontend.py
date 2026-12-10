from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=root/'frontend/src/App.vue'
s=p.read_text(encoding='utf-8')
s=s.replace("import {ref,computed,onMounted,onBeforeUnmount} from 'vue';", "import {ref,computed,onMounted,onBeforeUnmount} from 'vue';import {retrySync,reloadDatabase} from './sync';")
s=s.replace("state.reviews.unshift({id:w.id,date:","state.reviews.unshift({id:crypto.randomUUID(),wordId:w.id,date:")
s=s.replace('本机保存 · 前端 Demo','Python + MySQL')
s=s.replace('前端体验版','数据库体验版')
s=s.replace('本机前端 Demo · 学习数据保存在当前浏览器','{{persistence.status}} · 录音仅存本机浏览器')
s=s.replace('第一版前端已提供完整页面与交互。观看、收藏和练习记录使用浏览器本地存储，录音使用 IndexedDB。','学习记录、生词与表达、视频进度通过 Python 保存到本机 MySQL。浏览器保留缓存；录音仍保存在当前浏览器。当前为本机单人学习空间。')
s=s.replace('AI 问答和对话为规则演示；无真实语义评估、语音转写或发音评分。原文解锁目前是前端流程控制，后端接入后再实施服务端校验。','场景对话已接入 DeepSeek，需填写后端密钥；视频理解问答和报告仍为规则检查。暂不提供语音转写或发音评分。观看进度已入库，解锁仍依赖前端上报，不属于防作弊校验。')
s=s.replace('<button class="btn danger wide mt" @click="confirmClear=true">清空本机演示记录</button>', '<div class="answer-box"><strong>{{persistence.status}}</strong><p>DeepSeek：{{persistence.aiConfigured?"已配置（以实际调用为准）":"尚未填写密钥"}}</p><p v-if="persistence.error">{{persistence.error}}</p></div><button class="btn wide mt" @click="retrySync">重试连接 / 检查 AI 配置</button><button class="btn wide mt" @click="reloadDatabase">备份本页并读取数据库版本</button>')
# Show status near the page title, not only below the fold.
s=s.replace('<span class="demo-indicator">', '<span class="demo-indicator">')
s=s.replace('<main', '<main', 1)
s=s.replace('<footer class="page-footer">', '<footer class="page-footer">')
needle='<div v-if="persistence.error"'
if needle not in s:
    raise RuntimeError('Expected persistence error banner')
s=s.replace('数据库体验版</span>', '{{persistence.status}}</span>')
p.write_text(s,encoding='utf-8')

p=root/'frontend/src/components/SceneChat.vue'
s=p.read_text(encoding='utf-8')
s=s.replace("import {state,log} from '../store';import {opening,reply,evaluate} from '../demoService';", "import {state,log,persistence} from '../store';import {evaluate} from '../demoService';import {api,ApiError} from '../api';")
s=s.replace("const mode=ref('guided')", "const error=ref(''),pending=ref<{id:string;text:string;hint:boolean}|null>(null);const mode=ref('guided')")
start=s.index('function start()')
end=s.index('function toggleHint()',start)
s=s[:start]+'''async function start(){
 if(busy.value)return;busy.value=true;error.value='';
 try{const c=await api<Chat>('/chats','POST',{id:crypto.randomUUID(),lesson:props.lesson.id,mode:mode.value});
 state.chats.unshift(c);chatId.value=c.id;history.replaceState(null,'','#/chat/'+props.lesson.id+'?resume='+c.id);showText.value=mode.value==='guided';log('chat','开始 DeepSeek 场景对话',props.lesson.id);speak(c.messages[0].text);
 }catch(e){error.value=(e as Error).message;}finally{busy.value=false;}
}
async function send(){
 const c=chat.value;if(!c||busy.value||!input.value.trim()||c.ended)return;
 if(c.provider!=='deepseek'){error.value='这是旧版演示记录，请重新开始真实 AI 对话。';return;}
 const text=input.value.trim();if(!pending.value||pending.value.text!==text)pending.value={id:crypto.randomUUID(),text,hint:hint.value};
 busy.value=true;error.value='';
 try{const response=await api<{chat:Chat}>('/chats/'+c.id+'/turn','POST',{request_id:pending.value.id,text,hint:pending.value.hint});
 Object.assign(c,response.chat);input.value='';pending.value=null;hint.value=false;speak(c.messages.at(-1)!.text);
 if(c.ended)log('chat-done','完成 DeepSeek 场景演练',props.lesson.id);
 }catch(e){error.value=(e as Error).message;if(e instanceof ApiError&&e.status!==0)pending.value=null;}
 finally{busy.value=false;await nextTick();messagesEl.value?.scrollTo(0,messagesEl.value.scrollHeight);}
}
async function finish(){const c=chat.value;if(!c)return;error.value='';busy.value=true;
 try{if(c.provider==='deepseek')Object.assign(c,await api<Chat>('/chats/'+c.id+'/finish','POST'));else c.ended=true;
 if('speechSynthesis' in window)speechSynthesis.cancel();log('chat-done','完成场景演练',props.lesson.id);
 }catch(e){error.value=(e as Error).message;}finally{busy.value=false;}
}
''' + s[end:]
s=s.replace('规则对话演示 · 尚未连接 AI', '{{persistence.aiConfigured?"DeepSeek · 真实 AI 对话":"DeepSeek · 待配置密钥"}}')
s=s.replace('<div class="scene-layout">','<div v-if="error" class="feedback" role="alert">{{error}}</div><div class="scene-layout">')
s=s.replace('语音播放使用浏览器朗读。录音真实保存；自动转写与开放式 AI 对话将在后端阶段接入。','对话由 DeepSeek 生成，文字会发送至 DeepSeek。开场白预先准备，后续回复根据你的表达生成。语音使用浏览器朗读；录音暂不自动转写。')
s=s.replace('<button class="btn primary wide" @click="start">开始对话', '<button class="btn primary wide" :disabled="busy" @click="start">{{busy?"正在连接…":"开始对话"}}')
s=s.replace("'Alex · 演示回复'", "(chat.provider==='deepseek'?'Alex · DeepSeek':'Alex · 旧版演示')")
s=s.replace('前端模式只提供沟通思路，翻译辅助待接入 AI。','这里提供预设沟通思路，不额外调用模型。')
s=s.replace('以下仅为关键词规则检查，不代表 AI 语义评价。','对话已保存。下方目标仍采用关键词检查，不代表 AI 语义评价。')
s=s.replace('<div class="chat-composer">','<div class="chat-composer"><div v-if="chat.provider!==\'deepseek\'" class="answer-box">旧版演示记录可回看。<button class="btn" @click="chatId=\'\'">开始真实 AI 对话</button></div>')
p.write_text(s,encoding='utf-8')
print('Connected frontend persistence and real AI chat UI.')
