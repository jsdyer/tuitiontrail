import test from 'node:test';
import assert from 'node:assert/strict';
import {matches,comparisonCsv,series} from '../web/international.mjs';

const year='2026/2027', all='Total, field of study';
const fields={
  [all]:{Canada:{[year]:[50,150]},Yukon:{[year]:[12,'..']}},
  Law:{Canada:{[year]:[20,144]},Québec:{[year]:[120,110]},Ontario:{[year]:[30,[5,'E']]}},
  'Space technology':{Québec:{[year]:[20,70]}}
};
const input={year,scope:'places',field:'Law',place:'Québec',order:'name',search:''};

test('International browse pivots fields and places, supports accent-free search and new fields',()=>{
  assert.deepEqual(matches(fields,input).map(r=>r.label),['Canada','Ontario','Québec']);
  assert.deepEqual(matches(fields,{...input,scope:'fields'}).map(r=>r.label),['Law','Space technology']);
  assert.deepEqual(matches(fields,{...input,search:'space QUEbec'}).map(r=>r.label),['Québec · Space technology']);
  assert.deepEqual(matches(fields,{...input,search:'no-rows'}),[]);
});

test('Sorting keeps suppressed and questionable amounts at the bottom for the selected metric',()=>{
  const list=order=>matches(fields,{...input,order}).map(r=>r.label);
  assert.deepEqual(list('foreign'),['Québec','Canada','Ontario']);
  assert.deepEqual(list('domestic'),['Canada','Ontario','Québec']);
  assert.deepEqual(list('gap'),['Québec','Canada','Ontario']);
  assert.deepEqual(list('high'),['Canada','Québec','Ontario']);
});

test('CSV includes units and sources, preserves negative gaps and leaves missing figures blank',()=>{
  const rows=matches(fields,{...input,search:'Quebec Law'});
  const csv=comparisonCsv(rows,'Undergraduate',[year],'2026-10-01');
  assert.ok(csv.includes('"Yes",120,"",110,"",-10,"0.92"'));
  assert.ok(csv.includes('3710000301')&&csv.includes('3710000501'));
  const other=comparisonCsv([{...rows[0],place:'=example',field:all,pair:[0,'x']}],'Graduate',[],'2026-10-01');
  assert.ok(other.includes("'=example"));
  assert.ok(other.includes(',0,"","","Suppressed","",""'));
  assert.equal(other.match(/3710004501/g).length,2);
});

test('The two series use one ceiling and break at cautions, absent amounts and nonconsecutive years',()=>{
  const pairs={'2019/2020':[1000,2000],'2020/2021':[[25,'E'],2500],'2021/2022':[500,'x'],'2024/2025':[300,400]};
  const chart=series(pairs,Object.keys(pairs));
  assert.equal(chart.ceiling,3000);
  assert.equal(chart.paths[0].match(/M/g).length,3);
  assert.equal(chart.paths[1].match(/M/g).length,2);
  assert.equal(series({},['2019/2020','2020/2021']),null);
});
