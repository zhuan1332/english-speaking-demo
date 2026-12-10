import {test} from 'node:test';
import assert from 'node:assert/strict';
import {rankRecommendations} from '../src/recommendations';
import type {Lesson} from '../src/content';
import type {Progress} from '../src/store';
const videos=[{id:'food',category:'餐饮购物'},{id:'space',category:'拓展听力'},{id:'work',category:'工作交流'},{id:'space2',category:'拓展听力'}] as Lesson[];
test('interest match before activity; input order remains unchanged',()=>{
 const progress={work:{position:10,passes:0},space:{passes:1}} as Record<string,Progress>;
 assert.deepEqual(rankRecommendations(videos,['拓展听力'],progress).map(x=>x.id),['space2','space','work','food']);
 assert.equal(videos[0].id,'food');
});
test('continue unfinished matched video before unseen; finished last; empty preferences explore',()=>{
 const progress={space2:{position:10,passes:0},food:{passes:1}} as Record<string,Progress>;
 assert.equal(rankRecommendations(videos,['拓展听力'],progress)[0].id,'space2');
 assert.equal(rankRecommendations(videos,[],progress).at(-1)?.id,'food');
 assert.equal(rankRecommendations(videos,['工作交流'],{})[0].id,'work');
});
