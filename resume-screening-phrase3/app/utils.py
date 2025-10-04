import re
from typing import List

SAFE_TOKEN_RE = re.compile(r"[A-Za-z0-9#+._-]{2,}")

def normalize_skill(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"\s+", " ", s)
    return s

def unique_preserve_order(items: List[str]) -> List[str]:
    seen = set()
    out = []
    for x in items:
        if x is None:
            continue
        x2 = x if isinstance(x, str) else str(x)
        if x2 not in seen:
            seen.add(x2); out.append(x2)
    return out

def safe_tokens(text: str) -> List[str]:
    return SAFE_TOKEN_RE.findall(text or "")
