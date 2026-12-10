<script setup lang="ts">
import {ref,onBeforeUnmount} from 'vue';
import Icon from './UiIcon.vue';
import {saveAudio,getAudio} from '../store';
const props=defineProps<{existing?:string[];disabled?:boolean}>();const emit=defineEmits<{saved:[id:string];active:[value:boolean]}>();
const recording=ref(false),pending=ref(false),error=ref(''),url=ref(''),seconds=ref(0),level=ref(0);
let disposed=false,cancelled=false,recorder:MediaRecorder|undefined,stream:MediaStream|undefined,timer:number|undefined,animation:number|undefined,meter:AudioContext|undefined;
function cleanup(){stream?.getTracks().forEach(t=>t.stop());stream=undefined;clearInterval(timer);if(animation!==undefined)cancelAnimationFrame(animation);if(meter){void meter.close().catch(()=>{});meter=undefined;}level.value=0;recording.value=false;emit('active',false);}
function showAudio(blob:Blob){if(url.value)URL.revokeObjectURL(url.value);url.value=URL.createObjectURL(blob);}
function monitor(s:MediaStream){try{meter=new AudioContext();const input=meter.createMediaStreamSource(s),analyser=meter.createAnalyser();analyser.fftSize=256;input.connect(analyser);const values=new Uint8Array(analyser.fftSize);const frame=()=>{if(disposed||!recording.value)return;analyser.getByteTimeDomainData(values);const rms=Math.sqrt(values.reduce((n,v)=>n+(v-128)**2,0)/values.length)/128;level.value=Math.min(100,Math.round(rms*400));animation=requestAnimationFrame(frame);};frame();}catch{/* Meter is optional; recording can continue. */}}
async function start(){
 if(props.disabled||pending.value||recording.value||disposed)return;
 error.value='';pending.value=true;cancelled=false;emit('active',true);
 try{
  if(!navigator.mediaDevices?.getUserMedia||typeof MediaRecorder==='undefined')throw new Error('此浏览器暂不支持录音，请使用新版 Chrome 或 Edge。');
  stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}});
  if(disposed||cancelled){cleanup();return;}
  const mime=['audio/webm;codecs=opus','audio/mp4','audio/webm'].find(t=>MediaRecorder.isTypeSupported(t));
  const active=new MediaRecorder(stream,mime?{mimeType:mime}:undefined);recorder=active;const chunks:BlobPart[]=[];
  active.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};
  active.onerror=()=>{cancelled=true;error.value='录音中断，请检查麦克风后重新录制。';pending.value=true;stop();cleanup();};
  active.onstop=async()=>{
   pending.value=true;
   // Retain the active lock until the blob is saved and its parent starts recognition.
   stream?.getTracks().forEach(t=>t.stop());clearInterval(timer);recording.value=false;
   try{if(disposed||cancelled)return;const blob=new Blob(chunks,{type:active.mimeType||'audio/webm'});
    if(blob.size<100||seconds.value<0.3){error.value='录音太短，请至少说完一个词再结束。';return;}
    const id=crypto.randomUUID();await saveAudio(id,blob);if(disposed)return;showAudio(blob);emit('saved',id);
   }catch{if(!disposed)error.value='录音保存失败，请检查浏览器可用空间后重试。';}
   finally{cleanup();pending.value=false;recorder=undefined;}
  };
  const started=performance.now();active.start(250);recording.value=true;seconds.value=0;monitor(stream);
  timer=window.setInterval(()=>{seconds.value=Math.min(120,(performance.now()-started)/1000);if(seconds.value>=120)stop();},100);
 }catch(e){cleanup();const name=(e as Error).name;error.value=name==='NotAllowedError'?'麦克风权限未开启，请在地址栏的网站权限中允许录音。':name==='NotFoundError'?'没有找到麦克风，请连接设备后重试。':name==='NotReadableError'?'麦克风被其他程序占用，请关闭占用程序后重试。':(e as Error).message;}
 finally{if(!recording.value)cleanup();pending.value=false;}
}
function stop(){if(recorder?.state==='recording'){pending.value=true;recorder.stop();clearInterval(timer);}}
function cancel(){cancelled=true;stop();cleanup();}
async function playSaved(id:string){if(recording.value||pending.value)return;try{const blob=await getAudio(id);if(!blob){error.value='这段录音在当前浏览器中已不可用。';return;}error.value='';showAudio(blob);}catch{error.value='读取录音失败，请重试。';}}
onBeforeUnmount(()=>{disposed=true;cancelled=true;if(recorder){recorder.onstop=null;recorder.onerror=null;stop();}cleanup();if(url.value)URL.revokeObjectURL(url.value);});
</script>
<template><div class="recorder"><button :class="['btn',recording?'record-active':'primary']" :disabled="pending||(props.disabled&&!recording)" @click="recording?stop():start()"><Icon :name="recording?'pause':'mic'"/>{{pending?'正在处理…':recording?`结束录音 · ${Math.floor(seconds)}s`:'开始录音'}}</button><button v-if="recording" class="btn" :disabled="pending" @click="cancel">取消</button><span class="muted small">最长 2 分钟 · 支持回听</span><div v-if="recording" role="meter" aria-label="麦克风音量" :aria-valuenow="level" aria-valuemin="0" aria-valuemax="100" class="mic-meter"><i :style="{width:level+'%'}"/></div><p v-if="recording&&seconds>3&&level<2" class="small muted">声音较小，请靠近麦克风。</p><audio v-if="url&&!recording" :src="url" controls class="record-audio"/><div v-if="props.existing?.length" class="saved-recordings"><button v-for="(id,i) in props.existing" :key="id" class="text-button" :disabled="recording||pending" @click="playSaved(id)"><Icon name="volume" :size="15"/>回听录音 {{i+1}}</button></div><p v-if="error" role="alert" class="error">{{error}}</p></div></template>
<style scoped>.mic-meter{width:100%;height:6px;background:var(--soft);border-radius:6px;overflow:hidden;margin:12px 0}.mic-meter i{display:block;height:100%;background:var(--green);transition:width .1s}</style>
