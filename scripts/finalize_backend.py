from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=root/'frontend/src/App.vue';s=p.read_text(encoding='utf-8')
s=s.replace('当前对话使用预设流程与关键词规则演示，未接入真实 AI。语音朗读取决于浏览器支持。','场景对话通过后端调用 DeepSeek，需配置密钥。对话文字会发送至 DeepSeek；语音朗读由浏览器提供。')
s=s.replace(',confirmClear=ref(false)','')
start=s.index('function reset()');end=s.index('function speak(',start);s=s[:start]+s[end:]
start=s.index('<div v-if="confirmClear"');end=s.index('</section></div>',start);s=s[:start]+s[end:]
p.write_text(s,encoding='utf-8')
p=root/'frontend/src/components/VideoLearning.vue';s=p.read_text(encoding='utf-8').replace("import {progress,log} from '../store';","import {progress,log,persistence} from '../store';").replace('本遍有效覆盖 {{Math.round(ratio*100)}}% · 已保存','本遍有效覆盖 {{Math.round(ratio*100)}}% · {{persistence.status}}');p.write_text(s,encoding='utf-8')
p=root/'frontend/src/components/SceneChat.vue';s=p.read_text(encoding='utf-8').replace('以继续演示对话。','以继续对话。');p.write_text(s,encoding='utf-8')
for name in ('启动前端.ps1','启动完整Demo.ps1','scripts/初始化数据库.ps1'):
    p=root/name;p.write_text(p.read_text(encoding='utf-8-sig'),encoding='utf-8-sig')
print('Updated copy and Windows startup compatibility.')
