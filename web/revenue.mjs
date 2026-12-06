const el=id=>document.getElementById(id);
const {data,links}=JSON.parse(el('funds').textContent);
const area=el('area'),year=el('year');
const years=place=>Object.keys(data[place]).sort().reverse();
const latest=years('Canada')[0];
const dollars=n=>(n<0?'−':'')+'$'+Math.abs(n).toLocaleString('en-CA');
const share=n=>(n<0?'−':'')+'$'+Math.abs(n).toFixed(2);
const keys=[...document.querySelectorAll('.streams li')];
for(const place of Object.keys(data))area.add(new Option(place,place));

function choose(place,period,announce=false){
  const wanted=place;
  if(!Object.hasOwn(data,place))place='Canada';
  const available=years(place);
  const requested=period;
  if(!available.includes(period))period=available[0];
  area.value=place;
  year.replaceChildren(...available.map(y=>new Option(y,y)));
  year.value=period;
  const row=data[place][period];
  const label=place+' · '+period;
  const fallback=(wanted&&place!==wanted)||(requested&&period!==requested);
  const note=row.investment<0
    ? 'Investment losses reduced revenue by '+dollars(-row.investment)+'.'
    : 'Tuition and other fees supplied '+share(100*row.fees/row.total)+' of every $100.';
  el('message').textContent=(fallback?'That selection is unavailable. Showing '+label+'. ':'')+note;
  el('mix').textContent=label;
  for(const k of ['total','credit','awards','gifts'])el(k).textContent=dollars(row[k]);
  const values=keys.map(li=>100*row[li.dataset.key]/row.total);
  const low=Math.min(-20,...values),span=Math.max(80,...values)-low;
  keys.forEach((li,i)=>{
    const amount=row[li.dataset.key],v=values[i],bar=li.querySelector('i');
    li.querySelector('b').textContent=share(v);
    li.querySelector('small').textContent=dollars(amount);
    li.style.setProperty('--zero',(-100*low/span)+'%');
    bar.style.left=(100*(Math.min(0,v)-low)/span)+'%';
    bar.style.width=(100*Math.abs(v)/span)+'%';
    bar.classList.toggle('loss',v<0);
  });
  const tuition=el('tuition');
  tuition.hidden=!Object.hasOwn(links,place);
  if(!tuition.hidden){
    tuition.href=links[place];
    tuition.textContent='Compare domestic tuition in '+place;
  }
  el('rankYear').textContent=period+' · Tuition and other fees per $100 of revenue. Canada overall earned '+
    share(data.Canada[period].fees*100/data.Canada[period].total)+' per $100 from fees.';
  const rank=Object.entries(data).filter(([p,series])=>p!=='Canada'&&series[period])
    .map(([p,series])=>[p,100*series[period].fees/series[period].total]).sort((a,b)=>b[1]-a[1]);
  el('places').replaceChildren(...rank.map(([p,v])=>{
    const b=document.createElement('button');
    b.textContent=p+' · '+share(v);
    b.setAttribute('aria-pressed',String(p===place));
    b.onclick=()=>{choose(p,period,true);area.focus();};
    return b;
  }));
  const url=new URL(location.href);
  url.search=new URLSearchParams({area:place,year:period});
  url.hash='choices';
  el('share').href=url;
  if(announce)history.replaceState(null,'',url.pathname+url.search+location.hash);
}
area.onchange=year.onchange=()=>choose(area.value,year.value,true);
el('ontario').onclick=()=>choose('Ontario',years('Ontario')[0],true);
el('loss').onclick=()=>choose('Canada','2008/2009',true);
el('latest').onclick=()=>choose('Canada',latest,true);
const query=new URLSearchParams(location.search);
choose(query.get('area'),query.get('year'));
for(const id of ['choices','ranking','share'])el(id).hidden=false;
