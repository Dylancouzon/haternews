from extract import *
import pyarrow.parquet as pq
import collections

paths = sorted(Path("parts").glob("*.jsonl"))
p = np.zeros(60000000, np.int32)
titles = {}
count = 0
for f in paths:
    a = np.load(f.with_suffix(".npy"))
    count += len(a)
    p[a[:, 0]] = a[:, 1]
    titles.update(orjson.loads(f.with_suffix(".titles").read_bytes()))
print(len(paths), count, len(titles), flush=True)
# Resolve nested threads to the original submission.
for i in range(8):
    a = p[p]
    np.copyto(p, a, where=a != 0)
del a
strong = re.compile(
    r"""who (needs|would|wants|asked|in their)|why (on earth|would|the hell|not (just|use))|what.s (the point|wrong with)|isn.t (this|that) just|nothing (but|more than)|yet another|glorified|reinvent|ridiculous|absurd|no one (will|wants|cares|needs)|nobody|i hate|waste of|will never|would never|never (use|buy|work|pay|trust)|can.t wait|extra steps|buzzword|snake oil|pointless|useless|just use|hard pass|is a joke|solution (looking|in search)|solution to a|dumbest|terrible idea|bad idea|stupidest|could possibly|problem (does|is) this|we really need|seems like a lot|so basically""",
    re.I,
)
avoid = re.compile(
    r"\b(show hn: who's hiring|ask hn: who|hiring|freelancer|obituary|shooting|slavery|murder|assault|islam|gaza|holocaust|abuse|miscarriage|abortion|died|funeral|slur|rape|pedophil\w*|racist|cunt|rapist|genocide|raped|fascis\w*|nude|nsfw|bastard|tits|penis|pedo|prison|bible|musk|elon|putin|ass|russia|ukraine|boobs|jewish|slave|china|chinese|indian|african|gender|fat|obesity|violence|drug|homicide|dead|firing|cops|police|politics|government|military|terrorist|gun|men|religious|political|president|nazi|gambling|crash victims)\b|\[deleted\]|\[flagged\]|[<>]|&#|\.\.\.$",
    re.I,
)
n = 0
with open("corpus", "wb") as out:
    for f in paths:
        for b in f.open("rb"):
            i, day, line, q = orjson.loads(b)
            root = int(p[i])
            t = titles.get(root)
            if (
                not t
                or len(t) > 180
                or deny.search(t)
                or avoid.search(line + " " + t)
                or avoid.search(line)
            ):
                continue
            if not re.search("[a-zA-Z]", line):
                continue
            heat = int(bool(strong.search(line)))
            if q < 2 and not heat:
                continue
            cleanTitle = clean(t)
            out.write(orjson.dumps([i, day, line, q, root, cleanTitle, heat]) + b"\n")
            n += 1
stats = dict(
    months=len(paths),
    items=sum(
        pq.ParquetFile(f).metadata.num_rows for f in Path("raw").glob("*.parquet")
    ),
    comments=count,
    candidates=n,
)
open("stats.json", "wb").write(orjson.dumps(stats))
print(stats)
