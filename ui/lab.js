// Each switch selects one of the eight runs recorded by the local connector.
const panels = {lab:'explore',handover:'compare',scenarios:'example',manual:'your',review:'take'};
const channels = ['direct','group','shared'];
const toggles = channels.map((key,i)=>{
  const label=node('label','','knob');
  const tick=node('input','');
  tick.type='checkbox'; tick.id='grant-'+key; tick.setAttribute('role','switch');
  const names=['Direct share','Group membership','Shared schedule'];
  const text=node('span','');
  text.append(node('b',names[i]),node('small',''));
  const rail=node('span','','lever'); rail.setAttribute('aria-hidden','true');
  label.append(text,tick,rail);
  $('switches').append(label);
  tick.onchange=()=>showLab(data.roles[which]);
  return tick;
});
function setGrants(key){
  for(let i=0;i<3;i++) toggles[i].checked=key[i]==='1';
  showLab(data.roles[which]);
}
function currentKey(){return toggles.map(t=>Number(t.checked)).join('')}
function exportJson(obj,filename){
  const url=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)],{type:'application/json'}));
  const link=node('a','');link.href=url;link.download=filename;link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1200);
}
function drawRoute(id,open,y){
  const color=open?'#86f0c8':'#f4b295';
  const path=$(id+'Path');
  path.setAttribute('stroke',color);
  path.setAttribute('stroke-dasharray',open?'none':'4 6');
  $(id+'Indicator').setAttribute('fill',color);
  $(id+'Tick').setAttribute('d',open?'M137 '+y+' l4 4 7 -8':'M138 '+(y-4)+' l8 8 m0 -8 l-8 8');
}
function displayCell(tr,label,value){
  const td=node('td',value);
  td.dataset.label=label;
  tr.append(td);
  return td;
}
$('reviewLink').hidden=!['http:','https:'].includes(location.protocol);
$('reviewLink').onclick=async()=>{
  const target=new URL(location.href);
  target.search='';
  target.hash='review/'+which;
  try{
    await navigator.clipboard.writeText(target.href);
    $('linkStatus').textContent='Copied a fresh '+data.roles[which].name.toLowerCase()+' review link. Your choices stay here.';
  }catch{
    $('linkStatus').textContent=target.href;
  }
};
function showLab(org){
  $('linkStatus').textContent='';
  const key=currentKey();
  const entry=data.report.lab.states[key];
  const {direct,group,shared}=entry.grants;
  const records=org.files;
  const {status,rows}=entry;
  const newAccess=rows[3].observed==='fresh';
  const controlOK=rows[5].status==='Match';
  const typical=rows.slice(0,3).every(r=>r.status==='Match')&&rows[4].status==='Match'&&
    rows[3].observed===(direct||group?'fresh':'denied')&&rows[5].observed===(shared?'fresh':'denied');
  const notes=[records[0],org.group,records[2]];
  document.querySelectorAll('.knob small').forEach((n,i)=>n.textContent=notes[i]);
  drawRoute('direct',direct,30);
  drawRoute('group',group,122);
  $('paths').setAttribute('aria-label','Access to '+records[0]+'. Direct share '+(direct?'on':'off')+'. Group membership '+(group?'on':'off')+'.');
  $('labStatus').className=status;
  $('labStatus').textContent=status+'  /  '+({Match:'Limited check passed',Conflict:'Pause and review',Inconclusive:'Check shared access',Unsupported:'Missing evidence'}[status]);
  const basis=direct&&group?'Both grants still allow a read.':direct?'The direct share is still active.':'The account still has access through '+org.group+'.';
  let title,reason,tip,action;
  if(!typical){
    title='The recorded results need review';
    reason='A response differed from the configured access. Inspect the evidence before deciding.';
    tip='Inspect the recorded evidence'; action='Export this result and review each observation.';
  }else if(newAccess){
    title='New material still gets through';
    reason=basis+' The connector returned a new copy of '+records[0].toLowerCase()+'.';
    if(!controlOK)reason+=' Shared access also failed.';
    tip=direct&&group?'Two routes still lead to the file.':direct?'The direct share remains.':'A group still grants access.';
    action='Try switching off '+(direct&&group?'both routes':direct?'the direct share':'group membership')+(shared?' and keeping shared access on.':' and restoring shared access.');
  }else if(!controlOK){
    title='Too much access was removed';
    reason='The old work was denied, but the shared record was also denied. The handover is incomplete.';
    tip='Keep everyday work available.'; action='Restore only the shared schedule. Leave both old access routes off.';
  }else{
    title='Only the shared update arrived';
    reason='The connector denied the former assignment and the private record. A new copy of '+records[2].toLowerCase()+' still arrived.';
    tip='The three checks match the intended rule.'; action='Compare the original handover with the separate PostgreSQL results.';
  }
  $('labTitle').textContent=title; $('labDetail').textContent=reason;
  $('suggestion').textContent=tip; $('fixText').textContent=action;
  $('tryFix').textContent=!typical?'Export for review':status==='Match'?'See handover':'Try suggested settings';
  $('tryFix').onclick=!typical?()=>$('labSave').click():status==='Match'?()=>{phase=2;navigate('handover',which)}:()=>setGrants('001');
  $('labRows').replaceChildren();
  rows.slice(3).forEach((r,i)=>{
    const tr=node('tr','');
    tr.append(node('td',records[i]));
    displayCell(tr,'Intended',data.labels[r.expected]);
    const td=displayCell(tr,'Returned','');
    const tag=node('span',data.labels[r.observed],'badge '+r.status);
    tag.setAttribute('aria-label',data.labels[r.observed]+', '+r.status);
    td.append(tag); $('labRows').append(tr);
  });
  $('labExplain').textContent='You are replaying one of eight configurations recorded on '+data.report.lab.time_utc.slice(0,10)+' UTC. The Python runner made three initial reads and three more per configuration, in a single local session. The page never changes access in any workspace.';
}
$('resetLab').onclick=()=>setGrants('011');
$('labPrint').onclick=()=>window.print();
$('labSave').onclick=()=>{
  const key=currentKey(), lab=data.report.lab;
  exportJson({format:'scopecheck/lab-1',setting:which,synthetic:true,source:lab.source,recorded:lab.time_utc,
    configuration:key,...lab.states[key]},'scopecheck-'+which+'-'+key+'.json');
};
function configureView(org){
  const reviewing=mode==='review';
  for(const [key,id] of Object.entries(panels))$(id).setAttribute('aria-pressed',String(mode===key));
  $('handover').hidden=mode!=='handover';
  $('classic').hidden=!['manual','scenarios'].includes(mode);
  $('lab').hidden=mode!=='lab'; $('review').hidden=!reviewing;
  $('orgs').hidden=reviewing;
  document.body.classList.toggle('reading',reviewing);
  if(reviewing){
    $('heading').textContent=org.name+' / Reviewer exercise';
    $('take').textContent='Exit review';
  }else{
    $('take').textContent='Try a review \u2192';
  }
  if(mode==='lab'){
    $('heading').textContent='Access lab / '+org.name;
    showLab(org);
  }
}
let renderedHash;
function loadView(){
  if(renderedHash===location.hash)return;
  renderedHash=location.hash;
  const [page,context]=location.hash.slice(1).split('/');
  const to=Object.hasOwn(panels,page)?page:'lab';
  const setting=Object.hasOwn(data.roles,context)?context:'nonprofit';
  const changed=which!==setting, previous=mode;
  if(previous==='review' && to!=='review') clearReview();
  mode=to; which=setting;
  manual=mode==='manual';timeline=mode==='handover';
  if(changed||!active){
    toggles.forEach((t,i)=>t.checked=i>0);
    phase=1;
    reset();
  }else render();
  if(mode==='review'&&(changed||previous!=='review'||!reviewOrder.length))startReview();
  if(previous!==mode)window.scrollTo(0,0);
}
function navigate(page,context){
  if(page===mode&&context===which)return;
  if(context!==which&&($('seen').checked||$('confirmed').checked||$('same').checked)&&
    !confirm('Changing the setting clears the manual worksheet. Continue?'))return;
  if(mode==='review'&&Object.keys(answers).length&&!confirm('Leave this review and clear your answers?')) return;
  location.hash=page+'/'+context;
  loadView();
}
for(const [page,id] of Object.entries(panels)){
  $(id).onclick=()=>navigate(page==='review'&&mode==='review'?'lab':page,which);
}
window.addEventListener('hashchange',loadView);
