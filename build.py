import engine, os, time, requests, orjson, shutil, itertools
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from engine import DATA, post, URL


def batch(rows):
    engine.send([orjson.loads(x) for x in rows])


if __name__ == "__main__":
    assert not engine.base
    checkpoint = DATA / "build3.count"
    if requests.get(URL).status_code == 404:
        post(
            "PUT",
            "",
            dict(
                vectors={
                    "idea": dict(
                        size=256,
                        distance="Cosine",
                        datatype="float16",
                        on_disk=True,
                        hnsw_config=dict(m=10, ef_construct=80, on_disk=True),
                    )
                },
                sparse_vectors={
                    "words": {"modifier": "idf", "index": {"on_disk": True}}
                },
                optimizers_config=dict(default_segment_number=4, indexing_threshold=0),
                on_disk_payload=True,
            ),
        )
        post("PUT", "/index?wait=true", dict(field_name="year", field_schema="integer"))
        post(
            "PUT",
            "/index?wait=true",
            dict(
                field_name="heat",
                field_schema=dict(type="float", on_disk=True, enable_hnsw=False),
            ),
        )
        checkpoint.write_text("0")
    start = int(checkpoint.read_text())
    with ProcessPoolExecutor(4) as pool:
        t = time.time()
        fs = []
        n = 0
        for name in ["corpus", "bonus", "objections"]:
            if not (DATA / name).is_file():
                raise FileNotFoundError(DATA / name)
            with open(DATA / name, "rb") as f:
                for block in itertools.batched(f, 1000):
                    n += len(block)
                    if n <= start:
                        continue
                    fs.append((n, pool.submit(batch, block)))
                    if len(fs) >= 9:
                        done, fut = fs.pop(0)
                        fut.result()
                        checkpoint.write_text(str(done))
                    if n % 25000 < 1000:
                        print(n, round(time.time() - t, 1), flush=True)
                        if shutil.disk_usage(DATA).free < 4e9:
                            raise RuntimeError("low space")
        for done, fut in fs:
            fut.result()
            checkpoint.write_text(str(done))
    print("indexed", n, flush=True)
    post(
        "PATCH",
        "",
        dict(
            optimizers_config=dict(indexing_threshold=20000, max_optimization_threads=3)
        ),
    )
