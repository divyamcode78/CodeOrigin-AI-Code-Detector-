import re
from statistics import pstdev

GENERIC_NAMES = {"data", "result", "results", "temp", "tmp", "value", "item", "items", "obj",
                 "res", "response", "output", "info", "helper", "process_data", "handle_data"}
AI_PHRASES = re.compile(
    r"\b(here'?s (a|an|the)|this (function|method|class) (is responsible|handles)|"
    r"example usage|time complexity|gracefully|robust|comprehensive)\b", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
IDENT = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
DEF = re.compile(r"^\s*(?:async\s+)?(?:def|function|func|fn)\s+\w+", re.M)
COMMENT = re.compile(r"^\s*(#|//)")
BROAD_EXCEPT = re.compile(r"except\s*(Exception)?\s*:")


def extract_features(code: str) -> dict | None:
    lines = [l for l in code.splitlines() if l.strip()]
    if not lines:
        return None
    idents = IDENT.findall(code)
    defs = len(DEF.findall(code))
    lens = [len(l) for l in lines]
    return {
        "lines": len(lines),
        "comment_ratio": sum(bool(COMMENT.match(l)) for l in lines) / len(lines),
        "docstring_per_def": (code.count('"""') + code.count("'''")) / 2 / defs if defs else 0,
        "generic_name_ratio": sum(i.lower() in GENERIC_NAMES for i in idents) / max(len(idents), 1),
        "ai_phrase_hits": len(AI_PHRASES.findall(code)),
        "emoji_count": len(EMOJI.findall(code)),
        "line_len_stdev": pstdev(lens) if len(lens) > 1 else 0,
        "broad_except": len(BROAD_EXCEPT.findall(code)),
    }


def heuristic_score(f: dict | None) -> float:
    """Hand-tuned weights. Calibrate against a labeled dataset before trusting them."""
    if f is None:
        return 0.5
    s = 0.0
    s += min(0.3, 0.1 * f["ai_phrase_hits"])
    if f["docstring_per_def"] >= 0.9 and f["lines"] >= 40:
        s += 0.15
    if f["generic_name_ratio"] > 0.12:
        s += 0.15
    if f["comment_ratio"] > 0.25:
        s += 0.10
    if f["emoji_count"]:
        s += 0.10
    if f["lines"] >= 40 and f["line_len_stdev"] < 12:
        s += 0.10
    if f["broad_except"] >= 2:
        s += 0.05
    return round(min(s, 1.0), 3)
