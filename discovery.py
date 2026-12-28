"""Additional query views. All expansions are retrieval hints, never replies."""

import re
from engine import sparse, terms, vec, post

ALIASES = (
    (
        r"social (?:media|networks?|platforms?)|twitter|reddit|facebook|instagram|bluesky",
        "social network",
    ),
    (r"(?:ai )?agents?|agentic", "bots"),
    (r"ai", "LLM"),
    (r"bots?", "AI agents"),
    (r"uber", "on demand"),
    (r"tinder", "matching"),
    (r"airbnb", "rental"),
    (r"self driving", "autonomous"),
    (r"vr", "virtual reality"),
    (r"phones?", "smartphones"),
    (r"ads?", "advertising"),
    (r"crypto", "bitcoin"),
    (r"(?:fridge|refrigerator)", "ingredients"),
    (r"tutors?", "teachers"),
    (r"meeting notes", "meeting summaries"),
    (r"recruiters?", "hiring"),
    (r"lawyers?", "legal advice"),
    (r"doctors?", "medical advice"),
    (r"voice cloning", "cloned voices"),
    (r"password managers?", "password vault"),
    (r"stocks?", "trading"),
    (r"dating app", "online dating"),
    (r"bikes?", "cycling"),
    (r"pets?", "dogs"),
    (r"subscriptions?", "recurring payments"),
    (r"gpu", "graphics card"),
    (r"writing tests", "unit tests"),
)


def views(text):
    text = text.lower().strip()
    if re.search(
        r"\b(real estate|travel|insurance|sports|literary|talent|government|customer support|human|fbi)\b",
        text,
    ):
        return []
    variants = []
    # Apply substitutions to the original text, never recursively to a synonym.
    full = text
    for pattern, alias in ALIASES:
        pattern = r"\b(?:" + pattern + r")\b"
        if re.search(pattern, text):
            v = re.sub(pattern, alias, text)
            if "bots" not in full or alias != "AI agents":
                full = re.sub(pattern, alias, full)
            if terms(v) != terms(text):
                variants.append(v)
    if not variants:
        return []
    return [
        v
        for v in dict.fromkeys([full, *variants])
        if terms(v) and terms(v) != terms(text)
    ][:3]


def branches(queries, year):
    result = []
    for q in queries:
        sp = sparse(q)
        if not sp["indices"]:
            continue
        search = dict(using="words", query=sp, limit=42, with_payload=True)
        if year < 2026:
            search["filter"] = {"must": [{"key": "year", "range": {"lte": year}}]}
        result.append(search)
    return result


def retry(text, year, queries, blocked):
    # Independent sparse retrieval and dense rescore for each rewrite in one batch.
    requests = []
    for s in branches(queries, year):
        pool = dict(s, limit=220)
        pool.pop("with_payload")
        requests.extend(
            [
                s,
                dict(
                    prefetch=pool,
                    using="idea",
                    query=vec([text])[0],
                    limit=28,
                    with_payload=True,
                ),
            ]
        )
    if not requests:
        return [], 0
    raw = post("POST", "/points/query/batch", {"searches": requests})
    scores = {}
    hits = {}
    for group in raw["result"]:
        for rank, p in enumerate(group["points"]):
            i = p["id"]
            if i in blocked:
                continue
            scores[i] = scores.get(i, 0) + 1 / (16 + rank)
            hits[i] = p
    return [hits[i] for i in sorted(scores, key=scores.get, reverse=True)], round(
        raw["time"] * 1000, 2
    )


def focus(text):
    """Retain short modifiers even if they are frequent in startup pitches."""
    keys = terms(text)
    anchors = terms("agents bots ai gpu vr") & keys
    if re.search(
        r"(?i)\b(real estate|travel|insurance|sports|literary|talent|government|human|fbi) agents?\b",
        text,
    ):
        return set(), set()
    if not anchors or len(keys) < 2:
        return set(), set()
    other = keys - anchors
    if "agent" in anchors and not re.search(
        r"\b(real estate|travel|insurance|sports|literary|talent|government|human|fbi)\b",
        text.lower(),
    ):
        anchors |= terms("bots LLMs agentic chatbots AI")
    if "ai" in anchors:
        anchors |= terms("LLMs ChatGPT GPT bots")
    return anchors, other


def restage(text, year, phrase):
    from ranking import REMOVED, EXCLUDE, humor, OBJECTION, DEFENSE
    from models import cross

    aliases = list(dict.fromkeys(v.strip() for v in phrase.split("|") if terms(v)))[:3]
    pts, ms = retry(text, year, aliases, REMOVED)
    items = []
    for rank, p in enumerate(pts):
        date, line, _, thread, title, _ = p["payload"]["row"]
        if EXCLUDE.search(line):
            continue
        a = terms(line)
        coverage = max((len(a & terms(q)) / len(terms(q)) for q in aliases), default=0)
        if not coverage:
            continue
        score = (
            coverage
            + 0.14 * len(a & terms(text))
            + 0.42 * humor(line)
            + 0.3 * bool(OBJECTION.search(line))
            - 0.5 * bool(DEFENSE.search(line))
            + 0.35 / (1 + rank * 0.08)
        )
        items.append(
            (score, dict(id=p["id"], quote=line, title=title, thread=thread, date=date))
        )
    best = sorted(items, key=lambda x: -x[0])[:48]
    if not best:
        return dict(hits=[], ms=ms)
    relevance = cross(text, [h["quote"] for _, h in best])
    order = sorted(range(len(best)), key=lambda i: -best[i][0] - 0.057 * relevance[i])
    return dict(hits=[best[i][1] for i in order], ms=ms)
