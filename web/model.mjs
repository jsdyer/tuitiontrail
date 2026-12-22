export function numberOf(v) {
  return Array.isArray(v) ? v[0] : typeof v === "number" ? v : null;
}
export function dollars(n) {
  return new Intl.NumberFormat("en-CA",{style:"currency",currency:"CAD",maximumFractionDigits:0}).format(n);
}
export function show(v) {
  const amount = numberOf(v);
  if (amount !== null) return dollars(amount) + (Array.isArray(v) ? " (" + v[1] + ")" : "");
  return ({x:"Suppressed", "...":"Not applicable", F:"Too unreliable to publish"})[v] || "Unavailable";
}
export function slug(name) {
  return name.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"");
}
export function yearsFor(...series) {
  return [...new Set(series.flatMap(row => Object.keys(row || {})))].sort().reverse();
}
export function diffText(left, right, a, b) {
  const first=numberOf(a), second=numberOf(b);
  if(first===null || second===null) return "A comparison requires published figures for both places.";
  if(first===second) return "Both selections have the same published average.";
  return (first>second?left:right) + " is " + dollars(Math.abs(first-second)) + " higher for the year.";
}

// Whole cents prevent rounding a residual away. Only the year in which an
// award is payable can use that award, and only up to that year's tuition.
export function cents(value) {
  const entered=String(value).trim().replace(/^\$\s*/,"");
  if (entered.includes(",") && !/^\d{1,3}(?:,\d{3})+(?:\.\d{0,2})?$/.test(entered)) return null;
  const raw=entered.replaceAll(",","");
  if (!/^(?:\d+(?:\.\d{0,2})?|\.\d{1,2})$/.test(raw)) return null;
  const [whole,part=""]=raw.split(".");
  const amount=Number(whole+part.padEnd(2,"0"));
  return Number.isSafeInteger(amount) ? amount : null;
}

export function tuitionPlan({base,award,renew,years}) {
  const amount=cents(award);
  if (amount===null || cents(base)===null || !years.length) return null;
  const totals={tuition:0, applied:0, remaining:0, excess:0};
  const rows=[];
  for (const [i,entry] of years.entries()) {
    const tuition=cents(entry.quote===0 ? 0 : entry.quote || base), extra=cents(entry.extra || "0");
    if (tuition===null || extra===null) return null;
    const funding=extra+(i===0 || renew ? amount : 0);
    if (!Number.isSafeInteger(funding)) return null;
    const applied=Math.min(tuition,funding);
    const row={tuition,applied,remaining:tuition-applied,excess:funding-applied};
    for (const key of Object.keys(totals)) {
      totals[key]+=row[key];
      if (!Number.isSafeInteger(totals[key])) return null;
    }
    rows.push(row);
  }
  return {rows,...totals};
}

export function planRate(cell) {
  if (Array.isArray(cell) && !["","p","r"].includes(cell[1])) return "";
  const value=numberOf(cell);
  return Number.isSafeInteger(value) && value>=0 ? String(value) : "";
}

// A missing school quote falls back to the published fee for that place only.
// The two drafts share a duration so the difference always covers the same term.
export function planInputs(rate,draft={},duration) {
  return {
    base:draft.fee || rate,
    award:draft.award || "0",
    renew:draft.renew===true,
    years:Array.from({length:duration},(_,i)=>draft.years?.[i] || {})
  };
}

// Every row describes one academic year of one complete plan. All monetary
// columns are numeric CAD so the sheet can be summed without stripping symbols.
export function planCSV({field,year,preliminary,places,audience="Domestic undergraduate",source},drafts,duration) {
  const lines=[["Place",audience+" field","Reference year","Preliminary","Published average CAD",
    "Study year","Tuition basis","Tuition CAD","Main award CAD","Extra grant CAD","Awards applied CAD",
    "Excess excluded CAD","Tuition left CAD","Source"]];
  const decimal=value=>(value/100).toFixed(2);
  for (const [place,cell] of places) {
    const average=planRate(cell), draft=drafts.get(place);
    const input=planInputs(average,draft,duration);
    const plan=tuitionPlan(input);
    if (!plan) continue;
    plan.rows.forEach((row,i)=>{
      const entry=input.years[i];
      lines.push([place,field,year,preliminary?"Yes":"No",average,i+1,
        entry.quote?"Year override":draft?.fee?"Entered annual amount":"Constant average",
        decimal(row.tuition),decimal(i===0 || input.renew?cents(input.award):0),decimal(cents(entry.extra || "0")),
        decimal(row.applied),decimal(row.excess),decimal(row.remaining),
        source || "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710000301"]);
    });
  }
  const quote=value=>'"'+String(value).replaceAll('"','""')+'"';
  return lines.map(row=>row.map(quote).join(",")).join("\r\n")+"\r\n";
}
