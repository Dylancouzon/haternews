import re, html, duckdb, os, time, glob, orjson
from pathlib import Path
import numpy as np
from concurrent.futures import ProcessPoolExecutor

root = Path(__file__).resolve().parent
DATA = (root / ".local/social").resolve()
os.chdir(DATA)
# Candidate language for disagreement about an idea or technology
phrases = r"""(solution (in search|looking|in need)|looking for a problem|problem (that|which|does) (doesn|this|nobody|anyone|no one)|problem (is|are) (it|you|we|they|this)|solv(e|es|ing) (a |the )?(non|no |imaginary|made.up|fake)|reinvent|already (exist|do|use|have|solved|build)|can (just|already|easily)|could (just|easily)|isn.t (this|that)|just (a |another |use |learn |buy |write |run |do |get |call )|with extra steps|with a (worse|fancier|nicer)|why (on earth |the hell |in the world |would |do |does |not |did |bother|wouldn)|who (would|on earth|in (the world|their right)|needs|asked|wants|cares|pays)|what.s the point|what (is the point|a waste|a joke|could possibly|a terrible|a horrible|a stupid)|no one (wants|will|cares|would|needs|is going)|nobody (will|wants|needs|would|asked|cares|is going)|never (going|work|use|pay|buy|take|trust|happen|catch)|will (fail|flop|never|die)|dead on arrival|don.t (see|get|understand|want|need|buy|care|believe|think anyone)|doesn.t (make|solve|work|need)|can.t (imagine|see|believe|wait)|cannot (imagine|see|believe)|hard pass|i hate|hate (this|it|that)|absurd|over.engineer|ridiculous|pointless|useless|stupid(est)? (idea|thing|product|app)|dumbest|nonsense|terrible (idea|product|name|business)|bad idea|snake oil|buzzword|overhyped|hype train|unnecessary|nothing (new|more|but)|waste of (time|money|resources)|glorified|fancy (way|name|word)|yet another|sounds like|seems like (a lot|an? (bad|awful|terrible|expensive|waste|solution))|so basically|what could go wrong|could have been|not (going to|a real|a problem|convinced|impressed)|no (reason|need|point|idea why)|useless|wrong with|we really need|a few qualms)"""
tone = re.compile(phrases, re.I)
sharp = re.compile(
    "solution|problem|reinvent|why (would|on|the|not)|extra steps|nobody|no one|stupid|who |what (a |could)|glorified|waste|snake oil|absurd|pointless|useless|ridiculous|dumbest|terrible|never|i hate|actually need|yet another|fancy|can.t wait|hard pass|dead on arrival|buzzword|basically|don.t (need|want|see)|just use|hype|bad idea|joke",
    re.I,
)
deny = re.compile(
    r"\b(kill|suicide|rape|nazis?|hitler|jews?|muslims?|religio\w+|blacks?|whites?|immigrant\w*|women|female|gender|trans|gay|racis\w*|sex\w*|politic\w*|democrats?|republicans?|trump|biden|harris|terror\w*|covid\w*|vaccine\w*|israel\w*|palestin\w*|cancer|porn\w*|retard\w*|nigg\w+|fuck\w*|bitch\w*|shit\w*|moron\w*|idiot\w*|shut up|asshole\w*|die|death|war|religion|suicid\w*)\b|https?:|www\.|@|\d{7}|\byou (are|must be)\b",
    re.I,
)
tags = re.compile(r"<[^>]*>")


def clean(s):
    return " ".join(html.unescape(tags.sub(" ", s)).split())


def one(f):
    out = Path("parts") / (Path(f).stem + ".jsonl")
    if out.exists():
        return
    con = duckdb.connect(config={"threads": 1})
    con.execute("set enable_progress_bar=false")
    con.execute(
        "create temp view p as select * from read_parquet('"
        + f
        + "') where dead is not true and deleted is not true"
    )
    a = con.execute(
        "select id::integer i,parent::integer p from p where type='comment' and parent is not null"
    ).fetchnumpy()
    np.save(out.with_suffix(".npy"), np.column_stack([a["i"], a["p"]]))
    t = con.execute(
        "select id,title from p where type='story' and title is not null"
    ).fetchall()
    out.with_suffix(".titles").write_bytes(orjson.dumps(t))
    rows = con.execute(
        """select id, strftime(time-interval '7 hours','%Y-%m-%d'),text from p where type='comment' and length(text) between 22 and 2500 and regexp_matches(text,?,'i')""",
        [phrases],
    ).fetchall()
    with open(out.with_suffix(".tmp"), "wb") as o:
        for i, date, s in rows:
            if (
                not date
                or not s
                or deny.search(s[:140])
                or s.startswith((">", "&gt;", "<pre>", '"', "“", "*"))
            ):
                continue
            first = clean(s.split("<p>")[0])
            if not first or first.startswith(
                (">", "[", "|", "-", "~", "#", "(", "EDIT", "Edit", "*", '"', "“")
            ):
                continue
            parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", first)
            line = parts[0]
            if len(parts) > 1 and len(line) < 75 and len(line) + len(parts[1]) < 170:
                line += " " + parts[1]
            if len(line) > 188:
                line = parts[0]
            if (
                len(line) < 20
                or len(line) > 188
                or not tone.search(line)
                or deny.search(line)
                or len(line.split()) < 5
            ):
                continue
            if line.endswith((":", ",", "-", ";")):
                continue
            quality = (
                int(bool(sharp.search(line)))
                + int("?" in line)
                + int(len(s) < 235)
                + int(len(line) <= 105)
            )
            o.write(orjson.dumps([i, date, line, quality]) + b"\n")
    out.with_suffix(".tmp").rename(out)
    print(out, out.stat().st_size, flush=True)


if __name__ == "__main__":
    Path("parts").mkdir(exist_ok=True)
    with ProcessPoolExecutor(5) as ex:
        while True:
            fs = sorted(
                f
                for f in glob.glob("raw/*.parquet")
                if not Path("parts/" + Path(f).stem + ".jsonl").exists()
            )
            list(ex.map(one, fs))
            if len(glob.glob("parts/*.jsonl")) >= 237:
                break
            time.sleep(2)
