# Receipt Reader
Upload a photo of a receipt. The app reads the numbers with AI and tells you when they do not add up.

    python -m venv .venv        # then activate it
    pip install -r requirements.txt
    python app.py               # open http://127.0.0.1:5000
    pytest

Set `GEMINI_API_KEY` before you start the app. Your photo goes to Google's AI service, so use the made-up sample receipt for testing. The tests use a stand-in AI answer.
