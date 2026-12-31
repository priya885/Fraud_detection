"""Community scam reports.

Job seekers report suspicious websites; every signed-in user can read the (anonymous) reports.
Privacy and abuse rules, enforced here:
  * Public data never includes who reported. Emails, phone numbers and links typed in comments are masked.
  * One report per user per website, at most MAX_PER_DAY reports a day, role 'user' only.
  * Well-known job platforms and companies verified by JobShield cannot be reported as a whole website.
  * Admins can hide abusive reports and confirm or dismiss a website; dismissed websites disappear from the public list.
"""
import re
from collections import Counter
import auth, companies, linkcheck

CATEGORIES = ["Asked me to pay money or a registration fee", "Fake company or fake job offer",
              "Asked for bank, ID or personal details (phishing)", "Contacted me only on WhatsApp or Telegram",
              "Pretending to be a real company", "Other"]
MAX_PER_DAY = 10
MAX_COMMENT = 500
_URL, _EMAIL, _PHONE = re.compile(r"https?://\S+|www\.\S+"), re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), re.compile(r"\+?\d[\d\s().-]{7,}\d")


def _conn():
    return auth._conn()


def _user_id(viewer):
    """Only job seekers (role 'user') may report. The role is re-checked in the database."""
    if not viewer:
        raise PermissionError("Please sign in as a job seeker to report a website.")
    with _conn() as c:
        row = c.execute("SELECT id FROM users WHERE id=? AND role='user'", (viewer.get("id"),)).fetchone()
    if not row:
        raise PermissionError("Only job seeker accounts can report websites.")
    return row["id"]


def mask(text):
    """Public view of a comment: hides links, emails and phone numbers."""
    return _PHONE.sub("[number hidden]", _EMAIL.sub("[email hidden]", _URL.sub("[link hidden]", text or ""))).strip()


def _shared(info):
    return info["reg"] in linkcheck.SHORTENERS or info["reg"] in linkcheck.FREE_HOSTS or info["host"] == "docs.google.com"


def make_key(info):
    """Reports are grouped per website. Shortener / free-hosting / form links are grouped per page, so one bad page never blames the whole service."""
    if info["is_ip"]:
        return info["host"]
    if _shared(info):
        return (info["host"] + info["path"].split("?")[0].rstrip("/"))[:120].lower()
    return info["reg"]


def _plain_url(u):
    return u.split("?")[0].split("#")[0]


def submit_report(viewer, url, category, comment=""):
    uid = _user_id(viewer)
    if category not in CATEGORIES:
        return False, "Please choose what kind of scam this is."
    comment = (comment or "").strip()
    if len(comment) > MAX_COMMENT:
        return False, f"Please keep the description under {MAX_COMMENT} characters."
    if category == "Other" and len(comment) < 10:
        return False, "Please describe what happened (at least 10 characters)."
    info, err = linkcheck.normalise(url)
    if err:
        return False, err
    if info["reg"] in linkcheck.TRUSTED and not _shared(info):
        return False, f"{info['reg']} is a well-known platform, so it cannot be reported as a whole website. Use the platform's own report button for the specific posting."
    key = make_key(info)
    with _conn() as c:
        if c.execute("SELECT 1 FROM companies WHERE status='approved' AND website_domain=?", (info["reg"],)).fetchone():
            return False, "This website belongs to a company verified by JobShield. If you believe it is fraudulent, please contact support."
        if c.execute("SELECT COUNT(*) FROM scam_reports WHERE user_id=? AND created_at >= datetime('now','-1 day')", (uid,)).fetchone()[0] >= MAX_PER_DAY:
            return False, f"You can send up to {MAX_PER_DAY} reports a day. Please try again tomorrow."
        try:
            c.execute("INSERT INTO scam_reports(user_id,key,url,category,comment) VALUES(?,?,?,?,?)", (uid, key, info["url"][:300], category, comment))
        except Exception:
            c.rollback()
            return False, "You have already reported this website."
    return True, "Thank you. Your report is now visible to other users."


def my_reports(viewer):
    uid = _user_id(viewer)
    with _conn() as c:
        rows = c.execute("SELECT id,key,url,category,comment,status,created_at FROM scam_reports WHERE user_id=? ORDER BY id DESC", (uid,)).fetchall()
    return [dict(r, url=_plain_url(r["url"])) for r in rows]


def withdraw(viewer, report_id):
    uid = _user_id(viewer)
    with _conn() as c:
        cur = c.execute("DELETE FROM scam_reports WHERE id=? AND user_id=?", (report_id, uid))
    return (True, "Your report was withdrawn.") if cur.rowcount else (False, "Report not found.")


def _group(rows, verdicts, raw=False):
    groups = {}
    for r in rows:
        g = groups.setdefault(r["key"], {"key": r["key"], "users": set(), "cats": Counter(), "latest": "", "url": _plain_url(r["url"]), "comments": []})
        g["users"].add(r["user_id"]); g["cats"][r["category"]] += 1
        g["latest"] = max(g["latest"], r["created_at"] or "")
        if (r["comment"] or "").strip() and len(g["comments"]) < 3:
            g["comments"].append(r["comment"].strip() if raw else mask(r["comment"]))
    out = []
    for g in groups.values():
        v = verdicts.get(g["key"])
        out.append({"key": g["key"], "count": len(g["users"]), "categories": g["cats"].most_common(), "latest": g["latest"][:10],
                    "example_url": g["url"], "comments": g["comments"], "verdict": v})
    return out


def public_sites(search="", sort="count"):
    """What every signed-in user sees: anonymous, masked, visible reports only, dismissed websites excluded."""
    with _conn() as c:
        rows = c.execute("SELECT user_id,key,url,category,comment,created_at FROM scam_reports WHERE status='visible' ORDER BY id DESC").fetchall()
        verdicts = {r["key"]: r["verdict"] for r in c.execute("SELECT key, verdict FROM scam_sites").fetchall()}
    sites = [s for s in _group(rows, verdicts) if s["verdict"] != "dismissed"]
    q = search.strip().lower()
    if q:
        sites = [s for s in sites if q in s["key"] or any(q in c.lower() for c, _ in s["categories"])]
    if sort == "newest":
        sites.sort(key=lambda s: s["latest"], reverse=True)
    else:
        sites.sort(key=lambda s: (s["verdict"] == "confirmed", s["count"], s["latest"]), reverse=True)
    return sites


def public_stats():
    sites = public_sites()
    return {"sites": len(sites), "reports": sum(s["count"] for s in sites), "confirmed": sum(1 for s in sites if s["verdict"] == "confirmed")}


# ------------------------------------------------------------------ admin
def _admin_id(viewer):
    return companies._admin_id(viewer)


def admin_sites(viewer):
    """All visible reports grouped per website, with unmasked comments (admins only)."""
    _admin_id(viewer)
    with _conn() as c:
        rows = c.execute("SELECT user_id,key,url,category,comment,created_at FROM scam_reports WHERE status='visible' ORDER BY id DESC").fetchall()
        verdicts = {r["key"]: r["verdict"] for r in c.execute("SELECT key, verdict FROM scam_sites").fetchall()}
    return sorted(_group(rows, verdicts, raw=True), key=lambda s: (s["count"], s["latest"]), reverse=True)


def admin_reports(viewer, status="visible", key=None):
    _admin_id(viewer)
    q = "SELECT r.id, r.key, r.url, r.category, r.comment, r.status, r.hidden_reason, r.created_at, u.username FROM scam_reports r LEFT JOIN users u ON u.id=r.user_id WHERE r.status=?"
    args = [status]
    if key:
        q += " AND r.key=?"; args.append(key)
    with _conn() as c:
        return [dict(r) for r in c.execute(q + " ORDER BY r.id DESC", args).fetchall()]


def hide_report(viewer, report_id, reason):
    admin_id = _admin_id(viewer)
    if len((reason or "").strip()) < 3:
        return False, "Please give a reason for hiding the report."
    with _conn() as c:
        cur = c.execute("UPDATE scam_reports SET status='hidden', hidden_by=?, hidden_reason=? WHERE id=? AND status='visible'", (admin_id, reason.strip(), report_id))
    return (True, "Report hidden from other users.") if cur.rowcount else (False, "Report not found.")


def restore_report(viewer, report_id):
    _admin_id(viewer)
    with _conn() as c:
        cur = c.execute("UPDATE scam_reports SET status='visible', hidden_by=NULL, hidden_reason=NULL WHERE id=? AND status='hidden'", (report_id,))
    return (True, "Report restored.") if cur.rowcount else (False, "Report not found.")


def set_site_verdict(viewer, key, verdict, note=""):
    """verdict: 'confirmed' (shown as a confirmed scam), 'dismissed' (hidden from the public list) or None (clear the decision)."""
    admin_id = _admin_id(viewer)
    if verdict not in ("confirmed", "dismissed", None):
        return False, "Invalid decision."
    with _conn() as c:
        if verdict is None:
            c.execute("DELETE FROM scam_sites WHERE key=?", (key,))
        else:
            c.execute("INSERT INTO scam_sites(key,verdict,note,admin_id) VALUES(?,?,?,?) ON CONFLICT(key) DO UPDATE SET verdict=excluded.verdict, note=excluded.note, admin_id=excluded.admin_id, decided_at=CURRENT_TIMESTAMP",
                      (key, verdict, (note or "").strip(), admin_id))
    return True, {"confirmed": "Marked as a confirmed scam. Users will see this label.", "dismissed": "Dismissed. The website no longer appears in the public list.", None: "Decision cleared."}[verdict]


def counts(viewer):
    _admin_id(viewer)
    with _conn() as c:
        vis = c.execute("SELECT COUNT(*) FROM scam_reports WHERE status='visible'").fetchone()[0]
        hid = c.execute("SELECT COUNT(*) FROM scam_reports WHERE status='hidden'").fetchone()[0]
    return {"visible": vis, "hidden": hid, "sites": len(admin_sites(viewer))}
