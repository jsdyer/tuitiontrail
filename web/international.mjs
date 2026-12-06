import {show,dollars,numberOf} from './model.mjs';
const all='Total, field of study';
const fieldName=f=>f===all?'All fields':f;
const get=id=>document.getElementById(id);
const el=(tag,text)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;return n};
const plain=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
export function difference(pair){
 const [a,b]=pair.map(v=>Array.isArray(v)&&!['','p','r'].includes(v[1])?null:numberOf(v));
 if(a===null||b===null)return ['—','—'];
 return [dollars(b-a),a>0?(b/a).toFixed(2)+'×':'—'];
}
function options(id,values,wanted,label=x=>x){
 const box=get(id);
 box.replaceChildren(...values.map(v=>new Option(label(v),v)));
 if(values.includes(wanted))box.value=wanted;
 return box.value;
}
function table(caption,head,rows){
 const t=el('table'),tr=el('tr'),top=el('thead'),body=el('tbody');
 for(const name of head){const th=el('th',name);th.scope='col';tr.append(th)}
 top.append(tr);
 for(const [name,...cells] of rows){
  const row=el('tr'),th=el('th');th.scope='row';th.append(name);row.append(th);
  for(const value of cells)row.append(el('td',value));
  body.append(row);
 }
 t.append(el('caption',caption),top,body);return t;
}
const columns=['Domestic','International','Difference','Ratio'];
const values=pair=>[...pair.map(show),...difference(pair)];
function start({comparison,preliminary}){
 const q=new URLSearchParams(location.search);
 const yearLabel=y=>y+(preliminary.includes(y)?' · preliminary':'');
 let level=q.get('level')==='Graduate'?'Graduate':'Undergraduate',field=q.get('field')||all,place=q.get('place')||'Canada',year=q.get('year');
 get('level').value=level;
 function url(f,p,y){
  return '?'+new URLSearchParams({level,field:f,place:p,year:y});
 }
 function selectLink(text,f,p,y){
  const a=el('a',text);a.href=url(f,p,y);return a;
 }
 function list(){
  const words=plain(get('find-pair').value).trim().split(/\s+/).filter(Boolean);
  const rows=[];
  for(const [f,areas] of Object.entries(comparison[level])){
   if(!words.length&&f!==field)continue;
   for(const [p,years] of Object.entries(areas)){
    if(!words.every(w=>plain(p+' '+fieldName(f)).includes(w)))continue;
    const pair=years[year]||[null,null];
    const label=words.length?p+' · '+fieldName(f):p;
    rows.push([selectLink(label,f,p,year),...values(pair)]);
   }
  }
  rows.sort((a,b)=>Number(b[0].textContent.startsWith('Canada'))-Number(a[0].textContent.startsWith('Canada'))||a[0].textContent.localeCompare(b[0].textContent));
  get('pair-count').textContent=rows.length?'Choose a row to open that comparison. Clear the search to see the selected field across Canada.':'No matching place or field at this level.';
  get('intl-list').replaceChildren(...(rows.length?[table(level+' · '+(words.length?'Search results':fieldName(field))+' · '+yearLabel(year)+' · annual CAD',['Place',...columns],rows)]:[]));
 }
 function render(){
  const fields=comparison[level];
  field=options('field',[all,...Object.keys(fields).filter(f=>f!==all).sort()],field,fieldName);
  const areas=fields[field];
  const places=Object.keys(areas).sort();
  place=options('place',[...new Set(['Canada',...places])].filter(p=>places.includes(p)),place);
  const years=areas[place];
  const dates=[...new Set(Object.values(fields[all]).flatMap(Object.keys).concat(Object.keys(years)))].sort().reverse();
  year=options('year',dates,year,yearLabel);
  const pair=years[year]||[null,null], [gap,ratio]=difference(pair);
  const answer=get('intl-answer');
  answer.replaceChildren(el('h2',place+' · '+fieldName(field)),el('p',level+' · '+yearLabel(year)+' · annual CAD'));
  const max=Math.max(1,...pair.map(numberOf));
  pair.forEach((v,i)=>{
   const row=el('div');row.className='intl-line '+(i?'foreign':'domestic');
   row.append(el('span',i?'International':'Domestic'),el('strong',show(v)));
   if(numberOf(v)!==null){
    const track=el('div'),bar=el('i');track.setAttribute('aria-hidden','true');
    bar.style.width=100*numberOf(v)/max+'%';track.append(bar);row.append(track);
   }
   answer.append(row);
  });
  const delta=numberOf(pair[1])-numberOf(pair[0]);
  const message=gap==='—'?'A comparison needs two usable figures for this selection. Try another place, field or year.':
   delta===0?'Both groups have the same average tuition.':
   'International tuition averages '+dollars(Math.abs(delta))+(delta>0?' more':' less')+' per year'+(ratio==='—'?'':', or '+ratio+' the domestic average')+'.';
  answer.append(el('strong',message));
  get('intl-history').querySelector('div').replaceChildren(table(place+' · '+fieldName(field)+' · annual CAD',['Academic year',...columns],
   Object.keys(years).sort().reverse().map(y=>[selectLink(yearLabel(y),field,place,y),...values(years[y])])));
  get('find-pair').value='';list();
  history.replaceState(null,'',url(field,place,year));
 }
 get('intl-controls').onchange=()=>{
  level=get('level').value;field=get('field').value;place=get('place').value;year=get('year').value;render();
 };
 get('find-pair').oninput=list;
 render();
 for(const id of ['intl-controls','intl-tools','intl-history'])get(id).hidden=false;
}
if(typeof document!=='undefined')fetch('../../data/edition.json').then(r=>r.json()).then(start).catch(()=>{
 get('intl-error').textContent='Interactive comparisons could not load. Reload to try again. The starting table shows national and regional undergraduate averages.';
});
