let uploadMB=100;
const browserConfig=fetch('/api/browser-config').then(async response=>{
 if(!response.ok)throw Error();
 const config=await response.json();
 uploadMB=config.upload;
 if(!document.getElementById('file').files.length)
  document.getElementById('archiveHelp').textContent='One archive · Up to '+uploadMB+' MB';
 return config
}).catch(()=>null);
async function browserProof(sitekey){
 const message='Browser verification failed. Please refresh and try again.';
 if(!window.turnstile){
  await new Promise((resolve,reject)=>{
   const script=document.createElement('script');
   script.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
   script.onload=resolve;script.onerror=()=>reject(Error(message));
   document.head.append(script)
  })
 }
 const dialog=document.createElement('dialog');
 const widget=document.createElement('div');
 dialog.append('Checking your browser…',widget);
 document.body.append(dialog);
 dialog.showModal();
 let id,timer;
 try{
  return await new Promise((resolve,reject)=>{
   const cancel=()=>reject(Error(message));
   dialog.oncancel=cancel;
   timer=setTimeout(cancel,120000);
   id=turnstile.render(widget,{sitekey,action:'analyze',size:'flexible',callback:resolve,
    'expired-callback':cancel,'error-callback':cancel,'timeout-callback':cancel})
  })
 }finally{
  clearTimeout(timer);
  if(id!==undefined)turnstile.remove(id);
  dialog.remove()
 }
}
async function analyzeRequest(url,options){
 const config=await browserConfig;
 if(!config)throw Error('Could not load security settings. Please refresh.');
 const headers=new Headers(options.headers);
 if(config.site)headers.set('X-Turnstile-Token',await browserProof(config.site));
 return fetch(url,{...options,headers})
}
