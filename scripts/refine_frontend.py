from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent/'frontend/src'
def edit(path, replacements):
    p=ROOT/path;s=p.read_text(encoding='utf-8')
    for a,b in replacements:
        assert a in s, (path,a[:80])
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
edit('store.ts',[("sources:{lesson:string;segment:number;sentence:string;zh:string}[]", "sources:{lesson:string;segment:number;sentence:string;zh:string;chat?:string}[]")])
edit('components/SceneChat.vue',[
 ("collect:[text:string,lesson:string,segment:number]", "collect:[text:string,lesson:string,segment:number,chat?:string]"),
 ("const mode=ref('guided'),chatId=ref(props.resume||''),input=ref(''),busy", "const mode=ref('guided'),chatId=ref(props.resume||''),busy"),
 ("recordings=ref<string[]>([]),messagesEl", "messagesEl"),
 ("const chat=computed(()=>state.chats.find(c=>c.id===chatId.value));", "const chat=computed(()=>state.chats.find(c=>c.id===chatId.value));const input=computed({get:()=>chat.value?.draft||'',set:v=>{if(chat.value)chat.value.draft=v;}});const recordings=computed(()=>chat.value?.recordings||[]);function savedRecording(id:string){if(chat.value)(chat.value.recordings??=[]).push(id);emit('notify','录音已保存。当前请在输入框手动填写你说的话，以继续演示对话。');}"),
 ("chat.value.ended=true;speechSynthesis?.cancel();", "chat.value.ended=true;if('speechSynthesis' in window)speechSynthesis.cancel();"),
 ("emit('collect',m.text,lesson.id,-1)", "emit('collect',m.text,lesson.id,-1,chat.id)"),
 ("@saved=\"id=>{recordings.push(id);emit('notify','录音已保存。当前请在输入框手动填写你说的话，以继续演示对话。')}\"", "@saved=\"savedRecording\""),
 ("chatId='';recordings=[]", "chatId=''"),
 ("<details class=\"mt\">", "<div v-if=\"recordings.length\" class=\"mt\"><h4>本次录音</h4><Recorder :existing=\"recordings\" @saved=\"savedRecording\"/></div><details class=\"mt\">")
])
edit('App.vue',[
 ("const modal=ref<{text:string;lesson:string;segment:number;meaning:string;note:string;type:string;tags:string}", "const modal=ref<{id?:string;chat?:string;text:string;lesson:string;segment:number;meaning:string;note:string;type:string;tags:string}"),
 ("function openCollect(text:string,id:string,seg:number)", "function openCollect(text:string,id:string,seg:number,chat?:string)"),
 ("modal.value={text,lesson:id,segment:seg,meaning:", "modal.value={text,chat,lesson:id,segment:seg,meaning:"),
 ("let w=state.words.find(w=>normalized(w.text)===normalized(text));", "let w=state.words.find(w=>m.id?w.id===m.id:normalized(w.text)===normalized(text));const duplicate=state.words.find(w=>w.id!==m.id&&normalized(w.text)===normalized(text));if(m.id&&duplicate){notify('该表达已收藏，请使用原有条目，避免重复。');return;}"),
 ("else {w.meaning=m.meaning||w.meaning;w.note=m.note||w.note;w.tags=m.tags||w.tags;}", "else {w.text=text;w.meaning=m.meaning;w.note=m.note;w.tags=m.tags;w.type=m.type;}"),
 ("w.sources.push({lesson:m.lesson,segment:m.segment,sentence:seg?.en||text,zh:seg?.zh||m.meaning})", "w.sources.push({lesson:m.lesson,segment:m.segment,sentence:seg?.en||text,zh:seg?.zh||m.meaning,chat:m.chat})"),
 ("go('/learn/'+w.sources[0]?.lesson+'?tab=transcript')", "go(w.sources[0]?.chat?'/chat/'+w.sources[0].lesson+'?resume='+w.sources[0].chat:'/learn/'+w.sources[0]?.lesson+'?tab=transcript')"),
 ("modal={text:w.text,lesson:w.sources[0].lesson", "modal={id:w.id,chat:w.sources[0].chat,text:w.text,lesson:w.sources[0].lesson"),
 ("function hashChange(){", "function escapeModal(e:KeyboardEvent){if(e.key==='Escape'){modal.value=null;review.value=null;showSettings.value=false;menu.value=false;}}\nfunction hashChange(){"),
 ("onMounted(async()=>{window.addEventListener('hashchange',hashChange);", "onMounted(async()=>{window.addEventListener('keydown',escapeModal);window.addEventListener('hashchange',hashChange);"),
 ("onBeforeUnmount(()=>{window.removeEventListener('hashchange',hashChange);", "onBeforeUnmount(()=>{window.removeEventListener('keydown',escapeModal);window.removeEventListener('hashchange',hashChange);")
])
edit('components/VideoLearning.vue',[
 ("class=\"icon-btn\" :disabled=\"segment===0\"", "class=\"icon-btn\" aria-label=\"上一句\" :disabled=\"segment===0\""),
 ("class=\"icon-btn\" :disabled=\"segment===lesson.segments.length-1\"", "class=\"icon-btn\" aria-label=\"下一句\" :disabled=\"segment===lesson.segments.length-1\"")
])
print('Applied frontend interaction fixes.')
