"""Find compact skeptical lines elsewhere in the same monthly archive."""

from extract import DATA, clean, deny, sharp
import re, duckdb, numpy as np, orjson, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pyarrow.parquet as pq

EXTRA = DATA / "counter"
joke = r"""(why (would|should|does|do|not|exactly|anyone)|who (would|is going to|cares|will|actually)|what (if|stops|prevents|exactly|happens when)|what.s (the|wrong)|how (are|do|would|will|exactly|many)|why can.t|how is (this|that)|instead of|simpler|cheaper|too (expensive|slow|hard|complicated|much|many|little|easy)|costs? more|a lot (easier|cheaper)|nobody|no.one|no reason|no way|not worth|impractical|unnecessary|inconvenient|impossible|unreliable|broken|annoying|pointless|the (real |biggest |main )?(problem|issue|risk|downside|drawback|trouble|catch|difficulty) (is|with)|doesn.t (work|make|solve|address|need)|never (going|pay|trust|use|work|be able)|won.t (pay|work|use|solve)|don.t (want|need|trust|see why|care)|wouldn.t (use|trust|pay|want|work)|i.d rather|only works|already exists?|already (do|have|use)|just (buy|use|pay|go to|install|write)|waste of|unusable|overkill|defeats the|privacy (issue|nightmare|risk|concern)|nothing new|worse than|reinvent|fails? to|scam|expensive|more work than|completely (useless|unnecessary)|willing to pay|people (hate|won.t|don.t)|the last thing|better off|i hate|what.s the point|glorified)"""
rx = re.compile(joke, re.I)
ban = re.compile(
    r"\b(slavery|assault|islam|gaza|holocaust|abuse|miscarriage|abortion|died|funeral|slur|racist|cunt|rapist|genocide|raped|fascis\w*|nude|nsfw|bastard|tits|penis|pedo|prison|violence|nazi|slave|political|president|guns?|killing|retarded|jewish|fired|murder|dumbass|rape|ass|shooting|porn)\b|\[deleted\]|\[flagged\]|[<>]|&#|\.\.\.$",
    re.I,
)
cut = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])|<p>")


def allowed(line):
    return (
        len(line.split()) >= 5
        and not line.startswith(
            (">", "[", "|", "-", "~", "#", "(", "EDIT", "Edit", "*", '"', "“", "http")
        )
        and not line.endswith((":", ";", ","))
        and not (deny.search(line) or ban.search(line))
    )


def one(f):
    out = EXTRA / (f.stem + ".rows")
    if out.exists():
        return
    con = duckdb.connect(config={"threads": 1})
    con.execute(
        f"create temp view p as select * from read_parquet('{f}') where dead is not true and deleted is not true"
    )
    a = con.execute(
        "select id::integer i,parent::integer p from p where type='comment' and parent is not null"
    ).fetchnumpy()
    np.save(out.with_suffix(".npy"), np.column_stack([a["i"], a["p"]]))
    out.with_suffix(".titles").write_bytes(
        orjson.dumps(
            con.execute(
                "select id,title from p where type='story' and title is not null"
            ).fetchall()
        )
    )
    rows = con.execute(
        """select id, strftime(time-interval '7 hours','%Y-%m-%d'),text from p where type='comment' and length(text) between 24 and 3600 and regexp_matches(text,?,'i')""",
        [joke],
    ).fetchall()
    with out.with_suffix(".tmp").open("wb") as o:
        for i, date, txt in rows:
            if not date:
                continue
            for line in cut.split(txt):
                if not 32 <= len(line) <= 242 or not rx.search(line):
                    continue
                l = clean(line)
                if len(l) > 204 or not allowed(l):
                    continue
                o.write(
                    orjson.dumps([i, date, l, 1 + int(len(l) < 110) + int("?" in l)])
                    + b"\n"
                )
                break
    out.with_suffix(".tmp").rename(out)
    print(out.stem, len(rows), flush=True)


def merge():
    existing = set()
    for name in ["corpus", "bonus"]:
        with open(DATA / name, "rb") as old:
            for b in old:
                existing.add(orjson.loads(b)[0])
    p = np.zeros(60000000, np.int32)
    titles = {}
    fs = sorted(EXTRA.glob("*.rows"))
    for f in fs:
        a = np.load(f.with_suffix(".npy"))
        p[a[:, 0]] = a[:, 1]
        titles.update(orjson.loads(f.with_suffix(".titles").read_bytes()))
    for _ in range(8):
        a = p[p]
        np.copyto(p, a, where=a != 0)
    n = 0
    with (DATA / "objections").open("wb") as w:
        for f in fs:
            for b in f.open("rb"):
                i, day, line, q = orjson.loads(b)
                if i in existing:
                    continue
                root = int(p[i])
                title = titles.get(root)
                if (
                    not title
                    or len(title) > 180
                    or ban.search(title)
                    or deny.search(title)
                ):
                    continue
                w.write(
                    orjson.dumps(
                        [
                            i,
                            day,
                            line,
                            q,
                            root,
                            clean(title),
                            int(bool(sharp.search(line))),
                        ]
                    )
                    + b"\n"
                )
                n += 1
    print(n, flush=True)


if __name__ == "__main__":
    EXTRA.mkdir(exist_ok=True)
    with ProcessPoolExecutor(6) as ex:
        if len(list((DATA / "raw").glob("*.parquet"))) != 237:
            raise RuntimeError("Download all 237 monthly files first")
        while True:
            todo = [
                f
                for f in sorted((DATA / "raw").glob("*.parquet"))
                if not (EXTRA / (f.stem + ".rows")).exists()
            ]
            list(ex.map(one, todo))
            if len(list(EXTRA.glob("*.rows"))) >= 237:
                break
            time.sleep(2)
    merge()
