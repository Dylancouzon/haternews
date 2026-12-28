"""Refresh the local suppression list from public comment IDs, without uploading queries."""

import sys, requests, json, re, html
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

path = Path(__file__).with_name("removed.json")


def check(i):
    r = requests.get(f"https://hacker-news.firebaseio.com/v0/item/{i}.json", timeout=10)
    r.raise_for_status()
    x = r.json()
    return (
        i if not x or x.get("dead") or x.get("deleted") or not x.get("text") else None
    )


if __name__ == "__main__":
    removed = set(json.loads(path.read_text())) if path.exists() else set()
    ids = set(int(x) for x in sys.stdin.read().split())
    with ThreadPoolExecutor(5) as pool:
        removed.update(x for x in pool.map(check, ids) if x)
    print(len(ids), "checked,", len(removed), "suppressed")
    path.write_text(json.dumps(sorted(removed)))
