import {show,dollars,numberOf} from './model.mjs?v=3';
import {trailPoints,rankPlaces,displayField} from './study.mjs';
const $=id=>document.getElementById(id);
const node=(tag,text)=>{
  const item=document.createElement(tag);
  if(text!=null)item.textContent=text;
  return item;
};

export function updatePlaces({places,year,field,left,right,audience},choose) {
  const container=$('place-rows');
  const list=rankPlaces(places,year);
  const max=Math.max(1,...list.map(d=>numberOf(d.cell)||0));
  const rows=list.map(({cell,name})=>{
    const row=node('button');
    row.type='button';
    row.append(node('span',name),node('strong',show(cell)));
    if(numberOf(cell)!=null)row.style.setProperty('--cost',100*numberOf(cell)/max+'%');
    if(name===left||name===right){
      row.disabled=true;
      row.firstChild.append(name===left?' · First':' · Second');
    }else{
      row.onclick=()=>choose(name);
    }
    return row;
  });
  container.replaceChildren(...rows);
  $('all-context').textContent=[displayField(field),audience,year,'annual CAD'].join(' · ')+
    '. Choose a row to compare it with '+left+'. Canada is the national average.';
}

function svgNode(tag,attrs){
  const item=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [k,v] of Object.entries(attrs))item.setAttribute(k,v);
  return item;
}
export function drawHistory({places,left,right,years,year,preliminary}){
  const order=[...years].reverse(),index=order.indexOf(year);
  const names=[...new Set([left,right])];
  const {max,lines}=trailPoints(names.map(name=>places[name]),order);
  $('year-trail').hidden=years.length<2 || !lines.some(line=>line.some(Boolean));
  if($('year-trail').hidden)return;
  const svg=svgNode('svg',{viewBox:'0 0 720 160',preserveAspectRatio:'none','aria-hidden':'true'});
  const cursor=720*index/(years.length-1);
  svg.append(svgNode('line',{x1:cursor,x2:cursor,y1:0,y2:160,class:'cursor'}));
  lines.forEach((line,i)=>{
    const group=svgNode('g',{class:'trace trace-'+i});
    const path=line.map((pt,k)=>pt?(line[k-1]?'L':'M')+(pt.x*7.2)+','+(pt.y*1.6):'').join(' ');
    group.append(svgNode('path',{d:path}));
    line.forEach((point,k)=>{
      if(point)group.append(svgNode('circle',{cx:point.x*7.2,cy:point.y*1.6,r:k===index?6:2.6}));
    });
    svg.append(group);
  });
  const axis=node('div');
  axis.append(node('span',dollars(max)),node('span','$0'));
  const dates=node('div');
  dates.append(node('span',order[0]),node('span',order.at(-1)));
  $('chart').replaceChildren(axis,svg,dates);
  $('trail-key').replaceChildren(...names.map(n=>node('span',n+' · '+show(places[n][year]))));
  const label=year+(preliminary.includes(year)?' · preliminary':'');
  $('trail-label').value=label;
  $('trail-slider').max=years.length-1;
  $('trail-slider').value=index;
  $('trail-slider').setAttribute('aria-valuetext',label);
}
