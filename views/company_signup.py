import streamlit as st
import companies
from views import portals

QUESTIONS = ["What is your pet's name?", "What is your favourite teacher's name?", "What city were you born in?", "What is your favourite book?"]


def render():
    portals.header("company_signup")
    st.markdown('<div class="hero"><h1>Register your company</h1><p>Our admin team verifies every company before its profile is shown to job seekers</p></div>', unsafe_allow_html=True)
    with st.form("company_signup_form"):
        st.markdown("##### Login details")
        c1, c2 = st.columns(2)
        username = c1.text_input("Username")
        email = c2.text_input("Official company email")
        pw = c1.text_input("Password (min 8 characters)", type="password")
        pw2 = c2.text_input("Confirm password", type="password")
        question = c1.selectbox("Security question (for password reset)", QUESTIONS)
        answer = c2.text_input("Security answer")
        st.markdown("##### Company details")
        c3, c4 = st.columns(2)
        name = c3.text_input("Company name")
        reg = c4.text_input("Registration number (CIN / GSTIN / LLPIN)")
        industry = c3.selectbox("Industry", companies.INDUSTRIES)
        size = c4.selectbox("Company size (employees)", companies.SIZES)
        website = c3.text_input("Company website", placeholder="https://www.yourcompany.com")
        phone = c4.text_input("Phone number")
        address = st.text_input("Office address (area, city, state)")
        description = st.text_area("About the company (50 to 1500 characters)", height=120)
        st.markdown("##### Contact person and proof")
        c5, c6 = st.columns(2)
        person = c5.text_input("Contact person name")
        designation = c6.text_input("Designation")
        linkedin = st.text_input("LinkedIn company page (optional)", placeholder="https://www.linkedin.com/company/...")
        doc = st.file_uploader("Registration certificate or proof (PDF, PNG or JPG, max 5 MB)", type=["pdf", "png", "jpg", "jpeg"])
        go = st.form_submit_button("Submit for verification")
    if go:
        if pw != pw2:
            st.error("Passwords do not match.")
        else:
            ok, msg = companies.register_company(
                {"username": username, "email": email, "password": pw, "question": question, "answer": answer, "name": name,
                 "registration_no": reg, "industry": industry, "size": size, "website": website, "phone": phone, "address": address,
                 "description": description, "contact_person": person, "designation": designation, "linkedin": linkedin},
                (doc.name, doc.getvalue()) if doc else None)
            if ok:
                st.success(msg)
                st.session_state.company_registered = True
            else:
                st.error(msg)
    if st.session_state.get("company_registered"):
        if st.button("Go to company login", key="company_to_login"):
            st.session_state.company_registered = False
            st.session_state.page = "company_login"; st.rerun()
    if st.button("Back to company login", key="ghost_company_back"):
        st.session_state.page = "company_login"; st.rerun()
