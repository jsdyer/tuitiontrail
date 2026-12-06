import test from 'node:test';
import assert from 'node:assert/strict';
import {difference} from '../web/international.mjs';
test('International minus domestic and times domestic use the same pair',()=>{
 assert.deepEqual(difference([8021,42062]),['$34,041','5.24×']);
 assert.deepEqual(difference([[200,'r'],[100,'p']]),['-$100','0.50×']);
 assert.deepEqual(difference([0,100]),['$100','—']);
});
test('Missing, suppressed or cautionary amounts cannot establish a gap',()=>{
 for(const v of [null,'..','F','x',[10,'E']])assert.deepEqual(difference([100,v]),['—','—']);
});
