'use strict';
const $ = id => document.getElementById(id);
const csrf = document.querySelector('main').dataset.csrf;
let lastServerActivity = Date.now();
const values = form => Object.fromEntries(new FormData(form));
if($('today-label')) $('today-label').textContent=new Intl.DateTimeFormat('en-IN',{dateStyle:'medium',timeZone:'Asia/Kolkata'}).format(new Date());
const ist = new Intl.DateTimeFormat('en-IN',{timeZone:'Asia/Kolkata',dateStyle:'medium',timeStyle:'short'});
const dayISO = () => {const p=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()); const get=k=>p.find(x=>x.type===k).value;return `${get('year')}-${get('month')}-${get('day')}`;};
function error(e){$('message').textContent=e.message;}
function clearMessage(){$('message').textContent='';}
async function api(path,body){
  const options=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(body)};
  const res=await fetch(path,options); const data=await res.json();
  if(!res.ok){if(res.status===401&&!$('login')) location.reload();throw Error(data.error||'Request failed');}
  lastServerActivity=Date.now();return data;
}
async function busy(button,task){button.disabled=true;clearMessage();try{await task();}catch(e){error(e);}finally{button.disabled=false;}}
function cell(row,value){const td=row.insertCell();td.textContent=value??'—';return td;}
function badge(row,value){const td=cell(row,'');const s=document.createElement('span');s.className='status '+String(value).toLowerCase().replaceAll(' ','-');s.textContent=String(value).replaceAll('_',' ');td.append(s);}
function duration(sec){if(sec==null)return '—';return `${Math.floor(sec/3600)}h ${Math.floor(sec%3600/60)}m ${sec%60}s`;}
if($('login')){
  $('show-password').onchange=e=>{$('password').type=e.target.checked?'text':'password';};
  $('login').onsubmit=e=>{e.preventDefault();busy(e.submitter,async()=>{await api('/api/login',values(e.target));location.reload();});};
}
function renderMetrics(d){
  $('metrics').replaceChildren();
  for(const [symbol,label,value,hint] of [['◷','Weekly session hours',`${d.weekly_hours} h`,'Current week'],['◉','Online users',d.online_users,'Active sessions'],['◫','Late arrivals',d.late_today,'Today · unique users'],['✓','My punctuality',d.punctuality,'First successful login']]){
    const box=document.createElement('div');box.className='metric';
    const icon=document.createElement('span');icon.className='metric-icon';icon.textContent=symbol;icon.setAttribute('aria-hidden','true');
    const title=document.createElement('span');title.textContent=label;
    const number=document.createElement('strong');number.textContent=value; if(label==='My punctuality')number.className='punctuality-value';
    const detail=document.createElement('small');detail.textContent=hint;box.append(icon,title,number,detail);$('metrics').append(box);
  }
}
function renderChart(days){
  const ns='http://www.w3.org/2000/svg'; const svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 800 220');svg.setAttribute('role','img');svg.setAttribute('aria-label','Daily successful and failed login counts');
  const max=Math.max(4,...days.flatMap(d=>[d.successful,d.failed]));const ceiling=Math.ceil(max/4)*4;
  function el(tag,attrs,text){const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(text!==undefined)n.textContent=text;svg.append(n);return n;}
  for(let i=0;i<=4;i++){const y=172-i*36;el('line',{x1:36,x2:790,y1:y,y2:y,stroke:'#e2e8f0'});el('text',{x:27,y:y+4,'text-anchor':'end',fill:'#64748b','font-size':11},i*ceiling/4);}
  days.forEach((d,i)=>{const x=47+i*53;[['successful','#4f46e5',0],['failed','#f59e0b',16]].forEach(([key,color,off])=>{const h=d[key]/ceiling*144;const bar=el('rect',{x:x+off,y:172-h,width:13,height:h,rx:3,fill:color});const title=document.createElementNS(ns,'title');title.textContent=`${d.date}: ${d[key]} ${key}`;bar.append(title);});el('text',{x:x+14,y:192,'text-anchor':'middle',fill:'#64748b','font-size':10},d.date.slice(5));});
  $('chart').replaceChildren(svg);
}
async function loadLogs(){const query=new URLSearchParams(values($('filters')));const logs=await api('/api/logs?'+query);$('logs').replaceChildren();for(const r of logs){const tr=$('logs').insertRow();cell(tr,r.full_name||r.identifier);cell(tr,ist.format(new Date(r.login_time*1000)));badge(tr,r.status);cell(tr,duration(r.duration));cell(tr,['active','logged_out','timed_out'].includes(r.status)?(r.is_late?'Yes':'No'):'—');}if(!logs.length){const tr=$('logs').insertRow();const td=cell(tr,'No records match your filters.');td.colSpan=5;}$('log-count').textContent=`${logs.length} record${logs.length===1?'':'s'} shown`;}
async function loadUsers(){const users=await api('/api/users');$('users').replaceChildren();for(const u of users){const tr=$('users').insertRow();cell(tr,u.full_name);cell(tr,u.role);badge(tr,u.active?(u.locked_until>Date.now()/1000?'locked':'active'):'inactive');const td=cell(tr,'');for(const [label,path,body] of [['Unlock','unlock',{}],[u.active?'Deactivate':'Activate','active',{active:!u.active}]]){const b=document.createElement('button');b.className='secondary';b.textContent=label;b.onclick=()=>busy(b,async()=>{await api(`/api/users/${u.id}/${path}`,body);await refresh();});td.append(b);}}}
async function refresh(){const d=await api('/api/dashboard');renderMetrics(d);const a=await api('/api/analytics');renderChart(a.days);await loadLogs();if($('add'))await loadUsers();}
if($('logout')){
  $('logout').onclick=()=>busy($('logout'),async()=>{await api('/api/logout',{});location.reload();});
  $('refresh').onclick=()=>busy($('refresh'),refresh);
  $('filters').onsubmit=e=>{e.preventDefault();busy(e.submitter,loadLogs);};
  $('clear-filters').onclick=()=>{$('filters').reset();loadLogs().catch(error);};
  let warned=false;setInterval(()=>{const elapsed=Date.now()-lastServerActivity;if(elapsed>=1800000)location.reload();else if(elapsed>=1500000&&!warned){error(Error('Session may expire soon. Refresh to continue.'));warned=true;}else if(elapsed<1500000)warned=false;},15000);
  refresh().catch(error);
}
if($('report')){$('report').elements.date.value=dayISO();$('report').onsubmit=e=>{e.preventDefault();location.href='/api/reports?'+new URLSearchParams({...values(e.target),format:'csv'});};}
if($('add')){api('/api/departments').then(ds=>{for(const d of ds){const o=document.createElement('option');o.value=d.id;o.textContent=d.name;$('departments').append(o);}}).catch(error);$('add').onsubmit=e=>{e.preventDefault();busy(e.submitter,async()=>{await api('/api/users',values(e.target));e.target.reset();await refresh();});};}
