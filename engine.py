from pathlib import Path
import shutil
import functools, re, os, time, itertools, requests, orjson, zlib, snowballstemmer
import numpy as np

from tokenizers import Tokenizer

DATA = (Path(__file__).resolve().parent / ".local/social").resolve()
assets = Path(__file__).resolve().parent / "model_assets"
base = os.getenv("QDRANT_URL", "").rstrip("/")
key = os.getenv("QDRANT_API_KEY", "")
if base or os.getenv("VERCEL") or key:
    if not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]+)?", base) or not key:
        raise RuntimeError("Configure QDRANT_URL (HTTPS) and QDRANT_API_KEY")
URL = (base or "http://127.0.0.1:6406") + "/collections/haternews_v3"
tok = Tokenizer.from_file(str(assets / "dense.json"))
emb = np.load(assets / "dense.npy").astype("f")
stop = set(
    """a an the this that these those from of if for in all he i you as me or on to at do is it why would no one so how be well your you my we us their they are his our can it's its there them has was who what not did being will but have says get use should thing own got any just another like make makes everything lets really need new people way more want into when think about which also only does don't had much most less work two now could by with too first out without different other every and app website product tool company platform solution application startup powered based building build built service automatically using system show hn ask launch first time users online start simple better best create next let anyone something take help helps easy real than instead find""".split()
)
import threading

local = threading.local()


@functools.lru_cache(200000)
def word(w):
    if not hasattr(local, "stem"):
        local.stem = snowballstemmer.stemmer("english")
    return local.stem.stemWord(w) if len(w) > 3 else w


def terms(s):
    return {
        word(x)
        for x in re.findall(r"[a-z0-9][a-z0-9'+#]*", s.lower())
        if x not in stop and len(x) > 1
    }


def sparse(a, b=""):
    w = {zlib.crc32(x.encode()) % 2000000: 0.84 for x in terms(b)}
    w.update({zlib.crc32(x.encode()) % 2000000: 1.0 for x in terms(a)})
    return {"indices": sorted(w), "values": [w[i] for i in sorted(w)]}


def vec(ss):
    ids = [s.ids for s in tok.encode_batch_fast(ss, add_special_tokens=False)]
    a = np.array([emb[x or [0]].mean(0) for x in ids])
    return a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-8)


def post(method, path, obj):
    if base and method != "POST":
        raise RuntimeError("Read-only runtime")
    if not hasattr(local, "http"):
        local.http = requests.Session()
    r = local.http.request(
        method,
        URL + path,
        data=orjson.dumps(obj, option=orjson.OPT_SERIALIZE_NUMPY),
        headers={
            "Content-Type": "application/json",
            **({"api-key": key} if key else {}),
        },
        allow_redirects=False,
        timeout=(3, 8) if base else 120,
    )
    if not r.ok:
        raise RuntimeError(r.text[:450])
    return orjson.loads(r.content)


def send(rows):
    v = vec([s for i, d, l, q, r, t, h in rows for s in (l, t)])
    a = np.ascontiguousarray(0.58 * v[::2] + 0.42 * v[1::2])
    points = []
    for j, (i, d, l, q, r, t, h) in enumerate(rows):
        s = sparse(l, t)
        if not s["indices"]:
            s = {"indices": [2000001], "values": [0.1]}
        points.append(
            dict(
                id=i,
                vector=dict(words=s, idea=a[j]),
                payload=dict(
                    year=int(d[:4]),
                    heat=float(0.5 * h + q * 0.125),
                    row=[d, l, q, r, t, h],
                ),
            )
        )
    post("PUT", "/points?wait=true", dict(points=points))
