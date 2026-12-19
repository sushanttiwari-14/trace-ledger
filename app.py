import json, os, sqlite3
from pathlib import Path
from threading import Lock
from flask import Flask, g, request, abort, render_template
import ledger
from matcher import signature

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=256 * 1024**2, TRUSTED_HOSTS=["127.0.0.1", "localhost"]
)
PORT = int(os.getenv("LEDGER_PORT", 8765))
HOST = f"127.0.0.1:{PORT}"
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


def timeline(times):
    """Bucket UTC observations into at most 56 equal intervals."""
    from datetime import datetime, timezone

    if not times:
        return None
    stamps = [
        datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp() for t in times
    ]
    step = max(3600, int((stamps[-1] - stamps[0]) / 56 / 3600 + 1) * 3600)
    start = stamps[0] // step * step
    bins = [0] * (int((stamps[-1] - start) // step) + 1)
    for t in stamps:
        bins[int((t - start) // step)] += 1
    labels = [
        datetime.fromtimestamp(start + j * step, timezone.utc).strftime("%b %d %H:%M")
        for j in range(len(bins))
    ]
    return dict(bins=bins, labels=labels, peak=max(bins), hours=step // 3600)


# One immutable-by-convention view. Revision and rows come from the same
# read transaction. Even a late reader publishing an old view can only
# cause a cache miss for a newer request.
_view_lock = Lock()
_last_view = (None, None)


def current_view(db, week):
    global _last_view
    key = (app.config["DB"], g.token, week)
    with _view_lock:
        if _last_view[0] == key:
            return _last_view[1]
    result = ledger.overview(db, week)
    with _view_lock:
        _last_view = (key, result)
    return result


@app.get("/")
@app.get("/issues/<int:i>")
def index(i=None):
    from evidence import compare_paths

    db = g.db
    latest = db.execute("select count(*) from weeks").fetchone()[0]
    w = min(latest, max(1, request.args.get("asof", latest, type=int)))
    receipt = (
        json.loads(
            db.execute("select receipt from weeks where w=?", (w,)).fetchone()[0]
        )
        if w
        else {}
    )
    issues = current_view(db, w)
    size = Path(app.config["DB"]).stat().st_size if latest else 0
    ctx = dict(
        r=receipt,
        w=w,
        latest=latest,
        size=size,
        issues=issues.values(),
        causes=sorted({a["cause"].strip().split(" ")[0] for a in issues.values()}),
    )
    if i is None:
        i = next(iter(issues), None)
    if i is None:
        return render_template("list.html", **ctx)
    page = max(1, request.args.get("page", 1, type=int))
    offset = (page - 1) * 50
    ctx.update(page=page, offset=offset)
    if i not in issues:
        abort(404)
    week = request.args.get("week", 0, type=int)
    a = issues[i]
    rows = db.execute(
        """select * from reports where i=? and w<=? and (?=0 or w=?) order by time desc,id limit 50 offset ?""",
        (i, w, week, week, min(offset, 10**10)),
    ).fetchall()
    if not rows:
        abort(404)

    def fetch(k):
        if k is None:
            return
        record = db.execute(
            "select * from reports join traces using(k) where i=? and k=? and w<=?",
            (i, k, w),
        ).fetchone()
        if not record:
            abort(404)
        return dict(record, sig=signature(record["trace"]))

    selected = fetch(request.args.get("key", rows[0]["k"], type=int))
    example = fetch(selected["example"])
    releases = [
        x[0]
        for x in db.execute(
            "select distinct release from reports where i=? and w<=? order by release",
            (i, w),
        )
    ]
    times = [
        x[0]
        for x in db.execute(
            "select time from reports where i=? and w=? order by time", (i, w)
        )
    ]
    return render_template(
        "detail.html" if request.headers.get("X-Panel") else "list.html",
        chart=timeline(times),
        a=a,
        rows=rows,
        week=week,
        s=selected,
        b=example,
        path_rows=compare_paths(example["sig"][2], selected["sig"][2])
        if example
        else [],
        releases=releases,
        **ctx,
    )


if __name__ == "__main__":
    from waitress import serve

    path = app.config["DB"]
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = ledger.connect(path)
    ledger.setup(db)
    db.close()
    print("http://" + HOST, flush=True)
    serve(app, host="127.0.0.1", port=PORT, max_request_body_size=256 * 1024**2)
