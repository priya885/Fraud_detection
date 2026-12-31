"""Authentication, history and admin queries (SQLite + bcrypt). Uses its own platform.db."""
import sqlite3, bcrypt, json, re, hmac
import config

DB = "platform.db"
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
USER_RE = re.compile(r"[A-Za-z0-9_.-]{3,30}")

def _conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, email TEXT UNIQUE NOT NULL,
            password_hash BLOB NOT NULL, question TEXT, answer_hash BLOB, role TEXT DEFAULT 'user',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS history(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, kind TEXT, title TEXT, score REAL,
            verdict TEXT, details TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT, message TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS companies(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER UNIQUE, name TEXT NOT NULL, registration_no TEXT NOT NULL,
            industry TEXT, size TEXT, website TEXT, website_domain TEXT, phone TEXT, address TEXT, description TEXT,
            contact_person TEXT, designation TEXT, linkedin TEXT, doc_name TEXT, doc_data BLOB,
            status TEXT NOT NULL DEFAULT 'pending', message_to_company TEXT, internal_note TEXT, checks TEXT,
            reviewed_by INTEGER, reviewed_at TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS company_audit(
            id INTEGER PRIMARY KEY AUTOINCREMENT, company_id INTEGER, admin_id INTEGER, action TEXT, note TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_companies_status ON companies(status)")
        c.execute("""CREATE TABLE IF NOT EXISTS scam_reports(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, key TEXT NOT NULL, url TEXT NOT NULL, category TEXT NOT NULL,
            comment TEXT, status TEXT NOT NULL DEFAULT 'visible', hidden_by INTEGER, hidden_reason TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(user_id, key))""")
        c.execute("""CREATE TABLE IF NOT EXISTS scam_sites(
            key TEXT PRIMARY KEY, verdict TEXT NOT NULL, note TEXT, admin_id INTEGER, decided_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_scam_reports_key ON scam_reports(key)")

def _hash(s): return bcrypt.hashpw(s.encode(), bcrypt.gensalt())
def _check(s, h): return bcrypt.checkpw(s.encode(), h)

def validate_account(username, email, password, answer, min_pw=6):
    """Returns an error message, or None when the account details are acceptable."""
    if not (username and email and password and answer):
        return "All fields are required."
    if not USER_RE.fullmatch(username.strip()):
        return "Username must be 3-30 characters: letters, numbers, dot, dash or underscore."
    if not EMAIL_RE.fullmatch(email.strip()):
        return "Enter a valid email address."
    if len(password) < min_pw:
        return f"Password must be at least {min_pw} characters."
    return None

def _insert_user(c, username, email, password, question, answer, role):
    cur = c.execute("INSERT INTO users(username,email,password_hash,question,answer_hash,role) VALUES(?,?,?,?,?,?)",
                    (username.strip(), email.strip().lower(), _hash(password), question, _hash(answer.strip().lower()), role))
    return cur.lastrowid

def signup(username, email, password, question, answer):
    """Job-seeker sign-up. Admin and company accounts are created through their own portals."""
    err = validate_account(username, email, password, answer)
    if err:
        return False, err
    try:
        with _conn() as c:
            _insert_user(c, username, email, password, question, answer, "user")
        return True, "Account created! You can log in now."
    except sqlite3.IntegrityError:
        return False, "Username or email already exists."

def admin_exists():
    with _conn() as c:
        return c.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0] > 0

def create_first_admin(username, email, password, question, answer, setup_code=""):
    """One-time admin set-up, allowed only while no admin exists (optional setup code in config.py)."""
    if admin_exists():
        return False, "An admin account already exists."
    if config.ADMIN_SETUP_CODE and not hmac.compare_digest(setup_code or "", config.ADMIN_SETUP_CODE):
        return False, "Incorrect setup code."
    err = validate_account(username, email, password, answer, min_pw=8)
    if err:
        return False, err
    try:
        with _conn() as c:
            _insert_user(c, username, email, password, question, answer, "admin")
        return True, "Admin account created. You can sign in now."
    except sqlite3.IntegrityError:
        return False, "Username or email already exists."

def login(username, password):
    with _conn() as c:
        row = c.execute("SELECT * FROM users WHERE username=?", (username.strip(),)).fetchone()
    if row and _check(password, row["password_hash"]):
        return {"id": row["id"], "username": row["username"], "email": row["email"], "role": row["role"]}
    return None

ROLE_LABEL = {"user": "Job Seeker", "company": "Company", "admin": "Admin"}

def login_as(username, password, role):
    """Login for one portal. Returns (user, None) or (None, error message)."""
    u = login(username, password)
    if not u:
        return None, "Invalid username or password."
    if u["role"] != role:
        label = ROLE_LABEL.get(u["role"], "another")
        return None, f"This is a {label} account. Please use the {label} login."
    return u, None

def get_question(username):
    with _conn() as c:
        row = c.execute("SELECT question FROM users WHERE username=?", (username.strip(),)).fetchone()
    return row["question"] if row else None

def reset_password(username, answer, new_password):
    if len(new_password) < 6:
        return False, "Password must be at least 6 characters."
    with _conn() as c:
        row = c.execute("SELECT * FROM users WHERE username=?", (username.strip(),)).fetchone()
        if not row or not _check(answer.strip().lower(), row["answer_hash"]):
            return False, "Incorrect security answer."
        c.execute("UPDATE users SET password_hash=? WHERE id=?", (_hash(new_password), row["id"]))
    return True, "Password updated. Please log in."

def add_history(user_id, kind, title, score, verdict, details):
    with _conn() as c:
        c.execute("INSERT INTO history(user_id,kind,title,score,verdict,details) VALUES(?,?,?,?,?,?)",
                  (user_id, kind, title, score, verdict, json.dumps(details)))

def get_history(user_id, kind=None):
    q, a = "SELECT * FROM history WHERE user_id=?", [user_id]
    if kind: q += " AND kind=?"; a.append(kind)
    with _conn() as c:
        return [dict(r) for r in c.execute(q + " ORDER BY id DESC", a).fetchall()]

def admin_stats():
    with _conn() as c:
        return {
            "users": c.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "scans": c.execute("SELECT COUNT(*) FROM history WHERE kind='job'").fetchone()[0],
            "fake": c.execute("SELECT COUNT(*) FROM history WHERE kind='job' AND score>=?", (config.RISK_SUSPICIOUS,)).fetchone()[0],
            "resumes": c.execute("SELECT COUNT(*) FROM history WHERE kind='resume'").fetchone()[0],
            "messages": c.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
        }

def all_users():
    with _conn() as c:
        return [dict(r) for r in c.execute("SELECT id,username,email,role,created_at FROM users").fetchall()]

def delete_user(uid):
    with _conn() as c:
        c.execute("UPDATE companies SET user_id=NULL WHERE user_id=? AND status='declined'", (uid,))
        c.execute("DELETE FROM companies WHERE user_id=?", (uid,))
        c.execute("DELETE FROM users WHERE id=?", (uid,))
        c.execute("DELETE FROM history WHERE user_id=?", (uid,))

def add_message(name, email, message):
    name, email, message = name.strip(), email.strip(), message.strip()
    if not (name and email and message):
        return False, "Please fill in your name, email and message."
    if not EMAIL_RE.fullmatch(email):
        return False, "Enter a valid email address so we can reply."
    if not 10 <= len(message) <= 2000:
        return False, "Your message should be between 10 and 2000 characters."
    with _conn() as c:
        c.execute("INSERT INTO messages(name,email,message) VALUES(?,?,?)", (name, email, message))
    return True, "Thanks. Your message has been saved and will be read soon."

def all_messages():
    with _conn() as c:
        return [dict(r) for r in c.execute("SELECT id,name,email,message,created_at FROM messages ORDER BY id DESC").fetchall()]
