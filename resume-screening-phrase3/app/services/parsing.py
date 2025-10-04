import re, io, uuid
import pdfplumber
from docx import Document
from typing import Dict
from app.utils import unique_preserve_order

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(\+?\d[\d\s\-()]{8,}\d)")

def read_pdf_bytes(file_bytes: bytes) -> str:
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        return "\n".join([page.extract_text() or "" for page in pdf.pages])

def read_docx_bytes(file_bytes: bytes) -> str:
    bio = io.BytesIO(file_bytes)
    doc = Document(bio)
    return "\n".join([p.text for p in doc.paragraphs])

def detect_format(filename: str) -> str:
    low = filename.lower()
    if low.endswith(".pdf"): return "pdf"
    if low.endswith(".docx"): return "docx"
    return "txt"

def basic_extract_entities(text: str) -> Dict:
    email = EMAIL_RE.findall(text)
    phone = PHONE_RE.findall(text)
    name = None
    first_line = text.strip().splitlines()[:1]
    if first_line and 1 <= len(first_line[0].split()) <= 6:
        name = first_line[0].strip()
    return {"name": name, "email": email[0] if email else None, "phone": phone[0] if phone else None}

def split_sections(text: str) -> Dict[str, str]:
    lower = text.lower()
    sections = {}
    labels = {
        "experience": ["experience", "work history", "employment"],
        "education": ["education", "academics"],
        "skills": ["skills", "technical skills", "tooling"]
    }
    positions = []
    for key, keys in labels.items():
        found = [lower.find(k) for k in keys if lower.find(k) >= 0]
        if found:
            positions.append((min(found), key))
    positions.sort()
    for i, (pos, key) in enumerate(positions):
        end = positions[i+1][0] if i+1 < len(positions) else len(text)
        sections[key] = text[pos:end]
    return sections

def parse_resume(filename: str, data: bytes) -> Dict:
    fmt = detect_format(filename)
    text = read_pdf_bytes(data) if fmt=="pdf" else read_docx_bytes(data) if fmt=="docx" else data.decode("utf-8", errors="ignore")
    ents = basic_extract_entities(text)
    sections = split_sections(text)
    skills = []
    if "skills" in sections:
        parts = re.split(r"[,\n;/]", sections["skills"])
        skills = [s.strip().lower() for s in parts if len(s.strip())>1][:200]
    years = 0.0
    for m in re.findall(r"(20\d{2}|19\d{2})\s*[-–]\s*(20\d{2}|present|now)", text.lower()):
        try:
            start = int(m[0])
            end = 2025 if m[1] in ["present","now"] else int(m[1])
            if end >= start:
                years += max(0, end-start)
        except:
            pass
    return {
        "id": str(uuid.uuid4()),
        "name": ents["name"],
        "email": ents["email"],
        "phone": ents["phone"],
        "total_experience_years": round(years,1) if years>0 else None,
        "education": [],
        "work_experience": [],
        "skills": unique_preserve_order(skills)[:100],
        "raw_text": text
    }
