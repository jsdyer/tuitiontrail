import {setupPlan} from "./tuition-plan.mjs?v=2";
import {diffText, numberOf, show, slug, yearsFor} from "./model.mjs?v=3";

const el=(tag, value, cls) => {
  const node=document.createElement(tag);
  if (value != null) node.textContent=value;
  if (cls) node.className=cls;
  return node;
};
function anchor(path,label) {const a=el("a", label); a.href=path; return a;}
import {displayField,studyData,placeOrder,historyCsv} from "./study.mjs";
import {drawHistory,updatePlaces} from "./trails.mjs";
const $=id=>document.getElementById(id);
window.addEventListener('load',()=>{
  const note=document.querySelector('.quadrangle cc-notice');
  if(note)document.querySelector('footer').append(note);
});
function select(form, name, list, preferred) {
  const input=form.elements[name];
  input.replaceChildren(...list.map(key=>new Option(name==="field" ? displayField(key) : key,key)));
  input.value=list.includes(preferred)?preferred:list[0];
  return input.value;
}
function table(headers, rows, caption) {
  const t=el("table");
  t.append(el("caption",caption));
  const head=t.createTHead().insertRow();
  for (const title of headers) {
    const th=el("th",title); th.scope="col"; head.append(th);
  }
  const body=t.createTBody();
  for(const [label,...values] of rows){
    const tr=body.insertRow(), th=el("th",label); th.scope="row"; tr.append(th);
    for(const value of values) tr.append(el("td",value));
  }
  return t;
}
function explorer(data,defaults) {
  const feeForm=document.querySelector("#fees"), incomeForm=document.querySelector("#income");
  // Keep the controls and their results together above the five-year history on
  // phones. Move the figure itself so reading and keyboard order follow the layout.
  const trend=document.querySelector(".national-trend");
  if (trend) {
    const phone=window.matchMedia("(max-width:760px)");
    const hero=trend.parentElement;
    const comparison=document.querySelector("#tuition-comparison");
    const placeTrend=()=>{
      if(phone.matches) comparison.after(trend);
      else hero.append(trend);
    };
    phone.addEventListener("change",placeTrend);
    placeTrend();
  }
  // Step through the same options as the year selector, newest first.
  const year=feeForm.elements.year;
  const earlier=document.querySelector("#earlier"),later=document.querySelector("#later");
  function step(direction) {
    const index=year.selectedIndex+direction;
    if(index<0 || index>=year.options.length) return;
    year.selectedIndex=index;
    year.dispatchEvent(new Event("change",{bubbles:true}));
    if((direction>0?earlier:later).disabled) year.focus({preventScroll:true});
  }
  earlier.addEventListener("click",()=>step(1));
  later.addEventListener("click",()=>step(-1));
  const updatePlan=setupPlan(defaults.plan);
  const state={};
  let comparison;
  const notes=$('fallback-note');
  const compareURL=()=>{
    const url=new URL(location.pathname,location.origin);
    url.search=new URLSearchParams(state);
    url.hash='tuition-comparison';
    return url;
  };
  $('copy-link').onclick=async()=>{
    const url=compareURL().href;
    try{
      await navigator.clipboard.writeText(url);
      if(compareURL().href===url)$('copy-link').textContent='Copied ✓';
    }catch{
      $('direct-link').href=url;
      $('direct-link').hidden=false;
      $('direct-link').focus();
    }
  };
  $('swap').onclick=()=>{
    changeState({left:state.right,right:state.left});
  };
  $('show-places').onclick=()=>{
    const open=$('other-places').hidden;
    $('other-places').hidden=!open;
    $('show-places').setAttribute('aria-expanded',String(open));
    $('show-places').textContent=open?'Hide places':'All places';
  };
  $('export-fees').onclick=()=>{
    const file=new Blob(['\uFEFF',historyCsv(comparison)],{type:'text/csv;charset=utf-8'});
    const link=anchor(URL.createObjectURL(file),'Download tuition history');
    link.download='tuition-'+slug(state.field)+'-'+slug(comparison.audience)+'.csv';
    link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1500);
  };
  $('trail-slider').oninput=e=>{
    const y=comparison.years[comparison.years.length-1-Number(e.target.value)];
    if(y)changeState({year:y});
  };
  function jump(){
    if(location.hash==='#changes'){
      $('changes').open=true;
      $('changes').scrollIntoView({block:'start'});
    }
  }
  window.addEventListener('hashchange',jump);
  // A second click on the same fragment does not fire hashchange.
  for(const link of document.querySelectorAll('a[href="#changes"],a[href="#tuition-plan"]')){
    link.addEventListener('click',()=>{ $(link.hash.slice(1)).open=true; });
  }
  $('share-tools').hidden=$('compare-extras').hidden=false;
  function render(){
    const level=state.level==='Graduate'?'Graduate':'Undergraduate';
    const status=state.status==='International'?'International':'Domestic';
    $('student-status').value=status;
    $('study-level').value=level;
    const {places,source,original,audience,fields,field}=studyData(data,level,status,state.field);
    const f=select(feeForm,'field',fields,field);
    const options=Object.keys(places).sort(placeOrder);
    const left=select(feeForm,"left",options,state.left);
    const right=select(feeForm,"right",options,options.includes(state.right)?state.right:options.find(n=>n!==left));
    const years=yearsFor(places[left],places[right]);
    const y=select(feeForm,"year",years,state.year), a=places[left][y], b=places[right][y];
    const changed=[];
    if(state.field && state.field!==f)changed.push('field of study');
    if((state.left&&state.left!==left)||(state.right&&state.right!==right))changed.push('place');
    if(state.year && state.year!==y)changed.push('academic year');
    notes.textContent=changed.length?'This series has different coverage. Check the updated '+changed.join(' and ')+'.':'';
    $('swap').disabled=left===right;
    $('copy-link').textContent='Copy link';$('direct-link').hidden=true;
    $('scope-note').textContent='Full-time '+audience+' students.'+
      (level==='Graduate'?' Graduate fees can cover eight or twelve months.':'')+
      (f==='Total, field of study'&&level==='Graduate'?' Overall averages exclude executive and regular MBAs from 2010/2011 onward.':'')+
      (original&&f==='Total, field of study'&&y==='2009/2010'&&[left,right].includes('Canada')?' The domestic field table and paired level table differ for Canada in this year. This view uses the field table.':'');
    $('source-table').href=source;
    comparison={field:f,year:y,years,preliminary:data.preliminary,audience,source,places,left,right};
    updatePlaces(comparison,name=>{
      changeState({right:name});
      $('show-places').click();
      $('tuition-title').scrollIntoView();
      feeForm.elements.right.focus({preventScroll:true});
    });
    drawHistory(comparison);
    later.disabled=year.selectedIndex<=0;
    earlier.disabled=year.selectedIndex<0 || year.selectedIndex===years.length-1;
    document.querySelector("#year-step").hidden=false;
    updatePlan({audience,source,field:displayField(f),year:y,preliminary:data.preliminary.includes(y),places:new Map([[left,a],[right,b]])});
    const foreign=document.querySelector("#intl-current");
    foreign.href="./records/international/?"+new URLSearchParams({level,field:f.trim(),place:left,year:y});
    foreign.textContent="Compare domestic and international tuition in "+left;
    const context=displayField(f)+" · "+y+(data.preliminary.includes(y)?" · preliminary":"")+" · annual CAD";
    const body=document.querySelector("#tuition-output"),cards=el("div",null,"cards");
    const links=el("p",null,"result-links");
    for(const place of new Set([left,right])){
      if(Object.values(places[place]).some(v=>numberOf(v)!==null)){
        if(links.childNodes.length) links.append(" · ");
        const historyURL=original?"./records/"+slug(f)+"/"+slug(place)+"/?academic-year="+encodeURIComponent(y)+"#tuition-bands":
          "./records/international/?"+new URLSearchParams({level,field:f,place,year:y})+"#compare-status";
        links.append(anchor(historyURL,place+" tuition history"));
      }
    }
    // Draw both bars from zero on one scale. A withheld value isn't a zero.
    const amounts=[numberOf(a),numberOf(b)];
    const ceiling=amounts.every(Number.isFinite)?Math.max(...amounts):0;
    for (const [name,v] of [[left,a],[right,b]]) {
      const c=el("div",null,"card");c.append(el("span",name),el("strong",show(v)));
      if(ceiling>0) {
        const track=el("div",null,"cost-scale"),bar=el("i");
        track.setAttribute("aria-hidden","true");
        bar.style.width=100*numberOf(v)/ceiling+"%";
        track.append(bar); c.append(track);
      }
      cards.append(c);
    }
    body.replaceChildren(el("p",context,"context"),cards,el("p",diffText(left,right,a,b)),links);
    const names=[...new Set([left,right])];
    $("fee-history").replaceChildren(table(["Academic year",...names],
      years.map(t=>[t+(data.preliminary.includes(t)?" (p)":""),...names.map(place=>show(places[place][t]))]),
      displayField(f)+" · "+audience+" tuition in current CAD · (p) preliminary"));
    const group=select(incomeForm,"incomeField",Object.keys(data.earnings),state.incomeField);
    const g=select(incomeForm,"incomePlace",Object.keys(data.earnings[group]),state.incomePlace);
    const byYear=data.earnings[group][g],cohort=select(incomeForm,"cohort",yearsFor(byYear),state.cohort);
    const rows=[2,5,10].map(n=>[n+" years ("+(Number(cohort)+n)+")",show(byYear[cohort][n])]);
    document.querySelector("#income-output").replaceChildren(table(["After graduation","Median income"],rows,group+" · "+g+" · "+cohort+" cohort · "+data.income_units),anchor("./records/graduate-income/"+slug(group)+"/","Read the full "+group.toLowerCase()+" graduate record"));
    Object.assign(state,{status,level,field:f,left,right,year:y,incomeField:group,incomePlace:g,cohort});
    feeForm.hidden=false;incomeForm.hidden=false;
  }
  function restore(){
    const params=new URLSearchParams(location.search);
    for(const k of ["status","level","field","left","right","year","incomeField","incomePlace","cohort"]) state[k]=params.get(k)||defaults[k];
    render();
  }
  function change(event){
    if(event.target.name)changeState({[event.target.name]:event.target.value});
  }
  function changeState(values){
    Object.assign(state,values);
    render();
    const url=new URL(location.href);
    for(const [k,v] of Object.entries(state)) url.searchParams.set(k,v);
    history.replaceState(null,"",url);
  }
  feeForm.addEventListener("change",change);incomeForm.addEventListener("change",change);
  window.addEventListener("popstate",restore);
  restore();
  requestAnimationFrame(jump);
}
try {
  const load=async path=>{const response=await fetch(path); if(!response.ok) throw Error(); return response.json();};
  const [data,defaults]=await Promise.all([load("./data/edition.json"),load("./settings.json")]);
  explorer(data,defaults);
} catch (error) {
  console.error(error);
  document.querySelector("#load-note").prepend("Interactive comparisons could not load. ");
}
