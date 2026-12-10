<script setup lang="ts">
import {ref} from 'vue';
import {state} from '../store';
import {saveBeforeLogout} from '../sync';
const emit=defineEmits<{close:[]}>();
const topics=[['餐饮购物','点餐与购物'],['社交生活','社交与日常'],['出行住宿','旅行与住宿'],['工作交流','职场交流'],['拓展听力','太空与科学']];
const selected=ref([...(state.events.find(e=>e.id==='learning-interests'&&e.type==='preferences')?.interests||[])]);
const busy=ref(false),error=ref('');
async function save(skip=false){
 if(busy.value)return;busy.value=true;error.value='';
 const interests=skip?[]:[...selected.value];
 const record={id:'learning-interests',type:'preferences',title:interests.length?'设置学习兴趣：'+interests.join('、'):'选择探索全部主题',date:new Date().toISOString(),interests};
 const previous=state.events.find(e=>e.id===record.id);
 if(previous)Object.assign(previous,record);else state.events.unshift(record);
 try{if(!await saveBeforeLogout())throw new Error('兴趣已保留在本机，尚未同步。请检查连接后重试。');emit('close');}
 catch(e){error.value=(e as Error).message;}finally{busy.value=false;}
}
</script>
<template>
 <div class="modal-backdrop"><section class="modal interest-picker" role="dialog" aria-modal="true" aria-label="选择学习兴趣">
  <h2>从你感兴趣的内容开始</h2><p class="muted">选择喜欢的主题，为你优先推荐相关视频。之后可以随时修改。</p>
  <div class="export-type-grid"><label v-for="[id,title] in topics" :key="id" :class="['export-type-option',{selected:selected.includes(id)}]"><input type="checkbox" v-model="selected" :value="id" :disabled="busy"/><span>{{title}}</span></label></div>
  <p v-if="error" class="error" role="alert">{{error}}</p>
  <button class="btn primary wide mt" :disabled="busy||!selected.length" @click="save()">{{busy?'正在保存…':'保存兴趣并推荐'}}</button>
  <button class="text-button mt" :disabled="busy" @click="save(true)">探索全部主题</button>
 </section></div>
</template>
