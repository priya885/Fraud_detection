"""Company accounts, the admin verification workflow and the public verified-company directory.

Access rules (enforced here, not only in the pages):
  * Job seekers can read APPROVED companies only, and only public fields (public_companies).
  * A company can read and edit only its own record (get_own / update_own_profile).
  * Everything else (pending list, declined / "fake" list, documents, internal notes, decisions) needs an admin.
"""
import re, json, sqlite3
import auth, config, linkcheck, detector

PENDING, APPROVED, DECLINED = "pending", "approved", "declined"
SIZES = ["1-10", "11-50", "51-200", "201-1000", "1000+"]
INDUSTRIES = ["Information Technology", "Manufacturing", "Finance & Banking", "Healthcare", "Education",
              "Retail & E-commerce", "Consulting", "Media & Marketing", "Logistics", "Other"]
MANUAL_CHECKS = ["Registration number verified on the official government portal (MCA / GST)",
                 "Website, email domain and phone number verified",
                 "Uploaded documents reviewed"]
DOC_MAGIC = {"pdf": (b"%PDF",), "png": (b"\x89PNG",), "jpg": (b"\xff\xd8",), "jpeg": (b"\xff\xd8",)}
EDITABLE = ("phone", "address", "description", "size", "industry", "linkedin", "contact_person", "designation")
PHONE_RE = re.compile(r"\+?[\d\s()-]{8,18}")
REG_RE = re.compile(r"[A-Z0-9-]{5,30}")

_ADMIN_COLS = ("c.id, c.user_id, c.name, c.registration_no, c.industry, c.size, c.website, c.website_domain, c.phone, c.address, "
               "c.description, c.contact_person, c.designation, c.linkedin, c.doc_name, (c.doc_data IS NOT NULL) AS has_doc, "
               "c.status, c.message_to_company, c.internal_note, c.checks, c.reviewed_by, c.reviewed_at, c.created_at, "
               "u.email AS email, u.username AS username, (SELECT username FROM users WHERE id=c.reviewed_by) AS reviewed_by_name")


def _conn():
    return auth._conn()


def _admin_id(viewer):
    """Re-checks the admin role in the database (never trusts the session copy alone)."""
    if not viewer or viewer.get("role") != "admin":
        raise PermissionError("Admin access required.")
    with _conn() as c:
        row = c.execute("SELECT id FROM users WHERE id=? AND role='admin'", (viewer.get("id"),)).fetchone()
    if not row:
        raise PermissionError("Admin access required.")
    return row["id"]


def norm_reg(s):
    return re.sub(r"[^A-Z0-9-]", "", (s or "").upper())


def scam_hits(text):
    low = (text or "").lower()
    return [p for p, rx in detector._PHRASE_RES.items() if rx.search(low)]


def _check_doc(name, data):
    ext = (name or "").rsplit(".", 1)[-1].lower()
    if ext not in DOC_MAGIC:
        return "The document must be a PDF, PNG or JPG file."
    if len(data) > config.COMPANY_DOC_MAX_MB * 1024 * 1024:
        return f"The document must be smaller than {config.COMPANY_DOC_MAX_MB} MB."
    if not data.startswith(DOC_MAGIC[ext]):
        return "The file content does not match its type. Upload a real PDF, PNG or JPG."
    return None


def _validate_profile(f):
    name, desc = (f.get("name") or "").strip(), (f.get("description") or "").strip()
    if not (name and (f.get("address") or "").strip() and (f.get("contact_person") or "").strip()):
        return "Please fill in the company name, address and contact person."
    if not 2 <= len(name) <= 100:
        return "Company name must be 2 to 100 characters."
    if not PHONE_RE.fullmatch((f.get("phone") or "").strip()):
        return "Enter a valid phone number (8 to 15 digits, + and spaces allowed)."
    if not 50 <= len(desc) <= 1500:
        return "The company description must be between 50 and 1500 characters."
    hits = scam_hits(name + " " + desc)
    if hits:
        return "The description contains wording often used in scams (" + ", ".join(hits[:3]) + "). Please rewrite it."
    return None


# ------------------------------------------------------------------ company side
def register_company(f, doc=None):
    """f: account + company fields. doc: optional (filename, bytes). Creates a company login in 'pending' status."""
    err = auth.validate_account(f.get("username"), f.get("email"), f.get("password"), f.get("answer"), min_pw=8) or _validate_profile(f)
    if err:
        return False, err
    reg_no = norm_reg(f.get("registration_no"))
    if not REG_RE.fullmatch(reg_no):
        return False, "Enter a valid registration number (letters, numbers and dashes, 5 to 30 characters)."
    info, werr = linkcheck.normalise(f.get("website"))
    if werr or info["is_ip"]:
        return False, "Enter a valid company website, for example https://www.example.com."
    if doc:
        derr = _check_doc(*doc)
        if derr:
            return False, derr
    linkedin = (f.get("linkedin") or "").strip()
    if linkedin and not linkedin.lower().startswith(("http://", "https://")):
        return False, "The LinkedIn link must start with http:// or https://"
    with _conn() as c:
        if c.execute("SELECT 1 FROM companies WHERE status=? AND (registration_no=? OR website_domain=?)",
                     (DECLINED, reg_no, info["reg"])).fetchone():
            return False, "We are unable to accept this registration online. Please contact support."
        if c.execute("SELECT 1 FROM companies WHERE registration_no=? OR website_domain=?", (reg_no, info["reg"])).fetchone():
            return False, "A company with this registration number or website is already registered."
        try:
            uid = auth._insert_user(c, f["username"], f["email"], f["password"], f["question"], f["answer"], "company")
            c.execute("""INSERT INTO companies(user_id,name,registration_no,industry,size,website,website_domain,phone,address,
                         description,contact_person,designation,linkedin,doc_name,doc_data) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (uid, f["name"].strip(), reg_no, f.get("industry"), f.get("size"), info["url"], info["reg"], f["phone"].strip(),
                       f["address"].strip(), f["description"].strip(), f["contact_person"].strip(), (f.get("designation") or "").strip(),
                       linkedin, doc[0] if doc else None, doc[1] if doc else None))
        except sqlite3.IntegrityError:
            c.rollback()
            return False, "Username or email already exists."
    return True, "Application submitted. Our team will verify your company. Sign in to follow the status."


def get_own(user_id):
    """The company's own record. Internal notes, check results and documents are never included."""
    with _conn() as c:
        row = c.execute("""SELECT id,name,registration_no,industry,size,website,phone,address,description,contact_person,designation,
                           linkedin,doc_name,status,message_to_company,reviewed_at,created_at FROM companies WHERE user_id=?""",
                        (user_id,)).fetchone()
    return dict(row) if row else None


def update_own_profile(user_id, f):
    own = get_own(user_id)
    if not own:
        return False, "Company profile not found."
    if own["status"] == DECLINED:
        return False, "This application was declined, so the profile can no longer be edited."
    merged = dict(own); merged.update({k: (f.get(k) or "").strip() for k in EDITABLE if k in f})
    err = _validate_profile(merged)
    if err:
        return False, err
    sets = ", ".join(f"{k}=?" for k in EDITABLE)
    with _conn() as c:
        c.execute(f"UPDATE companies SET {sets} WHERE user_id=?", [merged.get(k) for k in EDITABLE] + [user_id])
    return True, "Profile updated."


# ------------------------------------------------------------------ job-seeker side (approved only)
def public_companies(search=""):
    q = "SELECT id,name,industry,size,website,address,description,reviewed_at FROM companies WHERE status='approved'"
    args = []
    if search.strip():
        q += " AND (name LIKE ? OR industry LIKE ? OR address LIKE ?)"
        args = [f"%{search.strip()}%"] * 3
    with _conn() as c:
        return [dict(r) for r in c.execute(q + " ORDER BY name COLLATE NOCASE", args).fetchall()]


# ------------------------------------------------------------------ admin side
def counts(viewer):
    _admin_id(viewer)
    with _conn() as c:
        rows = c.execute("SELECT status, COUNT(*) n FROM companies GROUP BY status").fetchall()
    out = {PENDING: 0, APPROVED: 0, DECLINED: 0}
    out.update({r["status"]: r["n"] for r in rows})
    return out


def list_companies(viewer, status=None):
    _admin_id(viewer)
    q = f"SELECT {_ADMIN_COLS} FROM companies c LEFT JOIN users u ON u.id=c.user_id"
    args = []
    if status:
        q += " WHERE c.status=?"; args.append(status)
    with _conn() as c:
        return [dict(r) for r in c.execute(q + " ORDER BY c.id DESC", args).fetchall()]


def get_document(viewer, company_id):
    _admin_id(viewer)
    with _conn() as c:
        row = c.execute("SELECT doc_name, doc_data FROM companies WHERE id=?", (company_id,)).fetchone()
    return (row["doc_name"], bytes(row["doc_data"])) if row and row["doc_data"] else None


def find_related(viewer, company):
    """Other applications sharing the registration number, website or email domain (duplicate / repeat-fraud signal)."""
    _admin_id(viewer)
    dom = linkcheck.registered_domain((company.get("email") or "@").split("@")[-1])
    with _conn() as c:
        rows = c.execute("""SELECT c.id, c.name, c.status, c.registration_no, c.website_domain, u.email FROM companies c
                            LEFT JOIN users u ON u.id=c.user_id WHERE c.id<>?""", (company["id"],)).fetchall()
    out = []
    for r in rows:
        why = []
        if r["registration_no"] == company["registration_no"]: why.append("same registration number")
        if r["website_domain"] and r["website_domain"] == company["website_domain"]: why.append("same website")
        if dom and r["email"] and linkcheck.registered_domain(r["email"].split("@")[-1]) == dom and dom not in ("gmail.com", "yahoo.com", "outlook.com"):
            why.append("same email domain")
        if why:
            out.append({"id": r["id"], "name": r["name"], "status": r["status"], "why": ", ".join(why)})
    return out


def decide(viewer, company_id, decision, message="", internal="", manual=None, auto_checks=None):
    """decision: 'approve' or 'decline'. Approving needs every manual check ticked; declining needs a reason."""
    admin_id = _admin_id(viewer)
    if decision not in ("approve", "decline"):
        return False, "Invalid decision."
    message, internal = (message or "").strip(), (internal or "").strip()
    with _conn() as c:
        row = c.execute("SELECT status FROM companies WHERE id=?", (company_id,)).fetchone()
        if not row:
            return False, "Company not found."
        status = row["status"]
        if decision == "approve":
            if status != PENDING:
                return False, "Only pending applications can be approved."
            if not manual or set(manual) != set(MANUAL_CHECKS) or not all(manual.values()):
                return False, "Complete all verification checks before approving."
            new, action = APPROVED, "approved"
            message = message or "Your company has been verified and is now listed in the JobShield directory."
        else:
            if status == DECLINED:
                return False, "This company is already marked as declined."
            if len(internal or message) < 5:
                return False, "Please give a reason for declining."
            new, action = DECLINED, ("revoked" if status == APPROVED else "declined")
            message = message or "We could not verify your company details. Please contact support if you believe this is a mistake."
        c.execute("""UPDATE companies SET status=?, message_to_company=?, internal_note=?, checks=?, reviewed_by=?,
                     reviewed_at=CURRENT_TIMESTAMP WHERE id=?""",
                  (new, message, internal, json.dumps({"manual": manual or {}, "auto": auto_checks or []}), admin_id, company_id))
        c.execute("INSERT INTO company_audit(company_id,admin_id,action,note) VALUES(?,?,?,?)",
                  (company_id, admin_id, action, internal or message))
    return True, {"approved": "Company approved. Its profile is now visible to job seekers.",
                  "declined": "Company declined and added to the Fake / Declined list.",
                  "revoked": "Approval revoked. The company was added to the Fake / Declined list."}[action]


def reopen(viewer, company_id):
    admin_id = _admin_id(viewer)
    with _conn() as c:
        cur = c.execute("UPDATE companies SET status=?, reviewed_at=NULL WHERE id=? AND status=?", (PENDING, company_id, DECLINED))
        if not cur.rowcount:
            return False, "Only declined companies can be reopened."
        c.execute("INSERT INTO company_audit(company_id,admin_id,action,note) VALUES(?,?,?,?)", (company_id, admin_id, "reopened", ""))
    return True, "Moved back to Pending for another review."


def audit_log(viewer, company_id):
    _admin_id(viewer)
    with _conn() as c:
        return [dict(r) for r in c.execute("""SELECT a.action, a.note, a.created_at, (SELECT username FROM users WHERE id=a.admin_id) AS admin
                                              FROM company_audit a WHERE a.company_id=? ORDER BY a.id DESC""", (company_id,)).fetchall()]
