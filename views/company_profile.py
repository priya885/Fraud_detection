import streamlit as st
import companies


def render(user):
    st.markdown('<div class="hero"><h1>Company profile</h1><p>Keep your public details up to date</p></div>', unsafe_allow_html=True)
    own = companies.get_own(user["id"])
    if not own:
        st.warning("No company profile is linked to this account."); return
    if own["status"] == "declined":
        st.error("This application was declined, so the profile is read-only."); return
    st.info("Name, registration number and website are locked after submission. Contact the admin team to change them.")
    c1, c2, c3 = st.columns(3)
    c1.text_input("Company name", own["name"], disabled=True)
    c2.text_input("Registration number", own["registration_no"], disabled=True)
    c3.text_input("Website", own["website"], disabled=True)
    with st.form("company_profile_form"):
        a, b = st.columns(2)
        industry = a.selectbox("Industry", companies.INDUSTRIES, index=companies.INDUSTRIES.index(own["industry"]) if own["industry"] in companies.INDUSTRIES else 0)
        size = b.selectbox("Company size (employees)", companies.SIZES, index=companies.SIZES.index(own["size"]) if own["size"] in companies.SIZES else 0)
        phone = a.text_input("Phone number", own["phone"])
        address = b.text_input("Office address", own["address"])
        description = st.text_area("About the company (50 to 1500 characters)", own["description"], height=140)
        person = a.text_input("Contact person", own["contact_person"])
        designation = b.text_input("Designation", own["designation"] or "")
        linkedin = st.text_input("LinkedIn company page", own["linkedin"] or "")
        go = st.form_submit_button("Save changes")
    if go:
        ok, msg = companies.update_own_profile(user["id"], {"industry": industry, "size": size, "phone": phone, "address": address, "description": description,
                                                            "contact_person": person, "designation": designation, "linkedin": linkedin})
        (st.success if ok else st.error)(msg)
