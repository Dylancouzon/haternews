"use strict";
const $ = (id) => document.getElementById(id),
  art = new Image();
art.src = "heckler.svg";
let last = null,
  index = 0,
  ticket = 0;
function button(label, fn) {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = label;
  b.onclick = fn;
  return b;
}
function poster(hit, pitch) {
  const canvas = document.createElement("canvas"),
    ctx = canvas.getContext("2d");
  canvas.width = 1200;
  canvas.height = 1120;
  canvas.className = "poster";
  const ink = "#201c19",
    orange = "#ff5d2c",
    cream = "#fff9ec";
  function rect(x, y, w, h, c) {
    ctx.fillStyle = c;
    ctx.fillRect(x, y, w, h);
  }
  function line(s, x, y, font, c = ink) {
    ctx.font = font;
    ctx.fillStyle = c;
    ctx.fillText(s, x, y);
  }
  function mono(s, x, y, size = 27, c = ink) {
    line(s, x, y, "bold " + size + "px Menlo,monospace", c);
  }
  function fit(s, x, y, w, h, max, weight, c) {
    let rows,
      size = max;
    for (; size > 16; size--) {
      ctx.font = weight + " " + size + "px Mona";
      rows = [];
      let buf = "";
      for (const item of s.split(/\s+/)) {
        const add = buf ? buf + " " + item : item;
        if (ctx.measureText(add).width <= w) {
          buf = add;
          continue;
        }
        if (buf) rows.push(buf);
        buf = "";
        for (const ch of item) {
          if (ctx.measureText(buf + ch).width > w) {
            rows.push(buf);
            buf = "";
          }
          buf += ch;
        }
      }
      if (buf) rows.push(buf);
      if (rows.length * size * 1.13 <= h) break;
    }
    const used = rows.length * size * 1.13;
    rows.forEach((r, i) =>
      line(
        r,
        x,
        y + (h - used) / 2 + size * 0.9 + i * size * 1.13,
        ctx.font,
        c,
      ),
    );
  }
  const d = new Date(hit.date + "T12:00:00Z")
    .toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      timeZone: "UTC",
    })
    .toUpperCase();
  rect(0, 0, 1200, 1120, orange);
  for (let i = 0; i < 1200; i += 16)
    for (let j = 0; j < 1120; j += 16) rect(i, j, 2, 2, "#c137173a");
  rect(58, 52, 1084, 258, ink);
  mono("01  /  MY BIG IDEA", 98, 115, 27, "#ffa887");
  fit(pitch, 96, 132, 995, 143, 62, 800, cream);
  if (art.complete && art.naturalWidth) ctx.drawImage(art, 74, 329, 199, 166);
  else line("H↓", 92, 455, "bold 110px sans-serif");
  mono("02  /  HACKER NEWS", 305, 404, 28);
  line(d, 304, 464, "800 53px Mona");
  ctx.beginPath();
  ctx.moveTo(124, 516);
  ctx.lineTo(124, 477);
  ctx.lineTo(183, 516);
  ctx.fillStyle = cream;
  ctx.fill();
  rect(67, 528, 1082, 450, ink);
  rect(55, 516, 1082, 450, cream);
  fit("“" + hit.quote + "”", 99, 540, 990, 398, 68, 740, ink);
  line("Hater News", 60, 1067, "850 47px Mona");
  const url = "news.ycombinator.com/item?id=" + hit.id;
  ctx.font = "bold 25px Menlo,monospace";
  mono(url, 1140 - ctx.measureText(url).width, 1064, 25);
  canvas.setAttribute("role", "img");
  canvas.setAttribute(
    "aria-label",
    "My idea: " +
      pitch +
      ". Hacker News on " +
      d +
      ": " +
      hit.quote +
      " Original at " +
      url,
  );
  return canvas;
}
function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  el.textContent = text;
  return el;
}
function external(url, label) {
  const el = node("a", label);
  el.href = url;
  el.target = "_blank";
  el.rel = "noreferrer";
  return el;
}
// A comment permalink still works if the browser ignores text fragments.
function commentUrl(hit) {
  const fragment = encodeURIComponent(hit.quote).replaceAll("-", "%2D");
  return (
    "https://news.ycombinator.com/item?id=" +
    Number(hit.id) +
    "#:~:text=" +
    fragment
  );
}
function commentLink(hit) {
  return external(commentUrl(hit), "Read exact comment ↗");
}
const dateFormat = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  year: "numeric",
  timeZone: "UTC",
});
function save(hit) {
  const a = document.createElement("a");
  a.download = "hater-news-" + hit.id + ".png";
  a.href = poster(hit, last.pitch).toDataURL();
  a.click();
}
async function copy(hit, b) {
  try {
    const blob = new Promise((resolve) =>
      poster(hit, last.pitch).toBlob(resolve),
    );
    await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]);
    b.textContent = "Copied ✓";
  } catch {
    save(hit);
    b.textContent = "Saved ↓";
  }
  setTimeout(() => (b.textContent = "Copy image"), 1800);
}
function render() {
  const rows = document.createDocumentFragment();
  for (const [i, h] of last.hits.entries()) {
    const item = node("li", "", "reply"),
      meta = node("div", "", "byline");
    const date = dateFormat.format(new Date(h.date + "T00:00:00Z"));
    const link = commentLink(h);
    link.textContent = "HN · " + date + " ↗";
    link.title = "Read exact comment on Hacker News";
    meta.append(node("span", String(i + 1).padStart(2, "0"), "num"), link);
    const copyBtn = button("Copy image", () => copy(h, copyBtn));
    meta.append(
      copyBtn,
      button("Save ↓", () => save(h)),
    );
    const body = node("blockquote", "“" + h.quote + "”");
    item.append(meta, body);
    if (h.title && h.title !== "-") {
      const context = external(commentUrl(h), h.title);
      context.className = "source";
      context.title = "Read the comment on “" + h.title + "”";
      item.append(context);
    }
    rows.append(item);
  }
  $("comments").replaceChildren(rows);
  $("details").textContent = "Qdrant · " + engineTime(last.trace.initial_ms ?? last.ms) + " ↗";
  $("details").title = "Initial Qdrant search time. View all timings";
  $("details").setAttribute("aria-label", "Initial Qdrant search " + engineTime(last.trace.initial_ms ?? last.ms) + ". View timing breakdown");
  $("matches").hidden = false;
  $("backTop").hidden = false;
}
function engineTime(ms) {
  return ms < 0.1 ? "<0.1 ms" : Number(ms.toFixed(1)) + " ms";
}
let request;
async function run(retry = false) {
  const text = $("pitch").value.trim() || $("pitch").placeholder;
  if (text !== last?.pitch && !retry) $("until").value = "2026";
  const until = +$("until").value;
  const id = ++ticket;
  request?.abort();
  const controller = new AbortController();
  request = controller;
  const timeout = setTimeout(() => controller.abort(), 10000);
  $("pitch").blur();
  document.body.classList.add("searched");
  $("intro").hidden = true;
  $("desk").hidden = false;
  $("matches").hidden = true;
  $("backTop").hidden = true;
  $("loading").hidden = false;
  $("output").textContent = "";
  $("go").disabled = true;
  window.scrollTo(0, 0);
  try {
    const started = performance.now();
    const res = await fetch("/api/pitch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, until }),
      signal: controller.signal,
    });
    const data = await res.json();
    data.elapsed = performance.now() - started;
    // Text results never depend on poster artwork or web fonts.
    if (id !== ticket) return;
    if (!res.ok)
      throw Error(
        typeof data.detail === "string" ? data.detail : "Try a shorter idea.",
      );
    last = { ...data, pitch: text };
    if (!last.hits.length)
      $("output").textContent =
        "No close match. Try describing the problem in a few other words.";
    render();
  } catch (e) {
    if (id === ticket) {
      last = null;
      const offline = e instanceof TypeError || e instanceof SyntaxError;
      const timedOut = controller.signal.aborted;
      $("output").textContent = timedOut
        ? "Search timed out. "
        : offline
          ? "Could not reach Hater News. "
          : e.message;
      if (offline || timedOut) {
        $("output").append(button("Try again", () => {
          $("pitch").value = text;
          run(true);
        }));
      }
    }
  } finally {
    clearTimeout(timeout);
    if (id === ticket) {
      $("loading").hidden = true;
      $("go").disabled = false;
    }
  }
}
$("pitch").oninput = () => {
  $("go").disabled = false;
};
$("form").onsubmit = (e) => {
  e.preventDefault();
  run();
};
$("until").onchange = () => {
  $("pitch").value = last.pitch;
  run();
};
$("close").onclick = () => $("modal").close();
$("backTop").onclick = () => {
  window.scrollTo(0, 0);
  $("pitch").focus();
  $("pitch").select();
};
if (matchMedia("(pointer:fine)").matches)
  $("pitch").focus({ preventScroll: true });
