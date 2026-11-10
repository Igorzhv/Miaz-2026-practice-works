/* Expanded training modules. All event positions are synthetic. */
const expanded={incidents:[],documents:[],stats:null,kind:'Усі',docSearch:'',modal:null,map:null};
PAGES.splice(3,0,'Вогневий вплив','Документообіг');
const originalPage=page, originalRender=render, originalLoad=load;
const kpi=(label,value)=>`<div class="metric"><small>${esc(label)}</small><strong>${fmt(value)}</strong></div>`;
const bars=(obj)=>chart(Object.entries(obj||{}).sort((a,b)=>b[1]-a[1]),12);
function incidentPanel(){let all=expanded.incidents.filter(x=>(state.region==='Усі'||x.region===state.region)),filtered=all.filter(x=>expanded.kind==='Усі'||x.category===expanded.kind);let kinds=tally(all,'category');return `<div class="notice"><b>НАВЧАЛЬНА СИМУЛЯЦІЯ.</b> Всі події та координати вигадані. Дані DeepState не імпортуються і не представляються як підтверджені.</div><div class="metric-row">${kpi('Подій у вибірці',filtered.length)}${kpi('Артилерійські',kinds['Артилерійський удар']||0)}${kpi('КАБ',kinds['Застосування КАБ']||0)}${kpi('БпЛА',kinds['Удар БпЛА']||0)}</div><div class="toolbar"><label>Тип події <select id="kindFilter">${['Усі',...INCIDENT_TYPES].map(x=>`<option ${expanded.kind===x?'selected':''}>${esc(x)}</option>`).join('')}</select></label><button id="newIncident">+ Навчальна подія</button></div><div class="grid">${panel('Структура умовних подій','Розподіл за категоріями',bars(tally(filtered,'category')))}${panel('Синтетичні події на карті','Позначення відображають вигадані випадки',`<div id="map" class="map large"></div>`)}${panel('Журнал подій','Натисни рядок для редагування',`<div class="tablewrap"><table><thead><tr><th>№</th><th>Категорія</th><th>Регіон</th><th>Статус</th><th>Дата</th></tr></thead><tbody>${filtered.slice(0,200).map(x=>`<tr data-incident="${x.id}"><td>${x.id}</td><td>${esc(x.category)}</td><td>${esc(x.region)}</td><td>${esc(x.status)}</td><td>${date(x.occurred_at)}</td></tr>`).join('')}</tbody></table></div>`,true)}</div>`}
const INCIDENT_TYPES=['Артилерійський удар','Застосування КАБ','Удар БпЛА','Ракетний удар','Інша подія'];
const DOCUMENT_TYPES=['Аналітична довідка','Звіт','Вхідний документ','Вихідний документ','Інформаційне повідомлення'];
function documentsPanel(){let all=expanded.documents.filter(x=>(state.region==='Усі'||x.region===state.region)&&[x.title,x.kind,x.owner].join(' ').toLowerCase().includes(expanded.docSearch.toLowerCase()));let st=tally(all,'status');return `<div class="metric-row">${kpi('Документів',all.length)}${kpi('Сторінок',all.reduce((s,x)=>s+x.pages,0))}${kpi('Обсяг, МБ',Math.round(all.reduce((s,x)=>s+x.size_kb,0)/1024))}${kpi('На опрацюванні',st['На опрацюванні']||0)}</div><div class="toolbar"><input id="docSearch" placeholder="Пошук документа" value="${esc(expanded.docSearch)}"><button id="newDocument">+ Додати документ</button></div><div class="grid">${panel('Типи документів','Поточна вибірка',bars(tally(all,'kind')))}${panel('Статус опрацювання','Поточна вибірка',bars(st))}${panel('Реєстр документації','Натисни для редагування. У базі зберігаються метадані, не файли.',`<div class="tablewrap"><table><thead><tr><th>№</th><th>Назва</th><th>Тип</th><th>Стор.</th><th>КБ</th><th>Статус</th></tr></thead><tbody>${all.slice(0,250).map(x=>`<tr data-document="${x.id}"><td>${x.id}</td><td>${esc(x.title)}</td><td>${esc(x.kind)}</td><td>${x.pages}</td><td>${x.size_kb}</td><td>${esc(x.status)}</td></tr>`).join('')}</tbody></table></div>`,true)}</div>`}
page=function(){if(state.tab==='Вогневий вплив')return incidentPanel();if(state.tab==='Документообіг')return documentsPanel();if(state.tab==='Карта')return `${panel('Геоінформаційна карта','OpenStreetMap · умовні APP-6 символи · синтетичні події',`<div class="notice"><b>ДЕМО:</b> APP-6 символи показують лише вигадані навчальні об’єкти. Шар реальних бойових позицій відсутній. <a href="https://deepstatemap.live/" target="_blank" rel="noopener noreferrer">Переглянути публічну карту DeepState ↗</a></div><div id="map" class="map large"></div>`,true)}`;if(state.tab==='Огляд')return `<div class="metric-row">${kpi('Навчальних матеріалів',state.stats?.total||0)}${kpi('Синтетичних подій',expanded.incidents.length)}${kpi('Документів',expanded.documents.length)}${kpi('Сторінок',expanded.stats?.pages_total||0)}</div>${originalPage()}`;if(state.tab==='Звіти')return `${originalPage()}<div class="grid">${panel('Обсяг документації','За типами',bars(expanded.stats?.document_kinds))}${panel('Умовні події','За типами',bars(expanded.stats?.incident_kinds))}${panel('Експорт метаданих','Завантажити таблиці у CSV',`<div class="toolbar"><button id="exportIncidents">CSV: події</button><button id="exportDocuments">CSV: документи</button></div>`,true)}</div>`;return originalPage()};
render=function(){document.getElementById('extraModal')?.remove();originalRender();if($('kindFilter'))$('kindFilter').onchange=e=>{expanded.kind=e.target.value;render()};if($('docSearch'))$('docSearch').oninput=e=>{expanded.docSearch=e.target.value;render();$('docSearch').focus()};if($('newIncident'))$('newIncident').onclick=()=>openExtra('incident');if($('newDocument'))$('newDocument').onclick=()=>openExtra('document');document.querySelectorAll('[data-incident]').forEach(x=>x.onclick=()=>openExtra('incident',expanded.incidents.find(y=>y.id===+x.dataset.incident)));document.querySelectorAll('[data-document]').forEach(x=>x.onclick=()=>openExtra('document',expanded.documents.find(y=>y.id===+x.dataset.document)));if($('exportIncidents'))$('exportIncidents').onclick=()=>downloadCSV(expanded.incidents,'obrii_incidents.csv');if($('exportDocuments'))$('exportDocuments').onclick=()=>downloadCSV(expanded.documents,'obrii_documents.csv');if(expanded.modal)showExtraEditor()};
load=async function(){await originalLoad();try{let [incidents,documents,stats]=await Promise.all([request('/incidents'),request('/documents'),request('/expanded-stats')]);expanded.incidents=incidents;expanded.documents=documents;expanded.stats=stats;render()}catch(e){console.error('Expanded modules:',e);state.error='Додаткові модулі не завантажено: '+e.message;render()}};
function downloadCSV(rows,name){if(!rows.length)return alert('Немає даних');let keys=Object.keys(rows[0]);let lines=[keys.join(';'),...rows.map(x=>keys.map(k=>'"'+String(x[k]??'').replaceAll('"','""')+'"').join(';'))];let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\uFEFF'+lines.join('\r\n')],{type:'text/csv;charset=utf-8'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)}
function openExtra(type,data){expanded.modal={type,data:data?{...data}:null};render()}
function showExtraEditor(){let {type,data}=expanded.modal;let isI=type==='incident';let d=data|| (isI?{title:'Нова навчальна подія',category:INCIDENT_TYPES[0],region:'Черкаська',severity:'Середня',status:'На перевірці',source:'Навчальний набір',description:'Вигадана подія',latitude:49.44,longitude:32.06,occurred_at:new Date().toISOString()}:{title:'Новий документ',kind:DOCUMENT_TYPES[0],status:'На опрацюванні',region:'Черкаська',pages:1,size_kb:100,owner:'Навчальна група',created_at:new Date().toISOString()});let field=(key,label,opts)=>`<label>${label}${opts?`<select data-extra="${key}">${opts.map(v=>`<option ${d[key]===v?'selected':''}>${esc(v)}</option>`).join('')}</select>`:`<input data-extra="${key}" value="${esc(d[key])}" ${['latitude','longitude','pages','size_kb'].includes(key)?'type="number" step="any"':''}>`}</label>`;let body=isI?[field('title','Назва'),field('category','Тип події',INCIDENT_TYPES),field('region','Регіон',REGION_NAMES),field('severity','Рівень',['Низька','Середня','Висока']),field('status','Статус',['Підтверджено','На перевірці']),field('source','Джерело'),field('latitude','Широта'),field('longitude','Довгота'),field('description','Опис')]:[field('title','Назва'),field('kind','Тип',DOCUMENT_TYPES),field('status','Статус',['Опрацьовано','На опрацюванні','Потребує уточнення']),field('region','Регіон',REGION_NAMES),field('pages','Сторінки'),field('size_kb','Обсяг, КБ'),field('owner','Виконавець')];let wrapper=document.createElement('div');wrapper.id='extraModal';wrapper.className='overlay';wrapper.innerHTML=`<div class="editor"><div class="editorhead"><h2>${data?'Редагувати':'Створити'} ${isI?'навчальну подію':'документ'}</h2><button id="extraClose">✕</button></div><p class="muted">Дані зберігаються в PostgreSQL. Географічні точки є синтетичними.</p><div class="fields">${body.join('')}</div><div class="editoractions">${data?'<button id="extraDelete" class="danger">Видалити</button>':''}<button id="extraSave" class="primary">Зберегти</button></div></div>`;document.body.appendChild(wrapper);$('extraClose').onclick=()=>{expanded.modal=null;wrapper.remove()};$('extraSave').onclick=async()=>{let payload={...d};delete payload.id;document.querySelectorAll('[data-extra]').forEach(x=>payload[x.dataset.extra]=['latitude','longitude','pages','size_kb'].includes(x.dataset.extra)?Number(x.value):x.value);try{await request(`/${isI?'incidents':'documents'}${data?'/'+data.id:''}`,{method:data?'PATCH':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});expanded.modal=null;await load()}catch(e){alert(e.message)}};if($('extraDelete'))$('extraDelete').onclick=async()=>{if(!confirm('Видалити запис?'))return;try{await request(`/${isI?'incidents':'documents'}/${data.id}`,{method:'DELETE'});expanded.modal=null;await load()}catch(e){alert(e.message)}}};
const REGION_NAMES=['Вінницька','Київська','Львівська','Одеська','Полтавська','Черкаська','Житомирська','Хмельницька','Тернопільська','Чернівецька','Івано-Франківська','Рівненська','Волинська','Закарпатська','Кіровоградська','Дніпропетровська','Миколаївська','Сумська','Чернігівська','Харківська'];
// Scale-aware, synthetic-only map. No live positions or front line are inferred.
function militaryIcon(symbol, zoom=9){
  const size=zoom>=10?32:zoom>=8?25:20;
  let svg='';
  if(window.ms){try{svg=new ms.Symbol(symbol,{size,outlineWidth:0}).asSVG()}catch(e){console.warn('APP-6 symbol:',e)}}
  return L.divIcon({className:'app6-marker obrii-app6',html:svg||'<span class="app6-fallback">▣</span>',iconSize:[size*1.6,size*1.6],iconAnchor:[size*.8,size*.8]});
}
function mapCountIcon(count,kind){
  const color=kind==='event'?'#d58c37':'#237a9e';
  return L.divIcon({className:'obrii-cluster',html:`<span style="display:flex;align-items:center;justify-content:center;width:34px;height:34px;border-radius:50%;background:${color};color:white;border:2px solid white;box-shadow:0 2px 7px #0008;font:700 12px Arial,sans-serif">${count}</span>`,iconSize:[34,34],iconAnchor:[17,17]});
}
function drawMap(){
  const node=$('map');if(!node||!window.L)return;
  if(expanded.map){try{expanded.map.remove()}catch(e){} expanded.map=null}
  const map=L.map(node,{preferCanvas:true,zoomControl:true}).setView([49.1,31.2],6);
  expanded.map=map;
  const osm=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:18,attribution:'© OpenStreetMap contributors'}).addTo(map);
  const topo=L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',{maxZoom:17,attribution:'© OpenTopoMap contributors'});
  const symbols=L.layerGroup().addTo(map),incidents=L.layerGroup().addTo(map);
  const eventColors={'Артилерійський удар':'#f1b657','Застосування КАБ':'#c77dff','Удар БпЛА':'#64d2d0','Ракетний удар':'#f06b75','Інша подія':'#a6b0c0'};
  function addAggregated(group,items,kind){
    const zoom=map.getZoom();
    // Group nearby points in screen pixels when zoomed out; show individual symbols only close up.
    const cell=zoom<=6?72:zoom<=8?54:zoom<=10?36:0;
    if(!cell){
      for(const e of items){
        const lat=Number(e.latitude),lng=Number(e.longitude);
        if(!Number.isFinite(lat)||!Number.isFinite(lng))continue;
        let marker;
        if(kind==='unit')marker=L.marker([lat,lng],{icon:militaryIcon(e.symbol,zoom)});
        else {const color=eventColors[e.category]||'#a6b0c0';marker=L.circleMarker([lat,lng],{radius:zoom>=12?6:4,color,fillColor:color,weight:1,fillOpacity:.8})}
        marker.bindPopup(kind==='unit'?`<b>${esc(e.title)}</b><br>Навчальний об'єкт · APP-6<br>${esc(e.region)}<br>${esc(e.status)}`:`<b>${esc(e.category)}</b><br>${esc(e.title)}<br>Синтетична подія`);
        if(kind==='unit')marker.on('click',()=>{state.selected={...e};render()});
        marker.addTo(group);
      }
      return;
    }
    const bins=new Map();
    for(const e of items){
      const lat=Number(e.latitude),lng=Number(e.longitude);
      if(!Number.isFinite(lat)||!Number.isFinite(lng))continue;
      const pt=map.project([lat,lng],zoom),key=`${Math.floor(pt.x/cell)}:${Math.floor(pt.y/cell)}`;
      if(!bins.has(key))bins.set(key,[]);bins.get(key).push(e);
    }
    for(const bin of bins.values()){
      const lat=bin.reduce((a,e)=>a+Number(e.latitude),0)/bin.length;
      const lng=bin.reduce((a,e)=>a+Number(e.longitude),0)/bin.length;
      const marker=L.marker([lat,lng],{icon:mapCountIcon(bin.length,kind==='unit'?'unit':'event')});
      marker.bindPopup(`<b>${bin.length} ${kind==='unit'?'навчальних об’єктів':'синтетичних подій'}</b><br>Наблизьте карту, щоб переглянути окремі позначення.`);
      marker.addTo(group);
    }
  }
  function redraw(){
    symbols.clearLayers();incidents.clearLayers();
    addAggregated(symbols,visible().slice(0,220),'unit');
    addAggregated(incidents,expanded.incidents.filter(e=>(state.region==='Усі'||e.region===state.region)&&(expanded.kind==='Усі'||e.category===expanded.kind)).slice(0,500),'event');
  }
  map.on('zoomend',redraw);redraw();
  L.control.layers({'OpenStreetMap':osm,'OpenTopoMap':topo},{'APP-6 · навчальні символи':symbols,'Умовні події':incidents},{collapsed:false}).addTo(map);
  const legend=L.control({position:'bottomleft'});
  legend.onAdd=()=>{const el=L.DomUtil.create('div','map-legend');el.innerHTML='<b>НАВЧАЛЬНА КАРТА</b><br>Сині кружки — групи умовних об’єктів<br>Помаранчеві — групи синтетичних подій<br>Наблизьте для APP-6 символів<br>Реальні позиції та лінія зіткнення не відображаються';return el};
  legend.addTo(map);
  setTimeout(()=>{if(expanded.map===map)map.invalidateSize()},180);
}
// Fetch new modules on first page load; original bootstrapping remains unchanged.
load();
