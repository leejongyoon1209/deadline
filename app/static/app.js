'use strict';
const $ = id => document.getElementById(id);
let tasks = [], filter = 'all', editing = null, analysis = null;
const labels = {active:'진행 중', urgent:'마감 임박', overdue:'기한 초과', completed:'제출 완료'};
function node(tag, text, cls) { const e = document.createElement(tag); if(text !== undefined) e.textContent = text; if(cls) e.className = cls; return e; }
function toast(message) { $('toast').textContent = message; $('toast').classList.add('visible'); clearTimeout(toast.timer); toast.timer = setTimeout(() => $('toast').classList.remove('visible'), 4500); }
async function api(path, method='GET', body) {
  const response = await fetch(path, {method, headers: {'Content-Type':'application/json'}, body: body === undefined ? undefined : JSON.stringify(body)});
  if (!response.ok) { let message='요청을 처리하지 못했습니다.'; try { const data=await response.json(); message=typeof data.detail==='string'?data.detail:'입력값과 글자 수를 확인하세요.'; } catch {} throw new Error(message); }
  return response.status===204?null:response.json();
}
function action(text, cls, handler) { const b=node('button',text,cls); b.type='button'; b.addEventListener('click',async()=>{b.disabled=true;try {await handler();}catch(e){toast(e.message);}finally{b.disabled=false;}});return b; }
async function refresh() { tasks=await api('/api/tasks'); render(); await stats(); }
async function stats() { const data=await api('/api/statistics'); for(const k of ['calls','failures','excluded','fallbacks']) $('stat-'+k).textContent=data[k]; $('provider-state').textContent=data.provider_configured?'설정됨 · 실연결 별도 확인':'Fallback 모드'; $('provider-help').textContent=data.provider_configured?'호출 설정이 있습니다. 실제 연결 성공은 분석 결과로 확인하세요.':'API 설정이 없으면 규칙으로 후보를 찾습니다. 누적 통계는 SQLite에 저장됩니다.'; }
function render() {
  $('pending-count').textContent=tasks.filter(t=>!t.is_submitted).length;
  $('urgent-count').textContent=tasks.filter(t=>['urgent','overdue'].includes(t.status)).length;
  $('done-count').textContent=tasks.filter(t=>t.is_submitted).length;
  $('task-count').textContent=tasks.length;
  const shown=tasks.filter(t=>filter==='all'||(filter==='unfinished'?!t.is_submitted:t.status===filter));
  $('task-list').replaceChildren();
  if(!shown.length) { const box=node('div',undefined,'empty'); box.append(node('b',tasks.length?'이 상태의 과제가 없습니다.':'아직 등록한 과제가 없습니다.'),node('p','공지를 분석하거나 첫 과제를 직접 등록해 보세요.')); $('task-list').append(box); }
  for(const task of shown) {
    const card=node('article',undefined,'task-card'+(task.is_submitted?' completed':''));
    const top=node('div',undefined,'card-top'); top.append(node('span',task.course||'과목 미지정','course-tag'),node('span',labels[task.status],'status status-'+task.status));
    const due=node('div',undefined,'due-label'); due.append(node('strong',task.d_day===0?'D-day':task.d_day>0?'D-'+task.d_day:'D+'+Math.abs(task.d_day)),document.createTextNode(task.due_date+(task.due_time?' · '+task.due_time:' · 해당 날짜 종료까지')));
    card.append(top,node('h3',task.title),due,node('p',task.submission_method?'제출 · '+task.submission_method:'제출 방법 미입력','method'));
    const count=task.checklist.filter(i=>i.is_done).length;
    const progressLabel=node('div',undefined,'progress-label'); progressLabel.append(node('span','체크리스트 '+count+'/'+task.checklist.length),node('span',task.progress+'%'));
    const track=node('div',undefined,'progress-track'), progress=node('progress'); progress.max=100;progress.value=task.progress;progress.setAttribute('aria-label','체크리스트 진행률');track.append(progress);card.append(progressLabel,track);
    const details=node('details',undefined,'check-details'); details.append(node('summary','체크리스트 관리'));
    for(const item of task.checklist) {
      const row=node('label',undefined,'check-row'), checkbox=node('input');checkbox.type='checkbox';checkbox.checked=item.is_done;checkbox.setAttribute('aria-label',item.text);
      checkbox.addEventListener('change',async()=>{try{await api(`/api/tasks/${task.id}/checklist/${item.id}`,'PATCH',{is_done:checkbox.checked});await refresh();}catch(e){toast(e.message);checkbox.checked=!checkbox.checked;}});
      row.append(checkbox,node('span',item.text),action('×','',async()=>{await api(`/api/tasks/${task.id}/checklist/${item.id}`,'DELETE');await refresh();}));details.append(row);
    }
    const add=node('form',undefined,'add-check'), input=node('input');input.placeholder='항목 추가';input.maxLength=1000;input.required=true;input.setAttribute('aria-label','추가할 체크리스트');const button=node('button','추가');button.type='submit';add.append(input,button);
    add.addEventListener('submit',async event=>{event.preventDefault();button.disabled=true;try{await api(`/api/tasks/${task.id}/checklist`,'POST',{text:input.value});await refresh();}catch(e){toast(e.message);}finally{button.disabled=false;}});details.append(add);card.append(details);
    const bottom=node('div',undefined,'card-bottom'), controls=node('div',undefined,'card-actions');
    controls.append(action('수정','text-button',()=>openForm(task)),action('삭제','text-button',async()=>{if(confirm('이 과제를 삭제할까요?')){await api('/api/tasks/'+task.id,'DELETE');await refresh();}}));
    bottom.append(action(task.is_submitted?'✓ 완료 취소':'제출 완료','complete-button'+(task.is_submitted?' is-done':''),async()=>{await api('/api/tasks/'+task.id,'PATCH',{is_submitted:!task.is_submitted});await refresh();}),controls);card.append(bottom);$('task-list').append(card);
  }
}
function openForm(task=null, result=null) {
  editing=task;analysis=result;$('task-form').reset();const fields=task||result?.fields||{};
  $('title').value=fields.title||'';$('course').value=fields.course||'';$('due-date').value=fields.due_date||'';$('due-time').value=fields.due_time||'';$('submission').value=fields.submission_method||'';
  $('checklist').value=(fields.checklist||[]).map(i=>typeof i==='string'?i:i.text).join('\n');
  $('form-heading').textContent=task?'과제 수정':result?'분석 결과 검토':'과제 직접 등록';$('form-mode').textContent=task?'EDIT ASSIGNMENT':result?'REVIEW BEFORE SAVING':'NEW ASSIGNMENT';$('save-task').textContent=task?'수정 저장':'확인하고 등록';
  $('review-note').hidden=!result;$('review-note').textContent=result?`${result.source==='llm'?'AI':result.source==='mixed'?'AI + 규칙':'Fallback'} 분석 후보입니다. 근거와 마감일을 확인하세요. 과목명·연도 누락은 직접 입력하세요.`:'';
  $('evidence-section').hidden=!result;$('evidence').textContent=result?'[원문]\n'+$('notice').value+'\n\n[검증된 추출 근거]\n'+JSON.stringify(result.fields.evidence,null,2):'';
  $('task-dialog').showModal();
}
$('new-task').addEventListener('click',()=>openForm());
for(const id of ['close-dialog','cancel-dialog']) $(id).addEventListener('click',()=>$('task-dialog').close());
$('sample').addEventListener('click',()=>{$('notice').value='과목: 오픈소스 소프트웨어\nHW6 보고서 제출 안내\n마감: 2026-12-10 23:59\n제출: LMS\n- 보고서 PDF 제출\n- 소스 코드 첨부';});
$('analyze').addEventListener('click',async()=>{const button=$('analyze');if(!$('notice').value.trim()){toast('공지사항을 입력하세요.');return;}button.disabled=true;button.textContent='분석 중…';try{const result=await api('/api/extractions','POST',{notice:$('notice').value});openForm(null,result);await stats();}catch(e){toast(e.message);}finally{button.disabled=false;button.textContent='✧ 공지 분석하기';}});
$('task-form').addEventListener('submit',async event=>{
  event.preventDefault();const button=$('save-task');button.disabled=true;
  const items=$('checklist').value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean).map((text,index)=>({text,is_done:editing?.checklist[index]?.text===text?editing.checklist[index].is_done:false}));
  const data={title:$('title').value,course:$('course').value.trim()||null,due_date:$('due-date').value,due_time:$('due-time').value||null,submission_method:$('submission').value,checklist:items,is_submitted:editing?.is_submitted||false,source_notice:analysis?$('notice').value:editing?.source_notice||''};
  try{await api(editing?'/api/tasks/'+editing.id:'/api/tasks',editing?'PATCH':'POST',data);$('task-dialog').close();toast(editing?'수정했습니다.':'과제를 등록했습니다.');await refresh();}catch(e){toast(e.message);}finally{button.disabled=false;}
});
document.querySelectorAll('[data-filter]').forEach(button=>button.addEventListener('click',()=>{filter=button.dataset.filter;document.querySelectorAll('[data-filter]').forEach(b=>b.classList.toggle('selected',b===button));render();}));
$('today').textContent=new Intl.DateTimeFormat('ko-KR',{timeZone:'Asia/Seoul',year:'numeric',month:'long',day:'numeric',weekday:'long'}).format(new Date());
refresh().catch(e=>toast(e.message));
