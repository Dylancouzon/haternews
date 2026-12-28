import json
from pathlib import Path
from discovery import views, branches, focus, restage
from engine import word, terms, vec, sparse, post
from legacy import weak, spice
from models import cross
import re, time, threading, zlib

REMOVED = set(json.loads(Path(__file__).with_name("removed.json").read_text()))
GENERIC = terms(
    "ai agents agentic assistants intelligent intelligence creates generate generated companies SaaS easy fast turn designed next future powered scale infrastructure software platform AI automated automate custom customers teams enterprises everyone businesses tech instantly startup management enabling modern technology takes gives personal smart world industry consumer market experience works faster online builder native apps application product made running businesses using assistant improve solution free super brings all days evolution alternative instantly through unlock efficiently use growth people next changes provide management workflows future really ever ai ml company automate full lets made reinvent reinventing helps give agent"
)
EDGE = re.compile(
    r"\b(just what|last thing|we call|please stop|step [12]|no thanks|how about|joke|punchline|if only|congratulations|what could|what.s next|finally|oh great|instead of|who needs|hate|hell|ridiculous|absurd|dumbest|insane|overkill|literally just|nightmare|wait till|great way to|extra steps|oh good|all fun|irony|hilarious|i.d rather|how long until|i can.t wait|glorified|in search of|reinvent|used to call|apparently|imagine paying|useless|lol|parody|wake me|buzzword|more like)\b",
    re.I,
)
EXCLUDE = re.compile(
    r"\b(i hate (?:you|to |the fact)|i am (?:an? )?.{0,25}fan|why would (?:you|anyone) not|who wants to (?:learn|build|be)|i love this|do not hate|i don.t hate|i would (?:use|buy|love)|please (?:hire|contact)|(?:girl|boy) developer|hi there|thanks for|this is great|nice work|i agree|you.re welcome|good luck|my condolences|rape|slurs?|pedo|killing|fat people|racial|murders?|assholes?|lol nice|you people|retarded)\b|https?://|\[flagged\]",
    re.I,
)


def humor(l):
    s = spice(l, None) + 0.16 * bool(EDGE.search(l))
    if len(l) < 35 or len(l) > 155:
        s -= 0.12
    if re.search(
        "^((ha)+|lol|thanks|true|maybe|yes|why would (he|it|they)|this is why|sure|this seems|i agree|i think|but|well|agreed|yep|actually|however|so what)\\b",
        l,
        re.I,
    ):
        s -= 0.13
    if re.search(
        r"\b(?:i love|i like|great idea|very useful|really nice|i.d use|would love|good point|interesting idea|job posting|pretty cool|i wish|good idea|thanks|awesome|email me|actually a good)\b",
        l,
        re.I,
    ):
        s -= 0.3
    return s


def keyhash(w):
    return zlib.crc32(w.encode()) % 2000000


def normalize(q):
    q = re.sub(
        r"(?i)^(?:(?:what if (?:we|i) (?:could |made )?|i (?:want to|wanna|would like to) (?:build |make )?|someone should (?:build|make) |(?:an? )?(?:app|website|platform|tool|service) (?:that |to |for )?)+)",
        "",
        q.strip(),
    )
    return re.sub(
        r"(?i)\b(whats|im|pls|please|just|basically|kinda|someone|something|lets|like|but)\b",
        " ",
        q,
    ).strip()


ATTACK = terms(
    "useless pointless bad terrible ridiculous absurd stupid dumb waste expensive privacy nightmare failure impossible unnecessary scam solution problem nobody annoying trust risk dangerous hate wrong worse sucks need failed never"
)


def channels(pitch, year, budget=720):
    pitch = normalize(pitch) or pitch
    keys = terms(pitch)
    if not keys:
        raise ValueError("Enter a topic or product.")
    anchors, other = focus(pitch)
    main = (keys - GENERIC) | (anchors & keys) or keys
    expanded = views(pitch)
    exact = sparse(pitch)
    v = vec([pitch])[0]

    augment = {keyhash(x): 1.3 if x in main else 0.33 for x in keys}
    extraq = {
        "indices": sorted(augment),
        "values": [augment[x] for x in sorted(augment)],
    }

    def pre(sp, n):
        b = dict(using="words", query=sp, limit=n)
        if year < 2026:
            b["filter"] = {"must": [{"key": "year", "range": {"lte": year}}]}
        return b

    branch = pre(extraq, budget)
    meaning = dict(prefetch=branch, using="idea", query=v, limit=380)
    fusion = dict(
        prefetch=[pre(exact, 380), pre(extraq, 380), meaning],
        query={"rrf": {"k": 48}},
        limit=400,
    )
    ranked = dict(
        prefetch=fusion,
        query={"formula": {"sum": ["$score", {"mult": [0.013, "heat"]}]}},
        limit=240,
        with_payload=True,
    )
    critical = {**{keyhash(x): 0.39 for x in ATTACK}, **augment}
    objection_query = dict(
        indices=sorted(critical), values=[critical[i] for i in sorted(critical)]
    )
    skeptical = dict(
        prefetch=pre(extraq, 1400),
        query=objection_query,
        using="words",
        limit=100,
        with_payload=True,
    )
    raw = post(
        "POST",
        "/points/query/batch",
        {
            "searches": [
                ranked,
                skeptical,
                dict(**pre(exact, 1), with_payload=True),
                *branches(expanded, year),
            ]
        },
    )
    points, skeptics, kw, *aliases = [r["points"] for r in raw["result"]]

    bonus = {p["id"]: 0.19 * 36 / (36 + j) for j, p in enumerate(skeptics)}
    seen = {p["id"] for p in points}
    for j, p in enumerate(skeptics):
        if p["id"] not in seen:
            seen.add(p["id"])
            points.append(dict(p, score=0.026 * 40 / (40 + j)))

    alias_ranks = {}
    for query, group in zip(expanded, aliases):
        required = terms(query)
        for j, p in enumerate(group[:12]):
            if required and required <= terms(p["payload"]["row"][1]):
                alias_ranks[p["id"]] = min(j, alias_ranks.get(p["id"], 12))
        for j, p in enumerate(group):
            if p["id"] not in seen:
                seen.add(p["id"])
                points.append(dict(p, score=0.038 * 48 / (48 + j)))

    def row(pt):
        d, l, q, r, t, h = pt["payload"]["row"]
        return dict(id=pt["id"], date=d, quote=l, thread=r, title=t)

    debug = dict(
        ms=round(raw["time"] * 1000, 2),
        keyword=row(kw[0])
        if kw and kw[0]["id"] not in REMOVED and not EXCLUDE.search(row(kw[0])["quote"])
        else None,
        expanded=expanded,
        shortlist=len(points),
        year=year,
    )
    candidates = []
    for j, p in enumerate(points):
        x = row(p)
        l = x["quote"]
        if x["id"] in REMOVED or EXCLUDE.search(l):
            continue
        a = terms(l)
        b = terms(x["title"])
        match = a & main
        if not match and not (b & main) and x["id"] not in alias_ranks:
            continue
        tone = humor(l)
        tone += 0.43 * bool(OBJECTION.search(l)) - 0.62 * bool(DEFENSE.search(l))
        tone += bonus.get(p["id"], 0)
        tone += 0.32 * bool(
            re.search(
                r"(?i)\b(?:nobody|won.t|can.t|wouldn.t|never|refuse|unsafe|why would|no one|worse|overpriced|problem with|fail|risk|expensive|don.t trust|bad idea|makes no sense|no reason|is just|instead of|useless)\b",
                l,
            )
        )
        if len(l) > 150:
            tone -= 0.16
        lexical = len(match) + 0.35 * len((a & keys) - match) + 0.25 * len(main & b)
        if anchors and other:
            if a & anchors and a & other:
                lexical += 4
            elif (a | b) & anchors and (a | b) & other:
                lexical += 1
            else:
                lexical -= 2
        if x["id"] in alias_ranks:
            lexical += 3.4 / (1 + 0.3 * alias_ranks[x["id"]])
            x["alias"] = True
            x["aligned"] = any(terms(query) <= (a & b) for query in expanded)
            if x["aligned"]:
                lexical += 2.5
        x.update(
            score=round(lexical * 0.28 + tone * 0.48 + float(p["score"]) * 10, 4),
            matched=len(match),
            tone=round(tone, 3),
            rank=j + 1,
        )
        candidates.append(x)
    candidates.sort(key=lambda x: -x["score"])
    return candidates, debug


def rerank(pitch, rows):
    pinned = [r for r in rows if r.get("aligned")][:3]
    rows = (pinned + [r for r in rows if r not in pinned])[:24]
    if not rows:
        return []
    scores = cross(pitch, [x["quote"] for x in rows])
    seen = set()
    out = []
    for x, ce in zip(rows, scores):
        l = x["quote"]
        if l.lower() in seen:
            continue
        seen.add(l.lower())
        x["ce"] = round(ce, 3)
        x["initial"] = x["score"]
        x["score"] = round(
            x["score"] * 0.52 + 0.085 * max(-10, min(6, ce)) + x["tone"] * 0.61, 4
        )
        out.append(x)
    return sorted(out, key=lambda x: -x["score"])


# Common startup adjectives have little power to distinguish two products.
FILLER = terms(
    "done modern powered provides through latest simple innovative get resources offers fastest helps process workflows tasks different except everyday processing process develop designed performance generation teams generate automatically assistant efficient service turn technology enterprise native solution open source intelligent team future manage faster technology platform management automatic workflow assistant efficient one two intuitive accelerate scale customers instant better smart using great best tools use delivery data insight operations tools first intelligence run revolution build supercharge agents"
)
WIT = re.compile(
    r"\b(?:thank god|where do i sign|what could possibly|finally|oh great|just what|just .{1,24} with extra steps|we used to call|we call (?:that|this)|no thanks|apparently|congratulations|ah yes|imagine paying|you.ve reinvented|glorified|joke|irony|a solution (?:looking|in search)|what a time|take my money|just what|yet another|turns out|wait until|go wrong|i.d rather|just what|but now|shut up and take|but with|just like|who needs|we really need)\b",
    re.I,
)
DULL = re.compile(
    r"^(?:[+\d]|lol|well,|i think|i agree|i believe|you |he|she|it is when|they|i.m not sure|yeah|yes|why would (?:it|you need this|they)|what do you mean|i.m curious|as someone|same here|no,|this is why|ah,|so you|i don.t understand|in my|to be fair|haha|meh|not sure)\b|i hate to|does anyone|anyone know|please help|what am i missing|thanks|for example|i love |your comment|your post|your question|from the article|read the|the article|the author|in the thread|e\.g\.|for instance|obviously|i would like to|^as an? |\bEDIT\b",
    re.I,
)


# Favor objections that stand alone, including serious arguments against adoption.
OBJECTION = re.compile(
    r"\b(?:why (?:on earth |in the world )?(?:(?:would|do|should) (?:i|anyone|we|you|anybody)|reinvent)|(?:^|[.!?] )who (?:needs|wants|would)|what.s the point|(?:i|you|we|people) (?:wouldn.t|won.t|don.t|can.t|never) (?:even |ever |really )?(?:use|want|need|trust|pay|buy|work|replace)|(?:no one|nobody) (?:wants|will|would|needs)|will never (?:work|replace|be able|sell|take|solve|use|have|catch)|never (?:work|replace|catch)|(?:waste of|bad idea|terrible idea|pointless|useless|unnecessary|overkill|disaster|ridiculous(?! argument)|nightmare|glorified|snake oil|dumbest|solution (?:looking|in search)|doesn.t (?:solve|work)|can go wrong|could possibly go wrong|privacy (?:risk|concern)|deal ?breaker))\b",
    re.I,
)
DEFENSE = re.compile(
    r"\b(?:i (?:really )?(?:like|love|recommend|use|prefer|can.t wait (?:for|until))|why (?:wouldn.t|not try)|why not\?|i.m (?:using|a fan)|we really need this|i.d (?:use|pay|buy)|i.ve been using|i hate that (?:you|i) can.t|works (?:great|well)|in favor of|no reason not to|pay good money)\b",
    re.I,
)


def select(pitch, hits):
    pitch = normalize(pitch) or pitch
    keys = terms(pitch)
    core = keys - GENERIC - FILLER or keys - GENERIC or keys
    anchors, other = focus(pitch)

    def tokens(s):
        return [
            word(w) for w in re.findall(r"[a-z0-9'+#]+", s.lower()) if word(w) in keys
        ]

    seq = tokens(pitch)
    pairs = set(zip(seq, seq[1:]))
    unique = set()
    out = []
    for x in hits:
        l = x["quote"]
        a = terms(l)
        direct = a & core
        overlap = len(a & keys)
        if (not direct and not x.get("alias")) or l.lower() in unique:
            continue
        unique.add(l.lower())
        ce = x["ce"]
        adjacent = len(pairs & set(zip(tokens(l), tokens(l)[1:])))
        if (
            ce < -8
            and len(direct) < 2
            and not adjacent
            and not (a & anchors and a & other)
            and not x.get("aligned")
        ):
            continue
        if len(core) >= 3 and overlap < 2 and ce <= 0 and not x.get("aligned"):
            continue
        wit = bool(
            WIT.search(l)
            or re.search(
                r"\([^)]{6,55}\)|\b(?:punchline|called a|sounds like a|we used to call|you.ve invented|parody|the solution to|why on earth)\b",
                l,
                re.I,
            )
        )
        dull = bool(
            DULL.search(l)
            or re.search(
                r"\b(none of|hardly|doesn.t make|not (?:a )?(?:bad|useless|terrible)|very appealing|beautiful work|nice job|wouldn.t (?:you|i)|why not try)\b",
                l,
                re.I,
            )
        )
        objection = bool(OBJECTION.search(l))
        defense = bool(DEFENSE.search(l))
        phrase = len(keys) > 1 and pitch.lower().strip() in l.lower()
        x["score"] = round(
            x["initial"]
            + 0.32 * bool(x.get("alias"))
            + 1.6 * bool(x.get("aligned"))
            + 0.44 * objection
            - 0.62 * defense
            + 0.12 * phrase
            + 0.09 * (len(l) < 110)
            - 0.18 * (len(l) > 152)
            + 0.12 * adjacent
            + 0.08 * overlap
            + 0.10 * wit
            - 0.20 * dull
            + 0.065 * min(5, ce),
            4,
        )
        x["highlight"] = bool(
            (objection or (x["tone"] >= 0.39 or wit) and not dull)
            and not defense
            and not weak.search(l)
            and (len(direct) >= min(2, len(core)) or adjacent)
            and (len(keys) == 1 or overlap >= 2)
            and ce >= -6
        )
        out.append(x)
    if anchors and other:
        focused = [
            x
            for x in out
            if x.get("aligned")
            or (terms(x["quote"]) & anchors and terms(x["quote"]) & other)
        ]
        if len(focused) >= 3:
            out = focused
    return sorted(out, key=lambda x: -x["score"])[:80]


guard = threading.BoundedSemaphore(2)


def retrieve_local(pitch, until=2026):
    with guard:
        start = time.perf_counter()
        rows, details = channels(pitch, until)
        start_cross = time.perf_counter()
        reranked = rerank(pitch, rows)
        out = select(pitch, reranked)
        # Strong independent evidence from the parent discussion and excerpt.
        # Reserve the first slot for a direct challenge matching all concepts in both.
        supported = [
            h
            for h in out
            if h.get("aligned")
            and len(terms(pitch)) >= 2
            and any(
                len(terms(q)) >= 3 and terms(q) <= terms(h["quote"]) & terms(h["title"])
                for q in details["expanded"]
            )
            and (h["quote"].endswith("?") or OBJECTION.search(h["quote"]))
            and not DEFENSE.search(h["quote"])
        ]

        # Independent matches in both fields can still describe unrelated roles.
        # Only force a result when a shared phrase explains most of the title.
        def specificity(hit):
            shared = terms(hit["title"]) & terms(hit["quote"])
            return max(
                (
                    len(terms(q)) / len(terms(hit["title"]))
                    for q in details["expanded"]
                    if len(terms(q)) >= 3 and terms(q) <= shared
                ),
                default=0,
            )

        supported.sort(key=specificity, reverse=True)
        if (
            supported
            and specificity(supported[0]) >= 0.60
            and (
                len(supported) == 1
                or specificity(supported[0]) > specificity(supported[1])
            )
        ):
            details["supported"] = supported[0]["id"]
            out.remove(supported[0])
            out.insert(0, supported[0])
        for hit in out:
            for field in [
                "initial",
                "alias",
                "aligned",
                "score",
                "matched",
                "tone",
                "rank",
                "ce",
            ]:
                hit.pop(field, None)
        now = time.perf_counter()
        details.update(
            hits=out,
            trace=dict(
                candidates=6272465,
                initial_ms=details["ms"],
                reranked=len(reranked),
                rerank_ms=round(1000 * (now - start_cross), 1),
                total_ms=round(1000 * (now - start), 1),
            ),
        )
        return details


def retrieve(pitch, until=2026):
    import selector, os

    result = retrieve_local(pitch, until)
    if not result["hits"] and not result["keyword"]:
        return result
    top = result["hits"][:1]
    # Only skip selection for a literal full idea with a direct objection.
    if (
        top
        and top[0]["highlight"]
        and len(terms(pitch)) >= 2
        and pitch.lower() in top[0]["quote"].lower()
        and re.search(
            r"(?i)\b(terrible idea|bad idea|who needs|solution looking|will never work|never use|why would anyone|pointless)\b",
            top[0]["quote"],
        )
    ):
        return result
    token = selector.key()
    if token or (
        os.getenv("HN_LOCAL_SELECTOR") == "1"
        and not os.getenv("VERCEL")
        and len(result["hits"]) > 1
    ):
        result = selector.refine(
            pitch, until, result, lambda q, y: restage(pitch, y, q), token
        )
        if result.get("supported"):
            result["hits"].sort(key=lambda x: x["id"] != result["supported"])
        return result
    return result
