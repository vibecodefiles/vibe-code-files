# Alt Text Helper

1. `pip install -r requirements.txt` and set `GEMINI_API_KEY`.
2. `python alt_helper.py scan sample-site` writes `review.csv`.
3. Check each row and type yes in the approved column.
4. `python alt_helper.py apply sample-site` changes the approved images and saves a .bak copy of each page.

Work on a copy of your site. Run `pytest` for the tests.
