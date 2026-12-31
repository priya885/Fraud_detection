"""Community scam reports page. Job seekers: browse, report, manage own reports. Admin: browse and moderate."""
import html
import streamlit as st
import linkcheck, reports

E = html.escape
STYLE = """<style>
.rep-cats { color:var(--muted); font-size:.88rem; margin:.1rem 0 .5rem; }
.rep-quote { border-left:3px solid var(--line); padding:.1rem .8rem; margin:.35rem 0; color:var(--ink-2); font-size:.93rem; }
.rep-url { font-family:ui-monospace,Consolas,monospace; font-size:.85rem; color:var(--muted); word-break:break-all; }
</style>"""
BADGE = {"high": "st-declined", "med": "st-pending", "low": "st-pending", "good": "st-approved"}


def render(user):
    st.markdown(STYLE, unsafe_allow_html=True)
    st.markdown('<div class="hero"><h1>Scam reports</h1><p>Websites that job seekers have reported as fake, shared so others can stay safe</p></div>', unsafe_allow_html=True)
    slot = st.container()                       # fixed slot, so a banner appearing or vanishing never resets the selected tab
    notice = st.session_state.pop("rep_flash", None)
    if notice:
        slot.success(notice)
    if user["role"] == "admin":
        t1, t2 = st.tabs(["Reported websites", "Moderation"])
        with t1: _browse()
        with t2: _moderation(user)
    else:
        t1, t2, t3 = st.tabs(["Reported websites", "Report a website", "My reports"])
        with t1: _browse()
        with t2: _report_form(user)
        with t3: _mine(user)


def _browse():
    s = reports.public_stats()
    for col, (lab, val) in zip(st.columns(3), [("Websites reported", s["sites"]), ("Reports from users", s["reports"]), ("Confirmed by admin", s["confirmed"])]):
        with col:
            st.markdown(f'<div class="card"><div class="metric">{val}</div><div class="metric-label">{lab}</div></div>', unsafe_allow_html=True)
    st.info("Reports are written by JobShield users. They are not verified unless marked **Confirmed scam**. Never open a reported website or share personal details with it.")
    c1, c2 = st.columns([3, 1])
    q = c1.text_input("Search by website or type of scam", placeholder="e.g. naukri or registration fee", key="rep_search")
    sort = c2.selectbox("Sort by", ["Most reported", "Newest"], key="rep_sort")
    sites = reports.public_sites(q, "newest" if sort == "Newest" else "count")
    if not sites:
        st.info("No reports match your search." if q else "No websites have been reported yet. If you meet a fake job website, use the Report a website tab.")
        return
    for site in sites:
        confirmed = site["verdict"] == "confirmed"
        badge = '<span class="status st-declined">Confirmed scam</span>' if confirmed else f'<span class="status st-pending">Reported by {site["count"]} user{"s" if site["count"] != 1 else ""}</span>'
        cats = " | ".join(f"{E(c)} ({n})" if n > 1 else E(c) for c, n in site["categories"])
        quotes = "".join(f'<div class="rep-quote">{E(c)}</div>' for c in site["comments"])
        r = linkcheck.analyse(site["example_url"], live=False)
        auto = "" if r.get("error") else f'<div class="co-meta">Automatic link check: {r["score"]}/100 ({E(r["verdict"])})</div>'
        st.markdown(f'<div class="co-card"><div class="co-name">{E(site["key"])} {badge}</div><div class="rep-url">{E(site["example_url"])}</div>'
                    f'<div class="rep-cats">{cats}</div>{quotes}{auto}<div class="co-meta">{site["count"]} report{"s" if site["count"] != 1 else ""}, latest on {E(site["latest"])}</div></div>',
                    unsafe_allow_html=True)


def _report_form(user):
    st.markdown("Found a fake job website, offer or company? Tell other users. Your name is never shown.")
    with st.form("report_form", clear_on_submit=True):
        url = st.text_input("Website or job link", placeholder="https://fake-jobs.example")
        cat = st.selectbox("What happened?", reports.CATEGORIES)
        comment = st.text_area(f"Describe it (optional, up to {reports.MAX_COMMENT} characters). Do not include phone numbers or personal details.", height=110)
        ok = st.checkbox("I confirm this report is true to the best of my knowledge")
        go = st.form_submit_button("Submit report")
    if go:
        if not ok:
            st.error("Please confirm that your report is truthful."); return
        try:
            done, msg = reports.submit_report(user, url, cat, comment)
        except PermissionError as e:
            st.error(str(e)); return
        if not done:
            st.error(msg); return
        r = linkcheck.analyse(url, live=False)
        extra = "" if r.get("error") else f" For reference, our automatic check scored this link {r['score']}/100 ({r['verdict']})."
        st.session_state.rep_flash = msg + extra
        st.rerun()          # refresh so the Reported websites tab shows the new report straight away


def _mine(user):
    rows = reports.my_reports(user)
    if not rows:
        st.info("You have not reported any websites yet."); return
    for r in rows:
        note = " (removed by moderators)" if r["status"] == "hidden" else ""
        with st.expander(f"{r['key']}  |  {r['created_at'][:10]}{note}"):
            st.write(r["category"])
            if r["comment"]: st.write(r["comment"])
            if st.button("Withdraw this report", key=f"wd{r['id']}"):
                ok, msg = reports.withdraw(user, r["id"])
                st.session_state.rep_flash = msg; st.rerun()


def _moderation(admin):
    n = reports.counts(admin)
    for col, (lab, val) in zip(st.columns(3), [("Websites", n["sites"]), ("Visible reports", n["visible"]), ("Hidden reports", n["hidden"])]):
        with col:
            st.markdown(f'<div class="card"><div class="metric">{val}</div><div class="metric-label">{lab}</div></div>', unsafe_allow_html=True)
    st.caption("Hide abusive or false reports, and confirm or dismiss a website. Dismissed websites disappear from the public list.")
    sites = reports.admin_sites(admin)
    if not sites: st.info("There are no visible reports.")
    for s in sites:
        tag = {"confirmed": "CONFIRMED", "dismissed": "DISMISSED"}.get(s["verdict"], "")
        with st.expander(f"{s['key']}  |  {s['count']} report(s)  {tag}"):
            st.markdown(f'<div class="rep-url">{E(s["example_url"])}</div>', unsafe_allow_html=True)
            b1, b2, b3 = st.columns(3)
            for col, (label, v, k) in zip((b1, b2, b3), (("Confirm as scam", "confirmed", "c"), ("Dismiss (not a scam)", "dismissed", "d"), ("Clear decision", None, "x"))):
                if col.button(label, key=f"{k}_{s['key']}"):
                    ok, msg = reports.set_site_verdict(admin, s["key"], v); st.session_state.rep_flash = msg; st.rerun()
            for r in reports.admin_reports(admin, "visible", s["key"]):
                st.markdown(f"**{E(r['username'] or 'deleted user')}** on {E(r['created_at'][:16])}: {E(r['category'])}" + (f"<br>{E(r['comment'])}" if r["comment"] else ""), unsafe_allow_html=True)
                with st.form(f"hide{r['id']}"):
                    reason = st.text_input("Reason for hiding this report", key=f"hr{r['id']}")
                    if st.form_submit_button("Hide this report"):
                        ok, msg = reports.hide_report(admin, r["id"], reason)
                        if ok: st.session_state.rep_flash = msg; st.rerun()
                        else: st.error(msg)
    hidden = reports.admin_reports(admin, "hidden")
    if hidden:
        st.markdown("##### Hidden reports")
        for r in hidden:
            st.write(f"{r['key']} by {r['username'] or 'deleted user'}: hidden because \"{r['hidden_reason']}\"")
            if st.button("Restore", key=f"rs{r['id']}"):
                ok, msg = reports.restore_report(admin, r["id"]); st.session_state.rep_flash = msg; st.rerun()
