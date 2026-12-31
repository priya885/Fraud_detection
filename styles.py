"""All CSS and small HTML helpers for the platform live here."""
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Figtree:wght@400;500;600;700&display=swap');
:root{--ink:#0F2235;--ink-2:#1B3550;--paper:#F3F5F7;--surface:#fff;--line:#D8DEE5;--muted:#566677;
  --brass:#E3B04B;--brass-ink:#7A5200;--seal:#B42318;--seal-bg:#FDECEA;--ok:#067647;--ok-bg:#E6F4EC;--warn:#B54708;--warn-bg:#FEF0DC;
  --display:'Bricolage Grotesque','Segoe UI',sans-serif;--body:'Figtree','Segoe UI',sans-serif;}
@media (prefers-reduced-motion: no-preference){ html, [data-testid="stMain"], section.main { scroll-behavior:smooth; } }
.stApp, .stApp p, .stApp li, .stApp label, .stApp a, .stApp button, .stApp input, .stApp textarea, .stApp td, .stApp th { font-family:var(--body); }
.stApp { background:var(--paper); color:var(--ink); }
.stApp h1,.stApp h2,.stApp h3,.stApp h4 { font-family:var(--display); color:var(--ink); letter-spacing:-.01em; }
#MainMenu, footer, [data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="collapsedControl"] { display:none !important; }
.block-container { max-width:1200px; padding:0 1.5rem 3rem !important; }

/* ---------- top panel ---------- */
.st-key-topbar, [data-testid="stLayoutWrapper"]:has(> .st-key-topbar) { position:sticky; top:0; z-index:999; }
.st-key-topbar { background:var(--paper); padding:.7rem 0 .6rem; }
.st-key-topbar-panel { background:var(--ink); border-radius:10px; padding:.6rem 1.1rem 1rem !important; }
.brand { margin-right:1.2rem; display:flex; align-items:center; gap:.6rem; color:#fff; font-family:var(--display); font-weight:700; font-size:1.2rem; white-space:nowrap; }
.brand svg { flex:none; }
.userchip { color:#C9D5E2; font-size:.82rem; line-height:1.25; text-align:right; }
.userchip b { color:#fff; display:block; font-size:.9rem; }
.st-key-topbar-panel .stButton>button { background:transparent; border:1px solid rgba(255,255,255,.6); color:#fff; padding:.3rem .8rem; min-height:0; }
.st-key-logout .stButton>button { padding:.3rem .5rem; font-size:.85rem; }
.st-key-logout .stButton>button * { overflow:visible !important; text-overflow:clip !important; white-space:nowrap !important; }
.st-key-topbar-panel .stButton>button:hover { background:rgba(255,255,255,.12); border-color:#fff; color:#fff; }

.st-key-topbar-panel [class*="st-key-nav"] .stButton>button { background:transparent; border:0; border-radius:6px; color:#C9D5E2; font-weight:500; font-size:.88rem; padding:.55rem .2rem; width:100%; white-space:nowrap; }
.st-key-topbar-panel [class*="st-key-nav"] .stButton>button * { overflow:visible !important; text-overflow:clip !important; white-space:nowrap !important; }
.st-key-topbar-panel [class*="st-key-nav"] .stButton>button:hover { background:rgba(255,255,255,.09); color:#fff; border:0; }
.st-key-topbar-panel [class*="st-key-navon_"] .stButton>button { background:rgba(227,176,75,.15); color:#fff; font-weight:600; box-shadow:inset 0 -2px 0 var(--brass); }
.st-key-navrow [data-testid="stHorizontalBlock"] { gap:.2rem !important; flex-wrap:wrap; justify-content:flex-start; }
.st-key-navrow [data-testid="stColumn"], .st-key-navrow [data-testid="column"] { flex:0 0 auto !important; width:auto !important; min-width:0 !important; }
.st-key-topbar-panel .st-key-navrow .stButton>button { width:auto; padding:.5rem .5rem; font-size:.86rem; }
.st-key-navrow { margin-left:.6rem; }
.jump { display:flex; padding-bottom:.9rem; flex-wrap:wrap; gap:.3rem 1.4rem; border-top:1px solid rgba(255,255,255,.14); margin-top:.45rem; padding-top:.5rem; }
.jump a { color:#AFC0D2 !important; font-size:.86rem; text-decoration:none !important; padding-bottom:2px; border-bottom:2px solid transparent; }
.jump a:hover, .jump a:focus-visible { color:#fff !important; border-bottom-color:var(--brass); outline:none; }

/* ---------- generic page header, cards, buttons, inputs ---------- */
.stApp .hero { padding:1.8rem 0 .8rem; }
.stApp .hero h1 { font-size:2.1rem; font-weight:700; margin:0; }
.stApp .hero p { color:var(--muted); margin:.3rem 0 0; }
.card { background:var(--surface); border:1px solid var(--line); border-radius:8px; padding:1.1rem 1.2rem; margin-bottom:.9rem; }
.metric { font-family:var(--display); font-size:2rem; font-weight:700; color:var(--ink); line-height:1.1; }
.metric-label { color:var(--muted); font-size:.88rem; margin-top:.2rem; }
.stApp .stButton>button, .stApp .stFormSubmitButton>button { background:var(--ink); color:#fff; border:1px solid var(--ink); border-radius:8px; padding:.55rem 1.2rem; font-weight:600; width:100%; transition:background .15s; }
.stApp .stButton>button p, .stApp .stFormSubmitButton>button p { color:inherit; }
.stApp .stButton>button:hover, .stApp .stFormSubmitButton>button:hover { background:var(--ink-2); border-color:var(--ink-2); color:#fff; }
.stApp .stButton>button:focus-visible, .stApp .stFormSubmitButton>button:focus-visible { outline:2px solid var(--brass); outline-offset:2px; }
.stApp [class*="st-key-ghost"] .stButton>button { background:transparent; color:var(--ink); border:1.5px solid var(--ink); }
.stApp [class*="st-key-ghost"] .stButton>button:hover { background:var(--ink); color:#fff; }
.stApp [data-baseweb="input"], .stApp [data-baseweb="textarea"], .stApp [data-baseweb="select"] > div { background:#fff !important; border-radius:8px !important; border-color:var(--line) !important; }
[data-testid="stExpander"] { background:var(--surface); border:1px solid var(--line) !important; border-radius:8px; }
.stApp hr { border-color:var(--line); margin:.7rem 0; }

.gauge { width:170px; height:170px; border-radius:50%; margin:auto; display:grid; place-items:center;
  background:conic-gradient(var(--c) calc(var(--p) * 1%), #E3E8EE 0); }
.gauge-in { width:132px; height:132px; border-radius:50%; background:var(--surface); display:flex; flex-direction:column; align-items:center; justify-content:center; }
.gauge-in b { font-family:var(--display); font-size:2rem; color:var(--ink); } .gauge-in span { font-size:.72rem; color:var(--muted); }
.badge { display:inline-block; padding:4px 14px; border-radius:999px; font-weight:600; font-size:.85rem; }
.b-blue { background:#E3EBF4; color:var(--ink); }
.skill { display:inline-block; margin:3px; padding:3px 12px; border-radius:999px; background:#E3EBF4; color:var(--ink); font-size:.8rem; font-weight:500; }
.reason { padding:10px 14px; border-left:4px solid; border-radius:6px; background:var(--surface); margin:6px 0; }
.r-high { border-color:var(--seal); } .r-med { border-color:var(--warn); } .r-low { border-color:#4A78A8; } .r-good { border-color:var(--ok); }
.job a { color:var(--ink); font-weight:700; text-decoration:underline; text-decoration-color:var(--brass); text-underline-offset:3px; }

/* ---------- home page ---------- */
.hero-h { font-family:var(--display); font-weight:800; font-size:clamp(2.5rem,5vw,4rem); line-height:1.02; letter-spacing:-.025em; color:var(--ink); margin:1.8rem 0 1rem; }
.hero-p { font-size:1.12rem; line-height:1.6; color:var(--muted); max-width:50ch; margin:0 0 1.2rem; }

.sec-head { margin:3.6rem 0 1.1rem; scroll-margin-top:9.5rem; }
.sec-title { font-family:var(--display); font-weight:700; font-size:2rem; letter-spacing:-.015em; color:var(--ink); }
.sec-lede { color:var(--muted); font-size:1.02rem; line-height:1.6; max-width:62ch; margin:.4rem 0 0; }
.prose p { line-height:1.7; max-width:62ch; margin:0 0 .9rem; }
.glance { background:var(--surface); border:1px solid var(--line); border-radius:8px; padding:.4rem 1.2rem; }
.glance div { display:grid; grid-template-columns:7.5rem 1fr; gap:.8rem; padding:.7rem 0; border-bottom:1px solid var(--line); font-size:.94rem; }
.glance div:last-child { border-bottom:0; } .glance span { color:var(--muted); }
.frow-title { font-family:var(--display); font-weight:700; font-size:1.2rem; }
.frow-text { color:var(--muted); line-height:1.55; max-width:58ch; }
.steps { display:grid; grid-template-columns:repeat(4,1fr); gap:1.6rem; }
.step { border-top:2px solid var(--ink); padding-top:.8rem; line-height:1.55; font-size:.95rem; }
.step .n { font-family:var(--display); font-weight:800; color:var(--brass-ink); }
.step b { display:block; font-family:var(--display); font-size:1.08rem; margin:.1rem 0 .3rem; }
.flags { display:grid; grid-template-columns:repeat(2,1fr); gap:1rem 2.2rem; }
.flag, .check { position:relative; padding-left:1.5rem; line-height:1.5; font-size:.96rem; }
.flag::before, .check::before { content:""; position:absolute; left:0; top:.45rem; width:.62rem; height:.62rem; border-radius:50%; background:var(--seal); }
.check::before { background:var(--ok); }
.flag b, .check b { display:block; }
.checks { background:var(--surface); border:1px solid var(--line); border-left:4px solid var(--ok); border-radius:8px; padding:1.1rem 1.3rem; display:grid; gap:.9rem; }
.cl { display:grid; gap:1rem; }
.cl span { display:block; color:var(--muted); font-size:.85rem; }
.cl a, .cl b { color:var(--ink) !important; font-weight:600; text-decoration-color:var(--brass); text-underline-offset:3px; }
.foot { margin-top:3.5rem; padding:1.3rem 0 .5rem; border-top:1px solid var(--line); display:flex; justify-content:space-between; flex-wrap:wrap; gap:.6rem; color:var(--muted); font-size:.9rem; }
.foot a { color:var(--ink) !important; font-weight:600; }
.auth-copy { padding:2.2rem 1rem 0 0; }
.auth-copy ul { list-style:none; padding:0; margin:1.2rem 0 0; display:grid; gap:.7rem; }
.st-key-authbox { background:var(--surface); border:1px solid var(--line); border-radius:12px; padding:1.4rem 1.5rem; margin-top:1.4rem; }

/* ---------- portals, company status, directory ---------- */
.st-key-portalbar { padding:1rem 0 .2rem; }
.st-key-portalbar .brand { margin:0; }
.status { display:inline-block; padding:3px 14px; border-radius:999px; font-weight:600; font-size:.82rem; }
.st-pending { background:var(--warn-bg); color:var(--warn); } .st-approved { background:var(--ok-bg); color:var(--ok); } .st-declined { background:var(--seal-bg); color:var(--seal); }
.co-card { background:var(--surface); border:1px solid var(--line); border-radius:8px; padding:1.1rem 1.3rem; margin-bottom:.9rem; }
.co-card .co-name { font-family:var(--display); font-weight:700; font-size:1.25rem; }
.co-card .co-meta { color:var(--muted); font-size:.9rem; margin:.15rem 0 .55rem; }
.co-card p { margin:0 0 .5rem; line-height:1.55; max-width:75ch; }
.co-card a { color:var(--ink) !important; font-weight:600; text-decoration-color:var(--brass); text-underline-offset:3px; }
.verified { display:inline-flex; align-items:center; gap:.3rem; background:var(--ok-bg); color:var(--ok); border-radius:999px; padding:2px 10px; font-size:.78rem; font-weight:700; margin-left:.5rem; vertical-align:middle; }
.kv { display:grid; grid-template-columns:9rem 1fr; gap:.35rem .9rem; font-size:.94rem; }
.kv span { color:var(--muted); }
.notice { border-radius:8px; padding:.9rem 1.1rem; margin:.4rem 0 1rem; line-height:1.5; }
.notice.pending { background:var(--warn-bg); border:1px solid #F2D2A5; } .notice.approved { background:var(--ok-bg); border:1px solid #B7DFC6; } .notice.declined { background:var(--seal-bg); border:1px solid #F2B8B2; }

/* ---------- hero report card ---------- */
.st-key-ctarow [data-testid="stHorizontalBlock"] { gap:.7rem !important; flex-wrap:wrap; justify-content:flex-start; }
.st-key-ctarow [data-testid="stColumn"], .st-key-ctarow [data-testid="column"] { flex:0 0 auto !important; width:auto !important; min-width:0 !important; }
.st-key-ctarow .stButton>button { width:auto; padding:.65rem 1.5rem; }
.st-key-ctarow .stButton>button * { overflow:visible !important; text-overflow:clip !important; white-space:nowrap !important; }
.hero-chips { display:flex; flex-wrap:wrap; gap:.5rem; margin-top:1rem; }
.hero-chips span { background:var(--surface); border:1px solid var(--line); border-radius:999px; padding:.25rem .8rem; font-size:.85rem; font-weight:500; color:var(--ink-2); }
.hero-chips span::before { content:""; display:inline-block; width:.45rem; height:.45rem; border-radius:50%; background:var(--ok); margin-right:.45rem; vertical-align:middle; }
.report { background:var(--surface); border:1px solid var(--line); border-top:4px solid var(--c); border-radius:14px; padding:1.1rem 1.4rem 1rem; margin-top:1.2rem; box-shadow:0 24px 48px -30px rgba(15,34,53,.5); }
.report-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem; }
.report-label { color:var(--muted); font-size:.85rem; font-weight:600; }
.report-chip { padding:.25rem .85rem; border-radius:999px; font-weight:700; font-size:.85rem; }
.report-body { display:flex; align-items:center; gap:1.2rem; padding-bottom:1rem; }
.report-body .gauge { width:118px; height:118px; flex:none; margin:0; }
.report-body .gauge-in { width:90px; height:90px; }
.report-body .gauge-in b { font-size:1.5rem; }
.report-title { font-family:var(--display); font-weight:700; font-size:1.2rem; line-height:1.25; }
.report-co { color:var(--muted); font-size:.9rem; margin:.15rem 0 .45rem; }
.report-snip { color:var(--ink-2); font-size:.9rem; line-height:1.5; margin:0; }
.report-sub { font-family:var(--display); font-weight:700; font-size:.95rem; border-top:1px solid var(--line); padding-top:.8rem; }
.report-flags { list-style:none; margin:.4rem 0 0; padding:0; }
.report-flags li { display:flex; gap:.7rem; align-items:flex-start; padding:.5rem 0; font-size:.92rem; line-height:1.4; }
.report-flags li + li { border-top:1px solid #EEF1F4; }
.sev { flex:none; min-width:4.4rem; text-align:center; font-size:.7rem; font-weight:700; padding:2px 8px; border-radius:999px; margin-top:.1rem; }
.sev-high { background:var(--seal-bg); color:var(--seal); } .sev-med { background:var(--warn-bg); color:var(--warn); }
.sev-low { background:#E3EBF4; color:var(--ink); } .sev-good { background:var(--ok-bg); color:var(--ok); }
.report-foot { color:var(--muted); font-size:.78rem; margin-top:.5rem; }
@media (max-width:860px){ .steps{grid-template-columns:1fr 1fr;} .flags{grid-template-columns:1fr;} }
@media (max-width:520px){ .steps{grid-template-columns:1fr;} .glance div{grid-template-columns:1fr;gap:.1rem;} }
</style>
"""

SHIELD = ('<svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2 4 5v6c0 5 3.4 9.3 8 11 4.6-1.7 8-6 8-11V5l-8-3Z" '
          'fill="#E3B04B"/><path d="m8.5 12 2.5 2.5 4.5-5" fill="none" stroke="#0F2235" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def h(html: str) -> str:
    """Collapse multi-line HTML to one line so Markdown never treats indented lines as code."""
    return " ".join(line.strip() for line in html.strip().splitlines())


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def gauge(score, color, label="fraud risk"):
    return (f'<div class="gauge" style="--p:{score};--c:{color}"><div class="gauge-in">'
            f'<b>{score}%</b><span>{label}</span></div></div>')


def card(html):
    st.markdown(f'<div class="card">{html}</div>', unsafe_allow_html=True)


def section(anchor, title, lede=""):
    p = f'<p class="sec-lede">{lede}</p>' if lede else ""
    st.markdown(h(f'<div id="{anchor}" class="sec-head"><div class="sec-title" role="heading" aria-level="2">{title}</div>{p}</div>'),
                unsafe_allow_html=True)


def show_df(df):
    """Full-width table that works on both older and newer Streamlit versions."""
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True)


def show_iframe(src, height):
    """Embed a page; st.iframe replaced st.components.v1.iframe in newer Streamlit."""
    if hasattr(st, "iframe"):
        st.iframe(src, height=height)
    else:
        import streamlit.components.v1 as components
        components.iframe(src, height=height)
