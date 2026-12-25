"""Receipt Reader: upload a photo, read the numbers, and check that they add up."""
import os

from flask import Flask, render_template, request

import ai
import images
import receipts

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/")
def read():
    photo = request.files.get("photo")
    if not photo or not photo.filename:
        return render_template("index.html", error="Please choose a photo first."), 400
    try:
        receipt = ai.read_receipt(images.prepare(photo.read()))
    except images.BadImage as err:
        return render_template("index.html", error=str(err)), 400
    except ai.AiProblem as err:
        return render_template("index.html", error=str(err)), 502
    return render_template("index.html", receipt=receipt, problems=receipts.problems(receipt))


@app.errorhandler(413)
def too_large(_):
    return render_template("index.html", error="This photo is larger than 10 MB."), 413


if __name__ == "__main__":
    if not os.environ.get("GEMINI_API_KEY"):
        raise SystemExit("Set GEMINI_API_KEY before you start the app.")
    app.run(host="127.0.0.1", port=5000)  # only this computer can open it
