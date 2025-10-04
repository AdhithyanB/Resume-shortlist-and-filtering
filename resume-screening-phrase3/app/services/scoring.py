from typing import Dict, List
import re
from app.services.nlp import (
    bag_of_skills_match,
    semantic_similarity,
    jd_features,
    extract_skills_spacy,
)

def pct(x: float) -> float:
    return round(max(0.0, min(1.0, float(x))) * 100.0, 1)

def text_readability_score(text: str) -> float:
    lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
    if not lines:
        return 0.3
    avg_len = sum(len(l) for l in lines) / max(1, len(lines))
    headings = sum(1 for l in lines if l.isupper() or l.endswith(":"))
    density = len(lines) / max(1, len((text or "")) / 60)
    score = 0.6 if avg_len < 110 else 0.4
    score += min(0.2, headings * 0.01)
    score += min(0.2, density * 0.02)
    return max(0.0, min(1.0, score))

def extract_name(text: str) -> str:
    first = (text or "").strip().splitlines()[:3]
    cand = " ".join(first)[:120]
    m = re.search(r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})", cand)
    return m.group(1) if m else ""

def detect_domain(text: str) -> str:
    t = (text or "").lower()
    domains = {
        "fintech": ["fintech","bank","payments","trading","risk","credit"],
        "healthcare": ["healthcare","clinical","patient","medical","pharma","hl7"],
        "ecommerce": ["ecommerce","retail","catalog","shopify","marketplace"],
        "ai": ["nlp","cv","llm","ml","deep learning","transformer","rag"],
        "cloud": ["aws","azure","gcp","kubernetes","k8s","docker"],
        "ads": ["ads","adtech","campaign","ctr","cvr","bid","auction"],
    }
    best, best_hits = "general", 0
    for d, cues in domains.items():
        hits = sum(1 for c in cues if c in t)
        if hits > best_hits:
            best, best_hits = d, hits
    return best

def ats_keywords_score(resume_tokens: List[str], jd_tokens: List[str]) -> float:
    if not jd_tokens:
        return 0.5
    have = sum(1 for k in jd_tokens if k in resume_tokens)
    return have / max(1, len(jd_tokens))

def soft_skills_score(text: str) -> float:
    cues = ["communication","collaborat","lead","mento","stakeholder","present","team","ownership","initiative","cross-functional"]
    t = (text or "").lower()
    hits = sum(1 for c in cues if c in t)
    return max(0.0, min(1.0, hits / 8.0))

def certifications_extract(text: str) -> List[str]:
    t = (text or "")
    pats = ["aws certified", "azure", "gcp", "pmp", "scrum", "coursera", "udacity", "deeplearning.ai", "oracle", "databricks", "snowflake"]
    found = []
    for p in pats:
        if re.search(re.escape(p), t, flags=re.I):
            found.append(p)
    return sorted(set(found))[:6]

def resume_last_updated(text: str) -> str:
    years = re.findall(r"(20\d{2})", text or "")
    return max(years) if years else ""

def diversity_of_skills(resume_skills: List[str]) -> float:
    bases = set([re.sub(r"[^a-z0-9]+"," ", s).split()[0] if s else "" for s in resume_skills])
    count = len([b for b in bases if b])
    return max(0.0, min(1.0, count / 20.0))

def compute_scores(resume: Dict, jd: Dict) -> Dict:
    text = resume.get("raw_text","") or ""
    name = resume.get("name") or extract_name(text)

    resume_skills = set([*(resume.get("skills") or []), *extract_skills_spacy(text)])
    req, nice, jd_phrases = jd_features(jd.get("description",""), jd.get("required_skills",[]), jd.get("nice_to_have_skills",[]))
    matched_req, missing_req = bag_of_skills_match(list(resume_skills), list(req))
    matched_nice, _ = bag_of_skills_match(list(resume_skills), list(nice))

    must_have_cov = 0.0 if len(req)==0 else len(matched_req)/len(req)
    nice_cov = 0.0 if len(nice)==0 else len(matched_nice)/len(nice)
    skill_match = 0.8*must_have_cov + 0.2*nice_cov

    sim = semantic_similarity(" ".join(list(resume_skills))[:1500], (jd.get("description") or "")[:1500])

    exp_years = float(resume.get("total_experience_years") or 0.0)
    target_exp = float(jd.get("target_experience_years") or 0.0)
    exp_align = min(1.0, exp_years/target_exp) if target_exp>0 else 1.0

    edu_match = 1.0 if re.search(r"\b(bachelor|master|phd|btech|be|mtech|ms)\b", text, flags=re.I) else 0.4
    domain = detect_domain(text)
    tokens = re.findall(r"[a-zA-Z0-9#+.]{3,}", text.lower())
    ats_score = ats_keywords_score(tokens, [*list(req), *list(nice)])
    soft_score = soft_skills_score(text)
    certs = certifications_extract(text)
    readability = text_readability_score(text)
    last_updated = resume_last_updated(text)
    diversity = diversity_of_skills(list(resume_skills))

    red_flags_cnt = 0
    red_flags_ratio = max(0.0, min(1.0, red_flags_cnt/5.0))

    must_have_penalty = 0.15 if missing_req else 0.0
    base = 0.45*skill_match + 0.2*sim + 0.15*exp_align + 0.05*edu_match + 0.05*soft_score + 0.05*readability + 0.05*diversity
    overall = max(0.0, min(1.0, base - must_have_penalty - 0.05*red_flags_ratio + 0.05*min(1.0, len(certs)/3.0)))

    components = {
        "candidate_name": name or "",
        "match_score_pct": pct(overall),
        "skill_match_pct": pct(skill_match),
        "experience_match_pct": pct(exp_align),
        "education_match_pct": pct(edu_match),
        "domain_fit": domain,
        "ats_keywords_pct": pct(ats_score),
        "soft_skills_pct": pct(soft_score),
        "certifications": certs,
        "red_flags_pct": pct(red_flags_ratio),
        "readability_pct": pct(readability),
        "last_updated": last_updated,
        "diversity_pct": pct(diversity),
        "final_recommendation": ("Shortlist" if overall>=0.75 and must_have_penalty==0.0 else "Review Manually" if overall>=0.45 else "Reject"),
        "must_have_coverage": round(must_have_cov,4),
        "nice_to_have_coverage": round(nice_cov,4),
        "semantic_similarity": round(sim,4),
        "experience_alignment": round(exp_align,4)
    }

    return {
        "overall_score": round(float(overall),4),
        "components": components,
        "matched_skills": sorted(set(list(matched_req)+list(matched_nice))),
        "missing_skills": sorted(set(list(missing_req)))
    }
