// Use the returned query trace, including when a user selects a different comment.
(() => {
  const esc = (s) =>
    String(s ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  function choice(h, label, rank) {
    if (!h) return "";
    return (
      '<article class="choice"><small>' +
      esc(label) +
      " · " +
      h.date.slice(0, 4) +
      "</small><blockquote>“" +
      esc(h.quote) +
      '”</blockquote><a href="' +
      commentUrl(h) +
      '" target="_blank" rel="noreferrer">Read original ↗</a></article>'
    );
  }
  function show(compare = false) {
    const data = last || {},
      hit = data.hits?.[index];
    const d = data.trace || {};
    const pitch = data.pitch || $("pitch").value;
    const duel =
      hit && data.keyword
        ? '<section class="compare"><h3>Keywords alone vs. the full search</h3><p>Both run in Qdrant. ' +
          (data.keyword.id === data.hits[0].id
            ? "Both chose the same line."
            : "Which one lands better?") +
          "</p><div>" +
          choice(
            data.keyword,
            "Keywords alone",
            data.hits.findIndex((h) => h.id === data.keyword.id),
          ) +
          choice(data.hits[0], "Hybrid search", 0) +
          "</div></section>"
        : "";
    const link = "https://qdrant.tech/documentation/search/hybrid-queries/";
    const searches = [...(data.expanded || []), ...(d.rewrite || "").split("|")]
      .map((x) => x.trim())
      .filter(Boolean);
    const trace = searches.length
      ? '<div class="hints"><strong>Also searched</strong>' +
        [...new Set(searches)]
          .map((x) => "<span>" + esc(x) + "</span>")
          .join("") +
        "</div>"
      : "";
    const steps = [
      [
        "Make the unusual words count",
        "Qdrant searches a sparse index of comments and thread titles twice. One search uses every meaningful term. The other discounts generic words while keeping terms that define who the idea is for. Rare words get a boost from the collection’s own word frequencies.",
      ],
      [
        "Compare ideas in context",
        "Qdrant takes up to 720 candidates from the weighted search and compares their dense vectors with your pitch. The year filter applies before ranking, so a 2014 cutoff can surface a prediction from a decade before launch.",
      ],
      [
        "Reward the hecklers",
        "Qdrant fuses the three rankings with reciprocal rank fusion. A comment that ranks well across several lists can beat a single keyword hit. FormulaQuery then adds a small bonus for terse, skeptical phrasing. In the same batch, Qdrant rescans up to 1,400 on-topic candidates with extra weight on words like “expensive” and “useless.”",
      ],
      [
        "Check the objection",
        "A two-layer MiniLM cross-encoder reads the pitch alongside " +
          (d.reranked != null ? d.reranked : "up to 24") +
          " candidate comments. An agent can try up to three other ways people might describe the idea. For each, Qdrant retrieves by words and reranks by meaning against your original pitch. It can promote up to three of 24 archived replies. A direct objection that matches the idea in both the comment and its thread title gets priority. It can miss sarcasm or take a line out of context.",
      ],
    ];
    $("notes").innerHTML =
      '<div class="showcase"><div class="powered"><img alt="Qdrant" src="/q.svg"> <span>Vector search engine</span></div><h2>' +
      (compare
        ? "Inside this search"
        : "Find the heckler<br>in the haystack.") +
      "</h2><p>Hacker News supplied the comments. Qdrant finds the ones that sound like a reply to " +
      (pitch ? "<strong>“" + esc(pitch) + "”</strong>" : "your idea") +
      ".</p>" +
      '<div class="counters"><div><strong>42.8M</strong>comments screened</div><div><strong>' +
      ((d.candidates || 6272465) / 1e6).toFixed(2) +
      "M</strong>excerpts indexed</div><div><strong>" +
      (data.ms != null ? esc(engineTime(d.initial_ms ?? data.ms)) : "3 paths") +
      "</strong>" +
      (data.ms != null ? "initial Qdrant search" : "in one batch") +
      "</div></div>" +
      (data.ms != null
        ? '<dl class="times">' + [
            ["Initial Qdrant batch", d.initial_ms ?? data.ms],
            ...(d.retry_ms > 0 ? [["Follow-up Qdrant batch", d.retry_ms], ["Qdrant total", data.ms]] : []),
            ["Browser request", data.elapsed]
          ].filter(([,v]) => v != null).map(([label,v]) =>
            "<div><dt>" + label + "</dt><dd>" + esc(engineTime(v)) + "</dd></div>"
          ).join("") +
          '</dl><p class="timing">The badge shows the first batch as timed by Qdrant. The browser request includes all searches, network trips, reranking, and any model calls. It ends when the browser reads the response.</p>'
        : "") +
      trace +
      (compare ? duel : "") +
      "<ol>" +
      steps
        .map(
          ([name, detail], i) =>
            "<li><span>0" +
            (i + 1) +
            "</span><div><h3>" +
            name +
            "</h3><p>" +
            detail +
            "</p></div></li>",
        )
        .join("") +
      "</ol>" +
      (compare ? "" : duel) +
      '<aside><h3>Give your own search a sense of context.</h3><p>Combine exact terms, semantic similarity, filters and your own scoring rules in the Qdrant Query API.</p><a class="build" href="' +
      link +
      '" target="_blank" rel="noreferrer">Build a hybrid search ↗</a></aside>' +
      '<p class="sources">Real excerpts, imaginary replies. The <a href="https://huggingface.co/datasets/adhikasp/hackernews" target="_blank" rel="noreferrer">Hacker News archive by adhikasp</a> runs through August 2026. Check the original thread before sharing. With OpenRouter enabled, the server sends the idea and shortlisted public excerpts to a model provider. Saving and copying happen in your browser.</p></div>';
    $("modal").showModal();
    $("modal").scrollTop = 0;
  }
  $("about").onclick = () => show();
  $("details").onclick = () => show(true);
})();
