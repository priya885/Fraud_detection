# JobShield AI

**An Intelligent NLP-Based Framework for Detecting Fake Job Postings and Assessing Employment Trust**
Final year project, 2026.

JobShield AI helps job seekers check a posting before applying, improve their resume and find suitable roles.

## Features
| Page | What it does |
|---|---|
| Home | Scrolling landing page: about, features, how scoring works, red flags, FAQ, contact form and location map. Sticky top panel with in-page links. |
| Job Detector | Fraud-risk score (0 to 100), verdict and the reasons behind it. Trained model blended 60/40 with an explainable rule engine. |
| Link Checker | Paste a job link or company website. A website that does not exist is flagged as high risk with the reason; recently created domains are flagged with their registration date; an offline check is reported honestly instead of blaming the site. Checks the address for scam patterns (look-alike brands, shortened links, risky domains) and can safely open the page to check domain age, redirects, certificate and scam wording. |
| Resume ATS | ATS score, detected skills, improvement checklist and keyword match against a job description. |
| Job Matches | Best-fit roles from a built-in catalogue and live remote listings (Remotive API). |
| History | Every scan and resume check, with a score trend. |
| Admin | Statistics, user management and contact-form messages. Admin portal sign-in only. |
| Companies (job seekers) | Directory of employers that passed admin verification. Job seekers see approved companies only, and only public details. |
| Scam Reports | Job seekers report fake websites; every signed-in user can read the reports. Anonymous, comments masked, one report per user per site. Admins hide abusive reports and confirm or dismiss websites. |
| Company portal | Companies register with details and a proof document, then track status (pending, verified, declined) and edit their profile. |
| Company Review (admin) | Review applications, run automatic background checks, tick the manual verification checklist, then approve or decline. Declined companies go to an admin-only Fake / Declined list. |
| Accounts | Three separate sign-in portals (Job Seeker, Company, Admin) with bcrypt-hashed passwords and security-question password reset. |

## Run
Requires Python 3.11 or later.
```bash
pip install -r requirements.txt
streamlit run app.py
```
Place `fraud_model.pkl` next to `app.py` to enable the ML model. Without it the app uses the rule engine only.

## Portals and company verification
1. **Admin set-up:** open the **Admin** portal. While no admin exists it shows a one-time set-up form (optional `ADMIN_SETUP_CODE` in `config.py`). Job-seeker sign-up never creates an admin.
2. **Company:** the **Company** portal lets a company register (details + registration certificate). Its status starts as *pending*.
3. **Admin review:** in **Company Review** the admin runs background checks (official email, website link check, registration number format, scam wording, duplicate or repeat applicants, document), ticks the manual checklist (MCA / GST verification, website and phone, documents) and approves or declines.
4. **Approved:** the profile appears in **Companies** for job seekers. **Declined:** the company is added to the admin-only **Fake / Declined** list, can never re-register with the same registration number or website, and sees only the message the admin chose to send. Job seekers never see pending or declined companies.
5. Every decision is written to an audit log (who, what, when).

## Community scam reports
- Job seekers open **Scam Reports** > *Report a website*, choose what happened and (optionally) describe it. Other users see the website, how many users reported it, the type of scam and masked comments.
- The reporter's name is never shown. Emails, phone numbers and links in comments are replaced with [hidden] markers. Reported links are shown as plain text, never clickable.
- One report per user per website, up to 10 a day. Well-known job platforms and companies verified by JobShield cannot be reported as a whole website.
- Admin: **Scam Reports > Moderation** hides abusive reports, and marks a website *Confirmed scam* (shown to everyone) or *Dismissed* (removed from the public list).

## Personalise
Edit **`config.py`**: project title, developer, guide, institution, contact details, map location and the risk thresholds
(`RISK_FAKE = 60`, `RISK_SUSPICIOUS = 30`). The Home page updates automatically.

## Structure
```
app.py          entry point and routing
config.py       project details, contact, location, risk bands
auth.py         SQLite + bcrypt: users, role-based login, history, messages, admin queries
reports.py      community scam reports: submit, public view, admin moderation
companies.py    company accounts, verification workflow, permissions, public directory
verification.py automatic background checks shown to the admin
detector.py     ML model + rule engine
linkcheck.py    website link analysis (URL checks + safe live page check)
resume.py       resume parsing and ATS scoring
jobs.py         role catalogue and live listings
styles.py       design system (CSS) and small HTML helpers
views/          one file per page (home, detect, link_check, ats, company_*, verified_companies, admin_login, jobs_view, history, admin, login, signup, reset, dashboard)
.streamlit/     theme settings
```

## Notes
- Risk bands are shared by the detector, home page and admin statistics, so counts always match the verdict labels.
- User-supplied and API text is HTML-escaped before display. Usernames are limited to letters, numbers, `. _ -`.
- The detector is a screening aid, not proof. Users should always verify a company independently.

## Publish a public link (Streamlit Community Cloud)
1. Push the project to a GitHub repository (`.gitignore` keeps `platform.db` and secrets out; do commit `fraud_model.pkl`).
2. At share.streamlit.io choose **Create app**, pick the repository, branch `main` and main file `app.py`.
3. Under **Advanced settings > Secrets** add `ADMIN_SETUP_CODE = "choose-a-long-secret"`, then deploy.
4. Open the new `https://<name>.streamlit.app` link and create the admin account straight away, using that code.

Notes: apps sleep after 12 hours without visitors (anyone can wake them). Data in `platform.db` is not guaranteed to survive a restart or redeploy on this host, so treat it as a demo. Edit the contact details in `config.py` first, because they become public.
