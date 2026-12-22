import {numberOf,planRate,show} from './model.mjs?v=3';

export const allFields='Total, field of study';
const table='https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=';
export const displayField=name=>name===allFields?'All fields of study':name;
export const placeOrder=(a,b)=>(b==='Canada')-(a==='Canada')||a.localeCompare(b,'en-CA');

export function studyData(data,level,status,field){
  const graduate=level==='Graduate',international=status==='International';
  const original=!graduate&&!international;
  // Retain the original national and field series for existing links. The
  // paired comparison stores the level table for totals and field tables otherwise.
  const series=original?data.tuition:data.comparison[level];
  const fields=Object.keys(series).sort((a,b)=>(b===allFields)-(a===allFields)||a.localeCompare(b));
  const name=fields.includes(field)?field:allFields;
  const places=original?series[name]:Object.fromEntries(Object.entries(series[name]).map(([place,years])=>
    [place,Object.fromEntries(Object.entries(years).map(([year,pair])=>[year,pair[international?1:0]]))]));
  const product=original?'37100003':name===allFields?'37100045':
    graduate?(international?'37100006':'37100004'):'37100005';
  return {original,fields,field:name,places,source:table+product+'01',audience:status+' '+level.toLowerCase()};
}
export function rankPlaces(places,year){
  return Object.entries(places).map(([name,years])=>({name,cell:years[year]}))
    .sort((a,b)=>(numberOf(a.cell)??Infinity)-(numberOf(b.cell)??Infinity)||a.name.localeCompare(b.name));
}
export function historyCsv({audience,field,source,years,places,left,right,preliminary}){
  const rows=[['Student group','Field','Place','Academic year','Tuition CAD','Published value or status','Preliminary year','Statistics Canada table']];
  for(const year of years) for(const place of new Set([left,right])){
    const value=places[place][year];
    rows.push([audience,displayField(field),place,year,planRate(value),show(value),preliminary.includes(year)?'Yes':'No',source]);
  }
  const quote=v=>'"'+String(v).replace(/^([\s]*[=+@-])/,"'$1").replaceAll('"','""')+'"';
  return rows.map(row=>row.map(quote).join(',')).join('\r\n')+'\r\n';
}

// Each point keeps its year index. Missing or suppressed values break the path.
export function trailPoints(series,years){
  const values=series.map(row=>years.map(y=>numberOf(row[y])));
  const max=Math.max(1,...values.flat().filter(Number.isFinite));
  return {max,lines:values.map(row=>row.map((value,i)=>Number.isFinite(value)?
    {x:100*i/Math.max(1,years.length-1),y:100-100*value/max}:null))};
}
