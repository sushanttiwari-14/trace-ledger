import json, os, sqlite3
from pathlib import Path
from flask import Flask, g, request, abort, render_template
import ledger
from matcher import signature

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=256 * 1024**2, TRUSTED_HOSTS=["127.0.0.1", "localhost"]
)
HOST = "127.0.0.1:8765"
app.config["DB"] = Path(
    os.getenv("LEDGER_DB", Path.home() / ".trace-ledger" / "history.sqlite")
)


@app.before_request
def begin():
    if request.method == "POST" and (
        request.host != HOST or request.headers.get("Origin") != "http://" + HOST
    ):
        abort(403)
    g.db = ledger.connect(app.config["DB"])
    g.db.execute("begin immediate" if request.method == "POST" else "begin")
    g.token = ledger.token(g.db)


@app.teardown_request
def close(error):
    if "db" in g:
        g.db.close()


@app.after_request
def protect(r):
    r.headers["Cache-Control"] = "no-store"
    r.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'"
    )
    return r


@app.errorhandler(sqlite3.Error)
def storage(error):
    return "Storage unavailable. Reload and check the last receipt.", 503


@app.post("/api/<action>")
def write(action):
    if request.headers.get("X-Revision") != g.token:
        return "History changed. Reload before trying again.", 409
    if action == "reset":
        ledger.reset(g.db)
        result = {}
    elif action == "import":
        file = request.files.get("file")
        if not file or not file.filename.lower().endswith(".txt"):
            return "Choose one .txt file.", 400
        try:
            result = ledger.ingest(g.db, file.stream, Path(file.filename).name)
        except ValueError as e:
            return str(e), 400
        if not result["added"] and "empty" not in request.form:
            return result, 202
    else:
        abort(404)
    g.db.commit()
    return result


@app.get("/")
@app.get("/issues/<int:i>")
def index(i=None):
    db = g.db
    row = db.execute("select receipt from weeks order by w desc limit 1").fetchone()
    receipt = json.loads(row[0]) if row else {"w": 0}
    w = receipt["w"]
    issues = ledger.overview(db, w)
    page = max(1, request.args.get("page", 1, type=int))
    offset = (page - 1) * 50
    ctx = dict(r=receipt, w=w, page=page, offset=offset)
    if i is None:
        return render_template("list.html", issues=issues.values(), **ctx)
    if i not in issues:
        abort(404)
    week = request.args.get("week", 0, type=int)
    a = issues[i]
    rows = db.execute(
        """select * from reports where i=? and (?=0 or w=?) order by time desc,id limit 50 offset ?""",
        (i, week, week, min(offset, 10**10)),
    ).fetchall()
    if not rows:
        abort(404)

    def fetch(k):
        if k is None:
            return
        record = db.execute(
            "select * from reports join traces using(k) where i=? and k=?", (i, k)
        ).fetchone()
        if not record:
            abort(404)
        return dict(record, sig=signature(record["trace"]))

    selected = fetch(request.args.get("key", rows[0]["k"], type=int))
    releases = [
        x[0]
        for x in db.execute(
            "select distinct release from reports where i=? order by release", (i,)
        )
    ]
    return render_template(
        "detail.html",
        a=a,
        rows=rows,
        week=week,
        s=selected,
        b=fetch(selected["example"]),
        releases=releases,
        **ctx
    )


if __name__ == "__main__":
    from waitress import serve

    path = app.config["DB"]
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = ledger.connect(path)
    ledger.setup(db)
    db.close()
    print("http://" + HOST, flush=True)
    serve(app, host="127.0.0.1", port=8765, max_request_body_size=256 * 1024**2)
