"""Automatic background checks shown to the admin while reviewing a company. They assist the decision; they never decide it."""
import re
import companies, detector, linkcheck

CIN = re.compile(r"[LU]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}")                 # Corporate Identification Number (21 characters)
GSTIN = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]")          # GST number (15 characters)
LLPIN = re.compile(r"[A-Z]{3}-\d{4}")                                    # LLP identification number


def run_checks(viewer, c, live=False):
    """Returns a list of {status: pass|warn|fail|info, label, detail}. Needs an admin viewer."""
    out = []
    add = lambda status, label, detail: out.append({"status": status, "label": label, "detail": detail})

    email = c.get("email") or ""
    edom = linkcheck.registered_domain(email.split("@")[-1].lower()) if "@" in email else ""
    import re as _re
    if _re.fullmatch(detector.FREE_MAIL, email.lower()):
        add("fail", "Official email", f"Uses a free email provider ({edom}). A real company normally uses its own domain.")
    elif edom and edom == c.get("website_domain"):
        add("pass", "Official email", f"Email domain ({edom}) matches the company website.")
    else:
        add("warn", "Official email", f"Email domain ({edom or 'unknown'}) differs from the website domain ({c.get('website_domain')}).")

    r = linkcheck.analyse(c.get("website") or "", live=live)
    if r.get("error"):
        add("warn", "Website link check", r["error"])
    else:
        top = " ".join(m for lvl, m in r["reasons"] if lvl in ("high", "med"))[:260]
        st = {"Looks Genuine": "pass", "Suspicious": "warn", "Likely FAKE": "fail"}[r["verdict"]]
        extra = f" Domain age: {r['age_days']} days." if r.get("age_days") is not None else ""
        add(st, "Website link check", f"Risk {r['score']}/100 ({r['verdict']}). {top}{extra}".strip())

    reg = c.get("registration_no") or ""
    kind = "CIN" if CIN.fullmatch(reg) else "GSTIN" if GSTIN.fullmatch(reg) else "LLPIN" if LLPIN.fullmatch(reg) else None
    if kind:
        add("info", "Registration number", f"{reg} has a valid {kind} format. This is a format check only; confirm it on the official government portal.")
    else:
        add("warn", "Registration number", f"{reg} does not match a CIN, GSTIN or LLPIN format. Confirm it on the official government portal.")

    hits = companies.scam_hits((c.get("name") or "") + " " + (c.get("description") or ""))
    add("fail" if hits else "pass", "Profile wording", ("Scam-style wording found: " + ", ".join(hits)) if hits else "No scam-style wording in the company name or description.")

    related = companies.find_related(viewer, c)
    if any(x["status"] == companies.DECLINED for x in related):
        add("fail", "Duplicate / repeat applicant", "; ".join(f"{x['name']} (declined): {x['why']}" for x in related if x["status"] == companies.DECLINED))
    elif related:
        add("warn", "Duplicate / repeat applicant", "; ".join(f"{x['name']} ({x['status']}): {x['why']}" for x in related))
    else:
        add("pass", "Duplicate / repeat applicant", "No other application shares this registration number, website or email domain.")

    add("pass" if c.get("has_doc") else "warn", "Supporting document", f"Uploaded: {c.get('doc_name')}" if c.get("has_doc") else "No document was uploaded.")
    return out
