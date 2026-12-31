"""Admin page: review company applications, run background checks, approve or decline. Declined = the admin-only Fake list."""
import html
import streamlit as st
import companies, verification

E = html.escape
ICON = {"pass": ("r-good", "✅"), "warn": ("r-med", "⚠️"), "fail": ("r-high", "🚩"), "info": ("r-low", "ℹ️")}


def render(user):
    st.markdown('<div class="hero"><h1>Company review</h1><p>Verify applicants, approve genuine companies and track the ones marked fake</p></div>', unsafe_allow_html=True)
    if st.session_state.get("flash"):
        st.success(st.session_state.pop("flash"))
    n = companies.counts(user)
    for col, (lab, key) in zip(st.columns(3), [("Pending review", "pending"), ("Verified", "approved"), ("Fake / declined", "declined")]):
        with col:
            st.markdown(f'<div class="card"><div class="metric">{n[key]}</div><div class="metric-label">{lab}</div></div>', unsafe_allow_html=True)
    t1, t2, t3 = st.tabs([f"Pending ({n['pending']})", f"Verified ({n['approved']})", f"Fake / Declined ({n['declined']})"])
    with t1:
        rows = companies.list_companies(user, "pending")
        if not rows: st.info("No applications are waiting for review.")
        for c in rows: _pending(user, c)
    with t2:
        rows = companies.list_companies(user, "approved")
        if not rows: st.info("No companies have been verified yet.")
        for c in rows: _approved(user, c)
    with t3:
        st.caption("Only admins can see this list. Job seekers and companies never see it.")
        rows = companies.list_companies(user, "declined")
        if not rows: st.info("No companies have been declined.")
        for c in rows: _declined(user, c)


def _details(user, c):
    rows = [("Company", c["name"]), ("Registration no.", c["registration_no"]), ("Industry / size", f"{c['industry']} / {c['size']}"),
            ("Website", c["website"]), ("Official email", c["email"] or "-"), ("Phone", c["phone"]), ("Address", c["address"]),
            ("Contact person", f"{c['contact_person']} ({c['designation'] or '-'})"), ("LinkedIn", c["linkedin"] or "-"), ("Applied on", (c["created_at"] or "")[:16])]
    st.markdown('<div class="kv">' + "".join(f"<span>{k}</span><div>{E(str(v or '-'))}</div>" for k, v in rows) + "</div>", unsafe_allow_html=True)
    st.markdown("**About the company**"); st.write(c["description"])
    doc = companies.get_document(user, c["id"])
    if doc:
        st.download_button(f"Download document ({doc[0]})", doc[1], file_name=doc[0], key=f"doc{c['id']}")
    else:
        st.caption("No document uploaded.")


def _history(user, c):
    log = companies.audit_log(user, c["id"])
    if log:
        with st.expander("Decision history"):
            for a in log:
                st.write(f"**{a['action'].title()}** by {a['admin'] or 'admin'} on {a['created_at'][:16]}" + (f": {a['note']}" if a["note"] else ""))


def _pending(user, c):
    cid = c["id"]
    with st.expander(f"{c['name']}  |  {c['registration_no']}  |  applied {(c['created_at'] or '')[:10]}"):
        _details(user, c)
        st.markdown("##### Background checks")
        live = st.checkbox("Include live website check (needs internet)", key=f"live{cid}")
        if st.button("Run background checks", key=f"run{cid}"):
            with st.spinner("Running checks..."):
                st.session_state[f"chk{cid}"] = verification.run_checks(user, c, live)
        results = st.session_state.get(f"chk{cid}")
        for r in results or []:
            cls, icon = ICON[r["status"]]
            st.markdown(f'<div class="reason {cls}">{icon} <b>{E(r["label"])}</b>: {E(r["detail"])}</div>', unsafe_allow_html=True)
        st.markdown("##### Decision")
        with st.form(f"decide{cid}"):
            ticks = {label: st.checkbox(label, key=f"m{cid}_{i}") for i, label in enumerate(companies.MANUAL_CHECKS)}
            decision = st.radio("Decision", ["Approve", "Decline (mark as fake)"], horizontal=True, key=f"d{cid}")
            msg = st.text_area("Message to the company (they will see this)", key=f"msg{cid}")
            note = st.text_area("Internal remarks (admin only, required when declining)", key=f"note{cid}")
            go = st.form_submit_button("Submit decision")
        if go:
            ok, out = companies.decide(user, cid, "approve" if decision == "Approve" else "decline", msg, note, ticks, results)
            if ok:
                st.session_state.flash = out; st.rerun()
            else:
                st.error(out)
        _history(user, c)


def _approved(user, c):
    cid = c["id"]
    with st.expander(f"{c['name']}  |  {c['registration_no']}  |  verified {(c['reviewed_at'] or '')[:10]}"):
        _details(user, c)
        with st.form(f"revoke{cid}"):
            reason = st.text_area("Reason for revoking approval (admin only)", key=f"rv{cid}")
            go = st.form_submit_button("Revoke approval and mark as fake")
        if go:
            ok, out = companies.decide(user, cid, "decline", "", reason)
            if ok: st.session_state.flash = out; st.rerun()
            else: st.error(out)
        _history(user, c)


def _declined(user, c):
    cid = c["id"]
    with st.expander(f"🚩 {c['name']}  |  {c['registration_no']}  |  declined {(c['reviewed_at'] or '')[:10]}"):
        _details(user, c)
        st.markdown(f'<div class="notice declined"><b>Internal remarks:</b> {E(c["internal_note"] or "-")}<br><b>Message sent to company:</b> {E(c["message_to_company"] or "-")}<br>'
                    f'<b>Decided by:</b> {E(c["reviewed_by_name"] or "-")}</div>', unsafe_allow_html=True)
        if st.button("Reopen for review", key=f"reopen{cid}"):
            ok, out = companies.reopen(user, cid)
            if ok: st.session_state.flash = out; st.rerun()
            else: st.error(out)
        _history(user, c)
