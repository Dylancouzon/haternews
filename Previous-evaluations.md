> Historical measurements. See [README](README.md) for current setup.

# Hater News

[Open locally](http://127.0.0.1:8850) or double-click Start.command. Type an idea, or submit the empty box to try its “Uber for dogs” placeholder. No search runs on load. Results appear in one ranked list. Open a date or thread title to see the exact comment. Copy image and Save create the shareable image for that row. The engine time opens a breakdown with the keyword comparison.

## Live OpenRouter test

[Inspect the 80 live comparisons](LiveComparison.csv). The same blinded Fable 5.2 grading pass scored 26 pointed objections for the previous local system, 34 for the cheaper selection-first approach and 38 for planned retrieval. There were 22, 22 and 9 unrelated, supportive or neutral picks respectively. The remaining grades were partial matches. These are development inputs. Model grading varies with presentation and is not equivalent to a user study.

With three concurrent workers on the local host, the updated pipeline measured 930 ms median and 1,264 ms p95, including OpenRouter. Qdrant reported 8.65 ms median across the queries for each idea. Returned usage costs totaled $0.00809 for that run. One request used fallback. Costs exclude any unreported charges. Two final guards skip a rewrite for high-confidence evidence in the thread and comment and avoid invented searches for gibberish. Five additional social-network queries were checked separately after those guards were enabled. The agent prioritizes software agents unless the query specifies a human profession.

The sparse index uses stemmed terms and Qdrant IDF. Alternative phrasings get their own sparse branches. A direct question or objection covering three or more alternate terms in both the comment and its parent thread gets first priority. The model orders other candidates and cannot supply quotes. The second search runs two additional query variants, each with sparse retrieval and a dense rescore over 220 candidates. All branches respect the requested cutoff. Click the engine time to inspect search variants.

## Earlier local selector evaluation

[80 side-by-side comparisons](FirstResults.csv) include 40 short topics and 40 conversational ideas. The latter are hand-written examples inspired by [public requests](https://www.reddit.com/r/SomebodyMakeThis/comments/1ta4o3j/whats_your_deeply_personal_someone_should_build/), not records of real app sessions. We used this set during development. Fable 5.2 graded unique replies in randomized order without system labels. Grade 2 means a pointed objection, 1 means indirect or vague criticism, and 0 means neutral, supportive, or irrelevant. Fable also made the offline selections in a separate run, so its own scores may be inflated. Ratings varied across passes. The table includes two grading passes before the source refresh. The second pass included an extra selector variant. Previous ranking got 17 and 22 pointed objections. Local selection got 21 and 30. Offline Fable selection got 52 and 59. Each pass covered the same 80 ideas.

The default local launcher enables a Qwen3 8B selector via Ollama when available. It can only promote one retrieved comment. The local run used the selector for 56 of 80 ideas. Median pipeline time was 496 ms with 624 ms p95. Median engine time was 38 ms. Seven Chrome viewport sizes were exercised. Run `python check_sources.py` with space-separated source IDs on stdin to refresh removed.json before staging. Restart after a refresh. 241 sampled IDs were checked and three were suppressed. This only covers sampled sources.

## OpenRouter configuration

Supply OPENROUTER_API_KEY to the server or save a capped key in ~/.config/hater-news/openrouter.key for local use. Keep it outside the project. When configured, the server can send the idea to Gemini 2.5 Flash Lite to plan a follow-up search. The agent can then select up to three IDs from 16 public excerpts and thread titles. The planner is limited to 48 output tokens and the selector to 64. The combined waiting budget is 2.2 seconds with at most two provider requests. Provider price limits are $0.10 per million input tokens and $0.40 per million output tokens. Keep a spending cap on the key. A timeout or validation error falls back to the archive ranking. Both configuration and model calls stay on the server.

Use `python benchmark.py --limit 10` for retrieval only. Add `--openrouter` to explicitly test paid selection on the same shortlists, including strong matches. Output includes both picks, timings, and returned usage costs. Run `python -m unittest test_selector` for mock tests. Vercel never calls Ollama. Without a server key it serves the hybrid ranking only.

## Earlier evaluations

[Short idea comparison](ShortIdeas.csv) covers 40 hand-written ideas used during development. Fable 5.2 graded the previous and updated first picks in randomized order, with duplicates shown once. Grade 2 means a pointed objection, 1 means indirect or vague criticism, and 0 means neutral, supportive, or irrelevant. Pointed objections increased from 9 to 12. Grade 0 fell from 16 to 7. This is a tuning check by one model, not a held-out evaluation. The new ranking rewards explicit reasons to reject a product and discounts endorsements. A joke is optional.

[20-second feed video](HaterNews.mp4) · [JavaScript](card0.png) · [AI browser](card1.png) · [Uber for dogs](card2.png) · [Microservices](card3.png) · [Vector database](card4.png) · [Smart fridge](card5.png)

## What is real

Each card juxtaposes a new pitch with a short excerpt from an unrelated public conversation. The browser draws the card. No generative model writes the quote. These six examples were chosen for the joke and checked against the [Hacker News API](https://github.com/HackerNews/API) for text and date. Original threads can change or disappear. The cards show dates derived in UTC and include a source URL. Review the source and surrounding conversation before posting. This is an independent parody.

The [monthly Hacker News archive](https://huggingface.co/datasets/adhikasp/hackernews), attributed to adhikasp and marked ODC-By, supplied 237 files ending August 2026. The pipeline counted 42,755,050 comment rows with parents after excluding deleted and dead entries. Phrase and safety heuristics, excerpt length limits and thread resolution narrowed the index to 2,519,012 candidates. The quotes belong to their respective authors. This is a local prototype. Before public deployment, review rights, add deletion checks and strengthen content moderation.

## Earlier model comparison before objection scoring

[Inspect all 60 held-out pitches](Results.html). A separate development set of 40 pitches guided selection. Fable 5.2 scored deduplicated, randomized replies without pipeline labels. Specificity 2 means the reply targets the product. Humor 1 means a dry jab and 2 means a clear joke. No user study was conducted. Treat small differences as uncertain.

The first comparison found 3 to 4 specific jabs for cross-encoder pipelines and 6 for the initial rank alone. We revised phrase overlap and penalties for generic replies. Within the second comparison, the two-layer reranker with weighted terms got 10 directly relevant replies and 6 specific jabs. Query-side neural expansion got 9 and 5. Omitting the cross-encoder from the weighted path got 6 and 5. All three got 2 clear specific jokes. Keep the smaller reranker and the keyword alternative. These are separate judging rounds.

In a randomized, interleaved local CPU run on those 40 pitches, median pipeline times with expansion were 68 ms for two layers, 135 ms for six layers at 24 pairs, and 193 ms for six at 48 pairs. Expanding the dense shortlist to 3,000 raised the two-layer median to 124 ms. The two-layer path without expansion measured 77 ms in this run. Cache state and local load varied. The 12-layer tests ran on Metal and are unsuitable for a CPU comparison. The 12B trial was dropped under memory pressure.

The frozen hybrid path returned a candidate on 60/60 held-out pitches, versus 17/60 for the old app. Only 13/60 were judged specific jabs. The keyword path found 11/60. They overlapped on 5. The 19/60 union requires someone to pick the better result. Local sequential HTTP measurements after one warm-up were 66 ms median and 96 ms p95. The engine reported 29 and 48 ms. These numbers exclude browser rendering and say nothing about hosted latency.

## Retrieval

Qdrant applies the requested year cutoff to two IDF sparse searches. One uses stemmed terms and one discounts generic startup language. Dense cosine search reranks up to 720 candidates from the weighted search using 256 dimensions from [potion-base-32M](https://huggingface.co/minishlab/potion-base-32M). The stored vector combines the excerpt and thread title. [Reciprocal rank fusion](https://qdrant.tech/documentation/search/hybrid-queries/) merges all three rankings with k = 48. FormulaQuery adds 0.013 times the stored skepticism score. An additional sparse rescore searches for objections among up to 1,400 candidates. The batch also includes a keyword comparison. The displayed engine time covers that whole batch. The app scores up to 24 pairs with [quantized MiniLM L2](https://huggingface.co/Xenova/ms-marco-MiniLM-L-2-v2), checks phrase overlap and tone, and exposes the surviving shortlist. The models run on CPU without a separate inference service.

