/* Offline UI demonstration only. Never used by the Flask application. */
(() => {
  const role = document.body.dataset.demoRole;
  const people = [{id:1,full_name:'Alex Morgan',role:'admin',active:true},{id:2,full_name:'Jamie Lee',role:'manager',active:true},{id:3,full_name:'Taylor Chen',role:'employee',active:true},{id:4,full_name:'Sam Rivera',role:'employee',active:false}];
  const user = people.find(p=>p.role===role)||people[0];
  const days = Array.from({length:14},(_,i)=>{const d=new Date();d.setDate(d.getDate()-13+i);return {date:d.toISOString().slice(0,10),successful:role==='employee'?i%2:7+(i*7)%15,failed:role==='employee'?0:i%4};});
  const logs = Array.from({length:12},(_,i)=>({full_name:role==='employee'?user.full_name:people[i%3].full_name,identifier:'demo'+i,login_time:Math.floor(Date.now()/1000)-i*3100,duration:i===0?null:7200+i*540,status:i===0?'active':i%5===0?'failed':'logged_out',is_late:i%4===0}));
  const reply=(data,status=200)=>Promise.resolve(new Response(JSON.stringify(data),{status,headers:{'Content-Type':'application/json'}}));
  window.fetch=(path,opts={})=>{
    const url=new URL(path,'https://preview.invalid');
    if(opts.method==='POST')return reply({error:'Offline preview only. Start Flask for account changes or authentication.'},403);
    switch(url.pathname){
      case '/api/dashboard':return reply({user,weekly_hours:role==='employee'?32.5:128.5,online_users:role==='employee'?1:8,late_today:role==='employee'?0:3,punctuality:'On Time'});
      case '/api/analytics':return reply({days});
      case '/api/logs':return reply(logs.filter(r=>{const q=(url.searchParams.get('q')||'').toLowerCase(),status=url.searchParams.get('status'),date=url.searchParams.get('date');return r.full_name.toLowerCase().includes(q)&&(!status||r.status===status)&&(!date||new Date(r.login_time*1000).toLocaleDateString('en-CA',{timeZone:'Asia/Kolkata'})===date);}));
      case '/api/users':return reply(people);
      case '/api/departments':return reply([{id:1,name:'Engineering'}]);
      default:return reply({error:'Unavailable in offline preview.'},404);
    }
  };
  document.addEventListener('DOMContentLoaded',()=>{
    const logout=document.getElementById('logout');if(logout)logout.onclick=()=>location.href='index.html';
    const report=document.getElementById('report');if(report)report.onsubmit=e=>{e.preventDefault();document.getElementById('message').textContent='CSV export is available in the running Flask application.';};
    const login=document.getElementById('login');if(login)login.onsubmit=e=>{e.preventDefault();document.getElementById('message').textContent='This preview does not authenticate. Choose a demo role above, or start Flask for real sign-in.';};
  });
})();
