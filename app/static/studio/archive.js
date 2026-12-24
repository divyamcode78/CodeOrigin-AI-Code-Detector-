const zone=$('archiveZone'), archive=$('file');
function selectArchive(files){
  reset();
  const f=files?.[0];
  let error='';
  if(files?.length>1) error='Choose one ZIP at a time.';
  else if(f&&!/\.zip$/i.test(f.name)) error='Please select a .zip archive.';
  else if(f&&!f.size) error='This file is empty. Choose another ZIP.';
  else if(f&&f.size>uploadMB*1024*1024) error='This archive exceeds '+uploadMB+' MB.';
  const ready=!!f&&!error;
  if(!ready) archive.value='';
  else if(files!==archive.files) archive.files=files;
  zone.classList.toggle('ready',ready);
  $('archiveTitle').textContent=ready?f.name:'Drop your ZIP here';
  const size=ready?(f.size>=1048576?(f.size/1048576).toFixed(2)+' MB':Math.ceil(f.size/1024)+' KB'):'';
  $('archiveHelp').textContent=ready?size+' · Ready to analyze':'One archive · Up to '+uploadMB+' MB';
  $('archiveError').textContent=error;
  $('browseZip').querySelector('span').textContent=ready?'Replace ZIP':'Browse files';
  $('removeZip').hidden=!ready;
}
archive.onchange=()=>selectArchive(archive.files);
$('browseZip').onclick=()=>archive.click();
$('removeZip').onclick=()=>{selectArchive(null);$('browseZip').focus()};
zone.ondragover=e=>{e.preventDefault();if(!archive.disabled)zone.classList.add('dragging')};
zone.ondragleave=e=>{if(!zone.contains(e.relatedTarget))zone.classList.remove('dragging')};
zone.ondrop=e=>{e.preventDefault();zone.classList.remove('dragging');if(!archive.disabled)selectArchive(e.dataTransfer.files)};
