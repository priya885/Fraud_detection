"""Company dashboard: verification status and a summary of the submitted details."""
import html
import streamlit as st
import companies, config

E = html.escape
LABEL = {"pending": "Pending review", "approved": "Verified", "declined": "Declined"}


def render(user):
    own = companies.get_own(user["id"])
    st.markdown(f'<div class="hero"><h1>Company dashboard</h1><p>Welcome, {E(user["username"])}</p></div>', unsafe_allow_html=True)
    if not own:
        st.warning("No company profile is linked to this account. Please contact support."); return
    status = own["status"]
    st.markdown(f'<span class="status st-{status}">{LABEL[status]}</span>', unsafe_allow_html=True)
    if status == "pending":
        body = "<b>Your application is under review.</b> Our admin team is verifying your registration details in the background. You will see the result here once it is done."
    elif status == "approved":
        body = "<b>Your company is verified.</b> Your profile is now visible to job seekers in the Companies directory."
    else:
        extra = f" <br>Message from the admin team: {E(own['message_to_company'])}" if own.get("message_to_company") else ""
        body = f"<b>Your application was declined.</b>{extra}<br>If you believe this is a mistake, contact {E(config.CONTACT['email'])}."
    st.markdown(f'<div class="notice {status}">{body}</div>', unsafe_allow_html=True)
    rows = [("Company", own["name"]), ("Registration no.", own["registration_no"]), ("Industry", own["industry"]), ("Size", own["size"]),
            ("Website", own["website"]), ("Phone", own["phone"]), ("Address", own["address"]), ("Contact person", f"{own['contact_person']} ({own['designation']})"),
            ("Document", own["doc_name"] or "Not uploaded"), ("Applied on", (own["created_at"] or "")[:10])]
    st.markdown('<div class="card"><div class="kv">' + "".join(f"<span>{k}</span><div>{E(str(v or '-'))}</div>" for k, v in rows) + "</div></div>", unsafe_allow_html=True)
    if status != "declined":
        st.caption("Use the Profile page to update your description, phone, address and other details.")
