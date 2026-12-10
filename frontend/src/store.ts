import {account,cacheKey} from './auth';
import { reactive, watch } from 'vue';
import type { Range } from './domain';
export interface Progress { passes:number; ranges:Range[]; ready:boolean; position?:number; watchedAt?:string; viewed:boolean; drafts:Record<string,string>; answers:Record<string,{text:string;result:string;assisted:boolean}[]>; checks:Record<string,{text:string;at:string;assisted:boolean}[]>; recordings:{id:string;segment:number;date:string}[]; shadowTexts?:Record<string,{text:string;date:string}> }
export interface Word {id:string;text:string;note:string;meaning:string;type:string;tags:string;date:string;due:string;level:number;sources:{lesson:string;segment:number;sentence:string;zh:string;chat?:string}[]}
export interface CustomScenario {title:string;scenario:string;userRole:string;aiRole:string;goals:string[];level:string;opening:string;sourceVideo?:string|null}
export interface Chat {scenarioDefinition?:CustomScenario;id:string;lesson:string;mode:string;messages:{role:'user'|'assistant';text:string;hint?:boolean}[];date:string;ended:boolean;hints:number;recordings?:string[];draft?:string;provider?:'deepseek'|'siliconflow'}
export interface AppState {progress:Record<string,Progress>;words:Word[];chats:Chat[];events:{id:string;type:string;title:string;date:string;lesson?:string;definition?:CustomScenario;interests?:string[]}[];reviews:{id:string;wordId?:string;date:string;result:string}[]}
const empty:AppState={progress:{},words:[],chats:[],events:[],reviews:[]};
export const state=reactive<AppState>(structuredClone(empty));
export function loadUserCache(){
 const text=localStorage.getItem(cacheKey('state'));let raw:AppState|null=null;
 try{raw=text?JSON.parse(text):null;if(raw&&(!raw.progress||typeof raw.progress!=='object'||Array.isArray(raw.progress)||!['words','chats','events','reviews'].every(k=>Array.isArray((raw as any)[k]))))throw new Error('invalid cache');}
 catch{if(text)localStorage.setItem(cacheKey('damaged-cache-'+Date.now()),text);localStorage.removeItem(cacheKey('dirty'));localStorage.removeItem(cacheKey('revision'));raw=null;}
 Object.assign(state,structuredClone(empty),raw||{});
}
export const persistence=reactive({error:'',status:'正在同步…',savedAt:'',aiConfigured:false,model:''});
watch(state,()=>{try{const serialized=JSON.stringify(state);if(localStorage.getItem(cacheKey('state'))!==serialized)localStorage.setItem(cacheKey('state'),serialized);}catch{persistence.error='浏览器存储已满，请先导出学习数据。';}},{deep:true,flush:'sync'});
export function progress(id:string):Progress{
 if(!state.progress[id])state.progress[id]={passes:0,ranges:[],ready:false,viewed:false,drafts:{},answers:{},checks:{},recordings:[]};
 // Return through the reactive proxy, not the raw object returned by an assignment.
 const item=state.progress[id];
 if(item.passes>2){item.passes=2;item.ready=false;}
 return item;
}
export function log(type:string,title:string,lesson?:string){state.events.unshift({id:crypto.randomUUID(),type,title,lesson,date:new Date().toISOString()});}
async function db(){return await new Promise<IDBDatabase>((resolve,reject)=>{const r=indexedDB.open(account.user?.id===1?'speakeasy-audio':cacheKey('audio'),1);r.onupgradeneeded=()=>r.result.createObjectStore('recordings');r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});}
export async function saveAudio(id:string,blob:Blob){const d=await db();await new Promise<void>((resolve,reject)=>{const tx=d.transaction('recordings','readwrite');tx.objectStore('recordings').put(blob,id);tx.oncomplete=()=>resolve();tx.onerror=()=>reject(tx.error);});d.close();}
export async function getAudio(id:string){const d=await db();return await new Promise<Blob|undefined>((resolve,reject)=>{const r=d.transaction('recordings').objectStore('recordings').get(id);r.onsuccess=()=>{d.close();resolve(r.result);};r.onerror=()=>reject(r.error);});}
