import React, {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
function App(){
  const [health,setHealth]=useState(null),[stats,setStats]=useState(null),[extra,setExtra]=useState(null),[tab,setTab]=useState('dashboard');
  const refresh=async()=>{
    try {const [h,s,e]=await Promise.all(['/health','/stats','/expanded-stats'].map(p=>fetch(p).then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r.json()})));setHealth(h);setStats(s);setExtra(e)}
    catch(err){setHealth({ok:false,error:err.message})}
  };
  useEffect(()=>{refresh();const id=setInterval(refresh,30000);return()=>clearInterval(id)},[]);
  const fmt=n=>Number(n||0).toLocaleString('uk-UA');
  return <div className="shell">
    <header className="top"><div><span className="diamond">◇</span><b>ОБРІЙ</b><small>Інформаційно-аналітична система · навчальний прототип</small></div><div className="topright"><span className={health?.ok?'online':'offline'}>{health?.ok?'● API працює':'● Перевірка API'}</span><button onClick={refresh}>Оновити</button></div></header>
    <nav><button className={tab==='dashboard'?'selected':''} onClick={()=>setTab('dashboard')}>Аналітична панель React</button><button className={tab==='legacy'?'selected':''} onClick={()=>setTab('legacy')}>Повний дашборд / карта APP-6</button><a href="/docs" target="_blank">FastAPI /docs ↗</a></nav>
    {tab==='dashboard'?<main><p className="notice">ДЕМОНСТРАЦІЯ · лише синтетичні дані. Повний інтерактивний модуль карти, подій, документів і редагування доступний у вкладці «Повний дашборд».</p><section className="cards"><article><small>Матеріалів</small><strong>{fmt(stats?.total)}</strong></article><article><small>Подій</small><strong>{fmt(extra?.incidents_total)}</strong></article><article><small>Документів</small><strong>{fmt(extra?.documents_total)}</strong></article><article><small>Сторінок документації</small><strong>{fmt(extra?.pages_total)}</strong></article></section><div className="columns"><section className="panel"><h2>Категорії навчальних подій</h2>{Object.entries(extra?.incident_kinds||{}).map(([k,v])=><div className="barrow" key={k}><span>{k}</span><div className="track"><i style={{width:`${100*v/Math.max(1,...Object.values(extra.incident_kinds))}%`}}/></div><b>{v}</b></div>)}</section><section className="panel"><h2>Статуси матеріалів</h2>{Object.entries(stats?.statuses||{}).map(([k,v])=><div className="barrow" key={k}><span>{k}</span><div className="track"><i style={{width:`${100*v/Math.max(1,stats.total)}%`}}/></div><b>{v}</b></div>)}</section></div><button className="primary" onClick={()=>setTab('legacy')}>Відкрити карту, документи та редактор →</button></main>:<iframe title="Повний навчальний дашборд ОБРІЙ" src="/legacy" className="dashboard"/>}
  </div>
}
createRoot(document.getElementById('root')).render(<App/>);
