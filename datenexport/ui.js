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
const collator=new Intl.Collator('de',{numeric:true,sensitivity:'base'});
let platforms={},busy=false,anchor=null;
const order={profiles:{key:'name',dir:1},entityTable:{key:'name',dir:1}};
function sortBy(table,key,dir){
 const sort=order[table];
 sort.dir=dir??(key===sort.key?-sort.dir:1);sort.key=key;
 if(table==='profiles')draw();else refresh()
}
for(const button of document.querySelectorAll('th button')){
 button.onclick=()=>sortBy(button.closest('table').id,button.dataset.key);
}
function sorted(table,items){
 const {key,dir}=order[table];
 for(const b of $(table).querySelectorAll('th button')){
  if(b.dataset.key===key)b.parentElement.setAttribute('aria-sort',dir===1?'ascending':'descending');
  else b.parentElement.removeAttribute('aria-sort')
 }
 return items.sort((a,b)=>dir*collator.compare(a[key],b[key])||collator.compare(a.name,b.name))
}
function iconButton(label,path){
 const b=make('button','');b.type='button';b.title=label;b.setAttribute('aria-label',label);
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
 const line=document.createElementNS(svg.namespaceURI,'path');line.setAttribute('d',path);svg.append(line);b.append(svg);return b
}
function closeOptions(focus=false){
 $('options').hidden=true;
 if(anchor){anchor.setAttribute('aria-expanded','false');if(focus)anchor.focus();anchor=null}
}
function openOptions(button,p){
 if(anchor===button)return closeOptions(true);
 closeOptions();anchor=button;button.setAttribute('aria-expanded','true');
 const box=$('options');box.replaceChildren();
 const actions=[
  ['Bearbeiten',()=>editor(p)],
  ['Herunterladen',()=>run(p)],
  ['Entitäten anzeigen',()=>{editor(p);only=true;refresh();$('list').scrollIntoView({block:'center'})}],
  ['Duplizieren',()=>editor({...p,id:null,revision:null,name:(p.name.slice(0,71)+' (Kopie)')})],
  ['Löschen',()=>deleteProfile(p)]
 ];
 for(const [text,fn] of actions){
  const b=make('button',text);b.onclick=()=>{closeOptions(true);fn()};box.append(b)
 }
 const r=button.getBoundingClientRect();box.hidden=false;
 box.style.right=Math.max(8,innerWidth-r.right)+'px';
 box.style.top=Math.max(6,r.bottom+box.offsetHeight+6<innerHeight?r.bottom+3:r.top-box.offsetHeight-3)+'px';
 box.firstChild.focus({preventScroll:true})
}
document.addEventListener('pointerdown',e=>{if(anchor&&!anchor.contains(e.target)&&!$('options').contains(e.target))closeOptions()});
document.addEventListener('focusin',e=>{if(anchor&&!anchor.contains(e.target)&&!$('options').contains(e.target))closeOptions()});
document.addEventListener('keydown',e=>{
 if(!anchor)return;
 if(e.key==='Escape')closeOptions(true);
 if(['ArrowDown','ArrowUp'].includes(e.key)){
  e.preventDefault();const items=[...$('options').children],i=items.indexOf(document.activeElement);
  items[(i+(e.key==='ArrowDown'?1:-1)+items.length)%items.length].focus()
 }
});
window.addEventListener('resize',()=>closeOptions());
window.addEventListener('scroll',()=>closeOptions());
function lock(on){
 busy=on;
 document.querySelectorAll('header button,main button,main input,main select').forEach(b=>b.disabled=on)
}
async function deleteProfile(p){
 if(!confirm('Profil „'+p.name+'“ löschen?'))return;
 lock(true);
 try{
  profiles=await (await request('save',{delete:true,id:p.id,revision:p.revision})).json();
  status('Profil gelöscht.');draw()
 }catch(e){status(e.message)}finally{lock(false)}
}
function cards(){
 $('edit').hidden=true;$('new').hidden=false;$('cards').hidden=false;draw()
}
function draw(){
 closeOptions();
 const q=$('query').value.toLowerCase().trim(),box=$('rows');
 $('sortMobile').value=order.profiles.key;$('direction').textContent=order.profiles.dir===1?'↑':'↓';
 const data=profiles.map(p=>{
  const period=p.period==='fixed'?[p.start,p.end].map(d=>d.replace('T',' ')).join(' – '):p.period==='days'?(p.days===1?'Letzter Tag · 24 Stunden':'Letzte '+p.days+' Tage'):periods[p.period];
  return {p,period,name:p.name,count:p.ids.length,format:p.format.toUpperCase()}
 }).filter(x=>[x.name,x.period,x.format,...x.p.ids].join(' ').toLowerCase().includes(q));
 $('profilesCount').textContent='('+data.length+')';
 $('empty').hidden=!!data.length;
 $('empty').textContent=profiles.length?'Keine passenden Profile.':'Lege mit „+ Neues Profil“ dein erstes Exportprofil an.';
 $('profiles').hidden=!profiles.length;
 box.replaceChildren();
 for(const {p,name,count,format,period} of sorted('profiles',data)){
  const row=box.insertRow(),title=row.insertCell(),edit=make('button',name,'editName');
  edit.setAttribute('aria-label',name+' bearbeiten');
  title.append(edit,make('small',period+' · '+format+' · '+count+(count===1?' Entität':' Entitäten'),'mobile'));
  row.insertCell().textContent=period;row.insertCell().textContent=count;
  row.insertCell().append(make('span',format,'format'));
  const actions=make('div','','actions');
  const dl=iconButton(name+' herunterladen','M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5');
  const menu=iconButton('Optionen für '+name,'M12 5h.01M12 12h.01M12 19h.01');
  menu.querySelector('path').setAttribute('stroke-width','3.6');
  menu.setAttribute('aria-expanded','false');menu.setAttribute('aria-controls','options');
  dl.onclick=()=>run(p);menu.onclick=()=>openOptions(menu,p);
  actions.append(dl,menu);row.insertCell().append(actions);
  row.onclick=e=>{if(!busy&&!actions.contains(e.target))editor(p)}
 }
}
$('query').oninput=draw;
$('sortMobile').onchange=()=>sortBy('profiles',$('sortMobile').value,1);
$('direction').onclick=()=>sortBy('profiles',order.profiles.key);
let homeZone;
function fallbackName(p,started){
 const clock=new Intl.DateTimeFormat('sv-SE',{timeZone:homeZone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
 const t=Object.fromEntries(clock.formatToParts(started).map(x=>[x.type,x.value]));
 const name=p.name.replace(/[<>:"\/\\|?*\x00-\x1f\x7f]/g,'_').replace(/^[ .]+|[ .]+$/g,'')||'Export';
 return name+'_'+t.year+t.month+t.day+'.'+t.hour+t.minute+t.second+'.'+p.format;
}
async function run(p){
 const started=new Date();
 lock(true);
 status('Export läuft · '+p.name);window.scrollTo(0,0);
 try{
  const r=await request('export',{id:p.id,revision:p.revision});
  if(!r.headers.get('Content-Type')?.startsWith({csv:'text/csv',json:'application/json',xlsx:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}[p.format]))throw Error('Sitzung abgelaufen. Bitte App neu laden.');
  const missing=Number(r.headers.get('X-Missing'));
  status(p.name+' · '+(r.headers.has('X-Count')?r.headers.get('X-Count')+' Einträge.':'Export erstellt.')+(missing?' Ohne Einträge: '+missing+' von '+p.ids.length+'. ':' '));
  if(Number(r.headers.get('X-Invalid')))$('status').append('Ungültige Zeilen übersprungen: '+r.headers.get('X-Invalid')+'. ');
  const a=make('a','Datei erneut laden');url=URL.createObjectURL(await r.blob());a.href=url;a.download=decodeURIComponent(r.headers.get('X-File')||'')||fallbackName(p,started);$('status').append(a);a.click()
 }catch(e){status(e.message)}finally{lock(false)}
}
function editor(p={}){
 status('');current=p;selected=new Set(p.ids||[]);only=false;limit=80;
 $('new').hidden=$('cards').hidden=true;$('edit').hidden=false;
 $('title').textContent=p.id?'Profil bearbeiten':'Neues Profil';
 $('name').value=p.name||'';$('period').value=p.period||'previous';$('format').value=p.format||'xlsx';
 $('days').value=p.days||30;$('start').value=p.start||'';$('end').value=p.end||'';$('search').value='';
 fileId=p.source==='file'?p.ids[0]:null;

 $('mTest').checked=p.tests!==false;
 showSources();
 $('remove').hidden=!p.id;$('period').onchange();setupFilter();refresh();window.scrollTo(0,0)
}
function integrationName(key){
 if(!key)return 'Ohne Zuordnung';
 return ({hassio:'Home Assistant Supervisor',mqtt:'MQTT',zha:'ZHA',hue:'Philips Hue',esphome:'ESPHome',homeassistant:'Home Assistant',ios:'iOS'})[key]||key.replaceAll('_',' ').replace(/\b[a-z]/g,c=>c.toUpperCase())
}
function setupFilter(){
 const filter=$('integration');filter.replaceChildren(new Option('Alle Integrationen',''));
 const keys=new Set([...Object.keys(entities),...selected].map(id=>platforms[id]||'-'));
 for(const key of [...keys].sort((a,b)=>collator.compare(integrationName(a),integrationName(b)))){
  filter.add(new Option(key==='-'?'Ohne Zuordnung':integrationName(key),key))
 }
}
function refresh(){limit=80;list();$('list').scrollTop=0}
function list(){
 const q=$('search').value.toLowerCase().trim(),box=$('entities'),filter=$('integration').value;
 const items=[];
 for(const id of new Set([...selected,...Object.keys(entities)])){
  const key=platforms[id],checked=selected.has(id),name=entities[id]||id;
  if((only&&!checked)||(filter&&filter!==(key||'-')))continue;
  const integration=integrationName(key);
  if(![name,id,integration,key].join(' ').toLowerCase().includes(q))continue;
  items.push({id,name,checked,integration})
 }
 box.replaceChildren();
 $('filter').textContent=only?'Alle anzeigen':'Nur Auswahl';$('filter').setAttribute('aria-pressed',String(only));
 $('count').textContent=selected.size+' ausgewählt';$('matches').textContent=items.length+' Treffer';
 for(const item of sorted('entityTable',items).slice(0,limit)){
  const {id,name,checked,integration}=item,row=box.insertRow(),c=make('input','');
  c.type='checkbox';c.checked=checked;c.setAttribute('aria-label',name+' · '+id);
  c.onchange=()=>{
   if(c.checked&&isFile(id)){c.checked=false;chooseSource(id);return}
   if(c.checked&&fileId){
    if(!confirm('Zum Entitätsverlauf wechseln und die Dateiauswahl ersetzen?')){c.checked=false;return}
    selected.clear();fileId=null;selected.add(id);showSources();list();return
   }
   if(c.checked)selected.add(id);else{selected.delete(id);if(fileId===id)fileId=null}
   showSources();
   $('count').textContent=selected.size+' ausgewählt';
   if(only||order.entityTable.key==='checked')list()
  };
  row.insertCell().append(c);
  const title=row.insertCell();title.append(document.createTextNode(name),make('small',id));
  if(!(id in entities))title.append(make('div','Aktuell nicht verfügbar'));
  row.insertCell().textContent=id;row.insertCell().textContent=integration;
  row.onclick=e=>{if(e.target!==c)c.click()}
 }
 $('noEntities').hidden=!!items.length;$('more').hidden=items.length<=limit
}
$('search').onkeydown=e=>{if(e.key==='Enter')e.preventDefault()};$('search').oninput=refresh;$('integration').onchange=refresh;
$('filter').onclick=()=>{only=!only;$('search').value='';$('integration').value='';refresh()};
$('days').oninput=()=>{
 const n=$('days').valueAsNumber;
 $('hint').textContent=Number.isInteger(n)&&n>0?'Beim Download jeweils die letzten '+(24*n)+' Stunden bis jetzt.':'Ganze Tageszahl ab 1 eingeben.';
};
$('period').onchange=()=>{
 const days=$('period').value==='days';
 $('daysbox').hidden=$('days').disabled=!days;$('days').required=days;$('days').oninput();
 $('allhint').hidden=!!fileId||$('period').value!=='all';
 const fixed=$('period').value==='fixed';
 $('dates').hidden=!fixed;$('start').required=$('end').required=fixed;
 $('start').disabled=$('end').disabled=!fixed
};
$('more').onclick=()=>{limit+=80;list()};
$('new').onclick=()=>editor();
$('cancel').onclick=()=>{status('');cards()};
async function save(remove){
 if(remove&&!confirm('Profil „'+current.name+'“ löschen?'))return;
 const data={...payload(),delete:remove};
 const buttons=document.querySelectorAll('form button');buttons.forEach(b=>b.disabled=true);
 try{
  profiles=await (await request('save',data)).json();$('query').value='';status(remove?'Profil gelöscht.':'Profil gespeichert.');cards()
 }catch(e){status(e.message)}finally{buttons.forEach(b=>b.disabled=false);window.scrollTo(0,0)}
}
$('remove').onclick=()=>save(true);
$('edit').onsubmit=e=>{e.preventDefault();save(false)};
request('init').then(r=>r.json()).then(data=>{
 profiles=data.profiles;entities=data.entities;platforms=data.platforms||{};
 $('registryHint').hidden=!!data.platforms;$('integration').disabled=!data.platforms;
 homeZone=data.zone;
 $('zone').textContent='Zeitzone · '+data.zone;
 $('new').disabled=false;status('');cards()
}).catch(e=>status(e.message));

let fileId=null, pendingId=null, previewVersion=0;
function isFile(id){
 return platforms[id]==='file'||(!platforms[id]&&/^(notify|sensor)\.file(_\d+)?$/.test(id))
}
function resetPreview(){
 previewVersion++;$('mRows').replaceChildren();$('mScroll').hidden=true;$('mStatus').textContent='';
}
function showSources(){
 resetPreview();
 $('meter').hidden=!fileId;

 $('allhint').hidden=!!fileId||$('period').value!=='all';
 const box=$('sources');box.replaceChildren();
 for(const id of selected){
  if(id!==fileId&&!isFile(id))continue;
  const line=make('div','','line'),change=make('button','Quelle ändern');
  change.type='button';change.onclick=()=>chooseSource(id);
  line.append(make('strong',id+' · '+(id===fileId?'Dateiinhalt':'Entitätsverlauf')),change);
  box.append(line)
 }
}
function chooseSource(id){
 pendingId=id;
 $('sourceId').textContent=id;
 $('replaceHint').hidden=![...selected].some(key=>key!==id);
 $('sourceChoice').showModal()
}
function applySource(file){
 const id=pendingId;
 if(!id)return;
 if(!file&&fileId&&fileId!==id&&!confirm('Bisherige Dateiauswahl ersetzen?'))return;
 if(file){
  if(fileId!==id){$('mTest').checked=true}
  selected.clear();fileId=id;

 }else if(fileId){
  selected.delete(fileId);fileId=null
 }
 selected.add(id);
 $('sourceChoice').close();
 $('period').onchange();showSources();list();
 if(fileId)$('mPreview').focus()
}
$('pickFile').onclick=()=>applySource(true);
$('pickHistory').onclick=()=>applySource(false);
$('pickCancel').onclick=()=>$('sourceChoice').close();
$('sourceChoice').onclose=()=>{pendingId=null};

function payload(){
 const d={days:$('days').valueAsNumber,id:current.id,revision:current.revision,ids:[...selected],source:fileId?'file':'history'};
 if(fileId){d.tests=$('mTest').checked}
 for(const k of ['name','period','format','start','end'])d[k]=$(k).value;
 return d
}
for(const id of ['mTest','period','days','start','end'])$(id).addEventListener('input',resetPreview);
$('mPreview').onclick=async()=>{
 resetPreview();
 const version=previewVersion;
 $('mStatus').textContent='Datei wird gelesen …';
 try{
  const data=await (await request('meter',payload())).json();
  if(version!==previewVersion)return;
  for(const row of data.rows){
   const tr=$('mRows').insertRow();
   for(const value of row)tr.insertCell().textContent=value
  }
  $('mScroll').hidden=!data.count;$('mScroll').scrollTop=0;
  $('mStatus').textContent=data.count+' Einträge · Vorschau der letzten '+data.rows.length+' Zeilen · Ungültige Zeilen in der Datei: '+data.invalid
 }catch(err){if(version===previewVersion)$('mStatus').textContent=err.message}
};
