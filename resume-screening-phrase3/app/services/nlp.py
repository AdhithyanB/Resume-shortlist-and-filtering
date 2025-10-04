import re
import spacy
from rapidfuzz import fuzz
from sentence_transformers import SentenceTransformer, util

nlp = spacy.load("en_core_web_sm")
embed_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def normalize_tokens(items):
    return [re.sub(r"[^a-z0-9#+. ]","", i.lower()).strip() for i in items if i and len(i.strip())>0]

def extract_skills_spacy(text: str):
    doc = nlp(text)
    noun_chunks = set([c.text.strip().lower() for c in doc.noun_chunks if 2 <= len(c.text.strip()) <= 60])
    cues = [
        "python","pandas","numpy","sklearn","pytorch","tensorflow","nlp",
        "docker","kubernetes","aws","gcp","azure","sql","spark","hadoop",
        "airflow","mlflow","spacy","transformers","bert","llm","grpc","rest",
        "linux","git","langchain","rag","vector","elasticsearch","databricks"
    ]
    skills = set()
    for c in noun_chunks:
        if any(k in c for k in cues):
            skills.add(c)
    return list(skills)[:100]

def jd_features(jd_text: str, required: list, nice: list):
    req = normalize_tokens(required)
    nice_norm = normalize_tokens(nice)
    jd_keyphrases = set([c.text.lower().strip() for c in nlp(jd_text).noun_chunks])
    return set(req), set(nice_norm), jd_keyphrases

def semantic_similarity(a: str, b: str) -> float:
    ea = embed_model.encode(a, convert_to_tensor=True, normalize_embeddings=True)
    eb = embed_model.encode(b, convert_to_tensor=True, normalize_embeddings=True)
    return float(util.cos_sim(ea, eb).cpu().item())

def bag_of_skills_match(resume_skills: list, jd_skills: list):
    matched, missing = [], []
    for s in jd_skills:
        best = max([fuzz.token_set_ratio(s, r) for r in resume_skills], default=0)
        if best >= 80:
            matched.append(s)
        else:
            missing.append(s)
    return list(set(matched)), list(set(missing))
