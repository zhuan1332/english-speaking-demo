import {account} from './auth';
export class ApiError extends Error { constructor(public status:number,message:string){super(message);} }
let token='';
export function setToken(value:string){token=value;}
export async function api<T>(path:string, method='GET', body?:unknown):Promise<T>{
 const controller=new AbortController();const timer=window.setTimeout(()=>controller.abort(),path==='/bootstrap'?5000:60000);
 try{
  const response=await fetch('/api'+path,{method,headers:{'Content-Type':body instanceof Blob?'audio/wav':'application/json','X-Local-Token':token,'X-Profile-ID':String(account.user?.id||'')},body:body===undefined?undefined:body instanceof Blob?body:JSON.stringify(body),signal:controller.signal});
  const result=await response.json();
  if(!response.ok)throw new ApiError(response.status,typeof result.detail==='string'?result.detail:'保存内容格式不正确，请导出记录并反馈问题。');
  return result;
 }catch(e){if(e instanceof ApiError)throw e;throw new ApiError(0,'无法连接后端，输入仍保留。请确认本机服务已启动，再重试。');}
 finally{clearTimeout(timer);}
}
