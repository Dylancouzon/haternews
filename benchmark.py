"""Compare local retrieval and the optional bounded OpenRouter selector on the same ideas."""

from pathlib import Path
from ranking import retrieve_local
import argparse, json, time
from selector import key, refine
from discovery import restage

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "--openrouter",
        action="store_true",
        help="Send ideas and excerpts to OpenRouter. Up to two paid calls per idea.",
    )
    p.add_argument("--limit", type=int, default=10)
    args = p.parse_args()
    token = key() if args.openrouter else None
    if args.openrouter and not token:
        raise SystemExit("Set OPENROUTER_API_KEY or provide the private key file.")
    for q in (
        Path(__file__)
        .with_name("ideas.txt")
        .read_text()
        .splitlines()[: max(0, args.limit)]
    ):
        start = time.perf_counter()
        r = retrieve_local(q)
        baseline = r["hits"][:1]
        if token:
            r = refine(q, 2026, r, lambda phrase, year: restage(q, year, phrase), token)
        print(
            json.dumps(
                dict(
                    idea=q,
                    hybrid=baseline,
                    selected=r["hits"][:1],
                    engine_ms=r["ms"],
                    elapsed_ms=round((time.perf_counter() - start) * 1000),
                    trace=r["trace"],
                )
            ),
            flush=True,
        )
