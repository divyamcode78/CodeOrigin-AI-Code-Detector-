const pct=x=>x==null?'Too short':(100*x).toFixed(1)+'%';
const readList=k=>JSON.parse(localStorage.getItem(k)||'[]');
function save(k,value){
 try{localStorage.setItem(k,JSON.stringify(value));return true}
 catch{fail('Browser storage full. Export or clear saved data.');return false}
}
function modal(title,body){
 $('title').textContent=title;$('content').innerHTML=body;$('dialog').showModal()
}
function syncInk(){
 $('syntax').scrollTop=editor.scrollTop;$('syntax').scrollLeft=editor.scrollLeft
}
function paint(){
 const text=editor.value,lang=$('language').textContent.toLowerCase().split(' ')[0];
 const use=text.length>0&&text.length<=100000&&window.hljs;
 editor.classList.toggle('ink',!!use);
 $('syntax').innerHTML=use?hljs.highlight(text,{language:hljs.getLanguage(lang)?lang:'plaintext',ignoreIllegals:true}).value:'';
 syncInk()
}
function theme(dark){
 document.body.classList.toggle('dark',dark);
 $('theme').textContent=dark?'Light mode':'Dark mode'
}
theme(localStorage.theme==='dark');
$('theme').onclick=()=>{theme(!document.body.classList.contains('dark'));localStorage.theme=document.body.classList.contains('dark')?'dark':'light'};
$('local').checked=localStorage.privateMode==='yes';
$('local').onchange=()=>{localStorage.privateMode=$('local').checked?'yes':'no';reset()};
$('expand').onclick=()=>{$('expand').textContent=document.body.classList.toggle('wide')?'Exit full screen':'⛶ Full screen';drawMarks();editor.focus()};
$('collapse').onclick=()=>{$('collapse').textContent=document.body.classList.toggle('folded')?'Show':'Hide';drawMarks()};
window.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.body.classList.contains('wide'))$('expand').click()});
window.addEventListener('resize',drawMarks);
$('load').onclick=()=>$('source').click();
async function loadSource(file){
 if(!file||editor.disabled)return;
 if(file.size>2000000)return fail('Choose a source file under 2 MB.');
 const text=await file.text();
 if(editor.disabled)return;
 if(text.includes('\0'))return fail('Choose a plain text source file.');
 if(editor.value&&!confirm('Replace the code in this editor?'))return;
 editor.value=text;editor.scrollTop=0;update();$('dropHint').textContent=file.name
}
$('source').onchange=e=>{loadSource(e.target.files[0]);e.target.value=''};
$('paste').ondragover=e=>e.preventDefault();
$('paste').ondrop=e=>{e.preventDefault();loadSource(e.dataTransfer.files[0])};
const calibration=fetch('/studio/calibration.json').then(r=>r.json()).catch(()=>({}));
function fileInfo(f,jump){
 const z=f.insights;
 const fn=z.functions.map(t=>{
 const tag=jump?'button':'div';
 return '<'+tag+' class="fn" '+(jump?'data-line="'+t.start+'"':'')+'>'+esc(t.name)+' · L'+t.start+'–'+t.end+' · '+pct(t.score)+' · complexity '+t.complexity+'</'+tag+'>'
 }).join('');
 return (z.mixed?'<p>Possible mixed style. Functions show opposing strong local signals.</p>':'')+
 '<details open><summary>Functions · '+z.functions.length+'</summary>'+(fn||'No supported function boundaries found.')+
 '<p>Experimental local scores, first 4,200 characters per function. Python uses syntax trees when parseable. Other boundaries and complexity are estimates.'+(z.limited?' Limited to 100 functions in the first 100,000 characters.':'')+'</p></details>'+
 '<details><summary>Code quality</summary><p>'+z.branches+' branch markers · '+z.duplicates+' repeated substantial lines · '+z.long_lines+' lines over 100 characters.</p><p>'+
 (z.functions.some(t=>t.complexity>10)?'Consider splitting functions above complexity 10. ':'')+(z.duplicates?'Review repeated lines for reusable logic. ':'')+(z.long_lines?'Wrap long expressions for readability. ':'')+'Counts are approximate and can include strings or comments.</p></details>'
}
function heatmap(f){
 const z=f.insights,n=Math.min(z.total,60);
 let html='<h3>Line heatmap</h3><div class="heat">';
 for(let i=0;i<n;i++){
 const start=Math.floor(i*z.total/n)+1,end=Math.floor((i+1)*z.total/n);
 const mark=f.highlights.find(m=>m.line>=start&&m.line<=end);
 const fn=z.functions.find(t=>t.start<=end&&t.end>=start);
 const cls=mark?'hot':fn?.score>=.8?'warm':fn?.score!=null&&fn.score<=.2?'cool':'';
 const label='Lines '+start+'–'+end+(mark?' · '+mark.reason:fn?' · '+fn.name+' '+pct(fn.score):'');
 html+='<button class="'+cls+'" data-line="'+(mark?.line||start)+'" title="'+esc(label)+'" aria-label="'+esc(label)+'"></button>'
 }
 return html+'</div><small>Red · flagged &nbsp; Amber · AI-like function &nbsp; Green · human-like function &nbsp; Neutral · other</small>'
}
function enhance(r){
 const box=$('result'),f=r.files[0],single=r.files.length===1;
 paint();
 const sum=cb=>r.files.reduce((a,file)=>a+cb(file),0);
 const metrics=[[sum(x=>x.insights.total),'Total lines'],[sum(x=>x.highlights.length),'Flagged lines'],[sum(x=>x.insights.functions.length),'Functions'],[sum(x=>x.insights.functions.filter(t=>t.score>=.8).length),'AI-like functions']];
 const summary={date:new Date().toLocaleString(),score:pct(r.overall_ai_score),verdict:r.verdict,language:[...new Set(r.files.map(x=>x.language))].join(', '),files:r.files.length,metrics};
 if(!$('local').checked)save('reviews',[summary,...readList('reviews')].slice(0,30));
 box.querySelector('.score-card').insertAdjacentHTML('afterend','<div class="bar"><button id="pdf">Download PDF</button><button id="feedback">Correct verdict</button></div><div class="metrics">'+metrics.map(([n,label])=>'<div><strong>'+n+'</strong>'+label+'</div>').join('')+'</div><p id="confidence"></p>'+
 (single?((mode==='paste'?heatmap(f):'')+fileInfo(f,mode==='paste')):'<h3>Repository overview</h3><p>'+r.files.filter(x=>x.highlights.length).length+' files flagged · '+r.files.filter(x=>x.insights.mixed).length+' with mixed signals</p><div class="bar"><button id="filter">Flagged files only</button></div>'));
 if(!single){
 if(!r.files.some(x=>x.highlights.length))$('filter').style.display='none';
 const rows=[...box.querySelectorAll('.files .file')];
 rows.forEach((row,i)=>row.querySelector('.lines').append(' · '+r.files[i].highlights.length+' flagged'));
 $('filter').onclick=()=>{const only=$('filter').textContent==='Flagged files only';$('filter').textContent=only?'Show all files':'Flagged files only';rows.forEach((row,i)=>{const hide=only&&!r.files[i].highlights.length;row.style.display=hide?'none':'';row.nextElementSibling.hidden=hide})}
 }
 const c=$('confidence');
 calibration.then(b=>{
 const key=(f.llm?'combined':'local')+(f.ai_score>=.58?'AI':f.ai_score<=.42?'Human':'Unknown');
 const pair=b[key];
 c.textContent=!single?'Confidence unavailable for aggregate scores.':!pair||key.endsWith('Unknown')||f.lines<5?'Low confidence · limited or conflicting evidence.':'Benchmark confidence · '+pair[0]+'/'+pair[1]+' verdicts in this category correct in 100 cached samples across 25 languages. Small sample, not an individual probability.'
 });
 $('pdf').onclick=()=>report(r,c.textContent);
 $('feedback').onclick=()=>{
 modal('Correct the verdict','<p>Save your label in this browser for review. Source is excluded by default. Export corrections from History. This does not retrain the model automatically.</p>'+(mode==='paste'?'<div class="bar"><label><input type="checkbox" id="include">Include this source in the local training dataset</label></div>':'')+'<div class="bar">'+['Human','AI','Mixed'].map(x=>'<button>'+x+'</button>').join('')+'</div>');
 $('content').querySelectorAll('button').forEach(btn=>btn.onclick=()=>{if(save('corrections',[{...summary,label:btn.textContent,code:$('include')?.checked?editor.value:undefined},...readList('corrections')])){$('dialog').close();$('feedback').textContent='Correction saved'}})
 }
}
$('historyBtn').onclick=()=>{
 const list=readList('reviews'),feedback=readList('corrections');
 modal('Analysis history','<p>Last 30 summaries on this browser. Local-only runs skip history. '+feedback.length+' corrections saved.</p><div class="bar"><button id="export">Export corrections</button><button id="erase">Clear history & corrections</button></div>'+list.map(x=>'<div class="entry">'+esc(x.date)+' · '+esc(x.language)+' · '+x.files+(x.files===1?' file':' files')+'<br><strong>'+esc(x.score)+' · '+esc(x.verdict)+'</strong><br>'+esc(x.metrics.map(v=>v.join(' ')).join(' · '))+'</div>').join(''));
 $('export').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(feedback,null,2)],{type:'application/json'}));a.download='corrections.json';a.click();URL.revokeObjectURL(a.href)};
 $('erase').onclick=()=>{if(confirm('Delete all history and corrections from this browser?')){localStorage.removeItem('reviews');localStorage.removeItem('corrections');$('dialog').close()}}
};
function report(r,confidence){
 const doc=new jspdf.jsPDF();let y=20;
 function line(text,size=11){
 doc.setFontSize(size);doc.setTextColor(...(size>12?[139,30,45]:[48,36,33]));
 for(const row of doc.splitTextToSize(String(text),175)){if(y>280){doc.addPage();y=18}doc.text(row,16,y);y+=size*.48}y+=3
 }
 line('CodeOrigin / Analysis report',20);line(new Date().toLocaleString());line(pct(r.overall_ai_score)+'  '+r.verdict,16);line(r.note);line(confidence);
 for(const f of r.files){
 line(f.file+' / '+f.language+' / '+pct(f.ai_score),14);line(f.explanation);
 for(const reason of f.llm?.reasons||[])line(reason);
 for(const m of f.highlights)line('Line '+m.line+'   '+m.excerpt+'\n'+m.reason,13);
 for(const t of f.insights.functions)line(t.name+'   L'+t.start+'-'+t.end+'   '+pct(t.score)+'   Complexity '+t.complexity)
 }
 doc.save('CodeOrigin-report.pdf')
}
function fingerprint(text){
 const rows=text.split('\n').filter(x=>x.trim()),n=rows.length;
 return [rows.reduce((a,x)=>a+x.length,0)/n,rows.reduce((a,x)=>a+x.search(/\S/),0)/n,100*rows.filter(x=>/^\s*(#|\/\/|--)/.test(x)).length/n,100*rows.filter(x=>/;\s*$/.test(x)).length/n]
}
function shingles(text){
 const tokens=text.match(/\w+|[^\s\w]/g)||[];
 return new Set(tokens.slice(6).map((_,i)=>tokens.slice(i,i+7).join(' ')))
}
async function localReview(code){
 const res=await analyzeRequest('/api/analyze/code?local=true',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code})});
 if(!res.ok)throw Error('Local review unavailable');
 const {job_id}=await res.json();
 for(let i=0;i<100;i++){
 const job=await (await fetch('/api/jobs/'+job_id)).json();
 if(job.status==='done')return job.result;
 if(job.status==='failed')break;
 await new Promise(resolve=>setTimeout(resolve,200))
 }
 throw Error('Review failed or timed out')
}
$('compare').onclick=()=>{
 modal('Compare code','<p>Local analysis only. Use a previous sample by the same developer as a style reference.</p><div class="pair"><label>Current sample<textarea id="left" maxlength="100000"></textarea></label><label>Reference sample<textarea id="right" maxlength="100000"></textarea></label></div><div class="bar"><button id="match">Compare locally</button></div><div id="similar"></div>');
 $('left').value=editor.value.slice(0,100000);
 $('match').onclick=async()=>{
 const out=$('similar'),values=[$('left').value,$('right').value];
 if(values.some(x=>!x.trim())){out.textContent='Enter both samples.';return}
 out.textContent='Comparing…';
 try{
 const results=[await localReview(values[0]),await localReview(values[1])],[a,b]=values.map(shingles),shared=[...a].filter(x=>b.has(x));
 out.innerHTML='<div class="pair">'+results.map((r,i)=>'<div class="entry">'+esc(r.files[0].language)+' · '+pct(r.files[0].local_score)+' local score · '+esc(r.verdict)+'<p>Style fingerprint</p>'+fingerprint(values[i]).map((x,k)=>['Mean line length','Mean indentation','Comment lines (%)','Semicolon endings (%)'][k]+' · '+x.toFixed(1)).join('<br>')+'</div>').join('')+'</div><strong>'+(a.size&&b.size?pct(shared.length/(a.size+b.size-shared.length))+' token overlap':'Need seven tokens in each sample')+'</strong><p>Shared seven-token sequences across both samples. Common patterns can match by chance. Similarity alone cannot establish plagiarism or identity.</p>'+shared.slice(0,5).map(x=>'<div class="entry">'+esc(x)+'</div>').join('')
 }catch(e){out.textContent=e.message}
 }
};
