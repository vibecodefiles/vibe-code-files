# Quiet Notes
A notes app with two versions of its login. first_version.py has mistakes on purpose, so never put it online.

    python -m venv .venv        # then activate it
    pip install -r requirements.txt
    python checks.py            # eight safety checks for both versions
    pytest

To run the fixed app, set SECRET_KEY to a long random value, then run python app.py. Use these checks only on your own app.
