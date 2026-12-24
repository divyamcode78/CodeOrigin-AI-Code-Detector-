import unittest,json,httpx
from unittest.mock import AsyncMock, patch
from app import detector, llm_judge

class TestJudge(unittest.IsolatedAsyncioTestCase):
    async def test_response(self):
        body=[dict(id=0,ai_probability=.9,reasons=['Readable example'],highlights=[dict(line=2,reason='Template')])]
        response=httpx.Response(200,request=httpx.Request('POST','https://example.org'),
            json={'candidates':[{'content':{'parts':[{'text':json.dumps(body)}]}}]})
        with patch.object(llm_judge.settings,'gemini_key','test'),patch.object(httpx.AsyncClient,'post',AsyncMock(return_value=response)):
            r=await detector.analyze_files([('x','one\ntwo\nthree\nfour\nfive')])
        self.assertTrue(r['llm_used'])
        self.assertEqual(r['files'][0]['highlights'][0]['excerpt'],'two')
        self.assertEqual(r['verdict'],'Uncertain / mixed')

    async def test_failure(self):
        error=Exception('sensitive diagnostic')
        error.status_code=401
        with patch.object(detector,'judge_with_llm',AsyncMock(side_effect=error)):
            r=await detector.analyze_files([('x','print(1)')])
        self.assertFalse(r['llm_used'])
        self.assertEqual(r['judge_status'],'invalid API key')
        self.assertEqual(r['overall_ai_score'],.5)
        self.assertNotIn('sensitive diagnostic',str(r))

    def test_invalid(self):
        for p in (None,True,float('nan'),2,-1,'0'):
            self.assertIsNone(llm_judge.clean({'ai_probability':p},'x'))
        marks=[dict(line=n,reason='why') for n in (0,-1,True,1,1,2,3)]
        self.assertEqual(len(llm_judge.clean(dict(ai_probability=.8,highlights=marks),'x\n ')['highlights']),1)

    def test_boundaries(self):
        self.assertEqual(detector.combine(0,{'ai_probability':.95},4),.5)
        self.assertEqual(detector.verdict(.42),'Leans human-written')
        self.assertEqual(detector.verdict(.58),'Leans AI-generated')
        self.assertEqual(detector.verdict(.5),'Uncertain / mixed')

    def test_local(self):
        code = 'def greet(name):\n    return name.title()\n' * 10
        with patch.object(detector, 'predict', return_value=.9):
            score, local = detector.score_file(code, 0, {'ai_probability':.5}, 20)
            self.assertEqual(local,.9)
            self.assertAlmostEqual(score,round(.7*.9+.3*detector.combine(0,{'ai_probability':.5},20),3))
            self.assertEqual(detector.score_file(code,0,None,20),(.9,.9))
        self.assertEqual(detector.score_file(code,0,None,2),(.5,None))
        with patch.object(detector,'predict',return_value=.65):
            self.assertEqual(detector.score_file(code,0,None,20),(.5,.65))

    def test_short_code(self):
        code = 'def first_available(items):\n    valid = [x for x in items if x]\n    return next(iter(valid), None)'
        with patch.object(detector, 'predict', return_value=.85):
            score,local=detector.score_file(code,0,{'ai_probability':.8},3)
            self.assertEqual(local,.85)
            self.assertGreater(score,.58)
            self.assertLess(score,.85)
            self.assertEqual(detector.score_file('a=1\nb=2\nc=3',0,{'ai_probability':.98},3),(.5,None))

    def test_model_coverage(self):
        from app.style_model import model
        from app.language import RULES
        self.assertEqual(set(model()['languages']),set(dict(RULES)))
        self.assertGreater(model()['short'],0)
