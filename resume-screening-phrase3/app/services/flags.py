import re

def detect_gaps(text: str):
    years = sorted(set([int(y) for y in re.findall(r"(20\d{2}|19\d{2})", text)]))
    gaps = []
    for i in range(1, len(years)):
        if years[i] - years[i-1] > 2:
            gaps.append(f"Gap between {years[i-1]} and {years[i]}")
    return gaps

def detect_keyword_stuffing(text: str):
    tokens = re.findall(r"[A-Za-z#\+\.]{2,}", text.lower())
    from collections import Counter
    c = Counter(tokens)
    stuffed = [t for t,f in c.items() if f>30 and t not in ["and","the","of"]]
    return [f"Possible keyword stuffing: {', '.join(stuffed[:10])}"] if stuffed else []

def detect_title_inflation(text: str):
    suspicious = []
    if re.search(r"intern|trainee", text.lower()) and re.search(r"senior|lead|architect", text.lower()):
        suspicious.append("Title inconsistency: junior and senior cues together")
    return suspicious

def detect_education_mismatch(text: str):
    if "bachelor" not in text.lower() and "master" not in text.lower() and "phd" not in text.lower():
        return ["No degree keywords found"]
    return []

def red_flags(text: str):
    return detect_gaps(text) + detect_keyword_stuffing(text) + detect_title_inflation(text) + detect_education_mismatch(text)
