# OCR Test Bench

1. Install Tesseract, then `pip install -r requirements.txt`.
2. `python classic.py samples` tests Tesseract. Nothing leaves your computer.
3. Set `GEMINI_API_KEY`, then `python vision.py samples/stamp.png`. This sends the image to Google.

Run `pytest` for the tests of the number checks. The sample invoices are made up.
