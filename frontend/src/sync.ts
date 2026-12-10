import {cacheKey} from './auth';
import {watch} from 'vue';
import {state,persistence,type AppState} from './store';
import {api,ApiError,setToken} from './api';

type Bootstrap={token:string;revision:number;state:AppState;ai:{configured:boolean;model:string;provider:string}};
let revision=0;
let dirty=false;
export function loadSyncMeta(){revision=Number(localStorage.getItem(cacheKey('revision'))||0);dirty=localStorage.getItem(cacheKey('dirty'))==='1';}
let ready=false,applying=false,saving=false,conflict=false,connecting=false;
let timer:number|undefined;
let inFlight:Promise<void>|null=null;
let started=false;
const snapshot=()=>JSON.parse(JSON.stringify(state)) as AppState;
function cacheMeta(){localStorage.setItem(cacheKey('revision'),String(revision));localStorage.setItem(cacheKey('dirty'),dirty?'1':'0');}
function schedule(){if(timer===undefined)timer=window.setTimeout(()=>{timer=undefined;void flush();},1500);}
function adopt(next:AppState){applying=true;Object.assign(state,next);applying=false;}
function markDirty(){dirty=true;try{cacheMeta();}catch{}persistence.status='等待保存';schedule();}

export async function initializeSync(){
 if(connecting||saving)return;connecting=true;
 try{
  const response=await api<Bootstrap>('/bootstrap');setToken(response.token);Object.assign(persistence,{aiConfigured:response.ai.configured,model:response.ai.model});
  const hasLocal=Object.keys(state.progress).length||state.words.length||state.events.length||state.chats.length;
  if(dirty&&response.revision!==revision){conflict=true;throw new ApiError(409,'学习记录已有更新，本页有未保存内容。请先导出本页记录，再读取已保存记录，避免覆盖。');}
  if(response.revision===0&&hasLocal){
   if(!localStorage.getItem(cacheKey('before-mysql')))localStorage.setItem(cacheKey('before-mysql'),JSON.stringify(state));
   for(const p of Object.values(state.progress)){p.passes=Math.min(p.passes,2);if(p.passes===2)p.ready=false;}
   state.reviews=state.reviews.map(r=>({...r,id:crypto.randomUUID(),wordId:r.wordId||r.id}));
   dirty=true;
  }else if(!dirty){
   if(hasLocal&&!localStorage.getItem(cacheKey('before-mysql')))localStorage.setItem(cacheKey('before-mysql'),JSON.stringify(state));
   adopt(response.state);
  }
  revision=response.revision;ready=true;conflict=false;cacheMeta();persistence.error='';persistence.status=dirty?'等待保存':'已保存';
  if(dirty)await flush();
 }catch(e){persistence.error=(e as Error).message;persistence.status=conflict?'存在保存冲突':'离线 · 仅本机缓存';}
 finally{connecting=false;}
}

export function flush():Promise<void>{
 if(inFlight)return inFlight;
 if(!ready||!dirty||conflict)return Promise.resolve();
 inFlight=saveOnce().finally(()=>{inFlight=null;});
 return inFlight;
}
export async function saveBeforeLogout(){
 await flush();
 if(dirty&&!conflict&&!persistence.error)await flush();
 return !dirty&&!saving&&!persistence.error;
}
async function saveOnce(){
 saving=true;const sent=snapshot();persistence.status='保存中…';
 try{
  const response=await api<{revision:number;savedAt:string}>('/state','PUT',{revision,state:sent});
  revision=response.revision;dirty=JSON.stringify(state)!==JSON.stringify(sent);cacheMeta();
  persistence.error='';persistence.status=dirty?'等待保存':'已保存';persistence.savedAt=response.savedAt;
 }catch(e){persistence.error=(e as Error).message;persistence.status='未保存 · 本机缓存';if(e instanceof ApiError&&e.status===409){conflict=true;persistence.status='存在保存冲突';}if(e instanceof ApiError&&e.status===401)ready=false;}
 finally{saving=false;}
}

export function startSync(){
 if(started)return;started=true;
 watch(state,()=>{if(!applying)markDirty();},{deep:true,flush:'sync'});
 window.addEventListener('online',()=>void initializeSync());
 window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();void flush();}});
 window.setInterval(()=>{if(!ready&&!conflict)void initializeSync();else if(dirty&&!conflict)void flush();},5000);
 window.addEventListener('focus',()=>{if(!dirty&&!saving)void initializeSync();});
}

export async function retrySync(){if(conflict){persistence.error='为避免覆盖，已停止自动保存。请导出本页记录后使用“读取已保存记录”。';return;}await initializeSync();}
export async function reloadDatabase(){
 if(saving||connecting){persistence.error='正在连接或保存，请稍后再读取。';return;}
 try{localStorage.setItem(cacheKey('conflict-backup'),JSON.stringify(state));const r=await api<Bootstrap>('/bootstrap');setToken(r.token);adopt(r.state);revision=r.revision;dirty=false;conflict=false;ready=true;cacheMeta();Object.assign(persistence,{aiConfigured:r.ai.configured,model:r.ai.model});persistence.error='';persistence.status='已保存';}
 catch(e){persistence.error=(e as Error).message;}
}
