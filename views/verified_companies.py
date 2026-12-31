"""Job-seeker view: only companies that passed admin verification (public fields only)."""
import html
import streamlit as st
import companies

E = html.escape


def render(user):
    st.markdown('<div class="hero"><h1>Verified companies</h1><p>Employers that passed JobShield background verification</p></div>', unsafe_allow_html=True)
    q = st.text_input("Search by company, industry or city", placeholder="e.g. Information Technology or Chennai")
    rows = companies.public_companies(q)
    if not rows:
        st.info("No verified companies match your search yet." if q else "No companies have been verified yet. Please check back soon."); return
    st.caption(f"{len(rows)} verified {'company' if len(rows) == 1 else 'companies'}")
    for c in rows:
        site = c["website"] if str(c["website"]).startswith(("http://", "https://")) else ""
        link = f'<a href="{E(site)}" target="_blank" rel="noopener">{E(site)}</a>' if site else ""
        meta = " · ".join(E(str(x)) for x in (c["industry"], c["address"], f"{c['size']} employees" if c["size"] else "") if x)
        st.markdown(f'<div class="co-card"><div class="co-name">{E(c["name"])}<span class="verified">Verified</span></div>'
                    f'<div class="co-meta">{meta}</div><p>{E(c["description"] or "")}</p>{link}</div>', unsafe_allow_html=True)
    st.caption("Verification means the company passed our background checks. It does not guarantee any individual job offer, so keep checking postings with the Job Detector.")
