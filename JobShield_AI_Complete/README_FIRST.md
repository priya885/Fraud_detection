# JobShield AI - complete package

- `jobshield/`        the full application (more detail in jobshield/README.md)
- `presentations/`    BE project first-review and second-review decks
- `docs/`             voice-over script for the company verification demo video

## Quick start
    cd jobshield
    pip install -r requirements.txt        (Python 3.11 or later)
    streamlit run app.py

1. Open the **Admin** login first and create the admin account (one-time set-up).
2. Edit `jobshield/config.py` with your own contact details and map location.
3. Copy your `fraud_model.pkl` next to `app.py` to enable the ML model (without it the rule engine is used).
4. Run the tests:  `python -m unittest discover tests -v`

Before presenting: fill in the bracketed placeholders on the title slide of both decks (date, register number, supervisor).
