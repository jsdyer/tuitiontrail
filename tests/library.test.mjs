import test from 'node:test';
import assert from 'node:assert/strict';
import {publishedRecords,findRecords} from '../web/find-record.mjs';

const records=publishedRecords({
  'New field':{
    'Québec':{'2024/2025':8500,'2025/2026':[9000,'p']},
    'New place':{'2024/2025':11000,'2025/2026':'x'},
    'Unpublished':{'2025/2026':'..'}
  },
  'Education':{'Québec':{'2024/2025':0,'2025/2026':[9700,'r']}}
});

test('The directory preserves zero and new records, with only published amounts for the selected year',()=>{
  assert.equal(records.length,3);
  assert.deepEqual(findRecords(records,{year:'2024/2025',sort:'low'}).map(row=>row.amount),[0,8500,11000]);
  assert.deepEqual(findRecords(records,{year:'2025/2026',sort:'high'}).map(row=>row.amount),[9700,9000]);
  assert.deepEqual(findRecords(records,{query:'QUEBEC new'})[0].cell,[9000,'p']);
});
test('Latest records keep their own years and cannot be sorted across different periods by price',()=>{
  assert.deepEqual(findRecords(records,{sort:'high'}).map(row=>row.amount),[9700,11000,9000]);
  assert.equal(findRecords(records,{place:'New place',field:'New field'})[0].period,'2024/2025');
  assert.equal(findRecords(records,{place:'New place',year:'2025/2026'}).length,0);
  assert.equal(findRecords(records,{query:'<script>'}).length,0);
});
