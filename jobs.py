"""Resume-based job recommendations: built-in catalogue + live listings (Remotive API)."""
import requests

CATALOGUE = [
    ("Python Developer Intern", "Open to fresher", ["python","sql","git","flask","django"]),
    ("Data Analyst Intern", "Remote / Hybrid", ["sql","excel","power bi","tableau","python","data analysis"]),
    ("Machine Learning Intern", "Remote", ["python","machine learning","pandas","numpy","scikit-learn","tensorflow"]),
    ("Frontend Developer Intern", "Remote / Hybrid", ["html","css","javascript","react","git"]),
    ("Full-Stack Developer", "Hybrid", ["javascript","node.js","react","sql","mongodb","rest api"]),
    ("Java Backend Developer", "On-site", ["java","spring","sql","mysql","rest api"]),
    ("Cloud / DevOps Intern", "Remote", ["aws","docker","linux","git","kubernetes"]),
    ("UI/UX Design Intern", "Remote", ["figma","ui/ux","html","css","communication"]),
    ("QA / Test Engineer", "Hybrid", ["testing","python","java","sql","agile"]),
    ("Digital Marketing Intern", "Remote", ["seo","marketing","communication","excel"]),
]

def recommend(skills, top=6):
    out = []
    for title, mode, req in CATALOGUE:
        hit = [s for s in req if s in skills]
        if hit:
            out.append({"title": title, "mode": mode, "match": round(len(hit) / len(req) * 100),
                        "have": hit, "need": [s for s in req if s not in skills]})
    return sorted(out, key=lambda j: -j["match"])[:top]

def live_jobs(query, limit=8):
    """Live remote listings. Returns [] if the API is unreachable."""
    try:
        r = requests.get("https://remotive.com/api/remote-jobs", params={"search": query, "limit": limit}, timeout=8)
        return [{"title": j["title"], "company": j["company_name"], "location": j.get("candidate_required_location", ""),
                 "url": j["url"], "type": j.get("job_type", "")} for j in r.json().get("jobs", [])][:limit]
    except Exception:
        return []
