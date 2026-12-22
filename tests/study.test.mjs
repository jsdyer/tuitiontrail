import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {studyData,rankPlaces,historyCsv,trailPoints,allFields} from '../web/study.mjs';
import {planCSV} from '../web/model.mjs';
const data=JSON.parse(readFileSync(new URL('../web/data/edition.json',import.meta.url)));
test('four student groups select the correct field, level, column and source',()=>{
  for(const [level,status,product] of [
    ['Undergraduate','Domestic','37100003'],['Undergraduate','International','37100005'],
    ['Graduate','Domestic','37100004'],['Graduate','International','37100006']]){
      const side=status==='Domestic'?0:1;
      const result=studyData(data,level,status,'Law');
      assert.ok(result.source.endsWith(product+'01'));
      assert.deepEqual(result.places.Ontario['2025/2026'],data.comparison[level].Law.Ontario['2025/2026'][side]);
      const total=studyData(data,level,status,allFields);
      assert.ok(total.source.endsWith(result.original?'3710000301':'3710004501'));
      const csv=planCSV({...result,places:new Map([['Ontario',100]]),year:'2025/2026'},new Map(),1);
      assert.ok(csv.includes(result.audience+' field'));
      assert.ok(csv.includes(result.source));
  }
  const first=studyData(data,'Undergraduate','Domestic',allFields);
  assert.deepEqual(first.places.Canada,data.tuition[allFields].Canada);
  assert.equal(studyData(data,'Undergraduate','International','Executive MBA').field,allFields);
});
test('unsupported and missing fees are not priced as zero or included in numeric exports',()=>{
  const places={A:{a:0,b:'x',c:70},B:{a:null,b:20,c:100},Z:{a:5}};
  const years=['a','b','c'];
  assert.deepEqual(rankPlaces(places,'a').map(r=>r.name),['A','Z','B']);
  const result=trailPoints([places.A,places.B],years);
  assert.deepEqual(result.lines[0],[{x:0,y:100},null,{x:100,y:30}]);
  assert.equal(result.lines[1][0],null);
  const csv=historyCsv({places,left:'A',right:'B',years,audience:'Domestic graduate',field:'Law',preliminary:['c'],source:'example'});
  assert.ok(csv.includes('"","Suppressed"'));
  assert.ok(csv.includes('"0","$0"'));
  assert.equal(csv.trim().split('\r\n').length,7);
});
