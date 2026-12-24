from .insights import inspect_source
import asyncio
from .language import detect
from .style_model import predict
import math
from .analyzer import AI_PHRASES, BROAD_EXCEPT

from .config import settings
from .analyzer import extract_features, heuristic_score
from .llm_judge import judge_with_llm

MAX_LLM_FILES = 60  # cost control: judge the largest files only
NOTE = "Style can suggest an origin, but cannot establish who wrote the code."


def verdict(score: float) -> str:
    if score >= 0.58:
        return "Leans AI-generated"
    if score <= 0.42:
        return "Leans human-written"
    return "Uncertain / mixed"


def combine(h, j, lines):
    # L2 logistic regression on 40 balanced CodeMirage samples. See benchmark/fit.py.
    if not j or lines < 5:
        return 0.5
    return review_score(h, j)


def review_score(h, j):
    z = 0.37874 + 0.99394 * (2 * j["ai_probability"] - 1) + 0.44680 * (2 * h)
    return round(1 / (1 + math.exp(-z)), 3)


def score_file(code, h, j, count):
    prior = combine(h, j, count)
    size = len(code.strip())
    if count < 3 or size < 65:
        if count >= 2 and size >= 40 and j:
            local = predict(code.strip())
            if (local >= .9 and j["ai_probability"] >= .9) or (local <= .1 and j["ai_probability"] <= .1):
                return round(.5 + .35*(local-.5),3), local
        return .5, None
    local = predict(code.strip()[:4200])
    if j is None:
        # Only make a local-only decision for strong evidence.
        return (local if local <= .2 or local >= .8 else .5), local
    if size < 250 or count < 5:
        # Shrink the local estimate for low-context snippets. Keep the
        # Gemini contribution even when the legacy formula abstains.
        blended = .7*local + .3*review_score(h, j)
        return round(.5 + .8*(blended-.5), 3), local
    return round(.70 * local + .30 * prior, 3), local


def evidence(code, j, feats, h, local):
    lines = code[:12000].splitlines()
    marks = {m["line"]: dict(m) for m in (j or {}).get("highlights", [])}
    for n, text in enumerate(lines, 1):
        if len(marks) >= 4:
            break
        if AI_PHRASES.search(text):
            marks.setdefault(n, {"line": n, "reason": "Tutorial-style wording also occurs in human documentation."})
        elif BROAD_EXCEPT.search(text) and feats and feats["broad_except"] >= 2:
            marks.setdefault(n, {"line": n, "reason": "Repeated broad exception handling may be boilerplate."})
    for n, mark in marks.items():
        mark["excerpt"] = lines[n-1].strip()[:240]
    if local is None:
        text = "Insufficient evidence for this short snippet. Try a longer excerpt."
    elif not j:
        text = "Gemini was unavailable. The local model only issues a verdict at 20% or lower or 80% or higher."
    else:
        if len(code.strip()) < 65 or feats["lines"] < 3:
            text = "Very short snippet. Both models strongly agree. The local score is shrunk 65% toward neutral."
        elif len(code.strip()) < 250 or feats["lines"] < 5:
            text = "Short snippet. The local model contributes 70% and Gemini with style rules 30%. Limited context moves the score 20% closer to neutral."
        else:
            text = "The local model weighs code layout and token patterns (70%). Gemini and style rules contribute 30%."
        text += " Scores above 42% and below 58% are uncertain."
        if h == 0:
            text += " No local style rules fired. This alone does not establish human authorship."
    if local is not None and len(code.strip()) > 4200:
        text += " The local model reviewed the first 4,200 characters."
    if len(code)>12000 and j:
        text += " Gemini reviewed only the first 12,000 characters."
    return text, list(marks.values())


async def analyze_files(files: list[tuple[str, str]], git: dict | None = None, private: bool = False) -> dict:
    llm_targets = {p for p, _ in sorted(files, key=lambda x: len(x[1]), reverse=True)[:MAX_LLM_FILES]}
    sem = asyncio.Semaphore(5)

    async def one(path: str, code: str) -> dict:
        feats = extract_features(code)
        h = heuristic_score(feats)
        j = None
        status = "not configured" if not settings.gemini_key else "file limit"
        if private:
            status = "off"
        elif path in llm_targets:
            async with sem:
                try:
                    j = await judge_with_llm(path, code)
                    if j:
                        status = "completed"
                    elif settings.gemini_key:
                        status = "invalid response"
                except Exception as exc:
                    status = {401: "invalid API key", 403: "access denied", 400: "request or billing error",
                              404: "model unavailable", 429: "rate limited"}.get(getattr(getattr(exc, "response", exc), "status_code", None), "service unavailable")
        count = feats["lines"] if feats else 0
        ai, local = score_file(code, h, j, count)
        explanation, highlights = evidence(code, j, feats, h, local)
        language = detect(code, path, j)
        if private:
            explanation = explanation.replace("Gemini was unavailable.", "Local-only mode.")
        return {"insights": inspect_source(code, language), "file": path, "language": language, "lines": feats["lines"] if feats else 0, "ai_score": ai, "local_score": local,
                "highlights": highlights, "explanation": explanation, "heuristic_score": h, "llm": j, "judge_status": status}

    results = await asyncio.gather(*(one(p, c) for p, c in files))
    total_lines = sum(r["lines"] for r in results)
    overall = round(sum(r["ai_score"] * r["lines"] for r in results) / total_lines, 3) if total_lines else 0.5

    return {
        "judge_status": next((r["judge_status"] for r in results if not r["llm"]), "completed"),
        "judge_model": settings.judge_model if settings.gemini_key and not private else None,
        "overall_ai_score": overall,
        "verdict": verdict(overall),
        "note": NOTE,
        "files_analyzed": len(results),
        "llm_used": any(r["llm"] for r in results),
        "git": git or {},
        "files": sorted(results, key=lambda r: r["ai_score"], reverse=True),
    }
