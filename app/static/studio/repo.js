const repoURL=$('url'), repoAction=$('repoAction'), repoStatus=$('repoStatus');
function checkRepo(required=false){
 const raw=repoURL.value.trim();
 let valid=false, label='';
 try{
   const input=raw.replace(/^git@github\.com:/,'https://github.com/');
   const u=new URL(input.includes('://')?input:'https://'+input);
   const [owner,repo,kind,...rest]=decodeURIComponent(u.pathname.replace(/^\/|\/$/g,'')).split('/');
   const gist=['gist.github.com','gist.githubusercontent.com'].includes(u.host);
   const file=u.host==='raw.githubusercontent.com'||['blob','raw'].includes(kind);
   valid=['http:','https:'].includes(u.protocol)&&!u.username&&!u.password&&!!owner&&!!repo&&
     (gist||u.host==='raw.githubusercontent.com'||(['github.com','www.github.com'].includes(u.host)&&
     (!kind||(['tree','blob','raw','pull','commit','releases'].includes(kind)&&rest.length>0))));
   label=owner+' / '+repo+(gist?' · Gist':file?' · File · '+rest.at(-1):kind==='pull'?' · PR head snapshot':kind==='commit'?' · Commit snapshot':kind?' · '+rest.join('/'):' · Whole repository');
 }catch{}
 const invalid=!valid && (required||!!raw);
 repoAction.textContent=raw?'Clear':'Paste';
 repoURL.setAttribute('aria-invalid',String(invalid));
 repoStatus.classList.toggle('invalid',invalid);
 repoStatus.textContent=valid?'✓  '+label:invalid?'Paste a public GitHub code link. Profiles and issues do not identify source code.':'';
 return !!valid;
}
repoURL.oninput=()=>{reset();checkRepo()};
repoAction.onclick=async()=>{
 try{
   const value=repoURL.value.trim()?'':await navigator.clipboard.readText();
   if(repoURL.disabled||mode!=='github')return;
   repoURL.value=value.trim();repoURL.oninput();
 }catch{
   repoStatus.classList.add('invalid');
   repoStatus.textContent='Paste the link directly into the field.';
 }
 repoURL.focus();
};
repoURL.onkeydown=e=>{if(e.key==='Enter'&&!e.ctrlKey&&!e.metaKey){e.preventDefault();$('analyze').click()}};

const repoHint=document.querySelector('.repoCard p');
if(repoHint)repoHint.textContent='Paste a public repo, branch, folder, file, Gist, commit or PR link.';
