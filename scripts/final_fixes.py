from pathlib import Path
r=Path(__file__).resolve().parent.parent/'frontend/src'
p=r/'App.vue';s=p.read_text(encoding='utf-8')
a="else {w.text=text;w.meaning=m.meaning;w.note=m.note;w.tags=m.tags;w.type=m.type;}"
b="else if(m.id){w.text=text;w.meaning=m.meaning;w.note=m.note;w.tags=m.tags;w.type=m.type;}else{if(!w.meaning)w.meaning=m.meaning;if(m.note)w.note=m.note;if(!w.tags)w.tags=m.tags;}"
assert a in s;s=s.replace(a,b);p.write_text(s,encoding='utf-8')
p=r/'components/SceneChat.vue';s=p.read_text(encoding='utf-8')
a="state.chats.unshift(c);chatId.value=c.id;showText.value="
b="state.chats.unshift(c);chatId.value=c.id;history.replaceState(null,'','#/chat/'+props.lesson.id+'?resume='+c.id);showText.value="
assert a in s;s=s.replace(a,b);p.write_text(s,encoding='utf-8')
print('Fixed duplicate-collection note retention and direct chat refresh recovery.')
