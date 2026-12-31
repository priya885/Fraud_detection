import html
import streamlit as st
import auth, linkcheck
from styles import gauge

E = html.escape


def render(user):
    st.markdown('<div class="hero"><h1>Website Link Checker</h1><p>Paste a job link or a company website to check whether it looks fake or genuine</p></div>', unsafe_allow_html=True)
    with st.form("linkcheck"):
        url = st.text_input("Website link", placeholder="https://company.com/careers/apply")
        live = st.checkbox("Also open the page and scan its content (needs internet, takes a few seconds)", value=True)
        go = st.form_submit_button("Check link")
    if not go:
        return
    with st.spinner("Checking the link..."):
        r = linkcheck.analyse(url, live=live)
    if r.get("error"):
        st.warning(r["error"]); return
    auth.add_history(user["id"], "link", r["host"], r["score"], r["verdict"],
                     {"reg": r["reg"], "reasons": [m for _, m in r["reasons"]]})
    if r.get("exists") is False:
        st.error("No working website exists at this address. Do not send personal details, documents or money.")
    elif r.get("age_days") is not None and r["age_days"] < 90:
        st.warning(f"This website's domain was registered only {r['age_days']} days ago. Be careful before you trust it.")
    a, b = st.columns([1, 2])
    with a:
        st.markdown(f'<div class="card">{gauge(r["score"], r["color"])}<p style="text-align:center;margin-top:12px">'
                    f'<span class="badge" style="background:{r["color"]}33;color:{r["color"]}">{r["verdict"]}</span></p>'
                    f'<p style="text-align:center;color:var(--muted);font-size:.8rem">{r["source"]}</p></div>', unsafe_allow_html=True)
    with b:
        st.markdown("#### Why this result?")
        cls = {"high": "r-high", "med": "r-med", "low": "r-low", "good": "r-good"}
        icon = {"high": "🚩", "med": "⚠️", "low": "ℹ️", "good": "✅"}
        for lvl, msg in r["reasons"]:
            st.markdown(f'<div class="reason {cls[lvl]}">{icon[lvl]} {E(msg)}</div>', unsafe_allow_html=True)
        facts = [("Domain", r["reg"])]
        if r["age_days"] is not None:
            facts.append(("Domain age", f'{r["age_days"]} days'))
        if r.get("created"):
            facts.append(("Domain registered on", r["created"]))
        if r.get("exists") is not None:
            facts.append(("Website online", "Yes" if r["exists"] else "No"))
        if r["final"]:
            facts.append(("Final address", r["final"]))
        if r["title"]:
            facts.append(("Page title", r["title"]))
        st.markdown('<div class="card">' + "".join(f'<div><span style="color:var(--muted)">{k}:</span> <code>{E(str(v))}</code></div>' for k, v in facts) + "</div>",
                    unsafe_allow_html=True)
    if r["score"] >= 30:
        st.info("Do not enter personal, bank or ID details on this site, and never pay to get a job. Verify the company on its official website.")
    st.caption("No automated check can prove a website is genuine. Even a trusted platform can host a fake posting, so copy the job text into the Job Detector too.")
