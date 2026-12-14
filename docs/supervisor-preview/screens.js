const app = document.querySelector('#app')
const paths = {
  queue:'M3 4h18v16H3z M7 9h1m4 0h5M7 15h1m4 0h5',
  history:'M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v5l4 2',
  out:'M10 3H4v18h6m-1-9h12m-5-5 5 5-5 5',
  arrow:'M3 12h17m-6-6 6 6-6 6', left:'M21 12H4m6-6-6 6 6 6',
  next:'m9 6 6 6-6 6',down:'m6 9 6 6 6-6',
  calendar:'M3 5h18v16H3z M7 3v4m10-4v4M3 10h18',
  filter:'M3 6h4m4 0h10M7 4h4v4H7zM3 17h10m4 0h4m-8-2h4v4h-4z',
  eye:'M2 12Q12-3 22 12 12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  check:'M4 12l5 5L20 6', close:'M5 5l14 14M19 5 5 19',
  lock:'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 14v3'
}
const icon = name => `<svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="${paths[name]}"/></svg>`
const logo = '<img class="logo" src="../../branding/loginlens-logo-dark.svg" alt="LoginLens">'
const esc = str => String(str).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const badge = s => `<span class="badge ${s}">${s}</span>`
const marker = result => `<span class="dot ${result==='Success'?'':result==='Rate limited'?'limited':'fail'}"></span>`
const account = n => 'emp-'+String(n).padStart(4,'0')
const fmt = date => new Date(date+'T00:00:00Z').toLocaleDateString('en-GB',{day:'2-digit',month:'short',timeZone:'UTC'})
const today = '2026-12-15'
const titles = {R1:'Repeated failures',R2:'Failures across accounts',R3:'Failures followed by success'}
const fixtures = [
  [1048,'R3','High','Pending','09:42:18','198.51.100.7',[42,42,42,42]],
  [1047,'R3','High','Pending','09:26:42','203.0.113.64',[17,17,17,17,17,17]],
  [1046,'R1','Medium','Pending','09:14:07','192.0.2.91',[86,86,86,86,86]],
  [1045,'R2','Medium','Pending','09:07:52','203.0.113.25',[12,31,68,74]],
  [1044,'R2','Low','Pending','08:51:20','192.0.2.14',[14,29,36,52]],
  [1043,'R1','Medium','Reviewed','08:28:33','198.51.100.8',[59,59,59,59,59]],
  [1042,'R3','High','Dismissed','08:11:05','192.0.2.56',[27,27,27,27]],
  [1041,'R1','Medium','Reviewed','07:54:14','203.0.113.12',[63,63,63,63,63]]
]
const shift = (time,seconds) => new Date(Date.parse(today+'T'+time+'Z')+seconds*1000).toISOString().slice(11,19)
function event(id,time,who,src,result,date=today){
  const code = ((id*2654435761)>>>0).toString(16).padStart(8,'0')
  return {id:code+'-7df1-4fe5-82c7-'+String(id).padStart(12,'0'),time,who,src,result,date}
}
const historyRows = []
const alerts = fixtures.map(([id,rule,priority,status,time,src,ids])=>{
  const people = [...new Set(ids.map(account))]
  const events = ids.map((n,i)=>event(id*100+i,shift(time,-[0,36,83,162,209,261][ids.length-1-i]),account(n),src,rule==='R3'&&i===ids.length-1?'Success':id===1046&&i===4?'Rate limited':'Failure'))
  const known = rule!=='R2'?[]:priority==='Low'?people:people.slice(0,2)
  const other = rule==='R2'?people.filter(p=>!known.includes(p)):[]
  const recent = people.flatMap((p,i)=>['2026-12-14','2026-12-10'].map((d,j)=>event(id*100+20+i*2+j,shift('08:12:25',i*91+j*601+id%24),p,known.includes(p)?src:'192.0.2.100','Success',d)))
  historyRows.push(...events,...recent)
  const reason = rule==='R3'?`${ids.length-1} failures followed by a success`:rule==='R2'?'Failed sign-ins across 4 accounts':id===1046?'4 failures and 1 blocked attempt':'5 failed sign-ins in 10 minutes'
  const context = rule==='R2'?`Familiar: ${known.join(', ')}. ${other.length?'Unfamiliar: '+other.join(', ')+'.':'Unfamiliar: none.'}`:''
  const review = status==='Pending'?null:{by:'Alex Chen',at:shift(time,420),note:status==='Reviewed'?'Sent the attempt history to the account owner for verification.':'The employee confirmed a typing error and the successful sign-in.'}
  return {id,rule,priority,status,time,src,people,events,recent,reason,context,review}
})
historyRows.push(event(90001,'09:38:08','emp-0091','192.0.2.82','Success'),event(90002,'09:23:45','emp-0034','203.0.113.21','Success'))
historyRows.sort((a,b)=>(b.date+b.time).localeCompare(a.date+a.time))
let queueFilter={}, logFilter={}, currentTab='All alerts', page=0, newUser='emp-0042', savedID=null
const records = new Map()
function shell(route,content){
  const logs = route==='history'
  const title = logs?'Login history':'Alert queue'
  const pending = alerts.filter(a=>a.status==='Pending').length
  return `<nav class="side" aria-label="Main">${logo}
    <p class="kicker">Monitoring</p>
    <a class="navitem ${logs?'':'current'}" href="#queue">${icon('queue')} Alert queue <b>${pending}</b></a>
    <a class="navitem ${logs?'current':''}" href="#history">${icon('history')} Login history</a>
    <div class="lower"><div class="who"><span class="avatar">AC</span><div><b>Alex Chen</b><small>Administrator</small></div></div>
    <a href="#admin" class="navitem exit">${icon('out')} Sign out</a></div>
  </nav><main><div class="eyeline"><div class="row">${route==='detail'?`<a class="back" href="#queue">${icon('left')} Back to alert queue</a>`:`Monitoring ${icon('next')} <b>${title}</b>`}</div><div class="row">${icon('calendar')} 15 December 2026 <span>/</span> UTC</div></div>${content}</main>`
}
const field = (title,name,f,type='text',hint='')=>`<label>${title}<input type="${type}" name="${name}" placeholder="${hint}" value="${esc(f[name]||'')}"></label>`
const select = (title,name,f,items)=>`<label>${title}<select name="${name}">${items.map((x,i)=>`<option value="${i?x:''}" ${x===f[name]?'selected':''}>${x}</option>`).join('')}</select></label>`
function filters(logs){
  const f=logs?logFilter:queueFilter
  return `<form class="filters ${logs?'history':''}" id="filters">
    ${logs?'':select('Rule','rule',f,['All rules','R1','R2','R3'])}
    ${field('Account','who',f,'text','Search account')}
    ${logs?field('Source','src',f,'text','IP address')+select('Result','result',f,['All results','Success','Failure','Rate limited']):''}
    ${field('From','from',f,'date')+field('To','to',f,'date')}
    <button class="action">${icon('filter')} Apply</button><button class="reset" type="button" data-reset>Reset</button></form>`
}
const match = (s,q)=>!q||s.toLowerCase().includes(q.trim().toLowerCase())
const inRange = (d,f)=>(!f.from||d>=f.from)&&(!f.to||d<=f.to)
const empty = '<tr><td class="empty" colspan="7">No matching records. Reset the filters to see all entries.</td></tr>'
function queue(){
  const f=queueFilter
  const rows=alerts.filter(a=>(!f.rule||a.rule===f.rule)&&a.people.some(p=>match(p,f.who))&&inRange(today,f))
  const list=rows.filter(a=>currentTab==='All alerts'||a.status===currentTab).sort((a,b)=>Number(a.status!=='Pending')-Number(b.status!=='Pending')||b.time.localeCompare(a.time))
  const tabs=['All alerts','Pending','Reviewed','Dismissed'].map(t=>`<button class="tab ${currentTab===t?'on':''}" data-tab="${t}" aria-pressed="${currentTab===t}">${t}<b>${t==='All alerts'?rows.length:rows.filter(a=>a.status===t).length}</b></button>`).join('')
  return shell('queue',`<div class="heading"><h1>Alert queue</h1></div>
    <div class="tabs">${tabs}</div>${filters(false)}
    <div class="scroll"><table class="queue"><thead><tr><th>Raised</th><th>Rule</th><th>Account / Source</th><th>Reason</th><th>Priority</th><th>Status</th><th aria-label="Open"></th></tr></thead>
    <tbody>${list.map(a=>`<tr data-open="${a.id}"><td><time>${a.time}</time><small>15 Dec</small></td><td class="rule">${a.rule}</td>
    <td><strong>${a.rule==='R2'?a.src:a.people[0]}</strong><small>${a.rule==='R2'?'4 accounts':a.src}</small></td>
    <td><strong>${a.reason}</strong><small>${a.context?(a.priority==='Low'?'Lowered to Low. ':'Kept at Medium. ')+a.context:'Alert #'+a.id}</small></td>
    <td>${badge(a.priority)}</td><td>${badge(a.status)}</td><td><a aria-label="Open alert ${a.id}" href="#case-${a.id}">${icon('arrow')}</a></td></tr>`).join('')||empty}</tbody></table></div>
    <div class="between footer"><span>${list.length} of ${alerts.length} alerts</span><span>Pending first, by priority and time</span></div>`)
}
const eventID=e=>`<span class="eventid" title="${e.id}">${e.id.slice(0,8)}</span>`
function eventTable(rows,recent=false){
  return `<div class="scroll"><table class="${recent?'':'historytable'}"><thead><tr><th>Date</th><th>Time (UTC)</th><th>Account</th><th>Source</th><th>Result</th><th>Event ID</th></tr></thead>
    <tbody>${rows.map(e=>`<tr><td>${fmt(e.date)}</td><td>${e.time}</td><td><b>${e.who}</b></td><td class="mono">${e.src}</td><td><span class="row">${marker(e.result)}${e.result}</span></td><td>${eventID(e)}</td></tr>`).join('')||empty}</tbody></table></div>`
}
function historyView(){
  const f=logFilter
  const list=historyRows.filter(e=>match(e.who,f.who)&&match(e.src,f.src)&&(!f.result||e.result===f.result)&&inRange(e.date,f))
  const start=page*12
  return shell('history',`<div class="heading between"><h1>Login history</h1><span class="muted">${list.length} attempts</span></div>
    ${filters(true)}${eventTable(list.slice(start,start+12))}
    <div class="between footer"><span>${list.length?start+1:0}–${Math.min(start+12,list.length)} of ${list.length} attempts</span><div class="row"><button class="action" data-step="-1" ${page?'':'disabled'}>Previous</button><button class="action" data-step="1" ${start+12>=list.length?'disabled':''}>Next</button></div></div>`)
}
function detail(a,stale){
  const {id,rule,people,src,priority,status,events,recent,review}=a
  const isMulti=rule==='R2'
  const what=isMulti?`Four accounts had unsuccessful sign-ins from ${src} within ten minutes.`:rule==='R3'?`${people[0]} signed in successfully after ${events.length-1} failed attempts from the same source within ten minutes.`:`${people[0]} had five unsuccessful sign-in attempts within ten minutes${id===1046?', including one blocked by the rate limit':''}.`
  const why=isMulti?(priority==='Low'?'Lowered from Medium to Low. All four accounts signed in from this source on at least two different days in the preceding 14 days.':'Kept at Medium. Two accounts lack successful sign-ins on two different days from this source in the preceding 14 days.')+`<small style="margin-top:7px">${a.context}</small>`:rule==='R3'?'A successful sign-in followed repeated failures. Verify whether the account owner recognises this activity.':'Repeated failures reached the alert threshold. No successful sign-in is linked to this alert.'
  const message=savedID===id?`<div class="notice between" role="status"><span class="row">${icon('check')} Decision saved by Alex Chen at ${review.at} UTC.</span><button aria-label="Close" data-close>${icon('close')}</button></div>`:''
  const reviewBox=review?`<h2>Saved decision</h2><dl><div><dt>Decision</dt><dd>${badge(status)}</dd></div><div><dt>Reviewer</dt><dd>${review.by}</dd></div><div><dt>Saved</dt><dd>15 Dec 2026 at ${review.at} UTC</dd></div><div><dt>Review note</dt><dd>${esc(review.note)}</dd></div></dl>`:
    `<h2>Review decision</h2><small>Record your assessment of the evidence.</small>
    ${stale?`<div class="warn" role="alert"><b>This alert has changed.</b><br>Check the latest evidence before saving.<br><button class="link" data-refresh>Reload alert</button></div>`:''}
    <form id="review" data-id="${id}"><div class="choice"><button type="button" data-decision="Reviewed" aria-pressed="false">Reviewed</button><button type="button" data-decision="Dismissed" aria-pressed="false">Dismissed</button></div>
    <label>Review note<textarea name="note" required maxlength="500" placeholder="Explain your decision…"></textarea></label>
    <button class="action" ${stale?'disabled':''}>Save decision ${icon('arrow')}</button><small role="alert" id="error"></small></form>`
  return shell('detail',`${message}<div class="heading"><div class="casehead"><h1>${titles[rule]}</h1><div class="row">${badge(priority)+badge(status)}</div></div>
    <div class="muted">Alert #${id} &nbsp; / &nbsp; ${rule} &nbsp; / &nbsp; ${id===1047?'Raised as R1 at '+events[4].time+' · Upgraded to R3 at '+a.time:'Raised at '+a.time} UTC</div></div>
    <div class="split"><div><div class="summary"><h3>Why this alert fired</h3><p>${what}</p><h3>Priority reason</h3><p>${why}</p></div>
    <div class="between section"><h2>Evidence timeline</h2><small>${events.length} attempts &nbsp; / &nbsp; Oldest first</small></div>
    <div class="timeline">${events.map(e=>`<div class="lineitem">${marker(e.result)}<time>${e.time}</time><span>${e.who}</span><span class="mono">${e.src}</span><strong>${e.result}</strong>${eventID(e)}</div>`).join('')}</div>
    <div class="recent"><div class="between section"><h2>Recent login history</h2><a class="link" href="#history">View all</a></div>${eventTable([...recent].sort((x,y)=>(y.date+y.time).localeCompare(x.date+x.time)),true)}</div></div>
    <div><aside class="review">${reviewBox}</aside><div class="sideinfo"><h3>Alert details</h3>
    <div class="pair"><span>${isMulti?'Accounts':'Account'}</span><b>${people.join(', ')}</b></div>
    <div class="pair"><span>Source</span><b>${src}</b></div><div class="pair"><span>Window</span><b>${shift(a.time,-600)} – ${a.time} UTC</b></div>
    <div class="pair"><span>Rule</span><b>${rule} · ${titles[rule]}</b></div></div></div></div>`)
}
const graphic=`<svg class="graphic" viewBox="0 0 540 470" aria-hidden="true">
  <path d="M0 390H540M0 304H540M0 218H540M0 132H540M0 46H540" stroke="#303030" stroke-dasharray="4 7"/>
  ${[75,130,92,185,214,140,268,360,144,96,180,92].map((h,i)=>`<rect x="${i*45+4}" y="${390-h}" width="30" height="${h}" fill="${i===7?'#C8102E':i===6||i===8||i===5?'#fff':'#414141'}"/>`).join('')}
  <path d="M201 100H419V317H201Z M419 317L505 403" fill="none" stroke="#0a0a0a" stroke-width="36"/>
  <path d="M201 100H419V317H201Z M413 311L505 403" fill="none" stroke="#fff" stroke-width="16"/>
</svg>`
function auth(route){
  const emp=['employee','register','home','limited'].includes(route)
  const register=route==='register'
  const title={admin:'Admin sign in',employee:'Employee sign in',register:'Create account',home:'You’re signed in',denied:'Access denied',limited:'Try again later'}[route]
  const text={admin:'Use your administrator account to review login alerts.',employee:'Enter your account details to access the employee portal.',register:'Set up your employee portal account.',home:'Your employee portal session is active.',denied:'Only administrators can open the monitoring dashboard. Sign in with an administrator account to continue.',limited:'Too many sign-in attempts. Wait before trying again.'}[route]
  const form=`<form id="login" autocomplete="off">
    <label>${emp?'Account ID':'Username'}<input name="user" maxlength="64" required value="${emp?(register?'emp-0105':esc(newUser)):'alex.chen'}"></label>
    <label>Password<div class="pass"><input required name="secret" type="password" autocomplete="off" value="DemoOnly42"><button type="button" data-eye aria-label="Show password">${icon('eye')}</button></div></label>
    <small role="alert" id="error"></small>
    <button class="action">${register?'Create account':'Sign in'} ${icon('arrow')}</button></form>
    ${emp?`<div class="switch">${register?'Already registered?':'New employee?'} <a class="link" href="#${register?'employee':'register'}">${register?'Sign in':'Create account'}</a></div>`:''}
    <div class="preview muted">Screen preview · Use fictional details only.</div>`
  const extra=route==='home'?`<dl><div><dt>Account ID</dt><dd>${esc(newUser)}</dd></div></dl><a class="action" href="#employee">Sign out ${icon('out')}</a>`:route==='denied'||route==='limited'?`<a class="action" href="#${emp?'employee':'admin'}">Back to sign in ${icon('arrow')}</a>`:form
  return `<div class="auth"><div class="brand">${logo}${graphic}<div class="kicker">${emp?'Employee portal':'Security monitoring'}</div></div>
    <div class="formwrap"><div class="form">${route==='denied'||route==='limited'?`<span class="errorlabel">${emp?'429 · Rate limited':'403 · Admin access required'}</span>`:''}
    <h1>${title}</h1><p>${text}</p>${extra}</div></div></div>`
}
function catalog(){
  const links=items=>`<div class="catalog">${items.map(([hash,text])=>`<a class="between" href="#${hash}">${text}${icon('arrow')}</a>`).join('')}</div>`
  return `<div class="pagebox"><div class="top between">${logo}<b>Group 9 &nbsp; / &nbsp; CSG3101</b></div>
  <h1>Screen preview</h1><p>Explore the interface with fictional data. Use the prefilled demo values. Press Esc to return here. Reload this page to reset decisions.</p>
  <h2>Monitoring dashboard</h2>${links([['queue','Alert queue'],['case-1048','High priority · Review an alert'],['case-1044','Low priority · Shared office'],['case-1045','Medium priority · Mixed history'],['history','Login history'],['case-1043','Saved review'],['admin','Administrator sign in'],['denied','Access denied'],['stale','Alert changed warning']])}
  <h2>Employee portal</h2>${links([['employee','Employee sign in'],['register','Create account'],['home','Employee home'],['limited','Rate limit message']])}
  <small>Interactive design only. No credentials are verified, no login events are sent and no live system is connected.</small></div>`
}
const view=()=>location.hash.slice(1)||'queue'
function render(){
  const r=view()
  const alert=alerts.find(a=>r==='case-'+a.id)
  app.innerHTML=r==='queue'?queue():r==='history'?historyView():alert?detail(alert,false):r==='stale'?detail({...alerts[2],review:null,status:'Pending'},true):['employee','register','admin','denied','limited','home'].includes(r)?auth(r):catalog()
  document.title=(app.querySelector('h1')?.textContent||'Preview')+' · LoginLens'
}
window.addEventListener('hashchange',()=>{savedID=null;render();window.scrollTo(0,0)})
window.addEventListener('keydown',e=>{if(e.key==='Escape')location.hash='screens'})
app.addEventListener('click',e=>{
  const el=e.target.closest('button,[data-open]')
  if(!el)return
  const d=el.dataset
  if(d.open)location.hash='case-'+d.open
  if(d.tab){currentTab=d.tab;render()}
  if('reset' in d){if(view()==='queue'){queueFilter={};currentTab='All alerts'}else{logFilter={};page=0}render()}
  if(d.step){page+=Number(d.step);render();window.scrollTo(0,0)}
  if('close' in d){savedID=null;render()}
  if('refresh' in d)location.hash='case-1046'
  if('eye' in d){
    const f=el.previousElementSibling
    f.type=f.type==='password'?'text':'password'
    el.setAttribute('aria-label',f.type==='password'?'Show password':'Hide password')
  }
  if(d.decision){
    el.form.dataset.decision=d.decision
    el.parentElement.querySelectorAll('button').forEach(b=>{b.classList.toggle('selected',b===el);b.setAttribute('aria-pressed',String(b===el))})
  }
})
app.addEventListener('submit',e=>{
  e.preventDefault()
  const form=e.target, data=Object.fromEntries(new FormData(form)), err=document.querySelector('#error')
  if(form.id==='filters'){
    if(data.from&&data.to&&data.from>data.to){form.elements.to.setCustomValidity('Select a date on or after the start date.');form.elements.to.reportValidity();form.elements.to.setCustomValidity('');return}
    if(view()==='queue')queueFilter=data
    else{logFilter=data;page=0}
    render()
  }
  if(form.id==='review'){
    if(view()==='stale')return
    if(!form.dataset.decision||!data.note.trim()){err.textContent='Choose a decision and add a note.';return}
    const a=alerts.find(x=>x.id===Number(form.dataset.id))
    a.status=form.dataset.decision
    a.review={by:'Alex Chen',at:'09:48:11',note:data.note.trim()}
    savedID=a.id
    render();window.scrollTo(0,0)
  }
  if(form.id==='login'){
    const user=data.user.trim().toLowerCase()
    if(!user){err.textContent='Enter an account ID.';return}
    if(view()==='admin'){location.hash=user==='alex.chen'?'queue':'denied';return}
    if(view()==='register'){
      if(records.has(user)||historyRows.some(r=>r.who===user)){err.textContent='That account ID is already registered.';return}
      if(data.secret.length<8){err.textContent='Use at least 8 characters for this preview.';return}
      records.set(user,true)
    }
    newUser=user
    location.hash=view()==='register'?'employee':'home'
  }
})
render()
