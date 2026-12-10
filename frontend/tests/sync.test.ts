import test from 'node:test';
import assert from 'node:assert/strict';
const cache=new Map<string,string>();
Object.assign(globalThis,{localStorage:{getItem:(k:string)=>cache.get(k)??null,setItem:(k:string,v:string)=>cache.set(k,v),removeItem:(k:string)=>cache.delete(k)},window:{setTimeout:(fn:()=>void,ms:number)=>{const t=setTimeout(fn,ms);t.unref();return t;},setInterval:(fn:()=>void,ms:number)=>{const t=setInterval(fn,ms);t.unref();return t;},addEventListener:()=>{}}});
const {account,cacheKey}=await import('../src/auth.ts');
const {state,loadUserCache}=await import('../src/store.ts');
const sync=await import('../src/sync.ts');
test('损坏缓存不阻断登录，原缓存备份保留且清除旧版本标记',()=>{
 account.user={id:88,username:'test',role:'user'};cache.set(cacheKey('state'),'{broken');cache.set(cacheKey('dirty'),'1');cache.set(cacheKey('revision'),'9');
 loadUserCache();assert.equal(state.words.length,0);assert.equal(cache.get(cacheKey('dirty')),undefined);assert.ok([...cache.keys()].some(k=>k.includes('damaged-cache')));
});
test('退出等待当前保存结束，并补存保存期间发生的新修改',async()=>{
 let resolveFirst:(v:Response)=>void=()=>{};let writes=0;const saved:any[]=[];
 globalThis.fetch=async (_url:any,options:any)=>{
  if(options.method==='GET')return Response.json({token:'test',revision:0,state:{progress:{},words:[],chats:[],events:[],reviews:[]},ai:{configured:false,model:'test'}});
  writes++;saved.push(JSON.parse(options.body));if(writes===1)return new Promise(r=>resolveFirst=r);return Response.json({revision:2,savedAt:'now'});
 };
 sync.loadSyncMeta();await sync.initializeSync();sync.startSync();
 state.events.push({id:'one',type:'test',title:'first',date:'now'});
 const first=sync.flush();state.events.push({id:'two',type:'test',title:'second',date:'now'});
 let finished=false;const exiting=sync.saveBeforeLogout().then(ok=>{finished=true;return ok;});
 await Promise.resolve();assert.equal(finished,false);resolveFirst(Response.json({revision:1,savedAt:'now'}));await first;
 assert.equal(await exiting,true);assert.equal(writes,2);assert.equal(saved[1].state.events.length,2);assert.equal(saved[1].revision,1);
});
