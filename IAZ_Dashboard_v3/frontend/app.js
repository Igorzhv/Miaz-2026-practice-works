const $ = id => document.getElementById(id);
let records = [], options = [], editing = null, requestId = 0;
const filters = () => new URLSearchParams({start:$('start').value, end:$('end').value, channel:$('channel').value});
async function api(path, settings={}) {
  const r = await fetch(path, settings);
  if (!r.ok) {
    const j = await r.json().catch(()=>({}));
    throw new Error(typeof j.detail === 'string' ? j.detail : `Помилка запиту (${r.status})`);
  }
  return r.json();
}
function row(tbody, values) {
  const tr = tbody.insertRow();
  for (const value of values) tr.insertCell().textContent = value;
  return tr;
}
function empty(tbody, n) {
  const td = tbody.insertRow().insertCell(); td.colSpan=n; td.textContent='Немає повідомлень';
}
function showTab(name) {
  document.querySelectorAll('.page').forEach(p=>p.hidden=p.id!==name);
  document.querySelectorAll('.tab').forEach(b=>{b.classList.toggle('active',b.dataset.tab===name); b.setAttribute('aria-pressed',String(b.dataset.tab===name));});
  $('filters').hidden = !['overview','messages'].includes(name);
  const headings={overview:['Облік вхідних повідомлень','Зведені показники надходження та своєчасності повідомлень'],messages:['Журнал повідомлень','Пошук, редагування та експорт навчальних записів'],channels:['Канали надходження','Довідник каналів і загальні показники'],about:['Про застосунок','Архітектура та призначення навчальної системи']};
  $('page-title').textContent=headings[name][0]; $('page-subtitle').textContent=headings[name][1];
}
function render(data) {
  for (const [id, val] of Object.entries({total:data.total,delayed:data.delayed,'channel-count':data.channel_count,sum:data.total,'sum-delayed':data.delayed})) $(id).textContent=val;
  $('avg-delay').textContent=data.avg_delay.toLocaleString('uk-UA');
  const late=data.total?100*data.delayed/data.total:0;
  const ontime=data.total?100-late:0;
  $('late-share').textContent=late.toFixed(1).replace('.',',')+'% від загальної кількості';
  $('ontime-label').textContent='До 30 хв: '+(data.total-data.delayed)+' ('+ontime.toFixed(1).replace('.',',')+'%)';
  $('late-label').textContent='Понад 30 хв: '+data.delayed+' ('+late.toFixed(1).replace('.',',')+'%)';
  $('ontime-bar').style.width=ontime+'%'; $('late-bar').style.width=late+'%';
  const selected=$('channel').value;
  options=data.channels;
  $('channel').replaceChildren(new Option('Усі канали','0'),...options.map(c=>new Option(c.name,c.id)));
  $('channel').value=selected;
  if ($('channel').selectedIndex<0) $('channel').value='0';
  $('channel-rows').replaceChildren();
  for (const c of data.by_channel) {
    const tr=row($('channel-rows'),['',c.total,c.delayed]);
    tr.cells[0].append(action(c.name,()=>{ $('channel').value=String(c.id); $('only-delayed').checked=false; $('search').value=''; showTab('messages'); loadAll(); },'channel-link'));
  }
  if (!data.by_channel.length) empty($('channel-rows'),3);
  $('chart').replaceChildren();
  const max=Math.max(1,...data.days.map(d=>d.total));
  for (const d of data.days) {
    const item=document.createElement('div'); item.className='bar-item';
    const area=document.createElement('div'); area.className='bar-area';
    const count=document.createElement('span'); count.className='bar-label'; count.textContent=d.total;
    const bar=document.createElement('div'); bar.className='bar'; bar.style.height=`${d.total/max*150}px`;
    const label=document.createElement('span'); label.className='day-label'; label.textContent=d.day.slice(8)+'.'+d.day.slice(5,7);
    area.append(count,bar); item.append(area,label); $('chart').append(item);
  }
}
function action(label, fn, className='secondary') {
  const button=document.createElement('button'); button.type='button'; button.textContent=label; button.className=className; button.addEventListener('click',fn); return button;
}
function visibleRecords() {
  const term=$('search').value.trim().toLocaleLowerCase('uk-UA');
  return records.filter(m=>(!$('only-delayed').checked || m.delay_min>30) && m.subject.toLocaleLowerCase('uk-UA').includes(term));
}
function renderMessages() {
  const target=$('message-rows'); target.replaceChildren();
  const list=visibleRecords();
  $('row-count').textContent=`Показано записів: ${list.length}`;
  for (const m of list) {
    const tr=row(target,[m.id,m.subject,m.channel_name,m.arrived_at.replace('T',' ').slice(0,16),m.delay_min]);
    if (m.delay_min>30) tr.cells[4].className='late';
    const td=tr.insertCell(); td.className='actions';
    td.append(action('Змінити',()=>openEditor(m)),action('Видалити',()=>removeMessage(m),'danger'));
  }
  if (!list.length) empty(target,6);
}
async function loadAll(note='') {
  const current=++requestId;
  $('status').textContent='Завантаження даних…';
  try {
    const query=filters();
    const [dashboard,msg,channels,status]=await Promise.all([api('/api/dashboard?'+query),api('/api/messages?'+query),api('/api/channels'),api('/api/status')]);
    if(current!==requestId) return;
    render(dashboard); records=msg; renderMessages();
    $('directory-rows').replaceChildren();
    for (const c of channels) row($('directory-rows'),[c.id,c.name,c.total,c.delayed]);
    $('db-status').textContent=status.mode==='postgres'?'PostgreSQL · підключено':'SQLite · резервний режим';
    $('db-status').className='db-status '+(status.mode==='postgres'?'connected':'fallback');
    $('status').textContent=note||'Дані оновлено';
    $('add').disabled=false; $('export').disabled=false; $('last-update').textContent='Оновлено: '+new Date().toLocaleTimeString('uk-UA');
  } catch(e) {
    if(current!==requestId) return;
    $('status').textContent='Помилка: '+e.message;
    $('db-status').textContent='Перевірте підключення / фільтри'; $('db-status').className='db-status fallback';
    for(const id of ['total','delayed','channel-count','sum','sum-delayed','avg-delay']) $(id).textContent='—';
    for(const id of ['chart','channel-rows','directory-rows','message-rows']) $(id).replaceChildren();
    records=[]; $('row-count').textContent=''; $('add').disabled=true; $('export').disabled=true; $('last-update').textContent=''; $('ontime-bar').style.width='0%'; $('late-bar').style.width='0%'; $('ontime-label').textContent='До 30 хв: —'; $('late-label').textContent='Понад 30 хв: —'; $('late-share').textContent='Частка від загальної кількості';
  }
}
function openEditor(m=null) {
  editing=m?.id??null;
  $('editor-title').textContent=m?'Редагування повідомлення':'Нове повідомлення';
  $('subject').value=m?.subject??''; $('delay').value=m?.delay_min??0;
  $('arrived').value=m?.arrived_at.slice(0,16)??($('start').value+'T09:00');
  $('edit-channel').replaceChildren(...options.map(c=>new Option(c.name,c.id)));
  $('edit-channel').value=String(m?.channel_id??(Number($('channel').value)||options[0]?.id));
  $('editor-error').textContent=''; $('editor').showModal();
}
$('message-form').addEventListener('submit',async e=>{
  e.preventDefault(); $('save').disabled=true; $('editor-error').textContent='';
  const data={subject:$('subject').value,channel_id:Number($('edit-channel').value),arrived_at:$('arrived').value,delay_min:Number($('delay').value)};
  try {
    await api('/api/messages'+(editing===null?'':'/'+editing),{method:editing===null?'POST':'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
    $('editor').close(); await loadAll('Повідомлення збережено. Показники перераховано за поточними фільтрами.');
  } catch(e) { $('editor-error').textContent=e.message; }
  finally { $('save').disabled=false; }
});
async function removeMessage(m) {
  if(!confirm(`Видалити навчальне повідомлення №${m.id}?`)) return;
  try { await api('/api/messages/'+m.id,{method:'DELETE'}); await loadAll('Повідомлення видалено. Показники перераховано.'); }
  catch(e) { $('status').textContent=e.message; }
}
document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>showTab(b.dataset.tab)));
$('filters').addEventListener('submit',e=>{e.preventDefault();loadAll();});
$('channel').addEventListener('change',()=>loadAll());
$('reset').addEventListener('click',()=>{$('start').value='2026-11-01';$('end').value='2026-11-07';$('channel').value='0';$('only-delayed').checked=false;$('search').value='';loadAll();});
$('only-delayed').addEventListener('change',renderMessages);
$('search').addEventListener('input',renderMessages);
$('view-late').addEventListener('click',()=>{ $('only-delayed').checked=true; $('search').value=''; showTab('messages'); renderMessages(); });
$('export').addEventListener('click',()=>{
  // Експорт лише показаних записів. Захист текстових полів від формул Excel.
  const quote=value=>{let text=String(value); if(/^[=+@\-\t\r]/.test(text)) text="'"+text; return '"'+text.replaceAll('"','""')+'"';};
  const lines=[['ID','Тема','Канал','Дата і час','Затримка, хв'],...visibleRecords().map(m=>[m.id,m.subject,m.channel_name,m.arrived_at,m.delay_min])];
  const blob=new Blob(['\ufeff'+lines.map(line=>line.map(quote).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'});
  const url=URL.createObjectURL(blob); const a=document.createElement('a'); a.href=url; a.download='messages.csv'; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
});
$('add').addEventListener('click',()=>openEditor());
$('cancel').addEventListener('click',()=>$('editor').close());
$('add').disabled=true; $('export').disabled=true; showTab('overview'); loadAll();
