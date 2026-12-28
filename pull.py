import requests, pathlib, concurrent.futures, time, pyarrow.parquet as pq
import os

basepath = pathlib.Path(__file__).resolve().parent
(basepath / ".local/social").mkdir(exist_ok=True, parents=True)
os.chdir(basepath / ".local/social")
pathlib.Path("raw").mkdir(exist_ok=True)
rev = (basepath / "rev").read_text().strip()
base = "https://huggingface.co/datasets/adhikasp/hackernews/resolve/" + rev


def get(k):
    y, m = divmod(k, 12)
    m += 1
    p = pathlib.Path(f"raw/{y}-{m:02}.parquet")
    if p.exists():
        return
    for t in range(5):
        try:
            r = requests.get(
                base + f"/data/year={y}/month={m}/data.parquet", timeout=75
            )
            r.raise_for_status()
            tmp = p.with_suffix(".temp")
            tmp.write_bytes(r.content)
            n = pq.ParquetFile(tmp).metadata.num_rows
            tmp.rename(p)
            print(p, n, flush=True)
            return
        except Exception as e:
            print(p, type(e).__name__, str(e)[:25], flush=True)
            time.sleep(4 + t * 4)


with concurrent.futures.ThreadPoolExecutor(6) as ex:
    list(
        ex.map(
            get,
            [
                k
                for k in range(2006 * 12 + 9, 2026 * 12 + 8)
                if k not in (2006 * 12 + 10, 2007 * 12)
            ],
        )
    )

if len(list(pathlib.Path("raw").glob("*.parquet"))) != 237:
    raise RuntimeError("Incomplete snapshot. Retry pull.py.")
