"""Resume parsing, ATS scoring and improvement suggestions."""
import re, io

SKILLS = {
    "python","java","javascript","typescript","c++","c#","sql","mysql","postgresql","mongodb","html","css","react",
    "angular","node.js","django","flask","fastapi","streamlit","spring","git","docker","kubernetes","aws","azure","gcp",
    "linux","machine learning","deep learning","nlp","tensorflow","pytorch","scikit-learn","pandas","numpy",
    "data analysis","data visualization","power bi","tableau","excel","rest api","api","sqlite","testing","agile",
    "communication","leadership","problem solving","figma","ui/ux","seo","marketing","sales","accounting","java script",
}
ACTION_VERBS = {"developed","built","designed","implemented","led","created","improved","optimized","managed","launched",
                "analyzed","automated","delivered","reduced","increased","collaborated","engineered","deployed"}
SECTIONS = {
    "Summary / Objective": ["summary","objective","profile"],
    "Education": ["education","academic"],
    "Experience / Internships": ["experience","internship","employment"],
    "Skills": ["skills","technologies"],
    "Projects": ["projects","project"],
}

def extract_text(uploaded):
    name = uploaded.name.lower()
    data = uploaded.read()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages)
    if name.endswith(".docx"):
        import docx
        return "\n".join(p.text for p in docx.Document(io.BytesIO(data)).paragraphs)
    return data.decode("utf-8", errors="ignore")

def extract_skills(text):
    low = text.lower()
    return sorted(s for s in SKILLS if re.search(r"(?<![\w+#.])" + re.escape(s) + r"(?![\w+#])", low))

def ats_check(text, job_description=""):
    low, words = text.lower(), text.split()
    checks = []  # (label, passed, points, tip)
    def add(label, ok, pts, tip): checks.append((label, ok, pts, tip))

    add("Email address", bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)), 8, "Add a professional email address.")
    add("Phone number", bool(re.search(r"(\+?\d[\d\s-]{8,13}\d)", text)), 7, "Include a phone number.")
    add("LinkedIn / GitHub link", ("linkedin" in low or "github" in low), 5, "Add your LinkedIn or GitHub profile link.")
    for sec, keys in SECTIONS.items():
        add(f"{sec} section", any(k in low for k in keys), 8, f"Add a clearly titled '{sec}' section.")
    add("Length (250–900 words)", 250 <= len(words) <= 900, 10,
        "Aim for 1 page (fresher) to 2 pages. Currently " + str(len(words)) + " words.")
    verbs = [v for v in ACTION_VERBS if v in low]
    add("Action verbs (3+)", len(verbs) >= 3, 8, "Start bullets with verbs like Built, Developed, Optimized.")
    add("Quantified achievements", len(re.findall(r"\d+\s?(%|\+|x|users|projects|students)", low)) >= 2, 8,
        "Add numbers: 'Reduced search time by 40%', 'Managed 500+ book records'.")
    skills = extract_skills(text)
    add("Technical skills (5+)", len(skills) >= 5, 10, "List more relevant skills in a Skills section.")

    missing = []
    if job_description.strip():
        jd_sk = extract_skills(job_description)
        jd_words = {w for w in re.findall(r"[a-zA-Z+#.]{4,}", job_description.lower())}
        matched = [s for s in jd_sk if s in skills]
        missing = [s for s in jd_sk if s not in skills]
        ratio = len(matched) / max(1, len(jd_sk))
        add(f"Job keyword match ({len(matched)}/{len(jd_sk)})", ratio >= 0.6, 15,
            "Add missing keywords naturally: " + (", ".join(missing) or "—"))
    total = sum(p for _, _, p, _ in checks)
    got = sum(p for _, ok, p, _ in checks if ok)
    score = round(got / total * 100)
    return {"score": score, "checks": checks, "skills": skills, "missing": missing, "words": len(words)}
