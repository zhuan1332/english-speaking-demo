<script setup lang="ts">
import {recognize} from '../speech';
import {ref,computed,onMounted,onBeforeUnmount,watch} from 'vue';
import type {Lesson} from '../content';
import {progress,log} from '../store';
import {addRange,coverage,diffWords,tokens} from '../domain';
import Icon from './UiIcon.vue';import Recorder from './Recorder.vue';
const props=defineProps<{lesson:Lesson;initialTab?:string}>();
const emit=defineEmits<{back:[];scenario:[id:string];report:[id:string];collect:[text:string,lesson:string,segment:number];notify:[text:string]}>();
const p=computed(()=>progress(props.lesson.id));
const tab=ref(props.initialTab||'questions'),player=ref<HTMLVideoElement>(),playing=ref(false),current=ref(0),length=ref(props.lesson.duration),rate=ref(1),qindex=ref(0),answer=ref(''),feedback=ref(''),showAnswer=ref(false),segment=ref(0),whole=ref(false),checked=ref(false),translation=ref(false),textVisible=ref(false),selection=ref(''),selectedSegment=ref(0),mediaError=ref(''),loop=ref(false);
const tabItems=[{id:'questions',name:'理解问答',icon:'help'},{id:'dictation',name:'听写复现',icon:'book'},{id:'shadow',name:'跟读练习',icon:'mic'},{id:'transcript',name:'原文积累',icon:'bookmark'}];
const ratio=computed(()=>coverage(p.value.ranges,length.value));const key=computed(()=>whole.value?'all':String(segment.value));
const draft=computed({get:()=>p.value.drafts[key.value]||'',set:v=>p.value.drafts[key.value]=v});
const expected=computed(()=>whole.value?props.lesson.segments.map(s=>s.en).join(' '):props.lesson.segments[segment.value].en);
const diff=computed(()=>checked.value?diffWords(expected.value,draft.value):[]);
const collectableDiff=computed(()=>{
 const indices=whole.value?props.lesson.segments.flatMap((s,i)=>tokens(s.en).map(()=>i)):tokens(expected.value).map(()=>segment.value);
 let index=0;
 return diff.value.map(d=>{const sourceSegment=indices[index]??segment.value;if(d.expected)index++;return {...d,segment:sourceSegment};});
});
function selectDiff(event:Event){
 const root=event.currentTarget as HTMLElement,sel=window.getSelection();
 selection.value='';
 if(!sel?.rangeCount||sel.isCollapsed)return;
 const range=sel.getRangeAt(0);
 if(!root.contains(range.startContainer)||!root.contains(range.endContainer))return;
 const selected=Array.from(root.querySelectorAll<HTMLElement>('[data-expected]')).filter(el=>{
  if(!range.intersectsNode(el))return false;
  const part=document.createRange();part.selectNodeContents(el);
  if(range.compareBoundaryPoints(Range.START_TO_START,part)>0)part.setStart(range.startContainer,range.startOffset);
  if(range.compareBoundaryPoints(Range.END_TO_END,part)<0)part.setEnd(range.endContainer,range.endOffset);
  return !!part.toString().trim();
 });
 const text=selected.map(el=>el.textContent?.trim()).join(' ');
 if(!text||text.length>300)return;
 selectedSegment.value=Number(selected[0]?.dataset.segment??segment.value);selection.value=text;
}
const q=computed(()=>props.lesson.questions[qindex.value]);const recordIds=computed(()=>p.value.recordings.filter(r=>r.segment===segment.value).map(r=>r.id));
const activeSentence=computed(()=>props.lesson.segments.findIndex(s=>current.value>=s.start&&current.value<s.end));
const transcriptPage=ref(1),transcriptContainer=ref<HTMLElement>();
const transcriptPageSize=3;
const transcriptPages=computed(()=>Math.max(1,Math.ceil(props.lesson.segments.length/transcriptPageSize)));
const transcriptRows=computed(()=>props.lesson.segments.map((s,i)=>({s,i})).slice((transcriptPage.value-1)*transcriptPageSize,transcriptPage.value*transcriptPageSize));
function turnTranscriptPage(page:number){transcriptPage.value=Math.max(1,Math.min(transcriptPages.value,page));selection.value='';window.getSelection()?.removeAllRanges();transcriptContainer.value?.scrollTo({top:0});}
watch(()=>props.lesson.id,()=>{transcriptPage.value=1;selection.value='';});

let disposed=false;let previous=0,wall=performance.now(),heartbeat:number|undefined;const owner=crypto.randomUUID();
const leaseKey=()=>`speakeasy-player-${props.lesson.id}`;
function ownLease(){try{const lease=JSON.parse(localStorage.getItem(leaseKey())||'null');if(lease&&lease.owner!==owner&&Date.now()-lease.time<4000){emit('notify','另一个标签页正在播放此视频；请先暂停那里。');return false;}localStorage.setItem(leaseKey(),JSON.stringify({owner,time:Date.now()}));return true;}catch{return false;}}
function release(){try{const l=JSON.parse(localStorage.getItem(leaseKey())||'null');if(l?.owner===owner)localStorage.removeItem(leaseKey());}catch{}}
function resetBaseline(){previous=player.value?.currentTime||0;wall=performance.now();}
function tick(){const v=player.value;if(!v)return;current.value=v.currentTime;p.value.position=v.currentTime;const now=performance.now(),elapsed=(now-wall)/1000,delta=v.currentTime-previous;
 if(p.value.passes===0&&!v.paused&&!v.seeking&&!v.muted&&v.volume>0&&document.visibilityState==='visible'&&delta>0&&delta<=Math.max(.65,elapsed*v.playbackRate+.3)){
  p.value.ranges=addRange(p.value.ranges,previous,v.currentTime,length.value);
  if(coverage(p.value.ranges,length.value)>=.95){p.value.passes=1;p.value.ready=false;p.value.watchedAt=new Date().toISOString();log('watch','完成视频观看',props.lesson.id);}
 }
 previous=v.currentTime;wall=now;
 if(loop.value){const s=props.lesson.segments[segment.value];if(v.currentTime>=s.end){v.currentTime=s.start;resetBaseline();}}
}
async function toggle(){if(micActive.value)return;const v=player.value;if(!v)return;if(v.paused){if(!ownLease())return;try{await v.play();resetBaseline();}catch{mediaError.value='视频暂时无法播放，请重试。';}}else v.pause();}
function seek(time:number){if(!player.value)return;player.value.currentTime=time;current.value=time;resetBaseline();}
function playSegment(i:number){if(micActive.value||speechBusy.value)return;segment.value=i;seek(props.lesson.segments[i].start);if(player.value?.paused)void toggle();}
function chooseTab(id:string){tab.value=id;selection.value='';if(id==='transcript')markViewed();}
function markViewed(){if(!p.value.viewed){p.value.viewed=true;log('read','查看双语原文',props.lesson.id);}}
function submitAnswer(unknown=false){if(!answer.value.trim()&&!unknown)return;const text=unknown?'我没听懂':answer.value.trim();const hits=q.value.keys.filter(k=>text.toLowerCase().includes(k)).length;feedback.value=unknown?'已记录：尚未听懂。先重听相关对话，再尝试回答。':hits?'已找到相关要点，可对照参考答案。':'暂未找到相关要点，可以补充细节，或重听后再试。';(p.value.answers[String(qindex.value)]??=[]).push({text,result:feedback.value,assisted:p.value.viewed||showAnswer.value});log('answer',`完成理解问题 ${qindex.value+1}`,props.lesson.id);}
function check(){checked.value=true;(p.value.checks[key.value]??=[]).push({text:draft.value,at:new Date().toISOString(),assisted:p.value.viewed});log('dictation','完成一次听写校验',props.lesson.id);markViewed();}
function loaded(){length.value=player.value?.duration||props.lesson.duration;if(player.value&&p.value.position&&p.value.position<length.value-.2)seek(p.value.position);}
function selectText(event:Event){const sel=window.getSelection();const text=sel?.toString().trim()||'';if(!text||text.length>300){selection.value='';return;}const el=event.currentTarget as HTMLElement;if(!sel?.anchorNode||!sel.focusNode||!el.contains(sel.anchorNode)||!el.contains(sel.focusNode))return;const sentence=(sel.anchorNode.parentElement?.closest('[data-segment]') as HTMLElement|undefined);selectedSegment.value=Number(sentence?.dataset.segment||0);selection.value=text;}
const speechBusy=ref(false),speechError=ref(''),micActive=ref(false),lastRecording=ref<{id:string;segment:number}>();
const shadowText=computed(()=>p.value.shadowTexts?.[String(segment.value)]?.text||'');
const shadowDiff=computed(()=>shadowText.value?diffWords(props.lesson.segments[segment.value].en,shadowText.value):[]);
async function saveRecording(id:string){const index=segment.value;p.value.recordings.push({id,segment:index,date:new Date().toISOString()});lastRecording.value={id,segment:index};log('record','保存跟读录音',props.lesson.id);await checkSpeech(id,index);}
async function checkSpeech(id:string,index:number){if(speechBusy.value)return;const target=p.value;speechBusy.value=true;speechError.value='';try{const r=await recognize(id);if(disposed)return;(target.shadowTexts??={})[String(index)]={text:r.text,date:new Date().toISOString()};markViewed();log('shadow','完成跟读内容识别',props.lesson.id);}catch(e){speechError.value=(e as Error).message;}finally{speechBusy.value=false;}}
function microphoneActive(value:boolean){micActive.value=value;if(value)player.value?.pause();}
function visibility(){if(document.hidden)player.value?.pause();resetBaseline();}
watch(qindex,()=>{answer.value='';feedback.value='';showAnswer.value=false;});watch([segment,whole],()=>{checked.value=false;selection.value='';});
watch(rate,v=>{if(player.value)player.value.playbackRate=v;});
onMounted(()=>{document.addEventListener('visibilitychange',visibility);heartbeat=window.setInterval(()=>{if(playing.value&&!ownLease())player.value?.pause();},1500);if(tab.value==='transcript')markViewed();});
onBeforeUnmount(()=>{disposed=true;player.value?.pause();release();clearInterval(heartbeat);document.removeEventListener('visibilitychange',visibility);});
const clock=(v:number)=>`${Math.floor(v/60)}:${String(Math.floor(v%60)).padStart(2,'0')}`;
</script>
<template>
 <div class="page-heading compact"><div><button class="text-button" @click="emit('back')"><Icon name="back" :size="16"/>返回视频库</button><h1>{{lesson.title}}</h1><p>{{lesson.subtitle}}</p></div><button class="btn" @click="emit('report',lesson.id)"><Icon name="chart"/>练习报告</button></div>
 <div class="learning-grid">
  <section class="video-side"><div class="video-shell"><video ref="player" :src="`/media/${lesson.id}.mp4`" :poster="`/media/${lesson.id}.png`" preload="metadata" playsinline @loadedmetadata="loaded" @timeupdate="tick" @seeking="resetBaseline" @seeked="resetBaseline" @play="playing=true;resetBaseline()" @pause="playing=false;release()" @ended="playing=false;release()" @error="mediaError='素材加载失败，请确认本机服务已启动并刷新页面。'" @click="toggle"/><button v-if="!playing" class="big-play" aria-label="播放视频" @click="toggle"><Icon name="play" :size="30"/></button><span class="video-badge">无字幕练习</span></div>
   <div class="player-controls"><button class="icon-btn" :aria-label="playing?'暂停':'播放'" @click="toggle"><Icon :name="playing?'pause':'play'"/></button><span class="small">{{clock(current)}}</span><input aria-label="视频进度" type="range" min="0" :max="length" step=".1" :value="current" @input="seek(Number(($event.target as HTMLInputElement).value))"/><span class="small muted">{{clock(length)}}</span><select v-model="rate" aria-label="播放速度"><option :value=".75">0.75×</option><option :value="1">1×</option><option :value="1.25">1.25×</option></select><button class="icon-btn" title="后退五秒" aria-label="后退五秒" @click="seek(Math.max(0,current-5))"><Icon name="reset"/></button></div>
   <p v-if="lesson.sourceUrl" class="small muted">素材来源：<a :href="lesson.sourceUrl" target="_blank" rel="noopener noreferrer">NASA（查看来源）</a></p>
   <p v-if="mediaError" class="error">{{mediaError}}</p>
   <div class="watch-summary"><span>{{p.passes>0?'已看完':'观看进度'}}</span><span>{{p.passes>0?100:Math.round(ratio*100)}}%</span></div>
   <button class="scenario-link" @click="emit('scenario',lesson.relatedScenario||lesson.id)"><span class="icon-tile"><Icon name="chat"/></span><div><strong>把这段对话，用在生活里</strong><p>进入相关场景，试着自己说</p></div><Icon name="arrow"/></button>
  </section>
  <section class="practice-panel"><div class="practice-tabs"><button v-for="t in tabItems" :key="t.id" :class="{active:tab===t.id}" :disabled="micActive||speechBusy" @click="chooseTab(t.id)"><Icon :name="t.icon" :size="17"/>{{t.name}}</button></div>
   <div v-if="tab==='questions'" class="panel-body"><div class="between"><span class="eyebrow">01 · UNDERSTAND</span><span class="muted small">问题 {{qindex+1}} / {{lesson.questions.length}}</span></div><h2>你听懂了多少？</h2><p class="muted">用中文或英文回答都可以，先关注意思。</p><div class="question-card"><span class="question-number">0{{qindex+1}}</span><h3>{{q.q}}</h3></div><textarea v-model="answer" rows="5" placeholder="试着回忆刚才的对话…" aria-label="理解问题回答"/><div class="between actions"><button class="text-button" @click="submitAnswer(true)">我还没听懂</button><button class="btn primary" :disabled="!answer.trim()" @click="submitAnswer()">提交回答<Icon name="arrow"/></button></div><div v-if="feedback" class="feedback"><span class="pill">要点反馈</span><p>{{feedback}}</p><button class="text-button" @click="seek(0);toggle()"><Icon name="headphones" :size="16"/>重新听一遍</button></div><button class="text-button mt" @click="showAnswer=!showAnswer;if(showAnswer)markViewed()">{{showAnswer?'收起':'查看'}}参考答案</button><div v-if="showAnswer" class="answer-box">{{q.answer}}</div><div class="between panel-footer"><button class="btn" :disabled="qindex===0" @click="qindex--">上一题</button><button class="btn" :disabled="qindex===lesson.questions.length-1" @click="qindex++">下一题<Icon name="chevron"/></button></div><p class="footnote">反馈根据关键词匹配，仅供参考。</p></div>
   <div v-if="tab==='dictation'" class="panel-body"><span class="eyebrow">02 · RECALL</span><h2>把听到的，写下来</h2><div class="between"><div class="segmented"><button :class="{active:!whole}" @click="whole=false">逐句听写</button><button :class="{active:whole}" @click="whole=true">整段听写</button></div><span class="small muted">自动保存</span></div><div v-if="!whole" class="sentence-nav"><button class="icon-btn" aria-label="上一句" :disabled="segment===0||speechBusy||micActive" @click="segment--"><Icon name="back"/></button><button class="text-button" @click="playSegment(segment)"><Icon name="volume"/>第 {{segment+1}} / {{lesson.segments.length}} 句</button><button class="icon-btn" aria-label="下一句" :disabled="segment===lesson.segments.length-1||speechBusy||micActive" @click="segment++"><Icon name="arrow"/></button></div><label class="checkbox small"><input type="checkbox" v-model="loop"/>循环当前句</label><textarea v-model="draft" rows="7" placeholder="Type what you hear… 不确定的地方可以写 ___" aria-label="听写内容"/><button class="btn primary wide mt" :disabled="!draft.trim()" @click="check"><Icon name="check"/>校验这次听写</button><div v-if="checked" class="feedback"><div class="between"><strong>逐词对照</strong><span class="small">{{diff.filter(d=>d.kind!=='ok').length}} 处差异</span></div><div class="diff-line dictation-diff" @mouseup="selectDiff" @touchend="selectDiff"><span v-for="(d,i) in collectableDiff" :key="i" :class="['diff-token',d.kind]" :title="d.kind==='missing'?'漏写':d.kind==='extra'?'多写':d.kind==='replace'?'替换词':'一致'"><s v-if="d.kind==='replace'||d.kind==='extra'">{{d.actual}}</s><span v-if="d.expected" data-expected :data-segment="d.segment">{{d.expected}}</span>{{' '}}</span></div><p class="small muted">选中正确文字可收藏。删除线为原输入，标点与大小写不计。</p><div v-if="selection" class="selection-bar"><span>“{{selection}}”</span><button class="btn primary small-btn" @mousedown.prevent @click="emit('collect',selection,lesson.id,selectedSegment);selection=''">收藏选中内容<Icon name="plus" :size="15"/></button><button class="icon-btn" aria-label="取消听写选词" @click="selection=''"><Icon name="x" :size="16"/></button></div></div></div>
   <div v-if="tab==='shadow'" class="panel-body"><span class="eyebrow">03 · SPEAK</span><h2>听一句，自己说一句</h2><div class="sentence-nav"><button class="icon-btn" aria-label="上一句" :disabled="segment===0||speechBusy||micActive" @click="segment--"><Icon name="back"/></button><button class="text-button" @click="playSegment(segment)"><Icon name="volume"/>播放原句 {{segment+1}}</button><button class="icon-btn" aria-label="下一句" :disabled="segment===lesson.segments.length-1||speechBusy||micActive" @click="segment++"><Icon name="arrow"/></button></div><button class="text-button" @click="textVisible=!textVisible;if(textVisible)markViewed()">{{textVisible?'隐藏':'查看'}}英文原句</button><div v-if="textVisible" class="answer-box english">{{lesson.segments[segment].en}}</div><div v-else class="audio-wave"><i v-for="n in 35" :key="n" :style="{height:(12+(n*17)%48)+'px'}"/></div><Recorder :key="lesson.id+'-'+segment" :existing="recordIds" :disabled="speechBusy" @active="microphoneActive" @saved="saveRecording"/><p v-if="speechBusy" role="status">正在识别跟读内容…</p><div v-if="speechError" class="error" role="alert">{{speechError}} <button v-if="lastRecording" class="text-button" :disabled="speechBusy" @click="checkSpeech(lastRecording.id,lastRecording.segment)">重试识别</button></div><div v-if="shadowText" class="answer-box"><strong>识别到的英语</strong><p class="english">{{shadowText}}</p><template><h4>与原句对比</h4><div class="speech-diff"><span v-for="(d,i) in shadowDiff" :key="i" :class="d.kind">{{d.kind==='missing'?'漏说：'+d.expected:d.kind==='replace'?'疑似说错：'+d.actual+' → '+d.expected:d.kind==='extra'?'多说：'+d.actual:d.actual}}</span></div></template></div><div class="soft-note mt"><Icon name="help"/><p>录音由硅基流动识别；对照结果仅供参考，不代表发音评分。</p></div></div>

   <div v-if="tab==='transcript'" class="panel-body"><div class="between"><span class="eyebrow">04 · COLLECT</span><button class="btn small-btn" @click="translation=!translation">{{translation?'仅看英文':'中英对照'}}</button></div><h2>好的表达，留下来</h2><p class="muted small">鼠标选中英文可收藏，点击时间回听原句。</p><div v-if="selection" class="selection-bar"><span>“{{selection}}”</span><button class="btn primary small-btn" @click="emit('collect',selection,lesson.id,selectedSegment);selection=''">查义 / 收藏<Icon name="plus" :size="15"/></button><button class="icon-btn" aria-label="关闭选区" @click="selection=''"><Icon name="x" :size="16"/></button></div><details v-if="lesson.expressions?.length" class="answer-box transcript-expressions"><summary>核心表达</summary><article v-for="e in lesson.expressions" :key="e.text"><strong>{{e.text}}</strong><p>{{e.meaning}}</p><button class="text-button" @click="playSegment(e.segment)">回听语境</button> · <button class="text-button" @click="emit('collect',e.text,lesson.id,e.segment)">收藏表达</button></article></details><div ref="transcriptContainer" class="transcript" @mouseup="selectText"><article v-for="{s,i} in transcriptRows" :key="i" :data-segment="i" :class="{speaking:activeSentence===i}"><div class="between"><button class="time-link" @click="playSegment(i)"><Icon name="volume" :size="13"/>{{clock(s.start)}}</button><button class="icon-btn" :aria-label="'收藏第'+(i+1)+'句'" @click="emit('collect',s.en,lesson.id,i)"><Icon name="bookmark" :size="16"/></button></div><p class="english">{{s.en}}</p><p v-if="translation" class="translation">{{s.zh}}</p></article></div><div class="transcript-pagination" aria-label="原文分页"><span class="small muted" aria-live="polite">第 {{transcriptPage}} / {{transcriptPages}} 页 · 共 {{lesson.segments.length}} 段</span><div><button class="btn small-btn" :disabled="transcriptPage===1" @click="turnTranscriptPage(transcriptPage-1)">上一页</button><button class="btn small-btn" :disabled="transcriptPage===transcriptPages" @click="turnTranscriptPage(transcriptPage+1)">下一页</button></div></div></div>
  </section>
 </div>
</template>
