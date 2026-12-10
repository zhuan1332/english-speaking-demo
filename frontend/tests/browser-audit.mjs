// Isolated browser QA: all API traffic uses in-memory fixtures; no user data is touched.
import {chromium,expect} from '@playwright/test';
import fs from 'node:fs/promises';
const out=new URL('../../docs/ui-check/',import.meta.url);await fs.mkdir(out,{recursive:true});
const browser=await chromium.launch({headless:true,channel:'msedge',args:['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream']});
const reports=[];const flowWidth=Number(process.env.FLOW_WIDTH||375);
const makeState=()=>({progress:{coffee:{passes:2,ready:false,viewed:true,ranges:[],position:0,drafts:{},answers:{},checks:{},recordings:[]}},words:[{id:'word-test',text:'Could you give me a little more time?',meaning:'可以再给我一点时间吗？',note:'在工作中礼貌地请求延期',type:'表达',tags:'工作',date:'2026-11-25T00:00:00Z',due:'2026-11-01T00:00:00Z',level:0,sources:[{lesson:'coffee',segment:0,sentence:'Could you give me a little more time?',zh:'可以再给我一点时间吗？'}]}],events:[...(process.env.INTEREST_ONLY?[]:[{id:'learning-interests',type:'preferences',date:'2026-12-10T00:00:00Z',title:'学习兴趣',interests:process.env.PRODUCT_SCREENSHOTS?['拓展听力']:[]}]),{id:'event-test',type:'watch',title:'完成第二遍无字幕观看',lesson:'coffee',date:'2026-11-25T00:00:00Z'}],reviews:[],chats:[]});
async function setup(width,role='admin'){
 const context=await browser.newContext({viewport:{width,height:844},deviceScaleFactor:1});let state=makeState(),revision=1,logged=true;
 if(process.env.SCREENSHOT_NAMES){
  state.words=[
   {text:'astronaut',meaning:'宇航员',type:'单词',tags:'太空科学',note:''},
   {text:'Could you give me a little more time?',meaning:'可以再给我一点时间吗？',type:'表达',tags:'工作',note:'礼貌地请求更多时间'},
   {text:'step by step',meaning:'一步一步地；循序渐进地',type:'词组',tags:'日常表达',note:''}
  ].map((w,i)=>({...w,id:'sample-word-'+i,date:'2026-12-10T01:00:00Z',due:'2026-12-10T01:00:00Z',level:0,sources:[]}));
  state.events=state.events.filter(e=>e.type==='preferences').concat([{id:'sample-watch',type:'watch',title:'完成无字幕观看',lesson:'nasa-career',date:'2026-12-10T02:00:00Z'}]);
 }
 await context.route('**/api/**',async route=>{
  const req=route.request(),path=new URL(req.url()).pathname;let body={};try{body=req.postDataJSON()||{}}catch{}
  let result={};const user={id:999999,username:'visual_test',role};
  if(path==='/api/auth/me')result={user:logged?user:null,token:'test-only'};
  else if(path==='/api/auth/login'){logged=true;result={user,token:'test-only'}}
  else if(path==='/api/auth/logout'){logged=false;result={ok:true}}
  else if(path==='/api/bootstrap')result={state,revision,token:'test-only',ai:{configured:true,model:'test',provider:'siliconflow'}};
  else if(path==='/api/state'){state=body.state;result={revision:++revision}}
  else if(path==='/api/scenarios/generate')result={title:'面包店点单',scenario:'你来到面包店，需要选购早餐并询问打包。',userRole:'顾客',aiRole:'店员',goals:['选择早餐','询问价格','确认打包'],level:'A2',opening:'Hi! What would you like for breakfast?',sourceVideo:body.video};
  else if(path==='/api/translate'){if(body.text==='failuretest'){await route.fulfill({status:502,json:{detail:'翻译暂时不可用'}});return}result={meaning:'当然，要打包带走吗？'}}
  else if(path.startsWith('/api/speech/'))result={text:'A small latte, please.',duration:1};
  else if(path==='/api/export')result={filename:'SpeakEasy-learning.xlsx',content:(await fs.readFile(new URL('export-fixture.xlsx',out))).toString('base64')};
  else if(path==='/api/admin/users')result=[user];
  else if(path==='/api/admin/overview')result={totals:{users:1,activeUsers:1,events:1,words:1,progress:1,unlocked:1,chats:0},items:[{...user,events:1,words:1,progress:1,unlocked:1,chats:0}],total:1,page:1,pageSize:10};
  else if(path==='/api/admin/records'){const kind=new URL(req.url()).searchParams.get('kind');result={items:kind==='progress'?[{id:'coffee',userId:user.id,username:user.username,data:state.progress.coffee}]:kind==='words'?state.words.map(data=>({id:data.id,userId:user.id,username:user.username,data})):state.events.map(data=>({id:data.id,userId:user.id,username:user.username,data})),counts:{events:1,words:1,progress:1},total:1,page:1,pageSize:10,readAt:'2026-11-25T00:00:00Z'}}
  else if(path==='/api/chats'){const chat={...body,date:new Date().toISOString(),ended:false,hints:0,provider:'siliconflow',messages:[{role:'assistant',text:'Hi! What can I get for you today?'}]};state.chats.push(chat);result=chat}
  else if(path.endsWith('/turn')){const chat=state.chats.find(c=>c.id===path.split('/')[3]);chat.messages.push({role:'user',text:body.text},{role:'assistant',text:process.env.PRODUCT_SCREENSHOTS&&body.text==='To go, please. Can I have oat milk?'?'Absolutely! A small latte with oat milk, to go. Anything else?':'Of course. Would you like that to go?'});result={chat}}
  else if(path.endsWith('/finish')){const chat=state.chats.find(c=>c.id===path.split('/')[3]);chat.ended=true;result=chat}
  else {await route.fulfill({status:501,json:{detail:'Unexpected test request: '+path}});return}
  await route.fulfill({json:result});
 });
 return {context,page:await context.newPage(),setLogin:v=>logged=v};
}
async function inspect(page,label,width){
 await page.evaluate(()=>document.fonts.ready);await page.waitForTimeout(150);
 const issues=await page.evaluate(()=>{
  const vw=innerWidth,issues=[];
  for(const el of document.querySelectorAll('main *,header *,aside *,[role=dialog] *')){
   const r=el.getBoundingClientRect(),s=getComputedStyle(el);
   if(!r.width||!r.height||s.display==='none'||r.right<=0||el.closest('.lesson-art, .overview-table, .admin-table-wrap, .hero-art, .collection-cover'))continue;
   if(el.closest('aside')&&!el.closest('aside').classList.contains('open')&&vw<=760)continue;
   if(r.right>vw+2||r.left< -2)issues.push({kind:'viewport',tag:el.tagName,cls:el.className,text:el.textContent?.trim().slice(0,45),right:Math.round(r.right)});
   if(el.matches('button,nav a')&&el.scrollWidth>el.clientWidth+2)issues.push({kind:'control',cls:el.className,text:el.textContent?.trim(),width:el.clientWidth,scroll:el.scrollWidth});
  }
  return {pageOverflow:document.documentElement.scrollWidth>vw+2,issues};
 });
 await page.screenshot({path:new URL(`${width}-${label}.png`,out).pathname.replace(/^\/(\w:)/,'$1'),fullPage:await page.getByRole('dialog').count()===0});
 reports.push({width,label,...issues});
}
try{
 for(const width of (process.env.FLOWS_ONLY?[]:[320,375,768,1024,1440])){
  const {context,page}=await setup(width);
  for(const [label,path] of Object.entries({home:'/',videos:'/videos',scenarios:'/scenarios',collection:'/collection',words:'/vocabulary',history:'/history',admin:'/admin',learning:'/learn/coffee',locked:'/learn/weekend',chat:'/chat/coffee',report:'/report/coffee'})){
   await page.goto('http://127.0.0.1:5174/#'+path);await page.locator('.app-shell').waitFor();await inspect(page,label,width);
  }
  if(width<=375){await page.getByRole('button',{name:'展开导航'}).click();await inspect(page,'navigation',width)}
  await context.close();
 }
 const {context,page,setLogin}=await setup(flowWidth);setLogin(false);await page.goto('http://127.0.0.1:5174/');await page.getByRole('button',{name:'登录',exact:true}).waitFor();await inspect(page,'login',flowWidth);
 if(process.env.FLOWS_ONLY){
  const goto=async path=>{await page.goto('http://127.0.0.1:5174/#'+path);await page.locator('.app-shell').waitFor()};
  await page.getByLabel('用户名',{exact:true}).fill('visual_test');await page.getByLabel('密码',{exact:true}).fill('fixture-password');await page.getByRole('button',{name:'登录',exact:true}).click();await page.locator('.app-shell').waitFor();
  if(process.env.INTEREST_ONLY){
   await expect(page.getByRole('dialog',{name:'选择学习兴趣'})).toBeVisible();await page.getByLabel('太空与科学',{exact:true}).check();await inspect(page,'interest-picker',flowWidth);await page.getByRole('button',{name:'保存兴趣并推荐'}).click();await expect(page.getByRole('dialog')).toHaveCount(0);await expect(page.locator('.hero h2')).toContainText('宇航员');await expect(page.locator('.hero-art img')).toBeVisible();await inspect(page,'personalized-home',flowWidth);await page.reload();await page.locator('.hero').waitFor();await expect(page.getByRole('dialog')).toHaveCount(0);await expect(page.locator('.hero h2')).toContainText('宇航员');await page.getByRole('button',{name:'调整兴趣'}).click();await page.getByLabel('太空与科学',{exact:true}).uncheck();await page.getByLabel('职场交流',{exact:true}).check();await page.getByRole('button',{name:'保存兴趣并推荐'}).click();await expect(page.locator('.hero h2')).toContainText('进度');await page.getByRole('button',{name:'调整兴趣'}).click();await page.getByRole('button',{name:'探索全部主题'}).click();await expect(page.locator('.hero')).toContainText('探索推荐');console.log('PASS interests onboarding, persistence, recommendation change, reset',JSON.stringify(reports));await browser.close();process.exit(reports.some(r=>r.issues.length||r.pageOverflow)?1:0);
  }
  if(process.env.PRODUCT_SCREENSHOTS){
   const dest=new URL('../../docs/screenshots/',import.meta.url);await fs.mkdir(dest,{recursive:true});
   for(const [name,path] of [['home','/'],['videos','/videos'],['video-practice','/learn/nasa-career?tab=transcript'],['dictation','/learn/nasa-career?tab=dictation'],['shadowing','/learn/nasa-career?tab=shadow'],['scenarios','/scenarios'],['vocabulary','/vocabulary'],['history','/history'],['scenario-chat','/chat/coffee']]){
    if(process.env.SCREENSHOT_NAMES&&!process.env.SCREENSHOT_NAMES.split(',').includes(name))continue;
    await goto(path);await page.evaluate(()=>document.fonts.ready);
    const captureTab={'video-practice':'原文积累',dictation:'听写复现',shadowing:'跟读练习'}[name];if(captureTab)await page.getByRole('button',{name:captureTab,exact:true}).click();
    if(['video-practice','dictation','shadowing'].includes(name)){await page.locator('video').evaluate(async v=>{if(v.readyState<2)await new Promise(resolve=>v.addEventListener('loadeddata',resolve,{once:true}));v.currentTime=12;await new Promise(resolve=>v.addEventListener('seeked',resolve,{once:true}));v.pause();});}
    if(name==='dictation'){await page.getByLabel('听写内容').fill('Hi I am Jasmin');await page.getByRole('button',{name:'校验这次听写'}).click();}
    if(name==='scenario-chat'){
     await page.getByRole('button',{name:'开始对话',exact:true}).click();
     for(const [i,message] of ['A small latte, please.','To go, please. Can I have oat milk?'].entries()){
      await page.getByLabel('对话输入').fill(message);await page.getByRole('button',{name:'发送回复'}).click();await expect(page.locator('.message.assistant')).toHaveCount(i+2);
     }
    }
    if(name==='shadowing'){await page.getByRole('button',{name:'查看英文原句'}).click();}
    await page.mouse.move(0,0);await page.waitForTimeout(1800);await page.screenshot({path:new URL(name+'.png',dest).pathname.replace(/^\/(\w:)/,'$1'),fullPage:['dictation','shadowing','vocabulary','history','scenario-chat'].includes(name)});
   }
   await browser.close();process.exit(0);
  }
  if(process.env.FREE_LEARNING_ONLY){
   await goto('/learn/hotel?tab=transcript');await expect(page.locator('.transcript')).toBeVisible();await page.getByRole('button',{name:'收藏第1句',exact:true}).click();await expect(page.getByLabel('自动释义')).not.toHaveValue('');await page.getByRole('button',{name:'关闭收藏'}).click();await page.getByRole('button',{name:'听写复现',exact:true}).click();await page.getByLabel('听写内容').fill('Hello I am staying in room two hundred and four');await page.getByRole('button',{name:'校验这次听写'}).click();await expect(page.locator('.dictation-diff')).toBeVisible();await inspect(page,'free-dictation',flowWidth);await page.getByRole('button',{name:'理解问答',exact:true}).click();await page.getByRole('button',{name:'查看参考答案'}).click();await expect(page.locator('.answer-box')).toBeVisible();await page.getByRole('button',{name:'跟读练习',exact:true}).click();await page.getByRole('button',{name:'查看英文原句'}).click();await expect(page.locator('.answer-box.english')).toBeVisible();await inspect(page,'free-shadow',flowWidth);await goto('/collection');await expect(page.locator('.locked-cover')).toHaveCount(0);await inspect(page,'free-collection',flowWidth);console.log('PASS unwatched video transcript, collect, dictation, answer, shadow and collection',JSON.stringify(reports));await browser.close();process.exit(reports.some(r=>r.issues.length||r.pageOverflow)?1:0);
  }
  if(process.env.EXPORT_ONLY){
   await goto('/history');await page.getByRole('button',{name:'导出 Excel',exact:true}).click();await page.getByRole('button',{name:'清空',exact:true}).click();await expect(page.getByRole('button',{name:'确认导出 Excel'})).toBeDisabled();await page.getByLabel('词汇与表达',{exact:true}).check();await page.getByLabel('开始日期').fill('2026-11-29');await page.getByLabel('结束日期').fill('2026-11-28');await expect(page.getByRole('button',{name:'确认导出 Excel'})).toBeDisabled();await page.getByLabel('结束日期').fill('2026-11-29');await inspect(page,'export-options',flowWidth);const request=page.waitForRequest(r=>r.url().endsWith('/api/export'));const download=page.waitForEvent('download');await page.getByRole('button',{name:'确认导出 Excel'}).click();const payload=(await request).postDataJSON();if(payload.types.join()!=='words'||payload.start!=='2026-11-29')throw Error('Wrong export filters');await download;await expect(page.getByRole('dialog')).toHaveCount(0);console.log('PASS filtered export',JSON.stringify(reports));await browser.close();process.exit(reports.some(r=>r.issues.length||r.pageOverflow)?1:0);
  }
  if(process.env.SCENARIO_ONLY){
   await goto('/scenarios');await page.getByRole('button',{name:'自定义场景',exact:true}).click();
   await page.getByLabel('场景标题',{exact:true}).fill('租房沟通');await page.getByLabel('情境描述').fill('询问租房费用、房间设施和入住时间。');await page.getByLabel('我的角色').fill('租客');await page.getByLabel('AI 的角色').fill('房东');await page.getByLabel('沟通目标').fill('询问租金\n确认入住时间');await inspect(page,'custom-scenario-form',flowWidth);await page.getByRole('button',{name:'保存到我的场景'}).click();await expect(page.getByRole('dialog')).toHaveCount(0);
   await page.reload();await expect(page.getByRole('heading',{name:'租房沟通'})).toBeVisible();await page.locator('.lesson-card').filter({hasText:'租房沟通'}).locator('.picture-button').click();await page.locator('.scene-intro').waitFor();await page.getByRole('button',{name:'开始对话',exact:true}).click();await page.getByRole('button',{name:'给我提示'}).click();await expect(page.locator('.answer-box')).toContainText('询问租金');await page.getByLabel('对话输入').fill('How much is the rent?');await page.getByRole('button',{name:'发送回复'}).click();await expect(page.locator('.message.user')).toHaveCount(1);await page.getByRole('button',{name:'结束练习',exact:true}).click();await expect(page.getByText('请对照左侧沟通目标回看对话，自评是否表达清楚。')).toBeVisible();
   await goto('/scenarios');await page.getByRole('button',{name:'根据视频生成'}).click();expect(await page.getByLabel('参考视频').locator('option').count()).toBeGreaterThan(2);await page.getByRole('button',{name:'生成类似场景',exact:true}).click();await expect(page.getByLabel('场景标题',{exact:true})).toHaveValue('面包店点单');await inspect(page,'video-generated-scenario',flowWidth);await page.getByRole('button',{name:'保存到我的场景'}).click();await expect(page.getByRole('heading',{name:'面包店点单'})).toBeVisible();await inspect(page,'custom-scenario-library',flowWidth);
   console.log('PASS custom create, reload, chat, hints, finish, eligible video selection, generation preview and save',JSON.stringify(reports));await fs.writeFile(new URL('scenario-results.json',out),JSON.stringify(reports,null,2));await browser.close();process.exit(reports.some(r=>r.issues.length||r.pageOverflow)?1:0);
  }
  if(process.env.ADD_WORD_ONLY){
   await goto('/vocabulary');await page.getByRole('button',{name:'新增词汇 / 表达'}).click();await expect(page.getByRole('button',{name:'加入词汇与表达本'})).toBeDisabled();await page.getByLabel('选中的内容').fill('serendipity');await expect(page.getByLabel('自动释义')).not.toHaveValue('');await page.getByRole('button',{name:'加入词汇与表达本'}).click();await expect(page.locator('.word-card')).toHaveCount(2);const manual=page.locator('.word-card').filter({hasText:'serendipity'});await expect(manual).toContainText('自主积累');await expect(manual.locator('.source-line')).toHaveCount(0);await manual.getByRole('button',{name:'编辑',exact:true}).click();await expect(page.locator('.source-preview')).toHaveCount(0);await page.getByRole('button',{name:'关闭收藏'}).click();
   await goto('/learn/coffee');await page.getByRole('button',{name:'听写复现',exact:true}).click();await page.getByLabel('听写内容').fill('wrong what can i get for you extra');await page.getByRole('button',{name:'校验这次听写'}).click();
   const reference=page.locator('.dictation-diff [data-expected]').first();await reference.evaluate(el=>{const range=document.createRange();range.setStart(el.firstChild,0);range.setEnd(el.firstChild,2);const selection=window.getSelection();selection.removeAllRanges();selection.addRange(range);});await page.locator('.dictation-diff').dispatchEvent('mouseup');await expect(page.getByRole('button',{name:'收藏选中内容'})).toBeVisible();await inspect(page,'dictation-select-word',flowWidth);await page.getByRole('button',{name:'收藏选中内容'}).click();await expect(page.getByLabel('选中的内容')).toHaveValue('hi');await expect(page.getByLabel('自动释义')).not.toHaveValue('');await page.getByRole('button',{name:'加入词汇与表达本'}).click();
   await page.getByRole('button',{name:'整段听写',exact:true}).click();await page.getByLabel('听写内容').fill('a whole attempt');await page.getByRole('button',{name:'校验这次听写'}).click();await expect(page.locator('.dictation-reference')).toHaveCount(0);await page.locator('.dictation-diff').evaluate(el=>{const words=Array.from(el.querySelectorAll('[data-expected][data-segment="1"]'));const range=document.createRange();range.setStartBefore(words[0]);range.setEndAfter(words.at(-1));const selection=window.getSelection();selection.removeAllRanges();selection.addRange(range);});await page.locator('.dictation-diff').dispatchEvent('mouseup');await page.getByRole('button',{name:'收藏选中内容'}).click();await expect(page.getByLabel('选中的内容')).toHaveValue('could i have a medium iced latte please');await page.getByRole('button',{name:'加入词汇与表达本'}).click();await goto('/vocabulary');await expect(page.locator('.word-card')).toHaveCount(4);await inspect(page,'manual-and-dictation-words',flowWidth);
   await fs.writeFile(new URL('add-word-results.json',out),JSON.stringify(reports,null,2));console.log('PASS: manual word + auto translation, no fake video source, edit, dictation word selection + full sentence collection',JSON.stringify(reports));await browser.close();process.exit(reports.some(r=>r.issues.length||r.pageOverflow)?1:0);
  }
  if(process.env.VOCABULARY_ONLY){
   await goto('/chat/coffee');await page.getByRole('button',{name:'开始对话',exact:true}).click();await page.getByRole('button',{name:'收藏回复'}).click();
   await expect(page.getByLabel('自动释义')).toHaveValue('当然，要打包带走吗？');await page.getByLabel('选中的内容').fill('failuretest');await expect(page.getByText('翻译暂时不可用',{exact:true})).toBeVisible();await expect(page.getByRole('button',{name:'加入词汇与表达本'})).toBeDisabled();
   await page.getByLabel('选中的内容').fill('Zebra crossing');await expect(page.getByLabel('自动释义')).toHaveValue('当然，要打包带走吗？');await page.getByLabel('补充释义与笔记').fill('自己的补充');await page.getByRole('button',{name:'加入词汇与表达本'}).click();
   await goto('/vocabulary');await expect(page.locator('.word-card')).toHaveCount(2);await expect(page.locator('.word-card h3').first()).toContainText('Could');await page.getByLabel('词汇排序').selectOption('za');await expect(page.locator('.word-card h3').first()).toContainText('Zebra');
   await page.getByRole('button',{name:'列表',exact:true}).click();await expect(page.locator('.word-list')).toBeVisible();await page.getByLabel('显示语言').selectOption('zh');await expect(page.locator('.word-card h3')).toHaveCount(0);await expect(page.locator('.word-meaning')).toHaveCount(2);await inspect(page,'vocabulary-chinese-list',flowWidth);
   await page.getByLabel('显示语言').selectOption('en');await expect(page.locator('.word-meaning')).toHaveCount(0);await expect(page.locator('.word-card h3')).toHaveCount(2);await expect(page.locator('.word-note')).toHaveCount(0);await inspect(page,'vocabulary-english-list',flowWidth);
   await page.getByLabel('显示语言').selectOption('both');await expect(page.getByText('自己的补充',{exact:true})).toBeVisible();await page.getByRole('button',{name:'卡片',exact:true}).click();await expect(page.locator('.word-list')).toHaveCount(0);
   await fs.writeFile(new URL('vocabulary-results.json',out),JSON.stringify(reports,null,2));console.log('PASS: automatic translation, failure blocks save, edited text retranslated, notes, sorting, languages, list/cards',JSON.stringify(reports));await browser.close();process.exit(reports.some(r=>r.pageOverflow||r.issues.length)?1:0);
  }
  if(process.env.PAGINATION_ONLY){
   await goto('/learn/coffee');await page.getByRole('button',{name:'原文积累',exact:true}).click();
   await expect(page.locator('.transcript article')).toHaveCount(3);await expect(page.getByRole('button',{name:'上一页',exact:true})).toBeDisabled();
   await page.getByRole('button',{name:'中英对照',exact:true}).click();await expect(page.locator('.transcript .translation')).toHaveCount(3);
   await page.getByRole('button',{name:'下一页',exact:true}).click();await expect(page.locator('.transcript article').first()).toHaveAttribute('data-segment','3');await expect(page.getByRole('button',{name:'下一页',exact:true})).toBeDisabled();
   const original=await page.locator('.transcript .english').first().innerText();await page.getByRole('button',{name:'收藏第4句',exact:true}).click();await expect(page.getByLabel('选中的内容')).toHaveValue(original);await page.getByRole('button',{name:'关闭收藏'}).click();
   await inspect(page,'paginated-transcript',flowWidth);await page.getByRole('button',{name:'上一页',exact:true}).click();await expect(page.locator('.transcript article').first()).toHaveAttribute('data-segment','0');
   await fs.writeFile(new URL('pagination-results.json',out),JSON.stringify(reports,null,2));console.log('PASS: 3 rows/page, page boundaries, bilingual toggle, global collection index, no overflow',JSON.stringify(reports));await browser.close();process.exit(reports.some(r=>r.pageOverflow||r.issues.length)?1:0);
  }
  await goto('/videos');await page.getByLabel('搜索视频或场景').fill('咖啡');await expect(page.locator('.lesson-card')).toHaveCount(1);await page.locator('.picture-button').click();
  await page.getByRole('button',{name:'听写复现',exact:true}).click();await page.getByLabel('听写内容').fill('Hi what can I get for you today');await page.getByRole('button',{name:'校验这次听写'}).click();await expect(page.getByText('逐词对照',{exact:true})).toBeVisible();await inspect(page,'dictation',flowWidth);
  if(process.env.QUICK_DICTATION){await fs.writeFile(new URL('dictation-recheck.json',out),JSON.stringify(reports,null,2));console.log(JSON.stringify(reports));await browser.close();process.exit(reports.some(r=>r.issues.length||r.pageOverflow)?1:0)}
  await page.getByRole('button',{name:'原文积累',exact:true}).click();await expect(page.locator('.transcript')).toBeVisible();await inspect(page,'transcript',flowWidth);
  await goto('/chat/coffee');await page.getByRole('button',{name:'开始对话',exact:true}).click();await page.getByLabel('对话输入').fill('A small coffee, please.');await page.getByRole('button',{name:'发送回复'}).click();await expect(page.locator('.message.assistant')).toHaveCount(2);await inspect(page,'conversation',flowWidth);
  await page.getByRole('button',{name:'收藏回复'}).last().click();await page.getByLabel('补充释义与笔记').fill('当然，要打包带走吗？');await inspect(page,'collect-dialog',flowWidth);await page.getByRole('button',{name:'加入词汇与表达本'}).click();await expect(page.getByRole('dialog')).toHaveCount(0);
  await page.getByRole('button',{name:'录音练习',exact:true}).click();await page.getByRole('button',{name:'开始录音',exact:true}).click();await page.waitForTimeout(1000);await page.getByRole('button',{name:/结束录音/}).click();await expect(page.locator('.message.user').last()).toContainText('A small latte, please.',{timeout:15000});await inspect(page,'recorded-conversation',flowWidth);
  await page.getByRole('button',{name:'结束练习',exact:true}).click();await expect(page.locator('.chat-report')).toBeVisible();await inspect(page,'conversation-report',flowWidth);
  await goto('/vocabulary');await expect(page.locator('.word-card')).toHaveCount(2);await page.getByRole('button',{name:'复习',exact:true}).first().click();await page.getByRole('button',{name:'我尝试过了，查看表达'}).click();await inspect(page,'review-dialog',flowWidth);await page.getByRole('button',{name:'独立想起',exact:true}).click();
  await goto('/history');const download=page.waitForEvent('download');await page.getByRole('button',{name:'导出 Excel',exact:true}).click();const file=await download;await file.saveAs(new URL('downloaded-learning.xlsx',out).pathname.replace(/^\/(\w:)/,'$1'));expect(file.suggestedFilename()).toMatch(/\.xlsx$/);
  await goto('/admin');await expect(page.getByRole('button',{name:'查看此人明细'})).toHaveCount(0);await page.getByRole('tab',{name:/生词与表达/}).click();await expect(page.locator('.admin-table tbody tr')).toHaveCount(2);await inspect(page,'admin-words',flowWidth);
  await page.getByRole('button',{name:/查看记录/}).first().click();await inspect(page,'admin-detail',flowWidth);await page.getByRole('button',{name:'关闭详情'}).click();
  await page.getByRole('button',{name:'展开导航'}).click();await page.locator('.profile').click();await inspect(page,'settings-dialog',flowWidth);await page.getByRole('button',{name:'退出登录 / 切换账号'}).click();await expect(page.getByRole('button',{name:'登录',exact:true})).toBeVisible();
  setLogin(true);await page.reload();await goto('/learn/weekend');await page.getByRole('button',{name:'原文积累',exact:true}).click();await expect(page.locator('.locked-state')).toBeVisible();await page.getByRole('button',{name:'理解问答',exact:true}).click();await page.getByRole('button',{name:'播放视频',exact:true}).click();
  await expect(page.getByRole('button',{name:'开始第二遍 · 边听边写'})).toBeVisible({timeout:45000});if(await page.getByRole('button',{name:'暂停',exact:true}).isVisible())await page.getByRole('button',{name:'暂停',exact:true}).click();console.log('First watch reached 95%; answering before second watch');
  await page.getByLabel('理解问题回答').fill('今晚不方便，提议周末再见。');await page.getByRole('button',{name:'提交回答',exact:true}).click();await expect(page.getByText('要点反馈',{exact:true})).toBeVisible();
  await page.getByRole('button',{name:'开始第二遍 · 边听边写'}).click();await page.getByLabel('听写内容').fill('Do you want to hang out tonight?');await expect(page.getByText('原文已解锁',{exact:true})).toBeVisible({timeout:45000});await page.getByRole('button',{name:'原文积累',exact:true}).click();await expect(page.locator('.transcript')).toBeVisible();await inspect(page,'two-watch-unlocked',flowWidth);
  await page.getByRole('button',{name:'跟读练习',exact:true}).click();await page.getByRole('button',{name:'开始录音',exact:true}).click();await page.waitForTimeout(1000);await page.getByRole('button',{name:/结束录音/}).click();await expect(page.getByText('识别到的英语',{exact:true})).toBeVisible({timeout:15000});await inspect(page,'shadowing',flowWidth);
  console.log('PASS: actual video playback twice, comprehension answer, unlock and shadowing with simulated microphone');
  const ordinary=await setup(375,'user');await ordinary.page.goto('http://127.0.0.1:5174/#/admin');await ordinary.page.locator('.app-shell').waitFor();await expect(ordinary.page.locator('nav a[href="#/admin"]')).toHaveCount(0);await expect(ordinary.page.locator('.overview')).toHaveCount(0);await ordinary.context.close();
  console.log('PASS: login, search, dictation, transcript, conversation, collect, fake microphone to mocked ASR/chat, review, Excel download, admin detail, logout');
 }
 await context.close();
 await fs.writeFile(new URL(process.env.FLOWS_ONLY?`flow-results-${flowWidth}.json`:'results.json',out),JSON.stringify(reports,null,2));
 console.log(JSON.stringify(reports.filter(r=>r.pageOverflow||r.issues.length),null,2));
 console.log('Audited',reports.length,'views; screenshots in docs/ui-check');
}finally{await browser.close()}
