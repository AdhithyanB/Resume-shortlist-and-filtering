from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from typing import List
from app.models import JobDescription, ResumeParsed, ScoreResult, RankedResult
from app.services.parsing import parse_resume
from app.services.scoring import compute_scores
from app.services.flags import red_flags
from app.db import init_db, insert_resume

app = FastAPI(title="AI Resume Screening Demo")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    init_db()

@app.post("/upload_resumes")
async def upload_resumes(files: List[UploadFile] = File(...)):
    parsed = []
    for f in files:
        data = await f.read()
        r = parse_resume(f.filename, data)
        insert_resume(r)
        parsed.append(r)
    return {"count": len(parsed), "resumes": parsed}

@app.post("/score", response_model=RankedResult)
async def score(jd: JobDescription, resumes: List[ResumeParsed]):
    results = []
    for r in resumes:
        s = compute_scores(r.dict(), jd.dict())
        flags = red_flags(r.raw_text)
        results.append(ScoreResult(
            resume_id=r.id,
            overall_score=s["overall_score"],
            components=s["components"],
            red_flags=flags,
            matched_skills=s["matched_skills"],
            missing_skills=s["missing_skills"]
        ))
    results = sorted(results, key=lambda x: x.overall_score, reverse=True)
    return RankedResult(job=jd, results=results)
