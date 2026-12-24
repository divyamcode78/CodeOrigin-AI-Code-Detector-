const repoURL=$('url'), repoAction=$('repoAction'), repoStatus=$('repoStatus');
function checkRepo(required=false){
 const raw=repoURL.value.trim();
 const match=/^https:\/\/github\.com\/([\w.-]+)\/([\w.-]+?)(?:\.git)?\/?$/.exec(raw);
 const valid=match && ![match[1],match[2]].some(x=>/^\.+$/.test(x));
 const invalid=!valid && (required||!!raw);
 repoAction.textContent=raw?'Clear':'Paste';
 repoURL.setAttribute('aria-invalid',String(invalid));
 repoStatus.classList.toggle('invalid',invalid);
 repoStatus.textContent=valid?'✓  '+match[1]+' / '+match[2]:invalid?'Use a repository link like https://github.com/owner/repo':'';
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
