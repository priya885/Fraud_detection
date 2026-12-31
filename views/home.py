"""Home page: one scrolling page with in-page navigation (About, Features, Contact, Location...)."""
import html, os
from urllib.parse import quote
import streamlit as st
import auth, config
from styles import h, card, section, show_iframe

E = html.escape
SECTIONS = [("about", "About"), ("features", "Features"), ("how", "How it works"), ("flags", "Red flags"),
            ("faq", "FAQ"), ("contact", "Contact"), ("location", "Location")]


def jump_bar():
    """Horizontal in-page links shown in the top panel on the Home page."""
    return '<div class="jump">' + "".join(f'<a href="#{i}">{t}</a>' for i, t in SECTIONS) + "</div>"


def render(user, go):
    _hero(go)
    _activity(user)
    _about()
    _features(user, go)
    _how()
    _flags()
    _faq()
    _contact(user)
    _location()
    _footer()



# ---- hero artwork: inline SVG (no external image needed). To use your own picture, save it as assets/hero.png (or .jpg / .webp).
HERO_SVG = (
    '<svg viewBox="0 0 560 470" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="A job posting being scanned, checked and verified">'
    '<defs><filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="14" stdDeviation="13" flood-color="#0F2235" flood-opacity=".2"/></filter>'
    '<clipPath id="docclip"><rect x="60" y="60" width="300" height="350" rx="18"/></clipPath><clipPath id="bgclip"><rect width="560" height="470" rx="26"/></clipPath></defs>'
    '<g clip-path="url(#bgclip)"><rect width="560" height="470" fill="#E8EEF5"/><circle cx="478" cy="84" r="112" fill="#F6E8C3"/><circle cx="64" cy="420" r="84" fill="#D3DFEC"/></g>'
    '<g filter="url(#sh)"><rect x="60" y="60" width="300" height="350" rx="18" fill="#FFFFFF"/></g>'
    '<circle cx="102" cy="106" r="22" fill="#0F2235"/><rect x="136" y="92" width="130" height="12" rx="6" fill="#0F2235"/><rect x="136" y="114" width="86" height="10" rx="5" fill="#C5D0DC"/>'
    '<rect x="90" y="156" width="240" height="10" rx="5" fill="#DCE3EA"/><rect x="90" y="178" width="206" height="10" rx="5" fill="#DCE3EA"/><rect x="90" y="200" width="228" height="10" rx="5" fill="#DCE3EA"/>'
    '<rect x="82" y="228" width="256" height="36" rx="9" fill="#F6E8C3"/><rect x="96" y="241" width="190" height="10" rx="5" fill="#E3B04B"/>'
    '<rect x="90" y="288" width="226" height="10" rx="5" fill="#DCE3EA"/><rect x="90" y="310" width="184" height="10" rx="5" fill="#DCE3EA"/>'
    '<rect x="90" y="354" width="120" height="32" rx="16" fill="#0F2235"/><rect x="108" y="366" width="84" height="8" rx="4" fill="#FFFFFF" fill-opacity=".85"/>'
    '<g clip-path="url(#docclip)"><g class="scan"><rect x="60" y="60" width="300" height="52" fill="#E3B04B" fill-opacity=".2"/><rect x="60" y="110" width="300" height="3" fill="#E3B04B"/></g></g>'
    '<circle cx="334" cy="82" r="22" fill="#067647"/><path d="M324 82l7 7 13-14" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
    '<g filter="url(#sh)"><circle cx="268" cy="262" r="66" fill="#FFFFFF" fill-opacity=".4" stroke="#0F2235" stroke-width="13"/></g>'
    '<line x1="316" y1="310" x2="372" y2="366" stroke="#E3B04B" stroke-width="20" stroke-linecap="round"/>'
    '<g transform="translate(404 52) scale(5.6)"><path d="M12 2 4 5v6c0 5 3.4 9.3 8 11 4.6-1.7 8-6 8-11V5l-8-3Z" fill="#0F2235"/>'
    '<path d="m8.5 12 2.5 2.5 4.5-5" fill="none" stroke="#E3B04B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>'
    '<g filter="url(#sh)"><rect x="352" y="378" width="176" height="46" rx="23" fill="#FFFFFF"/></g><circle cx="378" cy="401" r="8" fill="#067647"/>'
    '<text x="396" y="407" font-size="17" font-weight="700" fill="#067647">Looks Genuine</text></svg>')

HERO_CSS = """<style>
.hero-art { margin-top:1.2rem; } .hero-art svg { display:block; width:100%; height:auto; border-radius:26px; }
@media (prefers-reduced-motion: no-preference) { .hero-art .scan { animation:scan 3.4s ease-in-out infinite alternate; } }
@keyframes scan { from { transform:translateY(0); } to { transform:translateY(296px); } }
.hero-chips { display:flex; flex-wrap:wrap; gap:.5rem; margin-top:1rem; }
.hero-chips span { background:var(--surface); border:1px solid var(--line); border-radius:999px; padding:.25rem .8rem; font-size:.85rem; font-weight:500; color:var(--ink-2); }
.hero-chips span::before { content:""; display:inline-block; width:.45rem; height:.45rem; border-radius:50%; background:var(--ok); margin-right:.45rem; vertical-align:middle; }
.st-key-ctarow [data-testid="stHorizontalBlock"] { gap:.7rem !important; flex-wrap:wrap; justify-content:flex-start; }
.st-key-ctarow [data-testid="stColumn"], .st-key-ctarow [data-testid="column"] { flex:0 0 auto !important; width:auto !important; min-width:0 !important; }
.st-key-ctarow .stButton>button { width:auto; padding:.65rem 1.5rem; }
.st-key-ctarow .stButton>button * { overflow:visible !important; text-overflow:clip !important; white-space:nowrap !important; }
.flag::before { background:var(--brass) !important; }
</style>"""


def _custom_image():
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    for name in ("hero.png", "hero.jpg", "hero.jpeg", "hero.webp"):
        if os.path.exists(os.path.join(base, name)):
            return os.path.join(base, name)
    return None


def _hero(go):
    st.markdown(HERO_CSS, unsafe_allow_html=True)
    left, right = st.columns([1, 1.05], gap="large", vertical_alignment="center")
    with left:
        st.markdown(h(f'''<div id="top" class="hero-h">{E(config.TAGLINE)}</div>
            <p class="hero-p">Paste a job posting and JobShield AI scores its fraud risk, then lists every red flag behind the score.
            It also checks your resume for ATS readiness and matches you with roles that fit your skills.</p>'''), unsafe_allow_html=True)
        with st.container(key="ctarow"):
            b1, b2 = st.columns(2, gap="small")
            b1.button("Scan a job posting", on_click=go, args=("Job Detector",), key="cta_scan")
            b2.button("Check my resume", on_click=go, args=("Resume ATS",), key="ghost_cta_resume")
        st.markdown('<div class="hero-chips"><span>Explainable scores</span><span>Link checker</span><span>Resume ATS</span><span>Job matches</span></div>', unsafe_allow_html=True)
    with right:
        img = _custom_image()
        if img:
            try:
                st.image(img, width="stretch")
            except TypeError:
                st.image(img, use_container_width=True)
        else:
            st.markdown(f'<div class="hero-art">{HERO_SVG}</div>', unsafe_allow_html=True)


def _activity(user):
    hist = auth.get_history(user["id"])
    jobs = [x for x in hist if x["kind"] == "job"]
    res = [x for x in hist if x["kind"] == "resume"]
    risky = sum(1 for x in jobs if x["score"] >= config.RISK_SUSPICIOUS)
    last = f"{res[0]['score']:.0f}" if res else "-"
    st.write("")
    for col, (val, lab) in zip(st.columns(4), [(len(jobs), "Jobs you have scanned"), (risky, "Risky postings caught"),
                                               (len(res), "Resumes checked"), (last, "Latest ATS score")]):
        with col:
            card(f'<div class="metric">{val}</div><div class="metric-label">{lab}</div>')


def _about():
    section("about", "About the project", E(config.PROJECT_TITLE))
    a, b = st.columns([1.2, 1], gap="large")
    a.markdown(h('''<div class="prose"><p>Fake job offers target the people who are most eager to start a career. They ask for registration
        fees, collect personal documents, or move the conversation to a messaging app and then disappear. Students and fresh
        graduates are frequent targets.</p>
        <p>JobShield AI gives a job seeker one place to check a posting before applying, improve a resume, and find roles worth
        applying to. Every score comes with reasons, so users learn what to look for instead of trusting a number.</p></div>'''),
               unsafe_allow_html=True)
    stack = "".join(f'<span class="skill">{s}</span>' for s in
                    ["Python", "Streamlit", "SQLite", "bcrypt", "scikit-learn", "pandas", "pypdf", "python-docx"])
    b.markdown(h(f'''<div class="glance"><div><span>Project type</span>{E(config.PROJECT_LABEL)}, {config.YEAR}</div>
        <div><span>Developer</span>{E(config.DEVELOPER)}</div><div><span>Guide</span>{E(config.GUIDE)}</div>
        <div><span>Institution</span>{E(config.INSTITUTION)}</div><div><span>Built with</span><p style="margin:0">{stack}</p></div></div>'''),
               unsafe_allow_html=True)


def _features(user, go):
    section("features", "What you can do", "Each tool opens in its own page from the top navigation.")
    rows = [("Job Detector", "Enter a posting's title, description, requirements and company details. Get a 0 to 100 risk score, a verdict and the exact reasons behind it."),
            ("Link Checker", "Paste a job link or company website. The address is checked for scam patterns, and the page itself can be opened and scanned safely."),
            ("Resume ATS", "Upload a PDF, DOCX or TXT resume. See an ATS score, the skills found, a checklist of fixes and keyword gaps against a job description."),
            ("Job Matches", "Best-fit roles from a built-in catalogue plus live remote listings, matched to the skills in your resume."),
            ("History", "Every scan and resume check is saved to your account, with a score trend over time.")]
    if user["role"] == "user":
        rows.insert(4, ("Companies", "Browse employers that passed JobShield background verification before you apply."))
        rows.insert(5, ("Scam Reports", "See websites other job seekers reported as fake, and report any suspicious site you find."))
    if user["role"] == "admin":
        rows.append(("Scam Reports", "Moderate community scam reports: hide abusive ones and confirm or dismiss websites."))
        rows.append(("Company Review", "Verify company applications, approve genuine employers and keep the fake list."))
        rows.append(("Admin", "Platform statistics, user management and the messages sent through the contact form."))
    for name, text in rows:
        c1, c2, c3 = st.columns([1.3, 4, 1.2], vertical_alignment="center")
        c1.markdown(f'<div class="frow-title">{name}</div>', unsafe_allow_html=True)
        c2.markdown(f'<div class="frow-text">{text}</div>', unsafe_allow_html=True)
        c3.button("Open", on_click=go, args=(name,), key=f"ghost_open_{name}")
        st.divider()


def _how():
    section("how", "How a posting is scored", "Two engines look at the same text, and the result always comes with reasons.")
    st.markdown(h('''<div class="steps">
        <div class="step"><span class="n">1</span><b>Enter the posting</b>Title, company, description, requirements and benefits go in a simple form.</div>
        <div class="step"><span class="n">2</span><b>Two engines score it</b>A trained model estimates fraud probability. A rule engine checks scam phrases, free email domains, thin descriptions and unrealistic pay.</div>
        <div class="step"><span class="n">3</span><b>Read the reasons</b>The scores are blended into one verdict, and each red flag is listed in plain language.</div>
        <div class="step"><span class="n">4</span><b>Save and track</b>Results are stored in your history so you can compare postings over time.</div></div>'''),
                unsafe_allow_html=True)


def _flags():
    section("flags", "Red flags to know", "These are the patterns the detector looks for. They are worth checking by hand too.")
    a, b = st.columns([1.5, 1], gap="large")
    flags = [("Asks you to pay", "Registration or processing fees, security deposits, gift cards or wire transfers."),
             ("Chat only on messaging apps", "Contact through WhatsApp or Telegram, or a free Gmail or Yahoo address."),
             ("Too easy and too well paid", "High daily pay, guaranteed income, no experience and no interview."),
             ("Thin details", "No company profile, vague duties, no requirements, no location."),
             ("Pressure to act", "Urgent hiring, limited slots, act now."),
             ("Spam-style writing", "Excessive capital letters and exclamation marks.")]
    a.markdown('<div class="flags">' + "".join(f'<div class="flag"><b>{t}</b>{d}</div>' for t, d in flags) + "</div>", unsafe_allow_html=True)
    b.markdown(h('''<div class="checks"><div class="check"><b>Verify the company</b>Find the same posting on the company's official website.</div>
        <div class="check"><b>Search before you apply</b>Look up the company name with the word "scam" or "reviews".</div>
        <div class="check"><b>Never pay for a job</b>A genuine employer does not charge you to hire you.</div></div>'''), unsafe_allow_html=True)


def _faq():
    section("faq", "Questions and answers")
    faqs = [("How accurate is the score?", "It is a screening aid, not proof. The verdict blends a trained model with explainable rules, and the reasons show what drove it. Always verify a company independently."),
            ("What data is stored?", "Your account, your scan and resume history, and any messages you send are kept in the app's local SQLite database. Passwords and security answers are stored as bcrypt hashes."),
            ("Why is my ATS score low?", "The Resume ATS page lists every check that failed, such as missing sections, too few action verbs or no numbers, with a tip for each one."),
            ("Where do live listings come from?", "From the public Remotive job API. They need an internet connection, and each one should still be run through the Job Detector.")]
    for q, a in faqs:
        with st.expander(q):
            st.write(a)


def _contact(user):
    section("contact", "Contact", "Questions about the project, feedback or a demo request are welcome.")
    c = config.CONTACT
    a, b = st.columns([1, 1.3], gap="large")
    a.markdown(h(f'''<div class="cl">
        <div><span>Email</span><a href="mailto:{E(c["email"])}">{E(c["email"])}</a></div>
        <div><span>Phone</span><a href="tel:{E(c["phone"].replace(" ", ""))}">{E(c["phone"])}</a></div>
        <div><span>LinkedIn</span><a href="{E(c["linkedin"])}" target="_blank" rel="noopener">{E(c["linkedin"])}</a></div>
        <div><span>GitHub</span><a href="{E(c["github"])}" target="_blank" rel="noopener">{E(c["github"])}</a></div></div>'''),
               unsafe_allow_html=True)
    with b:
        with st.form("contact_form", clear_on_submit=True):
            n = st.text_input("Your name", value=user["username"])
            e = st.text_input("Your email", value=user["email"])
            m = st.text_area("Message", height=120)
            go = st.form_submit_button("Send message")
        if go:
            ok, msg = auth.add_message(n, e, m)
            (st.success if ok else st.error)(msg)


def _location():
    loc = config.LOCATION
    section("location", "Location")
    a, b = st.columns([1, 1.6], gap="large")
    a.markdown(h(f'''<div class="cl"><div><span>Where</span><b>{E(loc["name"])}</b></div>
        <div><span>Address</span>{E(loc["address"])}</div><div><span>Available</span>{E(loc["availability"])}</div></div>'''),
               unsafe_allow_html=True)
    lat, lon = loc["lat"], loc["lon"]
    src = (f"https://www.openstreetmap.org/export/embed.html?bbox={lon-.02},{lat-.012},{lon+.02},{lat+.012}"
           f"&layer=mapnik&marker={lat},{lon}")
    with b:
        show_iframe(src, 330)
        st.markdown(f'<a href="https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}" target="_blank" rel="noopener">Open a larger map</a>',
                    unsafe_allow_html=True)


def _footer():
    st.markdown(h(f'''<div class="foot"><span>{E(config.APP_NAME)}, {E(config.PROJECT_LABEL.lower())} by {E(config.DEVELOPER)}. &copy; {config.YEAR}</span>
        <a href="#top">Back to top</a></div>'''), unsafe_allow_html=True)
