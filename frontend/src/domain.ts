export type Range = [number,number];
export function addRange(ranges:Range[], start:number,end:number,duration:number):Range[] {
  if(!Number.isFinite(start)||!Number.isFinite(end)||end<=start||duration<=0)return ranges;
  const all:Range[]=[...ranges,[Math.max(0,start),Math.min(duration,end)] as Range].sort((a,b)=>a[0]-b[0]);
  const merged:Range[]=[];
  for(const [a,b] of all){if(b<=a)continue;const last=merged.at(-1);if(last&&a<=last[1]+0.04)last[1]=Math.max(last[1],b);else merged.push([a,b]);}
  return merged;
}
export function coverage(ranges:Range[],duration:number){return duration>0?Math.min(1,ranges.reduce((n,[a,b])=>n+b-a,0)/duration):0;}
export function tokens(text:string){return text.toLowerCase().replace(/[’]/g,"'").replace(/\bcan't\b/g,'cannot').replace(/\bi'm\b/g,'i am').replace(/\bit's\b/g,'it is').replace(/\bthat's\b/g,'that is').replace(/\bdoesn't\b/g,'does not').replace(/[^a-z0-9'\s]/g,' ').split(/\s+/).filter(Boolean);}
export function diffWords(expected:string,actual:string){
 const a=tokens(expected), b=tokens(actual), dp=Array.from({length:a.length+1},()=>Array(b.length+1).fill(0));
 for(let i=0;i<=a.length;i++)dp[i][0]=i;for(let j=0;j<=b.length;j++)dp[0][j]=j;
 for(let i=1;i<=a.length;i++)for(let j=1;j<=b.length;j++)dp[i][j]=Math.min(dp[i-1][j]+1,dp[i][j-1]+1,dp[i-1][j-1]+(a[i-1]===b[j-1]?0:1));
 const out:{kind:'ok'|'missing'|'extra'|'replace';expected?:string;actual?:string}[]=[];let i=a.length,j=b.length;
 while(i||j){if(i&&j&&dp[i][j]===dp[i-1][j-1]+(a[i-1]===b[j-1]?0:1)){out.unshift({kind:a[i-1]===b[j-1]?'ok':'replace',expected:a[--i],actual:b[--j]});}else if(i&&dp[i][j]===dp[i-1][j]+1)out.unshift({kind:'missing',expected:a[--i]});else out.unshift({kind:'extra',actual:b[--j]});}return out;
}
export function nextReview(level:number,result:string,now=new Date()){const next=result==='independent'?Math.min(3,level+1):result==='hint'?level:0;const date=new Date(now);date.setDate(date.getDate()+([1,3,7,14][next]));return {level:next,due:date.toISOString()};}
export const normalized=(s:string)=>s.trim().toLowerCase().replace(/\s+/g,' ');
export function completeWatchPass(p:{passes:number;ready:boolean},ratio:number){
 if(p.passes>=2||p.ready||ratio<.95)return false;
 p.passes=Math.min(2,p.passes+1);p.ready=p.passes===1;return true;
}
