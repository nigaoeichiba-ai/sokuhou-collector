import test from 'node:test';
import assert from 'node:assert/strict';
import {fromHash,routeHash} from '../dist/routes.js';
test('the chosen exam of a guide is written after # so crawlers see one address',()=>{
 assert.equal(fromHash('#/guide/prepared?exam=toeic-20261219'),'/guides/prepared/#exam=toeic-20261219');
 assert.equal(fromHash('#/guide/prepared'),'/guides/prepared/');
 assert.equal(fromHash('#/exam/nurse?event=x'),'/exams/nurse/?event=x');
});
test('both the new address and an old ?exam= address open the same guide',()=>{
 assert.equal(routeHash('/guides/prepared/','','#exam=boki'),'#/guide/prepared?exam=boki');
 assert.equal(routeHash('/guides/prepared/','?exam=boki',''),'#/guide/prepared?exam=boki');
 assert.equal(routeHash('/guides/prepared/','','#guide-title'),'#/guide/prepared');
 assert.equal(routeHash('/exams/nurse/','?event=x','#exam=boki'),'#/exam/nurse?event=x');
 assert.equal(routeHash('/','','#calendar-section'),'#calendar-section');
});
