import {cents, dollars, planCSV, planInputs, planRate, show, tuitionPlan} from "./model.mjs";

const money=new Intl.NumberFormat("en-CA",{style:"currency",currency:"CAD"});
const cad=n=>n%100===0 ? dollars(n/100) : money.format(n/100);
const codes={Canada:"CA",Alberta:"AB","British Columbia":"BC",Manitoba:"MB","New Brunswick":"NB",
  "Newfoundland and Labrador":"NL","Nova Scotia":"NS",Ontario:"ON","Prince Edward Island":"PE",Quebec:"QC",Saskatchewan:"SK"};
const get=name=>document.getElementById("plan-"+name);

function yearRow(year) {
  const card=document.createElement("div");
  const title=document.createElement("strong");
  title.textContent="Year "+year;
  card.append(title);
  function field(text) {
    const label=document.createElement("label");
    label.textContent=text;
    const input=document.createElement("input");
    input.type="text";
    input.inputMode="decimal";
    input.autocomplete="off";
    input.setAttribute("aria-label","Year "+year+" "+text.toLowerCase());
    label.append(input);
    card.append(label);
    return input;
  }
  const quote=field("Tuition ($)"), extra=field("Extra grant ($)");
  extra.placeholder="0";
  function result(text) {
    const label=document.createElement("span"), amount=document.createElement("b");
    label.append(text,amount);
    card.append(label);
    return amount;
  }
  return {card,quote,extra,applied:result("Awards used"),remaining:result("Left to pay")};
}

export function setupPlan(config) {
  const sheet=get("sheet"), section=document.getElementById("tuition-plan");
  const place=get("place"), years=get("years"), fee=get("fee"), award=get("award"), term=get("term");
  const result=get("result"), rows=[];
  // Keep quotes separate by field, place and academic year, in page memory only.
  const drafts=new Map();
  let selection;
  const key=name=>JSON.stringify([selection.field,selection.year,name]);
  function loadDraft() {
    const draft=drafts.get(key(place.value));
    fee.value=draft?.fee || "";
    award.value=draft?.award || "";
    term.value=draft?.renew?"renew":"once";
    rows.forEach((row,i)=>{
      row.quote.value=draft?.years[i]?.quote || "";
      row.extra.value=draft?.years[i]?.extra || "";
    });
    paint();
  }
  get("download").onclick=()=>{
    const active=new Map(Array.from(selection.places.keys(),name=>[name,drafts.get(key(name))]));
    const csv=planCSV(selection,active,Number(years.value));
    const link=document.createElement("a");
    link.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
    link.download="tuition-after-grants.csv";
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),30000);
  };
  function compare(plan,duration) {
    const download=get("download");
    download.hidden=!plan;
    download.textContent="Download "+place.value+" plan (CSV)";
    const other=Array.from(selection.places.keys()).find(name=>name!==place.value);
    get("alternative").hidden=!other;
    if (!other) return;
    const draft=drafts.get(key(other));
    const inputs=planInputs(planRate(selection.places.get(other)),draft,duration);
    const alternative=tuitionPlan(inputs);
    const custom=draft?.fee || draft?.award || inputs.years.some(y=>y.quote || y.extra);
    let text=other+" · ";
    if (alternative) {
      download.textContent="Download both plans by year (CSV)";
      text+=cad(alternative.remaining)+" over the same period"+(custom?" with your entries":" at the average, before aid");
      if (plan) {
        const gap=alternative.remaining-plan.remaining;
        text+=gap?" ("+cad(Math.abs(gap))+(gap>0?" more":" less")+")":" (same total)";
      }
    } else text+="Enter a valid tuition estimate to compare.";
    get("difference").textContent=text;
    const button=get("switch");
    button.textContent="Edit "+other;
    button.onclick=()=>{
      place.value=other;
      loadDraft();
      fee.focus({preventScroll:true});
      place.scrollIntoView({block:"center"});
    };
  }
  for (let y=1;y<=config.maxYears;y++) years.add(new Option(String(y),String(y)));
  function paint() {
    const average=selection.places.get(place.value);
    const rate=planRate(average);
    const base=fee.value || rate;
    fee.placeholder=rate || "Enter tuition";
    get("source").textContent=selection.field+" · "+place.value+" · "+selection.year+
      (selection.preliminary?" preliminary":"")+" · Published average "+show(average)+". "+
      (fee.value?"Using the entered amount.":rate?"Using the average each year.":"Enter your tuition to estimate a total.")+
      " Tuition stays flat unless you change a year below.";
    const link=get("grocery"), code=codes[place.value];
    link.hidden=!code;
    if (code) {
      link.href="https://coolcode.ca/priceatlas/?areas="+code+"&yearArea="+code+"#year-changes";
      link.textContent="Check grocery prices in "+place.value+" with Price Atlas";
    }
    const duration=Number(years.value);
    while (rows.length<duration) {
      const row=yearRow(rows.length+1);
      rows.push(row);
      get("rows").append(row.card);
    }
    rows.forEach((row,i)=>{row.card.hidden=i>=duration;row.quote.placeholder=base;});
    term.disabled=duration===1;
    const active=rows.slice(0,duration);
    const draft={fee:fee.value,award:award.value,renew:term.value==="renew",
      years:rows.map(row=>({quote:row.quote.value,extra:row.extra.value}))};
    drafts.set(key(place.value),draft);
    const inputs=planInputs(rate,draft,duration);
    const amounts=[fee,award,...active.flatMap(row=>[row.quote,row.extra])];
    for (const input of amounts) input.setAttribute("aria-invalid",String(!!input.value && cents(input.value)===null));
    const plan=tuitionPlan(inputs);
    compare(plan,duration);
    for (const [i,row] of active.entries()) {
      row.applied.textContent=plan?cad(plan.rows[i].applied):"—";
      row.remaining.textContent=plan?cad(plan.rows[i].remaining):"—";
    }
    result.replaceChildren();
    if (!plan) {
      result.textContent=base?"Use non-negative amounts with up to two decimal places, such as 8000.50.":"This average is unavailable. Enter an annual tuition amount or choose a different place.";
      return;
    }
    const summary=document.createElement("strong");
    summary.textContent=cad(plan.remaining)+" left to pay over "+duration+(duration===1?" year":" years");
    result.append(summary,cad(plan.tuition)+" tuition − "+cad(plan.applied)+" in awards");
    if (duration>1 && cents(inputs.award)>0) {
      const other=tuitionPlan({...inputs,renew:!inputs.renew});
      if (other) {
        const compare=document.createElement("p");
        compare.textContent=(inputs.renew?"If the award only covers year 1, ":"If the award renews every year, ")+
          "you’d pay "+cad(other.remaining)+" in total.";
        result.append(compare);
      }
    }
    if (plan.excess) {
      const note=document.createElement("p");
      note.textContent=cad(plan.excess)+" in awards above annual tuition stays outside this estimate.";
      result.append(note);
    }
  }
  function reset(example=false) {
    years.value=String(config.years);
    fee.value=example?String(config.tuition):"";
    award.value=example?String(config.award):"";
    term.value="once";
    for (const row of rows) row.quote.value=row.extra.value="";
    paint();
  }
  get("example").textContent="Try "+dollars(config.tuition)+" tuition and a "+dollars(config.award)+" grant";
  get("example").onclick=()=>reset(true);
  get("reset").onclick=()=>reset();
  sheet.addEventListener("input",event=>event.target===place?loadDraft():paint());
  function jump() {
    if (location.hash==="#tuition-plan") {
      section.open=true;
      section.scrollIntoView({block:"start"});
    }
  }
  window.addEventListener("hashchange",jump);
  return current=>{
    const first=!selection;
    const slot=place.selectedIndex;
    selection=current;
    place.replaceChildren(...Array.from(current.places.keys(),name=>new Option(name,name)));
    if (slot>=0 && slot<place.options.length) place.selectedIndex=slot;
    if (first) {
      reset();
      sheet.hidden=false;
      requestAnimationFrame(jump);
    } else loadDraft();
  };
}
