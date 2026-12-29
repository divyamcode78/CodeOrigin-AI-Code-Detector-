const panelLayout=document.createElement('style');
panelLayout.textContent=`
@media(max-width:849px){
 #result.show{max-height:75dvh;overflow-y:auto;padding-top:0}
 #result .score-card{position:sticky;top:0;z-index:2;background:var(--paper);padding:10px 0;border-bottom:1px solid var(--line)}
 #result .score-card .ring{width:74px;height:74px;margin:0 auto 6px}
 #result .ring span{width:62px;height:62px;font-size:16px}
 #result .score-card h2{margin:5px 0;font-size:18px}
 #fileScores .files{max-height:35dvh}
}
@media(min-width:850px){
 .grid{align-items:stretch;overflow-anchor:none}
 .grid>section.panel{position:static}
 body:not(.folded) .grid>aside{display:flex;flex-direction:column;min-height:0;contain:size}
 .grid>aside>h2{flex:none}
 .grid>aside #empty{flex:1;height:auto}
 .grid #result.show{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding-top:0;scrollbar-gutter:stable}
 #result .score-card{position:sticky;top:0;background:var(--paper);z-index:2;padding:12px 0;display:grid;grid-template-columns:78px minmax(0,1fr);gap:14px;text-align:left;border-bottom:1px solid var(--line)}
 #result .score-card .ring{width:78px;height:78px;margin:0}
 #result .ring span{width:66px;height:66px;font-size:17px}
 #result .score-card h2{font-size:18px;padding:0;line-height:1.2}
 #result .score-card .chip{font-size:12px}
 #scoreColumn{display:grid;grid-template-rows:repeat(2,minmax(0,1fr));gap:16px;height:clamp(574px,calc(100dvh - 36px),880px)}
 #scoreColumn>.panel{margin:0!important;display:flex;flex-direction:column;min-height:0}
 #scoreColumn .modes,#fileScores h2{height:48px;flex:none}
 #scoreColumn .actions{padding:10px 16px 14px}
 #scoreColumn #zip,#scoreColumn #github{flex:1;min-height:0;overflow:auto;padding:10px 16px 0;display:flex;flex-direction:column}
 #scoreColumn #archiveZone,#scoreColumn .repoCard{min-height:min-content;flex:1;padding:8px 12px}
 #scoreColumn .repoArt,#scoreColumn #archiveZone>svg{display:none}
 #scoreColumn h3{font-size:21px;margin:0 0 4px}
 #scoreColumn .repoField,#scoreColumn .archiveButtons{margin-top:6px}
 #scoreColumn .archiveInfo{padding-top:5px}
 #scoreColumn #repoStatus{margin-top:3px;min-height:0}
 #fileScores .files{min-height:0;flex:1;max-height:none;overflow:auto;overscroll-behavior:contain}
 #fileScores>h2,#fileScores>.note{flex:none}
 #fileScores .file{min-width:0}
 #result .finding code{white-space:pre-wrap;overflow-wrap:anywhere}
 .grid:has(#result.show)>section #code,.grid:has(#result.show)>section #syntax{max-height:100%}
 body:not(.wide) .grid:has(#result.show)>section .editor{height:clamp(200px,calc(100dvh - 306px),490px)}
}
`;
document.head.append(panelLayout);
const $ = id => document.getElementById(id), editor = $('code');
let flagged=[], selectedLine=0;
let numberedLines=0;
function drawNumbers(){
 const column=$('numbers');
 column.hidden=!numberedLines;
 if(!numberedLines){column.textContent='';return}
 const first=Math.floor(editor.scrollTop/24);
 const visible=Math.min(Math.max(0,numberedLines-first),Math.ceil(editor.clientHeight/24)+2);
 column.textContent=Array.from({length:visible},(_,i)=>first+i+1).join('\n');
 column.style.transform='translateY(-'+(editor.scrollTop%24)+'px)';
}
function drawMarks(){
 drawNumbers(); window.syncInk?.();
 const top=editor.scrollTop;
 $('marks').innerHTML=flagged.map(n=>'<i class="'+(n===selectedLine?'selected':'')+'" style="top:'+(18+(n-1)*24-top)+'px"></i>').join('');
}
function focusLine(n){
 selectedLine=n;
 editor.scrollTop=Math.max(0,18+(n-1)*24-editor.clientHeight/2);
 editor.scrollLeft=0;
 editor.focus({preventScroll:true});
 editor.scrollIntoView({block:'center'});
 drawMarks();
}
function clearFileScores(){
 const column=$('scoreColumn');
 if(column)column.replaceWith(column.firstElementChild);
}

function reset(){
 clearFileScores();
 $('result').replaceChildren();
 flagged=[]; selectedLine=0;drawMarks();
 $('result').classList.remove('show');
 $('error').classList.remove('show');
}
let languageTimer, languageVersion=0;
function previewLanguage(){
 const version=++languageVersion;
 clearTimeout(languageTimer);
 const code=editor.value.trim().slice(0,12000);
 $('language').textContent=code?'Detecting…':'Auto-detect';
 if(!code)return;
 languageTimer=setTimeout(async()=>{
   let label='Detect on analysis';
   try{
     const response=await fetch('/api/language',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code})});
     if(response.ok){
       const data=await response.json();
       if(data.language!=='Unknown')label=data.language;
     }
   }catch{}
   if(version===languageVersion){$('language').textContent=label;window.paint?.()}
 },300);
}
function update(){
 $("dropHint").textContent="or drop a source file";
 window.paint?.(); previewLanguage();
 reset();
 const value=editor.value;
 const n=value ? value.split('\n').length - Number(value.endsWith('\n')) : 0;
 numberedLines=n;
 editor.parentElement.style.setProperty('--gutter',(24+8*Math.max(2,String(n).length))+'px');
 $('lineTotal').textContent=n+(n===1?' line':' lines');
 $('chars').textContent=value.length+' chars';
 drawMarks();
}
editor.oninput=update;
editor.onscroll=drawMarks;
$('example').onclick=()=>{editor.value=`def group_by_status(tickets) -> dict:
    groups = {}
    for ticket in tickets:
        status = ticket.get("status", "open")
        groups.setdefault(status, []).append(ticket)
    return groups


tickets = [
    {"id": 1, "status": "closed"},
    {"id": 2, "status": "open"},
]
print(group_by_status(tickets))`;editor.setSelectionRange(0,0);editor.scrollTop=0;update();editor.focus()};
$('clear').onclick=()=>{editor.value='';update();editor.focus()};
$('file').onchange=$('url').oninput=reset;
document.onkeydown=e=>{if($('dialog').open)return;if((e.metaKey||e.ctrlKey)&&e.key==='Enter'){e.preventDefault();$('analyze').click()}};
if(!/Mac/.test(navigator.platform)) document.querySelector('kbd').textContent='Ctrl ↵';
let mode = 'paste';
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

function tone(score) {
  if (score >= 0.58) return 'var(--ai)';
  if (score <= 0.42) return 'var(--human)';
  return 'var(--mix)';
}

function show(m) {
  reset(); mode = m;
  for (const id of ['paste', 'zip', 'github']) {
    document.getElementById(id).hidden = id !== m;
    document.getElementById('tab-' + id).setAttribute('aria-pressed',String(id===m));
    document.getElementById('tab-' + id).classList.toggle('active', id === m);
  }
  document.getElementById('analyze-label').textContent =
    m === 'zip' ? 'Analyze archive' : m === 'github' ? 'Analyze repository' : 'Analyze code';
}

function setBusy(on, label) {
  const btn = document.getElementById('analyze');
  document.querySelectorAll('button,input,textarea').forEach(el=>el.disabled=on);
  $('empty').querySelector('h3').textContent=on?'Analyzing…':'Ready to analyze';
  btn.classList.remove('done');
  btn.classList.toggle('busy', on);
  btn.setAttribute('aria-busy',String(on));
  $('empty').classList.toggle('scanning',on);
  $('empty').querySelector('p').textContent=on?'Checking code patterns and reviewing the source.':'Run an analysis to see the AI score, verdict, and file breakdown.';
  document.getElementById('analyze-label').textContent = label;
  document.getElementById('status').textContent = on ? 'Reading the code and scoring each file.' : '';
}

function fail(msg) {
  const el = document.getElementById('error');
  el.textContent = msg;
  el.classList.add('show');
}

async function run() {
  if(mode==='github'&&!checkRepo(true)){repoURL.focus();return}
  if(mode==='paste'&&!editor.value.trim()) return fail('Paste code or try the example first.');
  try { await submitJob() } catch(e){setBusy(false,'');show(mode);fail(e.message)}
}
async function submitJob() {
  clearFileScores();
  document.body.classList.remove('wide','folded');
  $('expand').textContent='⛶ Full screen';$('collapse').textContent='Hide';drawMarks();
  const err = document.getElementById('error');
  err.classList.remove('show');
  document.getElementById('result').classList.remove('show');
  const idle = mode === 'zip' ? 'Analyze archive' : mode === 'github' ? 'Analyze repository' : 'Analyze code';
  setBusy(true, 'Analyzing…');
  let res;
  try {
    if (mode === 'paste') {
      res = await analyzeRequest('/api/analyze/code?local='+$('local').checked, {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({code: document.getElementById('code').value})});
    } else if (mode === 'zip') {
      const file = document.getElementById('file').files[0];
      if (!file) { setBusy(false, idle); fail('Choose a .zip file first.'); return; }
      const fd = new FormData();
      fd.append('file', file);
      res = await analyzeRequest('/api/analyze/zip?local='+$('local').checked, {method: 'POST', body: fd});
    } else {
      res = await analyzeRequest('/api/analyze/github?local='+$('local').checked, {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({url: document.getElementById('url').value})});
    }
  } catch (e) {
    setBusy(false, idle);
    fail(e.message || 'Unable to connect. Please retry.');
    return;
  }
  if (!res.ok) {
    setBusy(false, idle);
    const detail=(await res.json()).detail; fail(typeof detail==='string'?detail:'Check the input and try again.');
    return;
  }
  const {job_id} = await res.json();

  while (true) {
    await new Promise(r => setTimeout(r, 1500));
    const response=await fetch('/api/jobs/'+job_id);
    if(!response.ok) throw new Error('Unable to retrieve results. Please try again.');
    const j=await response.json();
    document.getElementById('status').textContent = j.status === 'running' || j.status === 'cloning'
      ? 'Status: ' + j.status
      : '';
    if (j.status === 'done') {
      $('analyze').classList.add('done');
      $('analyze-label').textContent='✓ Analysis complete';
      await new Promise(resolve=>setTimeout(resolve,480));
      setBusy(false, idle); render(j.result); return;
    }
    $('analyze-label').textContent=j.status==='cloning'?'Fetching repository…':j.status==='queued'?'Queued…':'Reviewing code…';
    if (j.status === 'failed') { setBusy(false, idle); fail(j.error || 'Analysis failed.'); return; }
  }
}

function evidence(f){
 const reasons=f.llm?.reasons || [];
 const marks=f.highlights || [];
 const local=f.local_score==null?'':'Local model '+Math.round(f.local_score*100)+'% · ';
 const label=local+(f.llm ? 'Gemini '+Math.round(f.llm.ai_probability*100)+'% · Style rules '+Math.round(f.heuristic_score*100)+'%' : 'Gemini '+esc(f.judge_status));
 return '<div class="evidence"><small>'+label+'</small>'+
   reasons.map(reason=>'<p>'+esc(reason)+'</p>').join('')+
   '<p>'+esc(f.explanation)+'</p>'+
   (marks.length?'<small>Lines to review · '+(mode==='paste'?'Select a line to jump to it':'Source excerpts')+'</small>':'<small>No specific lines flagged.</small>')+
   marks.map(m=>{
     const tag=mode==='paste'?'button':'div';
     return '<'+tag+' class="finding" '+(tag==='button'?'type="button" data-line="'+Number(m.line)+'"':'')+'><strong>Line '+Number(m.line)+'</strong><code>'+esc(m.excerpt)+'</code>'+esc(m.reason)+'</'+tag+'>';
   }).join('')+'</div>';
}
$('result').addEventListener('click',event=>{
 const button=event.target.closest('button[data-line]');
 if(button) focusLine(Number(button.dataset.line));
});
function render(r) {
  const languages=[...new Set(r.files.map(f=>f.language||'Unknown'))];
  if(mode==='paste'){
    ++languageVersion;
    clearTimeout(languageTimer);
    $('language').textContent=languages[0]==='Unknown'?'Language unclear':languages[0];
  }
  flagged=mode==='paste'?(r.files[0]?.highlights||[]).map(m=>m.line):[];
  drawMarks();
  const pct = Number((r.overall_ai_score * 100).toFixed(1));
  const color = tone(r.overall_ai_score);
  const git = r.git && r.git.commits
    ? `<span class="pill">${r.git.commits} commits · largest share ${Math.round(r.git.largest_commit_share * 100)}%</span>`
    : '';
  const files = (r.files || []).map(f => {
    const p = Number((f.ai_score * 100).toFixed(1));
    return `<div class="file" style="--tone:${tone(f.ai_score)}">
      <code>${esc(f.file)} · ${esc(f.language||"Unknown")}</code>
      ${mode==='paste' ? '<span class="pct">'+p+'%</span>' :
        `<span style="text-align:right;font-size:13px;line-height:1.5;font-variant-numeric:tabular-nums">
          <span style="color:var(--ai);white-space:nowrap">AI-like ${p}%</span><br>
          <span style="color:var(--human);white-space:nowrap">Human-like ${Number((100-p).toFixed(1))}%</span>
        </span>`}
      <div class="mini"><i style="width:${p}%"></i></div>
      <span class="lines">${f.lines} nonblank lines</span>
    </div>${r.files.length>1?'<details><summary>Review evidence</summary>'+evidence(f)+fileInfo(f,false)+'</details>':''}`;
  }).join('');

  const box = document.getElementById('result');
  box.innerHTML = `
    <div class="score-card">
      <div class="ring" style="--pct:${pct};--tone:${color}"><span>${pct}%</span></div>
      <div>
        <span class="chip" style="--tone:${color}">AI-like score</span>
        <h2 class="verdict">${esc(r.verdict)}</h2>
        <p class="note">${esc(r.note)}</p>
        <div class="meta">
          <span class="pill">${languages.length===1?(languages[0]==='Unknown'?'Language unclear':esc(languages[0])):esc(languages.join(' · '))}</span>
          <span class="pill">${r.files_analyzed} file${r.files_analyzed === 1 ? '' : 's'}</span>
          <span class="pill">${r.llm_used ? 'Gemini review · ' + r.files.filter(f=>f.llm).length + '/' + r.files_analyzed + ' files reviewed' : 'Local review only'}</span>
          ${r.judge_status === 'completed' ? '' : '<span class="pill">Gemini: '+esc(r.judge_status)+'</span>'}
          ${git}
        </div>
      </div>
    </div>
    ${r.files.length===1?'<h3>Why this score?</h3>'+evidence(r.files[0]):'<p class="note">Scores are weighted by nonblank lines. Expand each file to see its evidence.</p>'}
    <h3>File breakdown</h3><div class="files">${files}</div>`;
  box.classList.add('show');enhance(r);
  const cardTop=box.querySelector('.score-card');
  const description=cardTop.querySelector('.note');
  const badges=cardTop.querySelector('.meta');
  cardTop.after(description,badges);
  box.scrollTop=0;
  if(mode==='zip'||mode==='github'){
    clearFileScores();
    const input=$('error').closest('section');
    const column=document.createElement('div');
    column.id='scoreColumn';
    column.style.minWidth='0';
    input.before(column);
    const scores=document.createElement('section');
    scores.id='fileScores';
    scores.className='panel';
    scores.style.marginTop='20px';
    scores.setAttribute('aria-label','File breakdown');
    column.append(input,scores);
    const list=box.querySelector('.files');
    const heading=list.previousElementSibling;
    const card=box.querySelector('.score-card');
    card.querySelector('.chip').textContent='Overall AI-like score';
    const header=document.createElement('h2');
    header.textContent=heading.textContent;
    heading.remove();
    scores.append(header);
    const layout=document.createElement('style');
    layout.textContent=`
      #fileScores .files{padding:8px 14px 14px}
      #fileScores .note{padding:0 20px;font-size:12px}
      #fileScores .file{grid-template-columns:minmax(0,1fr) auto;gap:8px 14px;padding:14px 10px;border-bottom:1px solid var(--line)}
      #fileScores .file>span:first-of-type{display:flex;gap:14px;align-items:center}
      #fileScores .file br{display:none}
      #fileScores .mini{height:7px;background:var(--human);align-self:center}
      #fileScores .mini i{background:var(--ai)}
      #fileScores .lines{text-align:right}
      #fileScores .bar{margin-left:auto}
      #fileScores .bar button{font-size:12px}
      @media(max-width:600px){
        #fileScores .file{grid-template-columns:minmax(0,1fr)}
        #fileScores .file>span:first-of-type{justify-content:space-between}
        #fileScores .lines{text-align:left}
        #fileScores h2{padding:0 12px;font-size:15px}
      }`;
    scores.append(layout);
    const note=document.createElement('p');
    note.className='note';
    note.textContent='AI-like and human-like percentages estimate coding style. A 50/50 score is uncertain.';
    scores.append(note);
    if(r.files.length>1){
      const filter=$('filter');
      header.append(filter.parentElement);
      const rows=Array.from(list.querySelectorAll('.file'));
      const reviews=Array.from(list.children).filter(el=>el.tagName==='DETAILS');
      const review=document.createElement('div');
      const title=document.createElement('h3');
      title.style.overflowWrap='anywhere';
      review.append(title);
      card.after(review);
      let active;
      function select(i){
        if(active)active.setAttribute('aria-pressed','false');
        active=rows[i];
        active.setAttribute('aria-pressed','true');
        title.textContent='File evidence · '+r.files[i].file;
        review.replaceChildren(title,reviews[i]);
      }
      const style=document.createElement('style');
      style.textContent='#fileScores .file{cursor:pointer;border-radius:10px;padding:12px 8px}#fileScores .file:hover,#fileScores .file[aria-pressed=true]{background:var(--wash);box-shadow:inset 3px 0 var(--mint)}';
      scores.append(style);
      rows.forEach((row,i)=>{
        const detail=reviews[i];
        detail.remove();
        const content=document.createElement('div');
        detail.querySelector('summary').remove();
        content.append(...detail.childNodes);
        reviews[i]=content;
        row.tabIndex=0;
        row.setAttribute('role','button');
        row.setAttribute('aria-pressed','false');
        row.onclick=()=>{
          select(i);
          if(document.body.classList.contains('folded'))$('collapse').click();
          if(innerWidth<850){box.scrollTop=0;box.parentElement.scrollIntoView({block:'start'})}
          else box.scrollTop=0;
        };
        row.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();row.click()}};
      });
      let only=false;
      filter.onclick=()=>{
        only=!only;
        filter.textContent=only?'Show all files':'Flagged files only';
        rows.forEach((row,i)=>row.hidden=only&&!r.files[i].highlights.length);
        if(active.hidden)select(rows.findIndex(row=>!row.hidden));
      };
      select(Math.max(0,r.files.findIndex(f=>f.highlights.length)));
      box.querySelectorAll('p.note').forEach(p=>{
        if(p.textContent.startsWith('Scores are weighted'))p.textContent='Overall scores are weighted by nonblank lines.';
      });
    }else{
      const why=box.querySelector('.evidence');
      if(why)card.after(why.previousElementSibling,why);
    }
    scores.append(list);
    if(innerWidth<850)scores.scrollIntoView({block:'start'});
    else column.scrollIntoView({block:'center'});
    return;
  }
  box.parentElement.scrollIntoView({block:innerWidth<850?'start':'nearest'});
}

$('dialog').querySelector('button').onclick=()=>$('dialog').close();
for(const tab of ['paste','zip','github']) $('tab-'+tab).onclick=()=>show(tab);
$('analyze').onclick=run;

$('tab-paste').setAttribute('aria-pressed','true');
update();
document.addEventListener('DOMContentLoaded',()=>window.paint?.());
// Decorative effects must never block tab initialization.
if (window.IntersectionObserver && window.matchMedia && matchMedia('all').addEventListener) {

// Move the individual ribs of the sculpture, keeping its ground shadow fixed.
(() => {
  const sculpture = document.querySelector('.sculpture');
  const ribs = Array.from(sculpture.querySelectorAll('ellipse[transform]'), (rib, i) => ({
    rib, x: rib.cx.baseVal.value, y: rib.cy.baseVal.value,
    original: rib.getAttribute('transform'), phase: i * 0.067 + 0.7,
    tilt: i * 0.066 - 1
  }));
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let visible = false, frame = 0, last = null, phase = 0;
  function animate(now) {
    if (last !== null) phase = (phase + Math.min(now - last, 64) * Math.PI / 8000) % (2 * Math.PI);
    last = now;
    for (const r of ribs) {
      const dy = 85 + 29 * Math.sin(r.phase - phase) - r.y;
      const angle = 30 * Math.sin(r.tilt - phase);
      r.rib.setAttribute('transform', 'translate(0 ' + dy.toFixed(3) + ') rotate(' +
        angle.toFixed(3) + ' ' + r.x + ' ' + r.y + ')');
    }
    frame = requestAnimationFrame(animate);
  }
  function sync() {
    cancelAnimationFrame(frame);
    last = null;
    if (reduced.matches) {
      phase = 0;
      for (const r of ribs) r.rib.setAttribute('transform', r.original);
    } else if (visible && !document.hidden) {
      frame = requestAnimationFrame(animate);
    }
  }
  reduced.addEventListener('change', sync);
  document.addEventListener('visibilitychange', sync);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; sync(); }).observe(sculpture);
})();


}
