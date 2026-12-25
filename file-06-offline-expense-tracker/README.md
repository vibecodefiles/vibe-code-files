# Home Expenses
An expense tracker that works offline and syncs later. It has no login, so keep it on your own computer.

    python -m venv .venv        # then activate it
    pip install -r requirements.txt
    python app.py               # open http://127.0.0.1:5000
    playwright install chromium # once, for the tests
    pytest

Set SAFE=0 to see the first version, which can lose a change.
