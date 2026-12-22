import {numberOf, show, slug} from './model.mjs';

const allFields = 'Total, field of study';
const label = field => field === allFields ? 'All fields of study' : field;
const fold = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const fieldOrder = (a,b) => Number(b.field===allFields) - Number(a.field===allFields) ||
  a.field.localeCompare(b.field, 'en-CA');
const placeOrder = (a,b) => Number(b.place==='Canada') - Number(a.place==='Canada') ||
  a.place.localeCompare(b.place, 'en-CA');

export function publishedRecords(tuition) {
  const rows = [];
  for (const [field, places] of Object.entries(tuition)) {
    for (const [place, values] of Object.entries(places)) {
      const years = Object.keys(values).filter(y => Number.isFinite(numberOf(values[y]))).sort();
      if (!years.length) continue;
      rows.push({field, place, years, values, words:fold(label(field)+' '+place)});
    }
  }
  return rows;
}

export function findRecords(rows, {query='', place, field, year, sort}) {
  const terms = fold(query).trim().split(/\s+/).filter(Boolean);
  const selected = [];
  for (const row of rows) {
    if ((field && row.field!==field) || (place && row.place!==place)) continue;
    if (!terms.every(term=>row.words.includes(term))) continue;
    const period = year || row.years.at(-1);
    if (!row.years.includes(period)) continue;
    const cell = row.values[period];
    selected.push({...row, period, cell, amount:numberOf(cell)});
  }
  // Ranking by fee requires the same academic year across all rows.
  return selected.sort((a,b)=>{
    if (sort === 'place') return placeOrder(a,b) || fieldOrder(a,b);
    if (year && (sort === 'high' || sort === 'low') && a.amount!==b.amount)
      return sort === 'high' ? b.amount-a.amount : a.amount-b.amount;
    return fieldOrder(a,b) || placeOrder(a,b);
  });
}

const node = (name, text) => {
  const e = document.createElement(name);
  if (text != null) e.textContent = text;
  return e;
};
const get = name => document.getElementById('record-'+name);

function entry({field, place, period, cell, years}, preliminary, byField) {
  const link = node('a');
  link.href = './'+slug(field)+'/'+slug(place)+'/?'+new URLSearchParams({'academic-year':period})+'#tuition-bands';
  const fieldLine = node('span'), amountLine = node('span');
  const flag = Array.isArray(cell) ? cell[1] : '';
  const status = preliminary.includes(period) || flag === 'p' ? ' · preliminary' : flag === 'r' ? ' · revised' : '';
  const amount = flag === 'p' || flag === 'r' ? show(cell[0]) : show(cell);
  const [primary, secondary] = byField ? [place,label(field)] : [label(field),place];
  fieldLine.append(node('strong',primary),node('small',secondary));
  amountLine.append(node('strong',amount),node('small',period+status));
  const history = node('span',years.length+(years.length===1?' year':' years')+' →');
  link.append(fieldLine,amountLine,history);
  return link;
}

function setup({tuition, preliminary}) {
  const all = publishedRecords(tuition);
  const results = get('list'), more = get('more');
  const controls = ['query','place','field','year','sort'];
  const read = () => Object.fromEntries(controls.map(k=>[k,get(k).value]));
  let matches = [], visible = 0, byField = true;
  const batch = Number(get('finder').dataset.batch);
  function append(count) {
    const rows = matches.slice(visible,visible+count);
    results.append(...rows.map(r=>entry(r,preliminary,byField)));
    visible += rows.length;
    more.hidden = visible >= matches.length;
    more.textContent = 'Show '+Math.min(matches.length-visible,batch)+' more · '+(matches.length-visible)+' left';
  }
  function render(count=batch) {
    const sort = get('sort');
    const year = get('year').value;
    for (const key of ['low','high']) {
      sort.querySelector('[value='+key+']').disabled = !year;
      if (!year && sort.value===key) sort.value='field';
    }
    const filters = read();
    matches = findRecords(all,filters);
    // Highlight the distinguishing part of each name in a group of similar rows.
    byField = Boolean(filters.field || (!filters.place && sort.value==='field'));
    get('context').textContent = 'Average annual tuition in CAD for full-time domestic undergraduates. ' +
      (year ? 'Open a row to see all published years.' : 'Years vary by record. Pick one year to sort by tuition.');
    get('share').href = '#find?'+new URLSearchParams(filters);
    get('count').textContent = matches.length===1 ? '1 tuition history' : matches.length+' tuition histories';
    results.replaceChildren();
    visible=0;
    append(count);
    if (!matches.length) {
      results.append(node('p', 'No published averages match these filters. Try another year, field or place.'));
    }
  }
  function restore(params, count) {
    for (const key of controls) {
      const input=get(key);
      const value=params.get(key);
      if (key==='query') input.value=value||'';
      else input.value=[...input.options].some(o=>o.value===value) ? value : input.options[0].value;
    }
    render(count);
  }
  function load() {
    const restoreLink = location.hash.startsWith('#find?');
    restore(new URLSearchParams(restoreLink ? location.hash.slice(6) : ''));
    if (restoreLink) get('finder').scrollIntoView();
  }
  for (const key of controls) {
    get(key).addEventListener(key==='query'?'input':'change',()=>{
      if (location.hash.startsWith('#find?')) history.replaceState(null,'',location.pathname+location.search);
      render();
    });
  }
  more.onclick=()=>{
    const first=visible;
    append(batch);
    results.children[first]?.focus();
  };
  get('clear').onclick=()=>{
    if (location.hash.startsWith('#find?')) history.replaceState(null,'',location.pathname+location.search);
    restore(new URLSearchParams());
    get('query').focus();
  };
  get('query').onkeydown=event=>{
    if (event.key==='Enter') results.querySelector('a')?.focus();
  };
  // Restore the list and scroll position when returning from an individual record.
  results.addEventListener('click',event=>{
    if (event.target.closest('a')) history.replaceState({filters:read(),visible},'');
  });
  window.addEventListener('hashchange',()=>{
    if (location.hash.startsWith('#find?')) load();
  });
  get('finder').hidden=false;
  if (history.state?.filters) restore(new URLSearchParams(history.state.filters),history.state.visible);
  else load();
}

if (typeof document!=='undefined') {
  try {
    const response=await fetch('../data/edition.json');
    if (!response.ok) throw Error();
    setup(await response.json());
  } catch {
    get('finder').hidden=true;
    get('finder').before(node('p','The search could not load. Browse the records by field, place or year below.'));
  }
}
