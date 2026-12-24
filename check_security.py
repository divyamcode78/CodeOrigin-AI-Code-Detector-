import io,os,zipfile,tempfile
from unittest.mock import AsyncMock,patch
from fastapi.testclient import TestClient
from app.main import app,expire
from app import security
os.environ['LOCAL_BROWSER']='1'
client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',5000),headers={'sec-fetch-site':'same-origin'})
assert client.get('/.env').status_code==404
assert client.get('/api/browser-config').json()['upload']==100
assert client.get('/').headers['x-frame-options']=='DENY'
def send(data):
 return client.post('/api/analyze/zip?local=true',files={'file':('test.zip',data)})
with tempfile.TemporaryFile() as f:
 with zipfile.ZipFile(f,'w') as z:
  z.writestr('sample.py','print(1)')
  z.writestr('padding.bin',b'')
 extra=104857600-f.tell()
 f.seek(0);f.truncate()
 with zipfile.ZipFile(f,'w') as z:
  z.writestr('sample.py','print(1)')
  with z.open('padding.bin','w') as out:
   while extra:
    size=min(extra,1048576);out.write(bytes(size));extra-=size
 assert f.tell()==104857600
 f.seek(0);r=send(f)
 assert r.status_code==200,r.text
 f.seek(0,2);f.write(b'X');f.seek(0)
 assert send(f).status_code==413
print('100 MiB accepted, one byte above rejected')
for bad in ('../unsafe.py','/abs.py'):
 f=io.BytesIO()
 with zipfile.ZipFile(f,'w') as z:z.writestr(bad,'print(1)')
 assert send(f.getvalue()).status_code==400
assert send(b'bad').status_code==400
origin='https://example.org'
with patch.object(security,'ORIGIN',origin),patch.object(security,'SITE','demo'):
 def session():
  c=TestClient(app,base_url=origin,headers={'origin':origin,'sec-fetch-site':'same-origin'})
  assert 'HttpOnly' in c.get('/').headers['set-cookie']
  return c
 a,b=session(),session()
 def submit():return a.post('/api/analyze/code?local=true',json={'code':'print(1)'})
 assert submit().status_code==403
 with patch.object(security,'verify',AsyncMock(return_value=True)):
  r=submit()
  assert r.status_code==200,r.text
  jid=r.json()['job_id']; path='/api/jobs/'+jid
  assert b.get(path).status_code==404 and a.get(path).status_code==200
  expire(jid);assert a.get(path).status_code==404
  with patch('app.main.analyze_files',AsyncMock(side_effect=RuntimeError('sensitive_detail'))):
   error=a.get('/api/jobs/'+submit().json()['job_id'])
   assert 'sensitive_detail' not in error.text and error.json()['status']=='failed'
print('Archive safety, ownership, expiry, verification and sanitized errors passed')
