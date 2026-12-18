const $=id=>document.getElementById(id);
const periods={previous:'Vormonat',month:'Laufender Monat',yesterday:'Gestern',today:'Heute','24h':'Letzte 24 Stunden','7d':'Letzte 7 Tage',days:'Letzte X Tage',all:'Alle verfügbaren Daten',fixed:'Fester Zeitraum'};
for(const [v,label] of Object.entries(periods)) $('period').add(new Option(label,v));
let profiles=[],entities={},current,selected,only,limit,url;
function make(tag,text,cls=''){
 const e=document.createElement(tag);e.className=cls;e.textContent=text;return e
}
function status(s){
 if(url){URL.revokeObjectURL(url);url=null}
 $('status').textContent=s;
}
async function request(path,data){
 const r=await fetch(path,data?{method:'POST',headers:{'X-Export':'1','Content-Type':'application/json'},body:JSON.stringify(data)}:{});
 if(!r.ok)throw Error((await r.json().catch(()=>({}))).error||'Anfrage fehlgeschlagen. Bitte App neu laden.');
 return r;
}
function cards(){
 $('edit').hidden=true;$('new').hidden=false;
 const box=$('cards');box.hidden=false;box.replaceChildren();
 if(!profiles.length){
  const empty=make('div','Erstelle dein erstes Profil. Danach genügt ein Klick auf „Herunterladen“.');empty.id='empty';box.append(empty)
 }
 for(const p of profiles){
  const row=make('article',''),info=make('div',''),buttons=make('div','','line');
  const range=p.period==='fixed'?[p.start,p.end].map(d=>d.replace('T',' ')).join(' – '):p.period==='days'?(p.days===1?'Letzter Tag · 24 Stunden':'Letzte '+p.days+' Tage'):periods[p.period];
  info.append(make('h2',p.name),make('p',range+' · '+p.format.toUpperCase()));
  const details=make('details','');
  details.append(make('summary',p.ids.length+(p.ids.length===1?' Entität':' Entitäten')));
  for(const id of p.ids)details.append(make('div',id+(id in entities?'':' · aktuell nicht verfügbar')));
  info.append(details);
  const edit=make('button','Bearbeiten'),download=make('button','Herunterladen','primary');
  edit.onclick=()=>editor(p);download.onclick=()=>run(p);
  buttons.append(edit,download);row.append(info,buttons);box.append(row)
 }
}
async function run(p){
 const controls=document.querySelectorAll('header button,article button');
 controls.forEach(b=>b.disabled=true);
 status('Export läuft · '+p.name);window.scrollTo(0,0);
 try{
  const r=await request('export',{id:p.id,revision:p.revision});
  if(!r.headers.get('Content-Type')?.startsWith(p.format==='csv'?'text/csv':'application/json'))throw Error('Sitzung abgelaufen. Bitte App neu laden.');
  const missing=Number(r.headers.get('X-Missing'));
  status(p.name+' · '+(r.headers.has('X-Count')?r.headers.get('X-Count')+' Einträge.':'Export erstellt.')+(missing?' Ohne Einträge: '+missing+' von '+p.ids.length+'. ':' '));
  const a=make('a','Datei erneut laden');url=URL.createObjectURL(await r.blob());a.href=url;a.download=r.headers.get('X-File')||'Datenexport.'+p.format;$('status').append(a);a.click()
 }catch(e){status(e.message)}finally{controls.forEach(b=>b.disabled=false)}
}
function editor(p={}){
 status('');current=p;selected=new Set(p.ids||[]);only=false;limit=80;
 $('new').hidden=$('cards').hidden=true;$('edit').hidden=false;
 $('title').textContent=p.id?'Profil bearbeiten':'Neues Profil';
 $('name').value=p.name||'';$('period').value=p.period||'previous';$('format').value=p.format||'csv';
 $('days').value=p.days||30;$('start').value=p.start||'';$('end').value=p.end||'';$('search').value='';
 $('remove').hidden=!p.id;$('period').onchange();list();window.scrollTo(0,0)
}
function list(){
 const q=$('search').value.toLowerCase().trim(),box=$('list');box.replaceChildren();
 const ids=[...new Set([...selected,...Object.keys(entities)])].filter(id=>(!only||selected.has(id))&&(id+' '+(entities[id]||'')).toLowerCase().includes(q));
 $('filter').textContent=only?'Alle anzeigen':'Nur Auswahl';$('count').textContent=selected.size+' ausgewählt';
 for(const id of ids.slice(0,limit)){
  const label=make('label',''),c=make('input',''),name=make('span',entities[id]||id);
  c.type='checkbox';c.checked=selected.has(id);
  c.onchange=()=>{if(c.checked)selected.add(id);else selected.delete(id);$('count').textContent=selected.size+' ausgewählt';if(only)list()};
  name.append(make('small',id in entities?id:'Aktuell nicht verfügbar'));label.append(c,name);box.append(label)
 }
 if(!ids.length)box.textContent='Keine Treffer';
 $('more').hidden=ids.length<=limit
}
$('days').oninput=()=>{
 const n=$('days').valueAsNumber;
 $('hint').textContent=Number.isInteger(n)&&n>0?'Beim Download jeweils die letzten '+(24*n)+' Stunden bis jetzt.':'Ganze Tageszahl ab 1 eingeben.';
};
$('period').onchange=()=>{
 const days=$('period').value==='days';
 $('daysbox').hidden=$('days').disabled=!days;$('days').required=days;$('days').oninput();
 $('allhint').hidden=$('period').value!=='all';
 const fixed=$('period').value==='fixed';
 $('dates').hidden=!fixed;$('start').required=$('end').required=fixed;
 $('start').disabled=$('end').disabled=!fixed
};
$('search').oninput=()=>{limit=80;list();$('list').scrollTop=0};
$('filter').onclick=()=>{only=!only;$('search').value='';list()};
$('more').onclick=()=>{limit+=80;list()};
$('new').onclick=()=>editor();
$('cancel').onclick=()=>{status('');cards()};
async function save(remove){
 if(remove&&!confirm('Profil „'+current.name+'“ löschen?'))return;
 const data={days:$('days').valueAsNumber,id:current.id,revision:current.revision,delete:remove,ids:[...selected]};
 for(const k of ['name','period','format','start','end'])data[k]=$(k).value;
 const buttons=document.querySelectorAll('form button');buttons.forEach(b=>b.disabled=true);
 try{
  profiles=await (await request('save',data)).json();status(remove?'Profil gelöscht.':'Profil gespeichert.');cards()
 }catch(e){status(e.message)}finally{buttons.forEach(b=>b.disabled=false);window.scrollTo(0,0)}
}
$('remove').onclick=()=>save(true);
$('edit').onsubmit=e=>{e.preventDefault();save(false)};
request('init').then(r=>r.json()).then(data=>{
 profiles=data.profiles;entities=data.entities;$('zone').textContent='Zeitzone · '+data.zone;
 $('new').disabled=false;status('');cards()
}).catch(e=>status(e.message));
