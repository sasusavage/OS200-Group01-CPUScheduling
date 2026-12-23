/*
 * app.js - the visual display.
 * SHARED FILE: Gantt charts + step-by-step player [Member 1], comparison table + bar charts [Member 2],
 *              analysis charts + code tab [Member 3]. Change to whoever actually wrote each part.
 */
"use strict";

// Process colours: a validated colour-blind-safe order. Past 8 processes the hues repeat WITH stripes,
// and every bar is labelled with its process name, so colour is never the only clue.
const PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const DARK_TEXT = new Set(["#f47230", "#00b894", "#f2a600", "#ee7fac"]);
const BLUES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac"];
const PARAMS = ["quantum", "aging_interval", "q0", "q1", "boost", "cs_cost"];

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const state = {
  data: null, dataKey: null, prev: null, upload: null,
  t: 0, maxT: 1, selected: "FCFS", timer: null, colours: {},
};

/* ------------------------------------------------------------------ live clock */
function tickClock() {
  const d = new Date();
  $("clock-time").textContent = d.toLocaleTimeString("en-GB", { hour12: false });
  $("clock-date").textContent = d.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
}
tickClock();
setInterval(tickClock, 200);

/* ------------------------------------------------------------------ tabs */
document.querySelectorAll(".tab").forEach((btn) => btn.addEventListener("click", () => {
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b === btn));
  document.querySelectorAll(".tabpanel").forEach((p) => p.classList.toggle("active", p.id === "tab-" + btn.dataset.tab));
  if (btn.dataset.tab === "code" && !$("source").textContent) loadSource();
  if (btn.dataset.tab === "analysis") renderAnalysis();
}));

/* ------------------------------------------------------------------ running */
function showError(msg) {
  const el = $("error");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(showError.t);
  showError.t = setTimeout(() => { el.hidden = true; }, 6000);
}

function readParams() {
  const body = {};
  for (const p of PARAMS) body[p] = $(p).value;
  body.priority_preemptive = $("priority_preemptive").checked;
  return body;
}

async function run() {
  const body = readParams();
  if (state.upload) body.upload = state.upload; else body.dataset = $("dataset").value;
  $("status").textContent = "Running…";
  let data;
  try {
    const res = await fetch("/api/simulate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    data = await res.json();
    if (!res.ok) throw new Error(data.error || "the simulation failed");
  } catch (e) {
    $("status").textContent = "";
    showError(e.message);
    return;
  }
  const key = state.upload ? "upload:" + state.upload.name : body.dataset;
  state.prev = state.data && state.dataKey === key ? Object.fromEntries(state.data.results.map((r) => [r.algorithm, r])) : null;
  state.data = data;
  state.dataKey = key;
  state.colours = {};
  data.workload.processes.forEach((p, i) => { state.colours[p.pid] = i; });
  state.maxT = Math.max(...data.results.map((r) => r.makespan));
  state.t = state.maxT;
  $("scrub").max = state.maxT;
  stop();
  renderInput();
  renderCompare();
  renderBars();
  renderGantts();
  setTime(state.t);
  if ($("tab-analysis").classList.contains("active")) renderAnalysis();
  $("status").textContent = "Ran 6 algorithms at " + new Date().toLocaleTimeString("en-GB", { hour12: false });
}

let debounce;
PARAMS.forEach((p) => $(p).addEventListener("input", () => {
  clearTimeout(debounce);
  if ($(p).value !== "") debounce = setTimeout(run, 500);
}));
$("priority_preemptive").addEventListener("change", run);
$("run").addEventListener("click", run);
$("dataset").addEventListener("change", () => {
  if (!$("dataset").value.startsWith("upload:")) state.upload = null;
  run();
});
$("upload").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  state.upload = { name: file.name, text: await file.text() };
  let opt = $("dataset").querySelector("option[data-upload]");
  if (!opt) {
    opt = document.createElement("option");
    opt.dataset.upload = "1";
    $("dataset").appendChild(opt);
  }
  opt.value = "upload:" + file.name;
  opt.textContent = "Uploaded: " + file.name;
  $("dataset").value = opt.value;
  e.target.value = "";
  run();
});

/* ------------------------------------------------------------------ colours */
function colourOf(pid) {
  const i = state.colours[pid] ?? 0;
  const bg = PALETTE[i % PALETTE.length];
  return { bg, fg: DARK_TEXT.has(bg) ? "#191919" : "#ffffff", striped: i >= PALETTE.length };
}
function swatch(pid) {
  const c = colourOf(pid);
  return `<span class="swatch${c.striped ? " striped" : ""}" style="background-color:${c.bg}"></span>`;
}

/* ------------------------------------------------------------------ input table */
function renderInput() {
  const w = state.data.workload;
  $("description").textContent = w.description || "";
  $("input-table").querySelector("tbody").innerHTML = w.processes.map((p) =>
    `<tr><td>${swatch(p.pid)}${esc(p.pid)}</td><td>${p.arrival}</td><td>${p.burst}</td><td>${p.priority}</td></tr>`).join("");
}

/* ------------------------------------------------------------------ comparison [Member 2] */
function paramText(r) {
  const p = r.params;
  if (r.algorithm === "Round Robin") return `q = ${p.quantum}`;
  if (r.algorithm === "Priority + aging") return `${p.aging_interval ? "aging every " + p.aging_interval : "no aging"}, ${p.preemptive ? "preemptive" : "non-preemptive"}`;
  if (r.algorithm === "MLFQ") return `q0 = ${p.q0}, q1 = ${p.q1}, ${p.boost ? "boost every " + p.boost : "no boost"}`;
  return "";
}

function renderCompare() {
  const { results, metrics, best, params } = state.data;
  let html = "<thead><tr><th>Algorithm</th>" + metrics.map((m) => `<th>${m.title}</th>`).join("") + "</tr></thead><tbody>";
  for (const r of results) {
    const prev = state.prev && state.prev[r.algorithm];
    html += `<tr data-algo="${esc(r.algorithm)}"${r.algorithm === state.selected ? ' class="selected"' : ""}><td><b>${esc(r.algorithm)}</b> <span class="muted small">${esc(paramText(r))}</span></td>`;
    for (const m of metrics) {
      const v = r[m.key];
      const isBest = best[m.key].includes(r.algorithm);
      const was = prev && prev[m.key] !== v ? `<span class="was">was ${prev[m.key]}</span>` : "";
      html += `<td class="${isBest ? "best" : ""}">${v}${m.key === "cpu_utilization" ? "%" : ""}${was}</td>`;
    }
    html += "</tr>";
  }
  html += "</tbody>";
  $("compare-table").innerHTML = html;
  $("compare-table").querySelectorAll("tbody tr").forEach((tr) => tr.addEventListener("click", () => select(tr.dataset.algo)));
  $("compare-table").title = `Context-switch cost: ${params.cs_cost}`;
}

function renderBars() {
  const { results, best } = state.data;
  const charts = [["avg_waiting", "Average waiting time"], ["avg_turnaround", "Average turnaround time"], ["avg_response", "Average response time"]];
  $("bars").innerHTML = charts.map(([key, title]) => {
    const max = Math.max(...results.map((r) => r[key]), 0.0001) * 1.18;
    const rows = results.map((r) => {
      const pct = (100 * r[key]) / max;
      return `<div class="barrow${best[key].includes(r.algorithm) ? " best" : ""}" title="${esc(r.algorithm)}: ${r[key]}">
        <span class="name">${esc(r.algorithm)}</span>
        <span class="track"><span class="fill" style="width:${pct}%"></span><span class="val" style="left:${pct}%">${r[key]}</span></span>
      </div>`;
    }).join("");
    return `<div class="barchart"><h3>${title} <span class="muted small">(lower is better)</span></h3>${rows}</div>`;
  }).join("");
}

/* ------------------------------------------------------------------ Gantt + player [Member 1] */
function renderGantts() {
  const { results } = state.data;
  const trackPx = Math.max(200, $("gantts").clientWidth - 166);
  const pxPerUnit = trackPx / state.maxT;
  const pct = (x) => (100 * x) / state.maxT;

  $("gantts").innerHTML = results.map((r) => {
    const segs = r.timeline.map((s) => {
      const w = (s.end - s.start) * pxPerUnit;
      const tip = `${s.pid === "CS" ? "context switch" : s.pid === "IDLE" ? "CPU idle" : s.pid}: ${s.start} → ${s.end}`;
      if (s.pid === "IDLE" || s.pid === "CS") {
        const label = w >= 34 ? (s.pid === "CS" ? "CS" : "idle") : "";
        return `<div class="seg ${s.pid.toLowerCase()}" style="left:${pct(s.start)}%;width:${pct(s.end - s.start)}%" title="${tip}">${label}</div>`;
      }
      const c = colourOf(s.pid);
      const label = w >= 8 * s.pid.length + 6 ? `<span class="lbl" style="background:${c.bg}">${esc(s.pid)}</span>` : "";
      return `<div class="seg${c.striped ? " striped" : ""}" style="left:${pct(s.start)}%;width:${pct(s.end - s.start)}%;background-color:${c.bg};color:${c.fg}" title="${esc(tip)}">${label}</div>`;
    }).join("");

    // Time labels at every boundary, skipped where they would overlap.
    const points = [...new Set(r.timeline.flatMap((s) => [s.start, s.end]))].sort((a, b) => a - b);
    let lastPx = -100;
    const ticks = points.filter((x) => {
      const px = x * pxPerUnit;
      if (px - lastPx < 22 && x !== points[points.length - 1]) return false;
      lastPx = px;
      return true;
    }).map((x) => `<span style="left:${pct(x)}%">${x}</span>`).join("");

    return `<div class="gantt-row${r.algorithm === state.selected ? " selected" : ""}" data-algo="${esc(r.algorithm)}">
      <div class="gantt-name">${esc(r.algorithm)}<span class="params">${esc(paramText(r))}</span></div>
      <div><div class="gantt-track">${segs}<div class="future"></div><div class="cursor"></div></div><div class="ticks">${ticks}</div></div>
    </div>`;
  }).join("");

  document.querySelectorAll(".gantt-row").forEach((row) => row.addEventListener("click", () => select(row.dataset.algo)));

  const pids = state.data.workload.processes.map((p) => p.pid);
  $("legend").innerHTML = pids.map((pid) => `<span>${swatch(pid)}${esc(pid)}</span>`).join("") +
    `<span><span class="swatch idle"></span>CPU idle</span><span><span class="swatch cs"></span>Context switch (CS)</span>`;
}

function select(name) {
  state.selected = name;
  document.querySelectorAll(".gantt-row, #compare-table tbody tr").forEach((el) => el.classList.toggle("selected", el.dataset.algo === name));
  renderDetail();
}

function setTime(t) {
  state.t = Math.max(0, Math.min(state.maxT, t));
  $("scrub").value = state.t;
  $("t-now").textContent = state.t;
  const left = (100 * state.t) / state.maxT + "%";
  document.querySelectorAll(".gantt-track").forEach((track) => {
    track.querySelector(".future").style.left = left;
    track.querySelector(".cursor").style.left = left;
  });
  renderDetail();
}

function stop() {
  clearInterval(state.timer);
  state.timer = null;
  $("play").innerHTML = "&#9654; Play";
}
function play() {
  if (state.timer) return stop();
  if (state.t >= state.maxT) setTime(0);
  $("play").innerHTML = "&#10074;&#10074; Pause";
  state.timer = setInterval(() => {
    if (state.t >= state.maxT) return stop();
    setTime(state.t + 1);
  }, Number($("speed").value));
}
$("play").addEventListener("click", play);
$("step-fwd").addEventListener("click", () => { stop(); setTime(state.t + 1); });
$("step-back").addEventListener("click", () => { stop(); setTime(state.t - 1); });
$("scrub").addEventListener("input", (e) => { stop(); setTime(Number(e.target.value)); });
$("speed").addEventListener("change", () => { if (state.timer) { stop(); play(); } });
document.addEventListener("keydown", (e) => {
  if (!state.data || ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) return;
  if (!$("tab-sim").classList.contains("active")) return;
  if (e.key === " ") { e.preventDefault(); play(); }
  if (e.key === "ArrowRight") { stop(); setTime(state.t + 1); }
  if (e.key === "ArrowLeft") { stop(); setTime(state.t - 1); }
});
window.addEventListener("resize", () => { if (state.data) { renderGantts(); setTime(state.t); } });

/* ------------------------------------------------------------------ detail panel */
function renderDetail() {
  if (!state.data) return;
  const r = state.data.results.find((x) => x.algorithm === state.selected) || state.data.results[0];
  const t = state.t;
  $("detail-name").textContent = r.algorithm;
  $("detail-t").textContent = t;

  // What is the CPU doing at time t?
  const seg = r.timeline.find((s) => s.start <= t && t < s.end);
  let cpu;
  if (!seg) cpu = t >= r.makespan ? '<span class="empty">all processes have finished</span>' : '<span class="empty">no process has arrived yet</span>';
  else if (seg.pid === "IDLE") cpu = '<span class="empty">idle: nothing is ready</span>';
  else if (seg.pid === "CS") cpu = `<span class="chip">context switch (${seg.start} → ${seg.end})</span>`;
  else cpu = `<span class="chip running">${swatch(seg.pid)}${esc(seg.pid)}</span>`;

  const snap = r.snapshots.find((s) => s.time === t) || r.snapshots.find((s) => s.time > t && seg && seg.pid === "CS");
  let queues = `<div class="queue-line"><span class="queue-label">CPU</span>${cpu}</div>`;
  if (snap && seg && seg.pid !== "IDLE") {
    for (const [name, items] of Object.entries(snap.queues)) {
      const chips = items.length ? items.map((item) => {
        const pid = item.split("(")[0];
        return `<span class="chip">${swatch(pid)}${esc(item)}</span>`;
      }).join("") : '<span class="empty">empty</span>';
      queues += `<div class="queue-line"><span class="queue-label">${esc(name)}</span>${chips}</div>`;
    }
    if (r.algorithm === "SJF" || r.algorithm === "SRTF") queues += '<p class="muted small">(number) = remaining time</p>';
    if (r.algorithm === "Priority + aging") queues += '<p class="muted small">(p n) = current priority after aging; lower runs first</p>';
  }
  $("queues").innerHTML = queues;

  // Per-process results: only filled in once the process has finished by time t.
  const done = (p) => p.completion <= t;
  let html = "<thead><tr><th>Process</th><th>Arrival</th><th>Burst</th><th>Start</th><th>Finish</th><th>Turnaround</th><th>Waiting</th><th>Response</th></tr></thead><tbody>";
  for (const p of r.processes) {
    const f = done(p);
    const started = p.start !== null && p.start <= t;
    html += `<tr class="${f ? "" : "pending"}"><td>${swatch(p.pid)}${esc(p.pid)}</td><td>${p.arrival}</td><td>${p.burst}</td>
      <td>${started ? p.start : "–"}</td><td>${f ? p.completion : "–"}</td><td>${f ? p.turnaround : "–"}</td><td>${f ? p.waiting : "–"}</td><td>${started ? p.response : "–"}</td></tr>`;
  }
  if (r.processes.every(done)) {
    html += `<tr><td><b>Average</b></td><td></td><td></td><td></td><td></td><td><b>${r.avg_turnaround}</b></td><td><b>${r.avg_waiting}</b></td><td><b>${r.avg_response}</b></td></tr>`;
  }
  $("proc-table").innerHTML = html + "</tbody>";

  // Event log up to time t, the latest moment highlighted.
  const shown = r.events.filter((e) => e.time <= t);
  const lastTime = shown.length ? shown[shown.length - 1].time : -1;
  $("events").innerHTML = r.events.map((e) =>
    `<li class="${e.time > t ? "future-event" : e.time === lastTime ? "now" : ""}"><span class="t">t=${e.time}</span><span>${esc(e.text)}</span></li>`).join("");
  // Scroll only the log box (never the page) so the latest event stays in view.
  const now = [...$("events").querySelectorAll("li.now")].pop();
  if (now) $("events").scrollTop = Math.max(0, now.offsetTop - $("events").clientHeight + now.offsetHeight + 8);
}

/* ------------------------------------------------------------------ analysis [Member 3] */
function niceStep(maxValue) {
  const raw = Math.max(maxValue, 1) / 4;
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((m) => m >= raw);
}

function lineChart(el, xs, series, marker) {
  const W = 560, H = 260, L = 44, R = 125, T = 14, B = 34;
  const step = niceStep(Math.max(...series.flatMap((s) => s.values)));
  const maxY = Math.ceil(Math.max(...series.flatMap((s) => s.values), 0.0001) / step) * step;
  const x = (v) => L + ((v - xs[0]) / Math.max(1, xs[xs.length - 1] - xs[0])) * (W - L - R);
  const y = (v) => T + (1 - v / maxY) * (H - T - B);
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img">`;
  for (let v = 0; v <= maxY + 1e-9; v += step) {
    svg += `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text x="${L - 8}" y="${y(v) + 4}" text-anchor="end">${+v.toFixed(2)}</text>`;
  }
  const every = xs.length > 16 ? 5 : xs.length > 10 ? 2 : 1;
  xs.forEach((v, i) => { if (i % every === 0 || i === xs.length - 1) svg += `<text x="${x(v)}" y="${H - B + 18}" text-anchor="middle">${v}</text>`; });
  svg += `<text x="${(L + W - R) / 2}" y="${H - 2}" text-anchor="middle">time quantum</text>`;
  svg += `<line class="axis" x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}"/>`;
  if (marker !== undefined && marker >= xs[0] && marker <= xs[xs.length - 1]) {
    svg += `<line x1="${x(marker)}" x2="${x(marker)}" y1="${T}" y2="${y(0)}" stroke="#191919" stroke-dasharray="4 4"/><text x="${x(marker) + 4}" y="${T + 10}">q = ${marker}</text>`;
  }
  const ends = [];
  for (const s of series) {
    const pts = xs.map((v, i) => `${x(v)},${y(s.values[i])}`).join(" ");
    svg += `<polyline points="${pts}" fill="none" stroke="${s.colour}" stroke-width="2"/>`;
    xs.forEach((v, i) => { svg += `<circle cx="${x(v)}" cy="${y(s.values[i])}" r="4" fill="${s.colour}" stroke="#fff" stroke-width="2"><title>${s.name}, q = ${v}: ${s.values[i]}</title></circle>`; });
    ends.push({ name: s.name, colour: s.colour, y: y(s.values[s.values.length - 1]) });
  }
  ends.sort((a, b) => a.y - b.y).forEach((e, i, arr) => { if (i && e.y - arr[i - 1].y < 16) e.y = arr[i - 1].y + 16; });
  ends.forEach((e) => {
    svg += `<line x1="${W - R + 8}" x2="${W - R + 22}" y1="${e.y}" y2="${e.y}" stroke="${e.colour}" stroke-width="3"/>`;
    svg += `<text class="label" x="${W - R + 27}" y="${e.y + 4}">${e.name}</text>`;
  });
  el.innerHTML = svg + "</svg>";
}

function heatTable(el, rows, key, darkerWhenHigher, suffix) {
  const algos = [...new Set(rows.map((r) => r.algorithm))];
  const costs = [...new Set(rows.map((r) => r.cs_cost))];
  const vals = rows.map((r) => r[key]);
  const lo = Math.min(...vals), hi = Math.max(...vals);
  let html = "<thead><tr><th>Algorithm</th>" + costs.map((c) => `<th>cost ${c}</th>`).join("") + "</tr></thead><tbody>";
  for (const a of algos) {
    html += `<tr><td>${esc(a)}</td>`;
    for (const c of costs) {
      const v = rows.find((r) => r.algorithm === a && r.cs_cost === c)[key];
      let f = hi === lo ? 0 : (v - lo) / (hi - lo);
      if (!darkerWhenHigher) f = 1 - f;
      const i = Math.round(f * (BLUES.length - 1));
      html += `<td style="background:${BLUES[i]};color:${i >= 3 ? "#fff" : "#191919"}">${v}${suffix}</td>`;
    }
    html += "</tr>";
  }
  el.innerHTML = html + "</tbody>";
}

function renderAnalysis() {
  if (!state.data) return;
  const q = state.data.analysis.quantum;
  const xs = q.map((r) => r.quantum);
  const marker = Number(state.data.params.quantum);
  lineChart($("chart-q-times"), xs, [
    { name: "Avg waiting", colour: PALETTE[0], values: q.map((r) => r.avg_waiting) },
    { name: "Avg response", colour: PALETTE[1], values: q.map((r) => r.avg_response) },
  ], marker);
  lineChart($("chart-q-switches"), xs, [{ name: "Switches", colour: PALETTE[0], values: q.map((r) => r.context_switches) }], marker);
  heatTable($("cs-util"), state.data.analysis.cs_cost, "cpu_utilization", false, "%");
  heatTable($("cs-tat"), state.data.analysis.cs_cost, "avg_turnaround", true, "");
}

/* ------------------------------------------------------------------ code tab [Member 3] */
const KEYWORDS = /\b(def|return|if|elif|else|for|while|in|not|and|or|import|from|class|None|True|False|continue|break|raise|with|as|try|except|lambda|is|const|let|function)\b/;
function highlight(text) {
  let inDoc = false;
  return text.split("\n").map((line) => {
    const quotes = (line.match(/"""/g) || []).length;
    if (inDoc || line.trim().startsWith('"""')) {
      if (quotes % 2 === 1) inDoc = !inDoc;
      return `<span class="ln"><span class="cm">${esc(line)}</span></span>`;
    }
    const token = /("[^"]*"|'[^']*'|#.*$|\b[A-Za-z_]+\b)/g;
    let out = "", last = 0, m;
    while ((m = token.exec(line))) {
      out += esc(line.slice(last, m.index));
      const s = m[0];
      if (s.startsWith("#")) out += `<span class="cm">${esc(s)}</span>`;
      else if (s.startsWith('"') || s.startsWith("'")) out += `<span class="st">${esc(s)}</span>`;
      else if (KEYWORDS.test(s) && s.match(KEYWORDS)[0] === s) out += `<span class="kw">${s}</span>`;
      else out += esc(s);
      last = m.index + s.length;
    }
    return `<span class="ln">${out + esc(line.slice(last)) || " "}</span>`;
  }).join("");
}

async function loadSource() {
  const name = $("source-select").value;
  const res = await fetch("/api/source?name=" + encodeURIComponent(name));
  if (!res.ok) return showError("could not load " + name);
  const data = await res.json();
  $("source-path").textContent = data.path;
  $("source").innerHTML = highlight(data.text);
}
$("source-select").addEventListener("change", loadSource);
$("run-tests").addEventListener("click", async () => {
  const out = $("test-output");
  out.hidden = false;
  out.textContent = "Running the unit tests…";
  try {
    const res = await fetch("/api/tests", { method: "POST" });
    const data = await res.json();
    out.textContent = data.output.trim();
    out.classList.toggle("failed", !data.ok);
    out.scrollTop = out.scrollHeight;  // show the "Ran N tests ... OK" summary straight away
  } catch (e) {
    out.textContent = "Could not run the tests: " + e.message;
  }
});
$("code-size").addEventListener("change", () => { $("source").style.fontSize = $("code-size").value; });

run();
