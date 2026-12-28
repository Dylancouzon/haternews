# Hater News

[Open the public app](https://haternews.vercel.app). Across [ten sequential production searches](Production.log), medians were 40 ms for the first Qdrant batch, 58 ms for all Qdrant work, and 1.26 seconds for the HTTP request from the test machine. These are smoke checks, not load tests.

Submit a short idea to find real Hacker News comments that argue against it. The writers were responding to other discussions. Open the source for context. See the setup instructions for local use.

## First-result quality

The new search uses 6,272,465 excerpts, up from 2,519,012. I compared six configurations on 36 development ideas. Searching all vectors independently, including only on weaker queries, did not beat a wider selection pool on the last blind comparison. The chosen configuration searches with sparse vectors and reranks the candidates with dense vectors.

| Fresh inputs | Direct objections before and after | Adjacent objections | Misses | Local median before and after |
|---|---|---|---|---|
| [50 short simulated ideas](unseen.csv) | 18 → 22 | 21 → 17 | 11 → 11 | 1,025 → 1,052 ms |
| [25 Show HN titles](public.csv) | 12 → 14 | 7 → 9 | 6 → 2 | 983 → 1,005 ms |

Fable 5.2 generated the simulated ideas. The real examples are the first 25 eligible recent Show HN titles from an Algolia batch dated after the archive cutoff, with the prefix and, where possible, product name stripped. The first results were shuffled and deduplicated within each pair. Fable graded each quote from 0 (miss) through 1 (adjacent criticism) to 2 (direct objection). A specific serious argument counts as much as a good joke. These are small samples with a subjective model judge. Treat the changes as directional. The comparison predates a deployment fix for tied ranks. When multiple replies match both the thread title and the quote, a reply now gets guaranteed priority only if it has uniquely strongest title coverage and covers at least 60% of meaningful title terms. All 75 local test cases used the rewrite path rather than this shortcut. On [25 additional Show HN titles](cloud.csv) tested against Cloud after the change, 9 first replies were direct, 9 adjacent, and 7 misses. All 25 source checks passed. The Hacker News API confirmed the text and date of all 75 new first results at test time. Earlier artifacts and measurements are described in [Previous-evaluations.md](Previous-evaluations.md).

The timing samples use three local workers and include live OpenRouter calls. Reported model charges for the new 75 searches totaled about $0.0125. This excludes hosting. The result badge uses the time Qdrant returned for the initial batch. Open it to see subsequent engine work and elapsed browser request time.

## How search works

The [adhikasp Hacker News archive](https://huggingface.co/datasets/adhikasp/hackernews) provided 237 monthly files through August 2026. The pipeline screened 42,755,050 live comment rows with parents. It retained short excerpts using tone, context, and safety heuristics. Comments can be removed or edited later. Pipe space-separated HN IDs to `python check_sources.py` to refresh removed.json and restage. Filtering cannot guarantee every excerpt is appropriate.

Qdrant searches stemmed sparse terms with IDF and applies a year filter when requested. A 256-dimensional projection of potion-retrieval-32M compares the pitch to a blend of excerpt and thread title. The [Query API](https://qdrant.tech/documentation/search/hybrid-queries/) fuses two sparse rankings and a dense reranking using reciprocal rank fusion. FormulaQuery boosts concise skeptical lines. Another sparse query rewards objection language. MiniLM compares up to 24 promising replies to the idea. Gemini 2.5 Flash Lite can propose three more phrases and pick IDs from up to 24 retrieved comments. Model text never supplies a displayed quote. Ideas and excerpts may reach OpenRouter and its providers.

## Run a copy

Use Python 3.12. In the repository root, install dependencies and export the two models from pinned Hugging Face revisions.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python export_models.py
shasum -a 256 -c models.sha256
```

For an existing haternews_v3 collection, set QDRANT_URL to the HTTPS origin and QDRANT_API_KEY to a read-only collection key in the server environment. OPENROUTER_API_KEY enables optional search expansion and selection. Use a capped key. The per-instance burst guard is best effort. No credentials or database snapshots are included.

For a fresh index, run Qdrant 1.20.4 on 127.0.0.1 port 6406. Leave QDRANT_URL and QDRANT_API_KEY unset during the build. Allow tens of gigabytes of free disk. The scripts download the pinned archive and create local artifacts in .local/social. Keep all 237 monthly files through expansion.

```sh
python pull.py && python extract.py && python merge.py
python extra.py && python expand.py && python build.py
```

Launch with `python -m uvicorn app:app --host 127.0.0.1 --port 8850` and [open the app](http://127.0.0.1:8850). On Apple Silicon, Start.command can start the loopback service and launch the app once the collection exists. Use `python -m unittest test_selector` for offline tests. With Chrome and the app running, use `python verify.py` and `python mobile.py` for browser tests.

## Deploy

Run `python stage.py` to prepare a sibling HaterNews-Vercel directory. Deploy that directory to Vercel with the server environment variables described above. Keep write access separate. Use a same-version [snapshot](https://qdrant.tech/documentation/snapshots/) or upload.py with a temporary QDRANT_UPLOAD_KEY for a new empty target. Verify the exact count and indexes for year and heat before directing traffic.
