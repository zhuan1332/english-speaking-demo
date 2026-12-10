import assert from 'node:assert/strict';
import {createServer} from 'vite';
import {createSSRApp} from 'vue';
import {renderToString} from '@vue/server-renderer';
// Render the real component: no browser state, database writes or microphone calls.
const server=await createServer({server:{middlewareMode:true},appType:'custom'});
try {
 const {default:Video}=await server.ssrLoadModule('/src/components/VideoLearning.vue');
 const {lessons}=await server.ssrLoadModule('/src/content.ts');
 const {progress}=await server.ssrLoadModule('/src/store.ts');
 for(const lesson of lessons.filter(l=>l.sourceUrl)) {
  for(const passes of [0,1,2]) {
   progress(lesson.id).passes=passes;
   const html=await renderToString(createSSRApp(Video,{lesson,initialTab:'transcript'}));
   assert.equal(html.includes('先给耳朵两次机会'),passes<2);
   assert.equal(html.includes('核心表达'),passes===2);
   assert.equal(html.includes('class="transcript"'),passes===2);
   assert.ok(html.includes(`/media/${lesson.id}.mp4`));
   assert.ok(!html.includes('<track'));
  }
 }
 console.log('PASS: 9 real videos × 0/1/2 watches: transcript and expressions gate; no subtitle track.');
} finally {await server.close();}
