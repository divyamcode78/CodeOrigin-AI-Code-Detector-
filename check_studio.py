from fastapi.testclient import TestClient
from app.main import app
import app.detector as detector
from unittest.mock import AsyncMock
import os,io,zipfile
os.environ['LOCAL_BROWSER']='1'
client=TestClient(app,client=('127.0.0.1',12345),base_url='http://localhost',headers={'sec-fetch-site':'same-origin'})
detector.judge_with_llm=AsyncMock(side_effect=AssertionError)
code='def first(nums):\n    total = sum(nums)\n    return total / max(1, len(nums))\n\ndef second():\n    return 2'
def check(route,**kwargs):
 r=client.post('/api/analyze/'+route+'?local=true',**kwargs)
 assert r.status_code==200,r.text
 result=client.get('/api/jobs/'+r.json()['job_id']).json()['result']
 assert not result['llm_used']
 return result['files']
f=check('code',json={'code':code})[0]
print(f["language"], f["insights"])
assert [t['start'] for t in f['insights']['functions']]==[1,5]
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w') as z:
 z.writestr('a.py',code)
 z.writestr('b.js','function test() {\n return 42;\n}')
assert len(check('zip',files={'file':('x.zip',buf.getvalue())}))==2
detector.judge_with_llm.assert_not_awaited()
print('passed')
from unittest.mock import patch
from pathlib import Path
import tempfile
with tempfile.TemporaryDirectory() as tmp:
    Path(tmp,'sample.py').write_text(code)
    with patch('app.main.clone_github',return_value=Path(tmp)),patch('app.main.git_signals',return_value={'commits':3}):
        assert check('github',json={'url':'https://github.com/example/demo'})[0]['file']=='sample.py'
detector.judge_with_llm.assert_not_awaited()
print('Mock GitHub checkout and local privacy passed')
