import streamlit as st
import requests
import pandas as pd

st.set_page_config(page_title="AI Resume Screening Demo", layout="wide")
st.title("AI Resume Screening Demo")

with st.sidebar:
    st.header("Settings")
    backend = st.text_input("Backend URL", "http://localhost:8000")
    st.caption("Ensure the FastAPI server is running.")

st.subheader("Job description")
with st.form("job_form"):
    title = st.text_input("Job title", "Machine Learning Engineer")
    description = st.text_area("Job description", height=160, placeholder="Paste the JD here...")
    required_skills = st.text_input("Required skills (comma-separated)", "python, numpy, pandas, sklearn, pytorch, nlp")
    nice = st.text_input("Nice to have (comma-separated)", "docker, aws, mlflow")
    target_exp = st.number_input("Target experience (years)", min_value=0, max_value=40, value=2)
    submit = st.form_submit_button("Set JD")
if submit:
    st.session_state["jd"] = {
        "title": title,
        "description": description,
        "required_skills": [s.strip() for s in required_skills.split(",") if s.strip()],
        "nice_to_have_skills": [s.strip() for s in nice.split(",") if s.strip()],
        "target_experience_years": int(target_exp),
    }
    st.success("Job description set")

st.subheader("Upload resumes")
files = st.file_uploader("Upload PDF/DOCX resumes", type=["pdf","docx"], accept_multiple_files=True)

c1, c2 = st.columns(2)
with c1:
    if st.button("Parse resumes"):
        if not files:
            st.warning("Please upload one or more resumes first.")
        else:
            mfiles = [("files", (f.name, f.getvalue(), "application/octet-stream")) for f in files]
            try:
                res = requests.post(f"{backend}/upload_resumes", files=mfiles, timeout=180)
                if res.ok:
                    parsed = res.json()
                    st.session_state["resumes"] = parsed.get("resumes", [])
                    st.success(f"Parsed {parsed.get('count', 0)} resumes")
                else:
                    st.error(res.text)
            except Exception as e:
                st.error(f"Upload error: {e}")
with c2:
    if st.button("Clear parsed resumes"):
        st.session_state.pop("resumes", None)
        st.info("Cleared parsed resumes")

st.subheader("Ranking")
if st.button("Score & Rank"):
    if "jd" not in st.session_state:
        st.error("Set the Job description first.")
    elif "resumes" not in st.session_state:
        st.error("Parse resumes first.")
    else:
        payload = {"jd": st.session_state["jd"], "resumes": st.session_state["resumes"]}
        try:
            res = requests.post(f"{backend}/score", json=payload, timeout=180)
            if res.ok:
                data = res.json()
                results = data.get("results", [])
                rows = []
                for idx, r in enumerate(results, start=1):
                    c = r.get("components", {})
                    rows.append({
                        "Rank": idx,
                        "Candidate Name / Resume Name": c.get("candidate_name") or r.get("resume_id","")[:12],
                        "Match Score (%)": c.get("match_score_pct", 0.0),
                        "Skill Match (%)": c.get("skill_match_pct", 0.0),
                        "Experience Match (%)": c.get("experience_match_pct", 0.0),
                        "Education Match (%)": c.get("education_match_pct", 0.0),
                        "Domain Fit": c.get("domain_fit", "general"),
                        "ATS Keywords Match (%)": c.get("ats_keywords_pct", 0.0),
                        "Soft Skills Score": c.get("soft_skills_pct", 0.0),
                        "Certifications & Achievements": ", ".join(c.get("certifications", [])[:6]),
                        "Red Flags (%)": c.get("red_flags_pct", 0.0),
                        "Resume Length & Readability": c.get("readability_pct", 0.0),
                        "Last Updated": c.get("last_updated",""),
                        "Diversity of Skills": c.get("diversity_pct", 0.0),
                        "Final Recommendation": c.get("final_recommendation","Review Manually"),
                    })
                if rows:
                    df = pd.DataFrame(rows)
                    st.dataframe(df, use_container_width=True, hide_index=True)
                else:
                    st.info("No results to display yet.")

                for r in results:
                    rid = r.get("resume_id", "")
                    with st.expander(f"{rid} — score {round(r.get('overall_score',0.0),3)}"):
                        st.write("Components:", r.get("components", {}))
                        st.write("Matched skills:", ", ".join(r.get("matched_skills", [])[:40]))
                        st.write("Missing must‑haves:", ", ".join(r.get("missing_skills", [])[:40]))
                        flags = r.get("red_flags", [])
                        if flags:
                            st.error("Red flags: " + "; ".join(flags))
            else:
                st.error(res.text)
        except Exception as e:
            st.error(f"Scoring error: {e}")

with st.expander("Session data"):
    st.json({
        "backend": backend,
        "jd_set": "jd" in st.session_state,
        "resumes_count": len(st.session_state.get("resumes", []))
    })
