import {api,ApiError} from './api';import {getAudio} from './store';
export async function toWav(blob:Blob){
 const context=new AudioContext();let audio:AudioBuffer;try{audio=await context.decodeAudioData(await blob.arrayBuffer());}finally{await context.close();}
 if(audio.duration<.3||audio.duration>121)throw new Error('请录制 0.3–120 秒的英语。');
 const renderer=new OfflineAudioContext(1,Math.min(1920000,Math.ceil(audio.duration*16000)),16000);const source=renderer.createBufferSource();source.buffer=audio;source.connect(renderer.destination);source.start();const rendered=await renderer.startRendering(),samples=rendered.getChannelData(0);
 const buffer=new ArrayBuffer(44+samples.length*2),v=new DataView(buffer);const str=(offset:number,s:string)=>{for(let i=0;i<s.length;i++)v.setUint8(offset+i,s.charCodeAt(i));};str(0,'RIFF');v.setUint32(4,36+samples.length*2,true);str(8,'WAVE');str(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);v.setUint32(24,16000,true);v.setUint32(28,32000,true);v.setUint16(32,2,true);v.setUint16(34,16,true);str(36,'data');v.setUint32(40,samples.length*2,true);samples.forEach((n,i)=>v.setInt16(44+i*2,Math.max(-1,Math.min(1,n))*32767,true));return new Blob([buffer],{type:'audio/wav'});
}
const attempts=new Map<string,string>();const inFlight=new Map<string,Promise<{text:string;duration:number}>>();
export function recognize(id:string){const existing=inFlight.get(id);if(existing)return existing;const request=recognizeOnce(id).finally(()=>inFlight.delete(id));inFlight.set(id,request);return request;}
async function recognizeOnce(id:string){const blob=await getAudio(id);if(!blob)throw new Error('录音不存在，请重录。');const requestId=attempts.get(id)||id;try{return await api<{text:string;duration:number}>('/speech/'+requestId,'POST',await toWav(blob));}catch(e){if(e instanceof ApiError&&e.status!==0)attempts.set(id,crypto.randomUUID());throw e;}}
