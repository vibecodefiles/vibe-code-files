import re
import sys

from flask import Flask, render_template_string, request
from markupsafe import Markup, escape

from library import Library

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Document Finder</title><style>*{box-sizing:border-box}body{margin:0;background:#fbf3df;color:#2b2010;font:16px/1.55 system-ui,sans-serif}main{max-width:760px;margin:0 auto;padding:30px 24px}h1{margin:0 0 14px;font-size:28px}form{display:flex;gap:10px;margin-bottom:18px}input{flex:1;padding:12px;border:1px solid #9b8860;border-radius:7px;font:inherit}button{padding:0 20px;border:0;border-radius:7px;background:#8a3b12;color:#fff;font:inherit;font-weight:600}article{background:#fff;border:1px solid #e2d3ac;border-radius:9px;padding:15px 19px;margin-bottom:12px}article p{margin:0 0 9px}cite{font-style:normal;font-weight:600;color:#8a3b12}mark{background:#ffe08a;padding:0 2px}.none{font-weight:600}</style></head><body><main><h1>Document Finder</h1><form><input name="q" value="{{ q }}" maxlength="200" aria-label="Your question" placeholder="Ask about your documents"><button>Find</button></form>
{% for r in results %}<article><p>{{ r.html }}</p><cite>{{ r.file }}{% if r.page %}, page {{ r.page }}{% endif %}</cite></article>{% endfor %}{% if q and not results %}<article class="none">I did not find this in your documents. Try other words.</article>{% endif %}{% if empty %}<p>No readable text: {{ empty|join(', ') }}</p>{% endif %}</main></body></html>"""


def create_app(folder="documents", strict=True):
    app, library = Flask(__name__), Library()
    empty = library.load(folder)

    @app.get("/")
    def home():
        q = request.args.get("q", "")[:200].strip()
        results = library.search(q, strict=strict) if q else []
        for r in results:
            r["html"] = Markup(re.sub("\x03", "</mark>", re.sub("\x02", "<mark>", str(escape(r["marked"])))))
        return render_template_string(PAGE, q=q, results=results, empty=empty)
    return app


if __name__ == "__main__":
    create_app(sys.argv[1] if len(sys.argv) > 1 else "documents").run(host="127.0.0.1", port=5000)
