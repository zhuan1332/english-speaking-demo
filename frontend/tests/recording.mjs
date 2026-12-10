import assert from 'node:assert/strict';
import {createServer} from 'vite';
import {createRenderer,nextTick,ssrContextKey} from 'vue';
const server=await createServer({server:{middlewareMode:true},appType:'custom'});
globalThis.window=globalThis;
globalThis.requestAnimationFrame=()=>1;globalThis.cancelAnimationFrame=()=>{};
const renderer=createRenderer({createElement:()=>({}),createText:()=>({}),createComment:()=>({}),insert(){},remove(){},setText(){},setElementText(){},parentNode:()=>null,nextSibling:()=>null,patchProp(){}});
try{
 const {default:Recorder}=await server.ssrLoadModule('/src/components/Recorder.vue');
 let permission,requests=0,stops=0,active,events=[];
 Object.defineProperty(globalThis,'navigator',{configurable:true,value:{mediaDevices:{getUserMedia:()=>{requests++;return new Promise(resolve=>permission=resolve)}}}});
 globalThis.MediaRecorder=class {static isTypeSupported(){return true}state='inactive';constructor(){active=this}start(){this.state='recording'}stop(){this.state='inactive';queueMicrotask(()=>this.onstop?.())}};
 const stream=()=>({getTracks:()=>[{stop:()=>stops++}]});
 const mount=()=>{const app=renderer.createApp(Recorder,{onSaved:id=>events.push(id)});app.provide(ssrContextKey,{});app.config.warnHandler=()=>{};const vm=app.mount({});return {app,s:vm.$.setupState}};
 let c=mount();const first=c.s.start();await c.s.start();assert.equal(requests,1);c.app.unmount();permission(stream());await first;assert.ok(stops>0);assert.equal(events.length,0);
 c=mount();const second=c.s.start();permission(stream());await second;assert.equal(active.state,'recording');c.s.cancel();await nextTick();assert.equal(events.length,0);assert.equal(c.s.pending,false);c.app.unmount();
 navigator.mediaDevices.getUserMedia=async()=>{throw Object.assign(new Error('denied'),{name:'NotAllowedError'})};
 c=mount();await c.s.start();assert.match(c.s.error,/权限/);assert.equal(c.s.pending,false);c.app.unmount();
 const {toWav}=await server.ssrLoadModule('/src/speech.ts');let duration=120.7,closed=0;
 globalThis.AudioContext=class{async decodeAudioData(){return {duration}}async close(){closed++}};
 globalThis.OfflineAudioContext=class{constructor(channels,length,rate){assert.equal(channels,1);assert.equal(rate,16000);this.length=length}createBufferSource(){return {connect(){},start(){}}}async startRendering(){return {getChannelData:()=>new Float32Array(this.length)}}};
 const wav=await toWav(new Blob(['audio'])),v=new DataView(await wav.arrayBuffer());assert.equal(v.getUint32(24,true),16000);assert.equal(v.getUint16(22,true),1);assert.equal(v.getUint32(40,true),120*16000*2);assert.equal(closed,1);
 duration=.1;await assert.rejects(()=>toWav(new Blob(['short'])));assert.equal(closed,2);
 console.log('PASS: duplicate permission guard, unmount cleanup, cancel discard, permission denial, WAV format/120s cap/short audio.');
}finally{await server.close()}
