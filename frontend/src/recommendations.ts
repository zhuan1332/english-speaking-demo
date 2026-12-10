import type {Lesson} from './content';
import type {Progress} from './store';

// Interest match first, then unfinished practice, unseen videos, completed videos.
// Original catalog order resolves ties, so refresh does not reshuffle the list.
export function rankRecommendations(videos:Lesson[],interests:string[],progress:Record<string,Progress>){
 const stage=(id:string)=>{const p=progress[id];return p?.passes?2:p&&(p.position||0)>0?0:1;};
 return videos.map((lesson,index)=>({lesson,index})).sort((a,b)=>
  Number(interests.includes(b.lesson.category))-Number(interests.includes(a.lesson.category))||
  stage(a.lesson.id)-stage(b.lesson.id)||a.index-b.index
 ).map(item=>item.lesson);
}
