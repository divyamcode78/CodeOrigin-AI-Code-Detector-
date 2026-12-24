"""Run from the project root. --live sends six public/synthetic snippets to Google."""
import argparse
import ast
import asyncio
from pathlib import Path

from app import detector
from app.config import settings

GENERATED = {
    "bisect_left": '''def bisect_left(a, x, lo=0, hi=None):
    """Find the first position where x could be inserted in sorted a."""
    if lo < 0:
        raise ValueError("lo must be nonnegative")
    if hi is None:
        hi = len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo''',
    "heappush": '''def heappush(heap, item):
    heap.append(item)
    index = len(heap) - 1
    while index:
        parent = (index - 1) // 2
        if heap[parent] <= item:
            break
        heap[index] = heap[parent]
        index = parent
    heap[index] = item''',
    "indent": '''def indent(text, prefix, predicate=None):
    """Add a prefix to each selected line, preserving line endings."""
    lines = text.splitlines(keepends=True)
    if predicate is None:
        predicate = lambda line: bool(line.strip())
    return "".join(prefix + line if predicate(line) else line for line in lines)''',
}


async def compare(live, stdlib):
    if live and not settings.gemini_key:
        raise SystemExit("Missing GEMINI_API_KEY. No live comparison ran.")
    if not live:
        async def offline(*args):
            return None
        detector.judge_with_llm = offline
    samples = []
    for module, name in zip(("bisect", "heapq", "textwrap"), GENERATED):
        source = (stdlib / (module + ".py")).read_text()
        func = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name)
        samples.extend([(name, "human", ast.get_source_segment(source, func)), (name, "AI", GENERATED[name])])
    print(settings.judge_model if live else "Local-only baseline")
    correct = uncertain = 0
    for name, origin, code in samples:
        if live and (name, origin, code) != samples[0]:
            await asyncio.sleep(6)
        result = await detector.analyze_files([("pasted_code.txt", code)])
        if live and not result["llm_used"]:
            raise SystemExit("Gemini unavailable: " + result["judge_status"] + ". Comparison incomplete.")
        score = result["overall_ai_score"]
        pred = "AI" if score >= .58 else "human" if score <= .42 else "uncertain"
        correct += pred == origin
        uncertain += pred == "uncertain"
        print(name, origin, score, pred, result["files"][0]["llm"] and result["files"][0]["llm"]["ai_probability"])
    print(f"{correct}/{len(samples)} correct, {uncertain} uncertain, {len(samples)-correct-uncertain} incorrect")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--stdlib", type=Path, default=Path("/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/lib/python3.9"))
    args = parser.parse_args()
    asyncio.run(compare(args.live, args.stdlib))
