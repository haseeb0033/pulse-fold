import csv
from pathlib import Path
from flask import Flask, request, render_template, jsonify
from engine import parse, group

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2_000_000
DEMO = Path(__file__).with_name("demo.csv").read_text()


@app.after_request
def privacy(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'"
    return response


@app.route("/", methods=["GET","POST"])
def index():
    source = request.form.get("data", DEMO).replace("\r\n", "\n")
    try:
        rows = parse(source)
        groups = group(rows)
    except (ValueError, OverflowError, csv.Error):
        return "Check the header, unique IDs, timestamp offsets, field lengths and states.", 400
    if request.form.get("action") == "export":
        reply = jsonify(groups)
        reply.headers["Content-Disposition"] = "attachment; filename=pulse-fold.json"
        return reply
    return render_template("index.html", source=source, sample=source==DEMO,
                           count=len(rows), groups=groups, exact=len(group(rows,exact=True)))


if __name__ == "__main__":
    app.run(port=5054, host="127.0.0.1", debug=False)
