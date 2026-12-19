import json, sqlite3, uuid
from collections import defaultdict, Counter
from reader import records
from matcher import Matcher, signature


def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("pragma foreign_keys=on")
    return db


def setup(db):
    version = db.execute("pragma user_version").fetchone()[0]
    if version > 5:
        raise RuntimeError("This history needs a newer Trace Ledger version.")
    db.executescript(
        """
 create table if not exists state(token text);
 insert into state select lower(hex(randomblob(16))) where not exists(select * from state);
 create table if not exists weeks(w integer primary key, receipt text);
 create table if not exists issues(i integer primary key autoincrement,title text,cause text);
 create table if not exists reports(k integer primary key,id text unique,time text,release text,user text,device text,crash integer,
 w integer references weeks,i integer references issues,example integer references reports,reason text);
 create table if not exists traces(k integer primary key references reports,trace text);
 create table if not exists signatures(k integer primary key references reports,s text);
 create index if not exists timeline on reports(i,w,time);
 create index if not exists examples on reports(example);
 """
    )

    # Upgrade cached features without reassigning historical reports or IDs.
    if version < 5:
        with db:
            # Old ten-frame keys can expand into several paths. Revisit every
            # occurrence so each previously accepted path retains its issue.
            db.execute("delete from signatures")
            seen = set()
            for k, trace, example in db.execute(
                "select k,trace,example from traces join reports using(k) order by k"
            ):
                sig = signature(trace)
                if example is None or sig not in seen:
                    db.execute(
                        "insert into signatures values(?,?)", (k, json.dumps(sig))
                    )
                    seen.add(sig)
            db.execute("pragma user_version=5")


def token(db):
    return db.execute("select token from state").fetchone()[0]


def reset(db):
    for name in ("signatures", "traces", "reports", "issues", "weeks"):
        db.execute("delete from " + name)
    db.execute("update state set token=?", (uuid.uuid4().hex,))


def weekly_order(first_ids):
    """Prefer complete paths, then the smallest report ID."""
    return sorted(first_ids, key=lambda s: (-len(s[2]), first_ids[s]))


def ingest(db, stream, name):
    engine = Matcher()
    engine.count = db.execute(
        "select coalesce(max(seq),0) from sqlite_sequence where name='issues'"
    ).fetchone()[0]
    for k, s, i, example in db.execute(
        "select k,s,i,example from signatures join reports using(k) order by k"
    ):
        a, b, c, d = json.loads(s)
        engine.remember((a, b, tuple(c), d), i, k, example is None)
    w = db.execute("insert into weeks default values").lastrowid
    k = db.execute("select coalesce(max(k),0) from reports").fetchone()[0]
    stats = dict(name=name, w=w, added=0, duplicates=0, invalid=0, reasons={})
    # Spill raw traces to SQLite. Only distinct signatures stay in Python.
    db.execute(
        "create temp table pending(id text primary key, bucket integer, stamp, release, user, device, crash, trace)"
    )
    buckets = {}
    first_ids = {}
    for line, row in records(stream):
        reason = row if isinstance(row, str) else None
        if (
            not reason
            and db.execute(
                "select 1 from reports where id=?1 union all select 1 from pending where id=?1",
                (row[0],),
            ).fetchone()
        ):
            reason = "Duplicate"
        if reason:
            stats["duplicates" if reason == "Duplicate" else "invalid"] += 1
            stats["reasons"].setdefault(reason, [0, line])[0] += 1
            continue
        sig = signature(row[-1])
        bucket = buckets.setdefault(sig, len(buckets))
        first_ids[sig] = min(first_ids.get(sig, row[0]), row[0])
        db.execute(
            "insert into pending values(?,?,?,?,?,?,?,?)", (row[0], bucket, *row[1:])
        )

    db.execute("create index temp.by_signature on pending(bucket,id)")
    engine.prepare_week(first_ids)
    for s in weekly_order(first_ids):
        for row in db.execute(
            "select id,stamp,release,user,device,crash,trace from pending where bucket=? order by id",
            (buckets[s],),
        ):
            k += 1
            novel = s not in engine.exact
            i, example, why = engine.assign(s, k)
            if example is None:
                title = (
                    ".".join(s[2][0].split(".")[-2:]) if s[2] else "Unknown location"
                )
                db.execute(
                    "insert into issues values(?,?,?)",
                    (
                        i,
                        title[:120],
                        s[0].split(".")[-1][:90] + " " + s[3].split(" https")[0][:24],
                    ),
                )
            db.execute(
                "insert into reports values(?,?,?,?,?,?,?,?,?,?,?)",
                (k, *row[:-1], w, i, example, why),
            )
            db.execute("insert into traces values(?,?)", (k, row[-1]))
            if novel:
                db.execute("insert into signatures values(?,?)", (k, json.dumps(s)))
            stats["added"] += 1
    db.execute("drop table pending")
    if not stats["added"] and not stats["reasons"]:
        raise ValueError("Choose an extracted weekly report file.")
    db.execute("update weeks set receipt=? where w=?", (json.dumps(stats), w))
    db.execute("update state set token=?", (uuid.uuid4().hex,))
    return stats


def overview(db, w):
    rows = db.execute(
        """select i,title,cause,count(*) total,count(distinct user) people,
 sum(w=:w) current,sum(case when w=:w then crash else 0 end) crashes,sum(crash) lifetime_crashes,count(distinct case when w=:w then user end) reach,
 count(distinct case when w=:w and crash then user end) severe,
 min(time) first,max(time) last,min(w) born,
 case when max(w)<:w then 'Quiet' when min(w)=:w then 'New'
 when max(w=:w-1) then 'Ongoing' else 'Back' end status
 from reports join issues using(i) where w<=:w group by i
 order by reach desc,severe desc,current desc,i""",
        dict(w=w),
    )
    result = {r["i"]: dict(r, code=f"ISS-{r['i']:06}", history={}) for r in rows}
    for i, week, n in db.execute(
        "select i,w,count(*) from reports where w<=? group by i,w", (w,)
    ):
        result[i]["history"][week] = n
    for rank, item in enumerate(result.values(), 1):
        item["rank"] = rank
    distinguish_titles(db, result)
    return result


def distinguish_titles(db, result):
    """Use distinctive caller names when multiple issues share a failure site."""
    groups = defaultdict(list)
    for item in result.values():
        groups[item["title"]].append(item)
    if all(len(items) == 1 for items in groups.values()):
        return
    founders = dict(
        db.execute(
            "select i,s from reports join signatures using(k) where example is null"
        )
    )
    for title, items in groups.items():
        if len(items) < 2:
            continue
        paths = {}
        for item in items:
            _, message, calls, operation = json.loads(founders[item["i"]])
            paths[item["i"]] = [".".join(f.split(".")[-2:]) for f in calls[1:]]
            # A shared helper can have the same caller across several features.
            if operation or message:
                paths[item["i"]].append((operation or message)[:48])
        frequencies = Counter(name for names in paths.values() for name in set(names))
        for item in items:
            choices = [name for name in paths[item["i"]] if frequencies[name] == 1]
            # Prefer hand-written entry points over generated adapters.
            site = next((x for x in choices if "$" not in x), next(iter(choices), None))
            if site:
                item["title"] = f"{site} → {title}"
