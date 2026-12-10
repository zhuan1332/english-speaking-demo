<script setup lang="ts">
import {ref,computed} from 'vue';
import DifficultyTip from './DifficultyTip.vue';
import {lessons} from '../content';
import {state,type CustomScenario} from '../store';
import {api} from '../api';
import {saveBeforeLogout} from '../sync';
const emit=defineEmits<{created:[]}>();
const mode=ref(''),busy=ref(false),error=ref(''),video=ref(''),preference=ref(''),goals=ref(''),savedId=ref('');
const blank=():CustomScenario=>({title:'',scenario:'',userRole:'',aiRole:'',goals:[],level:'A2',opening:'Hi! How can I help you today?'});
const form=ref(blank());
const watched=computed(()=>lessons);
function open(value:string){mode.value=value;error.value='';form.value=blank();goals.value='';savedId.value='';video.value=watched.value[0]?.id||'';}
async function generate(){if(busy.value)return;busy.value=true;error.value='';try{
 if(!await saveBeforeLogout())throw new Error('观看记录尚未同步，请先完成保存再生成。');
 form.value=await api<CustomScenario>('/scenarios/generate','POST',{video:video.value,preference:preference.value});goals.value=form.value.goals.join('\n');savedId.value='';
}catch(e){error.value=(e as Error).message;}finally{busy.value=false;}}
async function save(){if(busy.value)return;error.value='';const data={...form.value,goals:goals.value.split('\n').map(g=>g.trim()).filter(Boolean)};
 if(!data.title.trim()||data.scenario.trim().length<5||!data.userRole.trim()||!data.aiRole.trim()||!data.opening.trim()||!data.goals.length||data.goals.length>5||data.goals.some(g=>g.length>150)){error.value='请填写标题、完整情境、双方角色、开场白和 1–5 个目标（每个不超过 150 字）。';return;}
 busy.value=true;
 try{
  if(!savedId.value){savedId.value='custom-'+crypto.randomUUID();state.events.unshift({id:savedId.value,type:'scenario',title:'创建场景：'+data.title,date:new Date().toISOString(),definition:data});}
  else {const event=state.events.find(e=>e.id===savedId.value);if(event){event.definition=data;event.title='创建场景：'+data.title;}}
  if(!await saveBeforeLogout())throw new Error('场景保留在本机，尚未同步到数据库。请恢复连接后再次保存。');
  mode.value='';emit('created');
 }catch(e){error.value=(e as Error).message;}finally{busy.value=false;}
}
</script>
<template>
 <div class="actions scenario-create-actions"><button class="btn primary" @click="open('manual')">自定义场景</button><button class="btn" @click="open('video')">根据视频生成</button></div>
 <div v-if="mode" class="modal-backdrop"><section class="modal scenario-creator" role="dialog" aria-modal="true" aria-label="创建对话场景">
  <div class="between"><h2>{{mode==='manual'?'自定义场景':'从视频延伸练习'}}</h2><button class="btn small-btn" :disabled="busy" @click="mode=''">关闭</button></div>
  <template v-if="mode==='video'">
   <p class="muted">选择视频，生成后可修改并保存。</p>
   <label>参考视频<select v-model="video" aria-label="参考视频" :disabled="busy"><option value="" disabled>请选择视频</option><option v-for="l in watched" :key="l.id" :value="l.id">{{l.title}}</option></select></label>
   <p v-if="!watched.length" class="small muted">暂无视频。</p>
   <label>生成偏好（可选）<input v-model="preference" maxlength="500" placeholder="例如：换成在餐厅点饮料的场景" :disabled="busy"/></label>
   <button class="btn" :disabled="busy||!video" @click="generate">{{busy?'正在处理…':'生成类似场景'}}</button>
  </template>
  <form v-if="mode==='manual'||form.title" @submit.prevent="save">
   <fieldset :disabled="busy" class="scenario-fields">
    <label>场景标题<input v-model="form.title" maxlength="60" required placeholder="例如：向房东询问租房条件"/></label>
    <label>情境描述<textarea v-model="form.scenario" maxlength="1200" minlength="5" required rows="3" placeholder="描述地点、发生的事情，以及你需要解决的问题。"/></label>
    <label>我的角色<input v-model="form.userRole" maxlength="100" required placeholder="例如：准备租房的租客"/></label>
    <label>AI 的角色<input v-model="form.aiRole" maxlength="100" required placeholder="例如：房东 Alex"/></label>
    <label>练习难度<select v-model="form.level"><option>A2</option><option>B1</option><option>B2</option></select></label><DifficultyTip/>
    <label>沟通目标（每行一个，最多 5 个）<textarea v-model="goals" maxlength="754" rows="3" required placeholder="询问月租\n了解房间设施\n确认入住时间"/></label>
    <label>AI 英文开场白<input v-model="form.opening" maxlength="400" required/></label>
    <button class="btn primary" type="submit">保存到我的场景</button>
   </fieldset>
  </form>
  <p v-if="error" class="feedback" role="alert">{{error}}</p>
 </section></div>
</template>
