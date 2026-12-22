import {show,dollars,numberOf} from './model.mjs';

const all='Total, field of study';
const fieldName=f=>f===all?'All fields':f;
const get=id=>document.getElementById(id);
const el=(tag,text,cls)=>{
  const node=document.createElement(tag);
  if(text!=null)node.textContent=text;
  if(cls)node.className=cls;
  return node;
};
const plain=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const amount=v=>Array.isArray(v)&&!['','p','r'].includes(v[1])?null:numberOf(v);
function measures(pair){
  const [a,b]=pair.map(amount);
  const gap=a===null||b===null?null:b-a;
  return {a,b,gap,ratio:gap!==null&&a>0?(b/a).toFixed(2):null};
}
export function difference(pair){
  const {gap,ratio}=measures(pair);
  return [gap===null?'—':dollars(gap),ratio===null?'—':ratio+'×'];
}

// Searching expands the scope to every field and place for the chosen year.
// Missing or flagged amounts keep their published labels, but always sort last.
export function matches(fields,{field,place,year,scope,search,order}){
  const words=plain(search).trim().split(/\s+/).filter(Boolean);
  const rows=[];
  for(const [f,areas] of Object.entries(fields)){
    if(!words.length&&scope==='places'&&f!==field)continue;
    for(const [p,years] of Object.entries(areas)){
      if(!words.length&&scope==='fields'&&p!==place)continue;
      if(!words.every(w=>plain(p+' '+fieldName(f)).includes(w)))continue;
      const pair=years[year]||[null,null];
      const label=words.length?p+' · '+fieldName(f):scope==='places'?p:fieldName(f);
      const {a,b,gap}=measures(pair);
      const value={domestic:a,foreign:b,gap,high:gap}[order];
      rows.push({field:f,place:p,year,pair,label,value});
    }
  }
  return rows.sort((a,b)=>{
    if(order==='name'){
      const first=scope==='fields'&&!words.length?'All fields':'Canada';
      const priority=Number(b.label.startsWith(first))-Number(a.label.startsWith(first));
      if(priority)return priority;
    }else{
      if(a.value===null&&b.value!==null)return 1;
      if(b.value===null&&a.value!==null)return -1;
      if(a.value!==b.value)return order==='high'?b.value-a.value:a.value-b.value;
    }
    return a.label.localeCompare(b.label);
  });
}

function sources(level,field){
  const tables=field===all?[45,45]:level==='Graduate'?[4,6]:[3,5];
  return tables.map(id=>'https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710'+String(id).padStart(4,'0')+'01');
}
export function comparisonCsv(rows,level,preliminary,checked){
  const data=[['Level','Field','Place','Academic year','Preliminary','Domestic CAD','Domestic status',
    'International CAD','International status','Difference CAD','Ratio','Domestic source','International source','Source checked']];
  const cell=v=>[numberOf(v), Array.isArray(v)?v[1]:numberOf(v)===null?show(v):''];
  for(const {year,field,place,pair} of rows){
    const {gap,ratio}=measures(pair);
    data.push([level,fieldName(field),place,year,preliminary.includes(year)?'Yes':'No',
      ...cell(pair[0]),...cell(pair[1]),gap,ratio,...sources(level,field),checked]);
  }
  const quote=v=>typeof v==='number'?String(v):
    '"'+String(v??'').replace(/^(\s*[=+@-])/,"'$1").replaceAll('"','""')+'"';
  return data.map(row=>row.map(quote).join(',')).join('\r\n')+'\r\n';
}

// Always use the same zero baseline for both series. Start a new path after a
// missing observation or a skipped year. Zero-length strokes draw isolated dots.
export function series(years,dates){
  const pairs=dates.map(y=>(years[y]||[null,null]).map(amount));
  const available=pairs.flat().filter(v=>v!==null);
  if(!available.length||dates.length<2)return null;
  const ceiling=Math.max(1000,Math.ceil(Math.max(...available)/1000)*1000);
  const paths=[0,1].map(index=>{
    let path='',last=null;
    pairs.forEach((pair,i)=>{
      if(pair[index]===null)return;
      const year=Number(dates[i].slice(0,4));
      const x=500*i/(dates.length-1),y=120*(1-pair[index]/ceiling);
      path+=(last===year-1?'L':'M')+x+' '+y+'h0 ';
      last=year;
    });
    return path.trim();
  });
  return {ceiling,paths};
}
function options(id,values,wanted,label=x=>x){
  const box=get(id);
  box.replaceChildren(...values.map(v=>new Option(label(v),v)));
  if(values.includes(wanted))box.value=wanted;
  return box.value;
}
function table(caption,first,rows,selected){
  const t=el('table');
  t.append(el('caption',caption));
  const tr=t.createTHead().insertRow();
  for(const name of [first,'Domestic','International','Difference','Ratio']){
    const th=el('th',name);th.scope='col';tr.append(th);
  }
  const body=t.createTBody();
  for(const {label,field,place,year,pair} of rows){
    const row=body.insertRow(),th=el('th'),link=el('a',label);
    link.href='?'+new URLSearchParams({level:selected.level,field,place,year})+'#compare-status';
    if(field===selected.field&&place===selected.place&&year===selected.year)link.setAttribute('aria-current','true');
    th.scope='row';th.append(link);row.append(th);
    for(const value of [...pair.map(show),...difference(pair)])row.append(el('td',value));
  }
  return t;
}
function drawChart(years,dates){
  const graph=series(years,dates);
  get('intl-chart').hidden=!graph;
  if(!graph)return;
  get('intl-top').textContent=dollars(graph.ceiling);
  get('intl-start').textContent=dates[0];
  get('intl-end').textContent=dates.at(-1);
  get('intl-slider').max=dates.length-1;
  get('intl-lines').replaceChildren(...graph.paths.map(d=>{
    const path=document.createElementNS('http://www.w3.org/2000/svg','path');
    path.setAttribute('d',d);
    return path;
  }));
  return graph.ceiling;
}
function answerFor({level,field,place,year},pair,years,yearLabel){
  const {gap,ratio}=measures(pair);
  const answer=get('intl-answer');
  answer.replaceChildren(el('h2',place+' · '+fieldName(field)),el('p',level+' · '+yearLabel(year)+' · annual CAD','intl-year'));
  const max=Math.max(1,...pair.map(amount));
  pair.forEach((v,i)=>{
    const row=el('div',null,'intl-line '+(i?'foreign':'domestic'));
    row.append(el('span',i?'International':'Domestic'),el('strong',show(v)));
    if(amount(v)!==null){
      const track=el('div'),bar=el('i');track.setAttribute('aria-hidden','true');
      bar.style.width=100*amount(v)/max+'%';track.append(bar);row.append(track);
    }
    answer.append(row);
  });
  const note=el('p',null,'intl-gap');
  if(gap===null){
    note.append('This comparison needs two usable averages. ');
    const latest=Object.keys(years).sort().reverse().find(y=>measures(years[y]).gap!==null);
    const alt=el('a',latest?'See '+latest+' instead':'Explore other places');
    alt.href=latest?'?'+new URLSearchParams({level,field,place,year:latest})+'#compare-status':'#compare-regions';
    note.append(alt);
  }else if(gap===0){
    note.append('Both groups have the same average tuition.');
  }else{
    note.append('International students pay ',el('strong',dollars(Math.abs(gap))+(gap>0?' more':' less')),' per year on average.');
    if(ratio!==null)note.append(' That’s ',el('strong',ratio+'×'),' the domestic average.');
  }
  answer.append(note);
}

function start({comparison,preliminary,checked_at:checked}){
  const q=new URLSearchParams(location.search);
  const yearLabel=y=>y+(preliminary.includes(y)?' · preliminary':'');
  const state={level:q.get('level')==='Graduate'?'Graduate':'Undergraduate',field:q.get('field')||all,
    place:q.get('place')||'Canada',year:q.get('year')};
  let dates,years,visibleRows,historyRows,ceiling,scope='places';
  get('level').value=state.level;
  const slider=get('intl-slider');
  function list(){
    const search=get('find-pair').value.trim();
    const {level,field,place,year}=state;
    const rows=matches(comparison[level],{...state,scope,search,order:get('intl-order').value});
    visibleRows=rows;
    for(const view of ['places','fields']){
      get('intl-'+view).setAttribute('aria-pressed',String(!search&&view===scope));
    }
    get('pair-count').textContent=rows.length?
      rows.length+(rows.length===1?' result. ':' results. ')+'Select a row to compare tuition.':
      'No match at this degree level. Try a shorter search or choose a view above.';
    get('intl-csv').disabled=!rows.length;
    const topic=search?'Search results':scope==='fields'?place:fieldName(field);
    const heading=search?'Place · Field':scope==='places'?'Place':'Field';
    get('intl-list').replaceChildren(...(rows.length?
      [table(level+' · '+topic+' · '+yearLabel(year)+' · annual CAD',heading,rows,state)]:[]));
  }
  function preview(year){
    state.year=year;
    get('year').value=year;
    const index=dates.indexOf(year);
    const pair=years[year]||[null,null];
    slider.value=index;
    slider.setAttribute('aria-valuetext',yearLabel(year));
    get('intl-selected').textContent=year;
    get('intl-earlier').disabled=index===0;
    get('intl-later').disabled=index===dates.length-1;
    answerFor(state,pair,years,yearLabel);
    if(ceiling){
      ['intl-domestic','intl-foreign'].forEach((id,i)=>{
        const point=get(id),value=amount(pair[i]);
        point.hidden=value===null;
        point.style.left=100*index/(dates.length-1)+'%';
        point.style.setProperty('--at',String(1-value/ceiling));
      });
    }
  }
  function renderYear(year){
    const {level,field,place}=state;
    preview(year);
    get('intl-history').querySelector('.intl-scroll').replaceChildren(
      table(level+' · '+place+' · '+fieldName(field)+' · annual CAD','Academic year',historyRows,state));
    get('intl-copy').textContent='Copy comparison link';
    get('intl-copy-url').hidden=true;
    const areas=comparison[level][field];
    const status=amount(years[year]?.[1])!==null?'International':'Domestic';
    const available=p=>amount(areas[p]?.[year]?.[status==='International'?1:0])!==null;
    const other=['Canada',...Object.keys(areas)].find(p=>p!==place&&available(p));
    const link=get('intl-two');
    link.hidden=!other||!available(place);
    if(!link.hidden){
      link.href='../../?'+new URLSearchParams({level,status,field,left:place,right:other,year})+'#tuition-comparison';
    }
    list();
  }
  function saveUrl(){
    history.replaceState(null,'','?'+new URLSearchParams(state)+location.hash);
  }
  function update(){
    const requested={...state};
    const fields=comparison[state.level];
    const field=state.field=options('field',[all,...Object.keys(fields).filter(f=>f!==all).sort()],state.field,fieldName);
    const areas=fields[field];
    const places=Object.keys(areas).sort((a,b)=>Number(b==='Canada')-Number(a==='Canada')||a.localeCompare(b));
    const place=state.place=options('place',places,state.place);
    years=areas[place];
    dates=[...new Set(Object.values(fields[all]).flatMap(Object.keys).concat(Object.keys(years)))].sort();
    const year=options('year',[...dates].reverse(),state.year,yearLabel);
    historyRows=Object.keys(years).sort().reverse().map(y=>({year:y,field,place,pair:years[y],label:yearLabel(y)}));
    const changed=[];
    if(requested.field!==field)changed.push('field');
    if(requested.place!==place)changed.push('place');
    if(requested.year&&requested.year!==year)changed.push('year');
    get('intl-error').textContent=changed.length?'The requested '+changed.join(', ')+' is unavailable. Showing '+place+' · '+fieldName(field)+' · '+year+'.':'';
    ceiling=drawChart(years,dates);
    renderYear(year);
    saveUrl();
  }
  function download(rows,name){
    const a=el('a');
    const csv=comparisonCsv(rows,state.level,preliminary,checked.slice(0,10));
    a.href=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
    a.download='tuition-trail-'+name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  }
  get('intl-controls').onchange=()=>{
    for(const key of ['level','field','place','year'])state[key]=get(key).value;
    update();
  };
  slider.oninput=()=>preview(dates[slider.valueAsNumber]);
  slider.onchange=()=>{
    get('intl-error').textContent='';
    renderYear(dates[slider.valueAsNumber]);
    saveUrl();
  };
  function step(n){
    const next=dates[dates.indexOf(state.year)+n];
    if(!next)return;
    get('intl-error').textContent='';
    renderYear(next);saveUrl();
    if(get(n<0?'intl-earlier':'intl-later').disabled)slider.focus({preventScroll:true});
  }
  get('intl-earlier').onclick=()=>step(-1);
  get('intl-later').onclick=()=>step(1);
  get('find-pair').oninput=list;
  get('intl-order').onchange=list;
  for(const view of ['places','fields'])get('intl-'+view).onclick=()=>{
    scope=view;get('find-pair').value='';list();
  };
  get('intl-csv').onclick=()=>download(visibleRows,'comparisons');
  get('intl-year-csv').onclick=()=>download(historyRows,'history');
  get('intl-copy').onclick=async()=>{
    const link=new URL(location.href);
    link.hash='compare-status';
    try{
      await navigator.clipboard.writeText(link.href);
      get('intl-copy').textContent='Link copied';
    }catch{
      const box=get('intl-copy-url');
      box.hidden=false;box.value=link.href;box.focus();box.select();
    }
  };
  update();
  for(const id of ['intl-controls','intl-actions','intl-tools','intl-history'])get(id).hidden=false;
  if(['#compare-status','#compare-regions','#intl-facts'].includes(location.hash))
    get(location.hash.slice(1)).scrollIntoView();
}
if(typeof document!=='undefined')fetch('../../data/edition.json').then(r=>r.json()).then(start).catch(()=>{
  get('intl-error').textContent='Interactive comparisons could not load. Reload to try again. The starting table shows national and regional undergraduate averages.';
});
