"""Project-wide settings. Edit the values below to personalise the app."""
import os

APP_NAME = "JobShield AI"
TAGLINE = "Check the job before you apply."
PROJECT_TITLE = "An Intelligent NLP-Based Framework for Detecting Fake Job Postings and Assessing Employment Trust"
PROJECT_LABEL = "Final year project"

DEVELOPER = "Riya"
GUIDE = "Your project guide's name"
INSTITUTION = "Your college / university"
YEAR = 2026

CONTACT = {
    "email": "your.email@example.com",
    "phone": "+91 00000 00000",
    "linkedin": "https://www.linkedin.com/in/your-profile",
    "github": "https://github.com/your-username",
}

LOCATION = {
    "name": "Your college / university",
    "address": "Street, Area, Chennai, Tamil Nadu, India",
    "lat": 13.0827,
    "lon": 80.2707,
    "availability": "Mon to Fri, 9:00 am to 5:00 pm IST",
}

# Risk bands used everywhere (detector verdicts, home stats, admin stats)
RISK_FAKE = 60
RISK_SUSPICIOUS = 30

# Required to create the first admin account in the Admin portal when set. Keep it OUT of the code on a public site:
# set it as an environment variable / Streamlit secret named ADMIN_SETUP_CODE.
ADMIN_SETUP_CODE = os.environ.get("ADMIN_SETUP_CODE", "")

# Company verification
COMPANY_DOC_MAX_MB = 5
