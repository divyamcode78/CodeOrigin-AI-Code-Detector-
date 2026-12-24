import asyncio,json,httpx,sys
from pathlib import Path
from app.llm_judge import judge_batch
from app.config import settings

if not settings.gemini_key:
    raise SystemExit("Set GEMINI_API_KEY in the project .env")
async def main():
    samples=json.load(open('samples.json'))
    for offset in range(0,100,10):
        dest=Path(f'batch{offset}.json')
        if dest.exists():continue
        for attempt in range(3):
            try:
                results=await judge_batch([s['code'] for s in samples[offset:offset+10]])
                if all(results):
                    dest.write_text(json.dumps(results))
                    print(offset,'complete',flush=True)
                    break
                print('incomplete',offset,flush=True)
            except httpx.HTTPStatusError as e:
                print(e.response.status_code,e.response.json()['error']['status'],flush=True)
                if e.response.status_code==400:raise SystemExit(1)
            except httpx.HTTPError as e:print(type(e).__name__,flush=True)
            await asyncio.sleep(25)
        else:raise SystemExit(1)
        await asyncio.sleep(7)
asyncio.run(main())
