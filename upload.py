"""Copy only the prepared collection. Use a temporary write key outside Vercel."""

import os, requests, orjson, re
from pathlib import Path

NAME = "haternews_v3"
COUNT = 6272465


def copy(src, dst, expected, checkpoint):
    def api(client, method, url, body=None):
        r = client.request(method, url, json=body, timeout=120, allow_redirects=False)
        if r.status_code != 200:
            raise RuntimeError(f"{method} {url} returned {r.status_code}")
        return r.json()["result"]

    local = requests.Session()
    remote = requests.Session()
    if dst.startswith("https://"):
        remote.headers.update({"api-key": os.environ["QDRANT_UPLOAD_KEY"]})

    def count(client, url):
        return api(client, "POST", url + "/points/count", {"exact": True})["count"]

    assert count(local, src) == expected
    if checkpoint.exists():
        state = orjson.loads(checkpoint.read_bytes())
        if (
            state["url"] != dst
            or state["src"] != src
            or count(remote, dst) < state["sent"]
        ):
            raise RuntimeError("Checkpoint mismatch")
    else:
        if remote.get(dst, timeout=10, allow_redirects=False).status_code != 404:
            raise RuntimeError("Need a new collection")
        api(
            remote,
            "PUT",
            dst,
            {
                "vectors": {
                    "idea": {
                        "size": 256,
                        "distance": "Cosine",
                        "datatype": "float16",
                        "on_disk": True,
                        "hnsw_config": {"m": 10, "ef_construct": 80, "on_disk": True},
                    }
                },
                "sparse_vectors": {
                    "words": {"modifier": "idf", "index": {"on_disk": True}}
                },
            },
        )
        api(
            remote,
            "PUT",
            dst + "/index?wait=true",
            {"field_name": "year", "field_schema": "integer"},
        )
        api(
            remote,
            "PUT",
            dst + "/index?wait=true",
            dict(
                field_name="heat",
                field_schema=dict(type="float", on_disk=True, enable_hnsw=False),
            ),
        )
        state = dict(url=dst, src=src, sent=0, offset=None)
    while state["sent"] < expected:
        page = api(
            local,
            "POST",
            src + "/points/scroll",
            dict(
                limit=512, offset=state["offset"], with_vector=True, with_payload=True
            ),
        )
        if not page["points"]:
            raise RuntimeError("Source ended early")
        api(remote, "PUT", dst + "/points?wait=true", {"points": page["points"]})
        state.update(
            sent=state["sent"] + len(page["points"]), offset=page["next_page_offset"]
        )
        tmp = checkpoint.with_suffix(".tmp")
        tmp.write_bytes(orjson.dumps(state))
        tmp.replace(checkpoint)
        if state["sent"] % 51200 == 0:
            print(state["sent"], flush=True)
    if count(remote, dst) != expected:
        raise RuntimeError("Point count mismatch")
    print(expected, api(remote, "GET", dst)["status"])


if __name__ == "__main__":
    url = os.environ["QDRANT_URL"].rstrip("/")
    if (
        not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]+)?", url)
        or not os.environ["QDRANT_UPLOAD_KEY"]
    ):
        raise ValueError("Configure HTTPS target and upload key")
    copy(
        "http://127.0.0.1:6406/collections/" + NAME,
        url + "/collections/" + NAME,
        COUNT,
        Path(".upload.json"),
    )
