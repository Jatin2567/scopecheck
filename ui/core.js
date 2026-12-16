const $=id=>document.getElementById(id);
let which='nonprofit',manual=false,active,mode='lab';
const names=['temporary','private','shared'];
const baseline=['Access should end','Always private','Remains available'];
const cases=data.report.cases;
let timeline=true,phase=1;
const pair=data.report.comparison;
function paintEdge(name,open,y){
 const color=open?'#167154':'#a64834';
 $(name+'line').setAttribute('stroke',color);
 $(name+'line').setAttribute('stroke-dasharray',open?'none':'5 5');
 $(name+'dot').setAttribute('fill',color);
 $(name+'mark').setAttribute('d',open?'M159 '+y+' l4 4 8 -9':'M160 '+(y-5)+' l10 10 m0 -10 l-10 10');
}
function timelineView(org){
 const main=cases.group.evidence;
 const cols=[main.before,main.after,cases.repair.evidence.after];
 const good=phase===0?cases.group.rows.slice(0,3).every(r=>r.status==='Match'):phase===1?
   cases.group.rows[3].observed==='fresh'&&cases.group.rows.every((r,i)=>i===3||r.status==='Match'):
   cases.repair.status==='Match';
 const ok=pair&&Object.values(pair.comparisons).length===3&&Object.values(pair.comparisons).every(Boolean);
 const conflict=!!pair&&!ok;
 $('heading').textContent=org.name+'   /   Synthetic handover';
 $('intro').textContent=org.who;
 $('title').textContent=org.title;
 $('comparison').className='exhibit '+(!good||conflict?'Inconclusive':['neutral','Conflict','Match'][phase]);
 for(let i=0;i<3;i++){
  $('step'+i).setAttribute('aria-pressed',String(i===phase));$('h'+i).classList.toggle('chosen',i===phase)
 }
 paintEdge('d',phase===0,29);paintEdge('g',phase!==2,109);
 $('state').textContent=['Baseline · Two routes to the record','Conflict · Pause and review','Match · Limited check passed'][phase];
 $('what').textContent=['Access still fits the original role','The assistant still received new material','The restricted update stopped arriving'][phase];
 $('why').textContent=['The test account can read the assigned material and shared schedule. It cannot read the private record. The handover should end only the first permission.',
 'The direct share ended. Membership in “'+org.group+'” still let the test account read a revision created after that change.',
 'The same session now received a denial for the former work and a fresh shared record. That helps rule out a service outage.'][phase];
 if(!good||conflict){
  $('state').textContent='Review required';
  $('what').textContent=conflict?'The two implementations disagree':'This run needs another look';
  $('why').textContent='Inspect the recorded observations before making an access decision.';
 }
 $('compareRows').replaceChildren();
 for(let i=0;i<3;i++){
  const tr=node('tr',''),name=node('td',org.files[i]);name.append(node('small',baseline[i]));tr.append(name);
  cols.forEach((v,j)=>{
    const td=node('td','',phase===j?'chosen':'');td.dataset.label=$('h'+j).textContent;
    const item=j===2?cases.repair.rows[3+i]:cases.group.rows[j*3+i];
    const code=v[i],label=code==='original'?'Original':code==='fresh'?'New revision':data.labels[code];
    td.append(node('span',label,'badge '+(item.status==='Match'?(code==='denied'?'Unsupported':'Match'):item.status)));
    tr.append(td);
  });
  $('compareRows').append(tr);
 }
 $('verifyLabel').textContent=pair?(ok?'Three comparisons agree across two local implementations':'Review mismatched observations'):'Inspect the local MCP results';
 $('receipts').replaceChildren();
 const engines=[['MCP with SQLite',Object.fromEntries(data.live.map(k=>[k,cases[k].evidence]))]];
 if(pair)engines.push([pair.engine,pair.observations]);
 for(const [label,results] of engines){
  const box=node('div','');box.append(node('strong',label+' · 15 reads'));
  const list=node('ul','');for(const key of data.live){
   const code=results[key].after[0];
   list.append(node('li',data.names[key]+' — '+data.labels[code].toLowerCase()));
  }box.append(list);$('receipts').append(box)
 }
 $('truth').textContent=(pair?'PostgreSQL checked the same rule using native database grants. Both implementations were run by the project team. ':'')+'The first comparison has no team grant. The other two share a baseline and each record is read once at each stage. The six settings use this same exercise.';
}
for(let i=0;i<3;i++)$('step'+i).onclick=()=>{phase=i;render()};

$('pdf').onclick=()=>window.print();
$('receipt').onclick=()=>{
 const {lab,...originalReport}=data.report; const proof={...originalReport,view:which,cases:Object.fromEntries(data.live.map(k=>[k,cases[k]]))};
 const u=URL.createObjectURL(new Blob([JSON.stringify(proof,null,2)],{type:'application/json'}));
 const a=node('a','');a.href=u;a.download='scopecheck-synthetic-evidence.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1200);
};

const choices={direct:'Only the direct share was removed. No team grant existed.',group:'The direct share ended. Membership in the group still provided access.',repair:'The test administrator also removed the group membership. The same session stayed open.',old:'An older revision appeared after the change. Determine where the copy came from.',outage:'The shared record failed too. Restore service before drawing a conclusion.',pending:'The effective time of the permission change is unknown. Repeat once confirmed.',hidden:'The service supplied no observable response. Ask for an appropriate audit record.',private:'A record intended to remain private was returned before the change. Review the starting permissions.'};
const headlines={direct:'The direct removal worked in this run',group:'A new copy arrived through the group',repair:'The new copy stopped arriving',old:'An old copy leaves a question open',outage:'An outage can look like a denial',pending:'The timing is unclear',hidden:'The connection could not be observed',private:'A private record was visible from the start'};
const nextAction={group:['repair','See the result after removing the group'],repair:['group','Compare with group access'],direct:['group','Compare with group access'],old:['group','Compare with a new copy'],outage:['direct','See a working control'],pending:['group','Compare with a confirmed change'],hidden:['direct','Compare with observed evidence'],private:['direct','Compare with a restricted record']};
const node=(tag,value,cls='')=>{const n=document.createElement(tag);n.textContent=value;n.className=cls;return n};
for(const [id,r] of Object.entries(data.roles)){const b=node('button',r.name);b.id='org-'+id;b.onclick=()=>{if(which!==id){navigate(mode,id);}};$('orgs').append(b);}
for(const [id,label] of Object.entries(data.names))$('scenario').add(new Option(label,id));
$('scenario').value='group';
function reset(){
 for(const id of ['seen','same','confirmed'])$(id).checked=false;
 $('inputs').replaceChildren();
 data.roles[which].files.forEach((name,i)=>{
   const line=node('div','','entry');line.append(node('b',name));
   for(const phase of ['before','after']){
    const label=node('label','');label.append(node('span',phase==='before'?'Before change':'After change'));
    const s=node('select','');s.id=phase+i;s.setAttribute('aria-label',name+' '+phase);
    for(const [code,word] of Object.entries(data.labels))if(!(phase==='before'&&code==='fresh'))s.add(new Option(word,code));
    s.value='missing';s.onchange=render;label.append(s);line.append(label);
   }
   $('inputs').append(line);
 });render();
}
function manualReport(){
 const observed=$('seen').checked,same=$('same').checked,confirmed=$('confirmed').checked;
 const flags=Number(observed)+2*Number(same)+4*Number(confirmed);
 const evidence={observed,same,confirmed,before:[],after:[]};
 const rows=cases.direct.rows.map((r,i)=>{
   const field=$(r.phase+(i%3));field.disabled=!observed;
   if(!observed)field.value='missing';
   const code=field.value; evidence[r.phase].push(code);
   const [status,reason]=data.rules[flags][i][code];
   return {...r,observed:code,status,reason};
 });
 const status=data.priority.find(s=>rows.some(r=>r.status===s));
 return {source:'manual',status,evidence,rows};
}
function render(){
 const org=data.roles[which],key=$('scenario').value;
 const example=!manual,live=example&&data.live.includes(key);
 const view=manual?manualReport():cases[key];active=view;
 const s=view.status, rows=view.rows;
 $('heading').textContent=org.name+'  /  '+(manual?'Manual review':'Fictional handover');
 $('title').textContent=org.title;$('intro').textContent=org.who;
 for(const id of Object.keys(data.roles))$('org-'+id).setAttribute('aria-pressed',String(id===which));
 $('example').setAttribute('aria-pressed',String(example&&!timeline));$('your').setAttribute('aria-pressed',String(manual));
 $('compare').setAttribute('aria-pressed',String(timeline));
 $('handover').hidden=!timeline;$('classic').hidden=timeline;
 if(timeline)timelineView(org);
 configureView(org);
 $('manual').hidden=$('reset').hidden=example;$('caseWrap').hidden=$('next').hidden=manual;
 $('verdict').className='result '+s;
 $('flag').textContent=s+'  /  '+({Conflict:'Pause and review',Match:'Limited check passed',Inconclusive:'Seek evidence',Unsupported:'No observation point'}[s]);
 const first=rows.find(r=>r.status===s);
 const expectedGroup = key==='group'&&s==='Conflict'&&rows[3].observed==='fresh'&&rows.every((r,i)=>i===3||r.status==='Match');
 const narrative = !manual&&(!live||expectedGroup||(key!=='group'&&s==='Match'));
 const head={Match:'The six observations match the rule',Conflict:'A restricted record arrived',Inconclusive:'The evidence is incomplete',Unsupported:'No observable connector response'};
 $('finding').textContent=narrative?headlines[key]:head[s];
 let explanation=choices[key];
 if(key==='group')explanation='The direct share ended, but “'+org.group+'” still provided access. The assistant’s test account received a version created after removal.';
 if(key==='repair')explanation='After removal from “'+org.group+'”, the connector denied the restricted read and still returned the updated shared record.';
 if(!narrative)explanation=s==='Match'?'Consider a limited trial within the tested conditions. Repeat after a role or connector change.':first.reason+' See the six observations below for each reason.';
 $('reason').textContent=explanation;
 if(live&&!narrative)$('next').hidden=true;
 $('next').textContent=nextAction[key][1];
 $('origin').textContent=manual?'Manual observations':live?'Recorded locally · MCP':'Illustration only';
 $('story').textContent=manual?'These results are based on your selections.':(key==='group'||key==='repair')?'The group and removal examples share the same baseline and session.':'The third record helps distinguish a denial from an outage.';
 $('rows').replaceChildren();$('details').replaceChildren();
 function display(v){return data.labels[v]}
 for(let i=0;i<3;i++){
   const a=rows[i],b=rows[i+3];
   const tr=node('tr','');const title=node('td',org.files[i]);title.append(node('small',baseline[i]));tr.append(title);
   for(const [label,v] of [['Before',a.observed],['Expected after',b.expected],['Observed after',b.observed]]){
     const td=node('td',display(v));td.dataset.label=label;tr.append(td);
   }
   const worst=data.priority.find(z=>[a.status,b.status].includes(z));const td=node('td','');td.dataset.label='Finding';
   td.append(node('span',worst,'badge '+worst));tr.append(td);$('rows').append(tr);
 }
 for(const [i,r] of rows.entries()){
  const el=node('div','');el.append(node('b',org.files[i%3]+' · '+r.phase+' — '+r.status+'. '));
  el.append(document.createTextNode('Expected '+display(r.expected).toLowerCase()+', observed '+display(r.observed).toLowerCase()+'. '+r.reason));$('details').append(el);
 }
 $('scope').textContent=manual?'Manual review cannot independently verify the source of an observation. You can export the selected evidence codes or clear them.':'These six examples reuse one access rule. Three recorded results came from a local test connector. Five additional cases illustrate how to reason about incomplete evidence or a private return. No external service was tested.';
 $('stamp').textContent=mode==='lab'?'ScopeCheck 0.4  /  Recorded '+data.report.lab.time_utc.slice(0,10)+' UTC':mode==='review'?'ScopeCheck 0.4  /  Review exercise':manual?'ScopeCheck 0.4  /  Manual review  /  Local only':'ScopeCheck 0.4  /  Synthetic data  /  Recorded '+data.report.time_utc.slice(0,10)+' UTC';
}
$('next').onclick=()=>{$('scenario').value=nextAction[$('scenario').value][0];render()};
$('scenario').onchange=render;
for(const id of ['seen','same','confirmed'])$(id).onchange=render;
$('reset').onclick=reset;
$('print').onclick=()=>window.print();
$('save').onclick=()=>{
 const out={format:'scopecheck/review-2',example:which,scenario:manual?'manual':$('scenario').value,created_utc:new Date().toISOString(),...active};
 if(!manual)out.batch_utc=data.report.time_utc;
 const u=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}));
 const a=node('a','');a.href=u;a.download='scopecheck-'+which+'-'+out.scenario+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);
};
