import {cents, dollars, planCSV, planInputs, planRate, show, tuitionPlan} from "./model.mjs?v=3";

const money=new Intl.NumberFormat("en-CA",{style:"currency",currency:"CAD"});
const cad=n=>n%100===0 ? dollars(n/100) : money.format(n/100);
const codes={Canada:"CA",Alberta:"AB","British Columbia":"BC",Manitoba:"MB","New Brunswick":"NB",
  "Newfoundland and Labrador":"NL","Nova Scotia":"NS",Ontario:"ON","Prince Edward Island":"PE",Quebec:"QC",Saskatchewan:"SK"};
const get=name=>document.getElementById("plan-"+name);
function node(tag,text,cls) {
  const el=document.createElement(tag);
  if (text!==undefined) el.textContent=text;
  if (cls) el.className=cls;
  return el;
}

function yearRow(year) {
  const card=node("div");
  const title=node("strong","Year "+year);
  card.append(title);
  function field(text) {
    const label=node("label",text);
    const input=node("input");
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
    const label=node("span"), amount=node("b");
    label.append(text,amount);
    card.append(label);
    return amount;
  }
  const applied=result("Awards used"), remaining=result("Left to pay");
  const excess=node("small");
  applied.after(excess);
  return {card,quote,extra,applied,remaining,excess};
}

// Display whole cents as reported. The coloured strip partitions only tuition,
// so awards above a given year's tuition never appear as savings in another.
function breakdown(plan,duration) {
  const header=node("strong");
  header.append(node("b",cad(plan.remaining))," left to pay over "+duration+(duration===1?" year":" years"));
  const equation=node("div",undefined,"plan-equation");
  equation.append(node("span",cad(plan.tuition)+" tuition")," − ",node("span",cad(plan.applied)+" in awards"));
  const strip=node("div",undefined,"plan-coverage");
  strip.setAttribute("aria-hidden","true");
  strip.hidden=!plan.tuition;
  const fill=node("i");
  fill.style.width=(plan.tuition ? 100*plan.applied/plan.tuition : 0)+"%";
  strip.append(fill);
  const summary=node("div",undefined,"plan-balance");
  summary.append(header,equation,strip);
  return summary;
}

function yearComparison() {
  const details=node("details");
  details.id="plan-compare";
  const table=node("table");
  const caption=node("caption");
  const head=table.createTHead().insertRow();
  const body=table.createTBody();
  table.prepend(caption);
  details.append(node("summary","Compare both plans by year"),table);
  get("alternative").after(details);
  return (left,a,right,b,edit)=>{
    details.hidden=!a || !b || a.rows.length<2;
    if (details.hidden) {
      body.replaceChildren();
      return;
    }
    caption.textContent="Tuition left after awards · CAD. Select an amount to edit that year. All bars start at zero.";
    const headings=["Year",left,right].map(label=>node("th",label));
    headings.forEach(cell=>cell.scope="col");
    head.replaceChildren(...headings);
    body.replaceChildren();
    const max=Math.max(1,...a.rows.map(r=>r.remaining),...b.rows.map(r=>r.remaining));
    for (let i=0;i<a.rows.length;i++) {
      const row=body.insertRow(), year=node("th",i+1);
      year.scope="row";
      row.append(year);
      for (const [name,plan] of [[left,a],[right,b]]) {
        const amount=plan.rows[i].remaining;
        const button=node("button",cad(amount));
        button.type="button";
        button.setAttribute("aria-label",cad(amount)+" left · Edit "+name+", year "+(i+1));
        button.style.setProperty("--portion",100*amount/max+"%");
        button.onclick=()=>edit(name,i);
        row.insertCell().append(button);
      }
    }
  };
}

export function setupPlan(config) {
  const sheet=get("sheet"), section=document.getElementById("tuition-plan");
  const place=get("place"), years=get("years"), fee=get("fee"), award=get("award"), term=get("term");
  const result=get("result"), rows=[];
  const renderComparison=yearComparison();
  const detailed=get("rows");
  detailed.previousElementSibling.before(node("h3","Adjust individual years"));
  // Each audience, field, place and reference year has a separate in-memory draft.
  const drafts=new Map();
  let selection;
  const key=name=>JSON.stringify([selection.audience,selection.field,selection.year,name]);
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
  function edit(name,index) {
    place.value=name;
    loadDraft();
    const field=index===undefined ? fee : rows[index].quote;
    field.focus({preventScroll:true});
    field.scrollIntoView({block:"center"});
  }
  get("download").onclick=()=>{
    const active=new Map(Array.from(selection.places.keys(),name=>[name,drafts.get(key(name))]));
    const csv=planCSV(selection,active,Number(years.value));
    const link=node("a");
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
    if (!other) {
      renderComparison();
      return;
    }
    const draft=drafts.get(key(other));
    const inputs=planInputs(planRate(selection.places.get(other)),draft,duration);
    const alternative=tuitionPlan(inputs);
    // Keep chart columns and colours tied to the original comparison order.
    if (place.selectedIndex===0) renderComparison(place.value,plan,other,alternative,edit);
    else renderComparison(other,alternative,place.value,plan,edit);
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
    button.onclick=()=>edit(other);
  }
  for (let y=1;y<=config.maxYears;y++) years.add(new Option(String(y),String(y)));
  function paint() {
    const average=selection.places.get(place.value);
    const rate=planRate(average);
    const base=fee.value || rate;
    fee.placeholder=rate || "Enter tuition";
    const context=[selection.audience,selection.field,place.value,selection.year+
      (selection.preliminary?" preliminary":"")].filter(Boolean).join(" · ");
    get("source").textContent=context+" · Average "+show(average)+". "+
      (fee.value?"Your quote applies each year unless adjusted below.":
        rate?"The average applies each year unless adjusted below.":"Enter tuition to estimate a total.");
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
      detailed.append(row.card);
    }
    rows.forEach((row,i)=>{row.card.hidden=i>=duration;row.quote.placeholder=base;});
    term.disabled=duration===1;
    const active=rows.slice(0,duration);
    const draft={fee:fee.value,award:award.value,renew:term.value==="renew",
      years:rows.map(row=>({quote:row.quote.value,extra:row.extra.value}))};
    drafts.set(key(place.value),draft);
    const inputs=planInputs(rate,draft,duration);
    const amounts=[fee,award,...active.flatMap(row=>[row.quote,row.extra])];
    for (const input of amounts) {
      const invalid=input.value ? cents(input.value)===null : input===fee && !rate;
      input.setAttribute("aria-invalid",String(invalid));
      if (invalid) input.setAttribute("aria-describedby",result.id);
      else input.removeAttribute("aria-describedby");
    }
    const plan=tuitionPlan(inputs);
    compare(plan,duration);
    for (const [i,row] of active.entries()) {
      row.applied.textContent=plan?cad(plan.rows[i].applied):"—";
      row.remaining.textContent=plan?cad(plan.rows[i].remaining):"—";
      const excess=plan?.rows[i].excess;
      row.excess.textContent=excess?cad(excess)+" excluded":"";
    }
    result.replaceChildren();
    result.classList.toggle("plan-invalid",!plan);
    if (!plan) {
      result.textContent=base?"Use non-negative amounts with up to two decimal places, such as 8000.50.":"This average is unavailable. Enter an annual tuition amount or choose a different place.";
      return;
    }
    result.append(breakdown(plan,duration));
    if (duration>1 && cents(inputs.award)>0) {
      const other=tuitionPlan({...inputs,renew:!inputs.renew});
      if (other) {
        const comparison=node("p",(inputs.renew?"If the award only covers year 1, ":"If the award renews every year, ")+
          "you’d pay "+cad(other.remaining)+" in total.","plan-renewal");
        const change=node("button",inputs.renew?"Limit to year 1":"Apply every year");
        change.type="button";
        change.onclick=()=>{
          term.value=inputs.renew?"once":"renew";
          paint();
          result.querySelector("button").focus({preventScroll:true});
        };
        comparison.append(" ",change);
        result.append(comparison);
      }
    }
    if (plan.excess)
      result.append(node("p",cad(plan.excess)+" in awards above annual tuition stays outside this estimate."));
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
