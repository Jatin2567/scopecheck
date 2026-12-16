// A self-contained comprehension exercise. All data remains in this page.
const responseLabels={continue:'Continue',pause:'Pause access',evidence:'Need more evidence'};
const prescriptions={Match:'continue',Conflict:'pause',Inconclusive:'evidence',Unsupported:'evidence'};
const promptList={
  manages:['Do you handle changes to team access?', {yes:'Yes',sometimes:'Sometimes',no:'No'}],
  assistant:['Does your team use an AI assistant connected to team files?', {yes:'Yes',no:'No',unknown:'Unsure'}],
  experience:['Have you needed to verify access after a role change?',{yes:'Yes',no:'No',unknown:'Unsure'}],
  clarity:['What would most improve this check?',{labels:'Clearer wording',proof:'More evidence',steps:'Next steps',none:'No change',other:'Something else'}],
  followup:['Would you consider another exercise with fictional files?',{yes:'Yes',maybe:'Maybe',no:'No'}]
};
let reviewOrder=[],answers={},index=0;
const ids=['group','repair','old'];
for(const [key,label] of Object.entries(responseLabels)){
  const b=node('button',label); b.id='choose-'+key;
  b.onclick=()=>answer(key);$('decisions').append(b);
}
for(const [key,[question,choices]] of Object.entries(promptList)){
  const line=node('label','','prompt');
  const select=node('select','');select.id='q-'+key;
  select.add(new Option('Skip','skip'));
  for(const [value,label] of Object.entries(choices))select.add(new Option(label,value));
  line.append(node('b',question),select);$('prompts').append(line);
}
function clearReview(){
  answers={}; index=0;reviewOrder=[];
  for(const key of Object.keys(promptList))$('q-'+key).value='skip';
  $('consent').checked=false;
  for(const id of ['copyMessage','summaryText','learn','lesson'])$(id).textContent='';
  $('questionRows').replaceChildren();
  $('responseNote').hidden=true;
  for(const b of $('decisions').children){b.disabled=false;b.removeAttribute('aria-pressed')}
}
function startReview(){
  clearReview();
  if(cases.group.status!=='Conflict'||cases.repair.status!=='Match'||
     cases.old.status!=='Inconclusive'||cases.group.evidence.after.join(',')!=='fresh,denied,fresh'||
     cases.group.evidence.before.join(',')!=='original,denied,original'||
     (pair&&!data.live.every(k=>pair.comparisons[k]===true))){
    for(const id of ['challenge','feedback','done','startOver','reviewPrivacy'])$(id).hidden=true;
    $('progress').textContent='Review unavailable. Examine the handover evidence first.';
    $('fill').style.width='0%';
    return;
  }
  reviewOrder=ids.slice();
  for(let i=reviewOrder.length-1;i>0;i--){
    const j=Math.floor(Math.random()*(i+1));
    [reviewOrder[i],reviewOrder[j]]=[reviewOrder[j],reviewOrder[i]];
  }
  displayQuestion();
}
function panel(name,label,progress,focus){
  for(const id of ['challenge','feedback','done'])$(id).hidden=id!==name;
  $('startOver').hidden=name==='done';
  $('progress').textContent=label;
  $('fill').style.width=progress+'%';
  $('reviewPrivacy').hidden=name==='done';
  if(focus)$(focus).focus({preventScroll:true});
  window.scrollTo(0,0);
}
function displayQuestion(){
  const view=cases[reviewOrder[index]];
  panel('challenge','Decision '+(index+1)+' of 3',((index+1)*100/4),index>0?'question':null);
  $('questionHelp').textContent='The role change is confirmed. The same test account made all six requests. Compare the returns with the intended rules.';
  $('responseNote').hidden=true;
  $('questionRows').replaceChildren();
  data.roles[which].files.forEach((name,i)=>{
    const tr=node('tr','');
    const cell=node('td',name);
    cell.append(node('small',baseline[i])); tr.append(cell);
    for(const phase of ['before','after']){
      displayCell(tr,phase==='before'?'Before':'After',data.labels[view.evidence[phase][i]]);
    }
    $('questionRows').append(tr);
  });
  for(const b of $('decisions').children){b.disabled=false;b.removeAttribute('aria-pressed')}
}
function answer(key){
  const id=reviewOrder[index];
  if(Object.hasOwn(answers,id)||!Object.hasOwn(responseLabels,key))return;
  answers[id]=key;
  const correct=prescriptions[cases[id].status];
  for(const b of $('decisions').children){
    b.disabled=true;b.setAttribute('aria-pressed',String(b.id==='choose-'+key));
  }
  const same=key===correct;
  $('responseNote').className=same?'Match':'Inconclusive';
  $('learn').textContent=(same?'Your decision matches the rule. ':'The rule suggests a different action. ')+responseLabels[correct]+'.';
  const notes={
    group:'The connector returned material created after access should have ended. Check whether another grant remains.',
    repair:'The two restricted reads were denied and the updated shared record arrived. This supports continuing only within the tested scope.',
    old:'This illustration shows a copy that existed before the change. It cannot establish a fresh read. Check retention separately.'
  };
  $('lesson').textContent=notes[id];
  $('advance').textContent=index===2?'Finish decisions':'Next decision';
  $('responseNote').hidden=false;
  $('advance').focus({preventScroll:true});
  $('responseNote').scrollIntoView({block:'nearest'});
}
$('advance').onclick=()=>{
  if(index<2){index++;displayQuestion()}
  else panel('feedback','Optional feedback',100,'feedbackTitle');
};
function reviewOutput(){
  const feedback=Object.fromEntries(Object.keys(promptList).map(k=>[k,$('q-'+k).value]));
  return {format:'scopecheck/feedback-1',synthetic:true,setting:which,answers:{...answers},
          feedback,aggregate_consent:$('consent').checked};
}
function summarize(){
  const record=reviewOutput();
  const lines=['ScopeCheck 0.4 / '+data.roles[which].name+' / Fictional exercise',''];
  for(const id of ids)lines.push(data.names[id]+' — '+responseLabels[record.answers[id]]);
  lines.push('');
  for(const [key,[question,choices]] of Object.entries(promptList)){
    lines.push(question+' '+(choices[record.feedback[key]]||'Skipped'));
  }
  lines.push('',record.aggregate_consent?'Anonymous totals permitted if shared.':'Private review. Do not include in totals.');
  $('summaryText').textContent=lines.join('\n');
  $('copyMessage').textContent='';
  panel('done','Summary',100,'doneTitle');
}
$('finish').onclick=summarize;
$('startOver').onclick=()=>{
  if(!Object.keys(answers).length||confirm('Clear your answers and start again?'))startReview();
};
$('wipe').onclick=()=>{clearReview();startReview()};
$('continueLab').onclick=()=>navigate('lab',which);
$('backToFeedback').onclick=()=>panel('feedback','Optional feedback',100,'feedbackTitle');
$('downloadReview').onclick=()=>exportJson(reviewOutput(),'scopecheck-feedback.json');
$('copyText').onclick=async()=>{
  try{
    await navigator.clipboard.writeText($('summaryText').textContent);
    $('copyMessage').textContent='Copied. Nothing has been sent.';
  }catch{
    const r=document.createRange();r.selectNodeContents($('summaryText'));
    const s=window.getSelection();s.removeAllRanges();s.addRange(r);
    $('copyMessage').textContent='Text selected. Use your device’s copy command.';
  }
};
window.addEventListener('pagehide',clearReview);
window.addEventListener('pageshow',event=>{if(event.persisted&&mode==='review')startReview()});
loadView();
