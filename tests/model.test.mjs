import test from "node:test";
import assert from "node:assert/strict";
import {cents, planCSV, planInputs, planRate, tuitionPlan, diffText, numberOf, show, slug, yearsFor} from "../web/model.mjs";

test("display distinguishes withheld amounts from zero and respects quality flags", () => {
  assert.equal(show(0), "$0");
  assert.equal(show([9000, "E"]), "$9,000 (E)");
  assert.equal(show("x"), "Suppressed");
  assert.equal(show(".."), "Unavailable");
  assert.equal(numberOf(undefined), null);
});

test("comparison uses observed values and preserves direction and missingness", () => {
  assert.equal(diffText("Nova Scotia","British Columbia",9803,5717), "Nova Scotia is $4,086 higher for the year.");
  assert.equal(diffText("A","B",[0, "E"],1000), "B is $1,000 higher for the year.");
  assert.match(diffText("A","B",0,"x"), /requires published figures/);
  assert.match(diffText("A","B",500,500), /same published average/);
});

test("academic year menu takes union across selected series including new observations", () => {
  assert.deepEqual(yearsFor({"2025/2026":100},{"2024/2025":200,"2027/2028":300}),["2027/2028","2025/2026","2024/2025"]);
  assert.equal(slug("Québec, Arts and Design"), "quebec-arts-and-design");
});

test("only non-repayable awards reduce the per-year tuition gap",()=>{
  const draft={fee:"8000",award:"2000",loan:"9000"};
  const once=tuitionPlan(planInputs("7000",draft,2));
  assert.deepEqual(once.rows.map(row=>row.remaining),[600000,800000]);
  assert.equal(once.tuition,1600000);
  assert.equal(once.applied,200000);
  assert.equal(once.remaining,1400000);
  const annual=tuitionPlan(planInputs("7000",{...draft,renew:true},2));
  assert.deepEqual(annual.rows.map(row=>row.remaining),[600000,600000]);
  assert.equal(annual.remaining,1200000);
});

test("yearly quotes, extra awards and excess apply to their own year",()=>{
  const draft={award:"2500",years:[{quote:"1999.95"},{quote:"8250.01",extra:"250"},{quote:"0"}]};
  const plan=tuitionPlan(planInputs("7500",draft,4));
  assert.deepEqual(plan.rows.map(row=>row.remaining),[0,800001,0,750000]);
  assert.equal(plan.excess,50005);
  assert.equal(plan.remaining,1550001);
  assert.equal(plan.tuition,plan.remaining+plan.applied);
  assert.equal(tuitionPlan(planInputs("7500",draft,1)).remaining,0);
  assert.equal(tuitionPlan(planInputs("10",{},13)).remaining,13000);
});

test("a missing average can be replaced with an entered quote, never a silent zero",()=>{
  for (const value of [null,"x",undefined,"F","...",[9500,"E"]]) {
    assert.equal(planRate(value),"");
    assert.equal(tuitionPlan(planInputs(planRate(value),{},2)),null);
    assert.equal(tuitionPlan(planInputs(planRate(value),{fee:"20"},2)).remaining,4000);
  }
  assert.equal(planRate([9000,"p"]),"9000");
  assert.equal(planRate([8000,"r"]),"8000");
  assert.equal(planRate(0),"0");
});

test("reject invalid amounts, fractions of cents and unsafe totals",()=>{
  for (const value of ["-20","1e4","Infinity","0.001","x"," ","7,50","1,,020"]) {
    assert.equal(cents(value),null);
    assert.equal(tuitionPlan(planInputs("8000",{award:value},2)),null);
    assert.equal(tuitionPlan(planInputs("8000",{years:[{quote:value}]},2)),null);
  }
  assert.equal(cents(".05"),5);
  assert.equal(cents("$8,000.50"),800050);
  assert.equal(tuitionPlan(planInputs("50000000000000",{},2)),null);
});

test("worksheet export preserves reference averages, currencies and separate overrides",()=>{
  const choice={field:"Law, legal",year:"2026/2027",preliminary:true,places:new Map([["A",6000],["B",7000],["C","x"]])};
  const csv=planCSV(choice,new Map([["A",{fee:"8000",award:"2000"}]]),2);
  const lines=csv.trim().split("\r\n");
  assert.equal(lines.length,5);
  assert.ok(lines[1].startsWith('"A","Law, legal","2026/2027","Yes","6000","1","Entered annual amount","8000.00","2000.00"'));
  assert.ok(lines[1].includes('"6000.00"'));
  assert.ok(lines[2].includes('"8000.00","0.00","0.00","0.00","0.00","8000.00"'));
  assert.ok(lines[3].includes('"Constant average","7000.00"'));
});
