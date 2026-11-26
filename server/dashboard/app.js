"use strict";
const $ = id => document.getElementById(id);
const MOODS = ["Happy", "Annoyed", "Angry", "Furious"];
const APPS = { instagram: "Instagram", tiktok: "TikTok" };
const NS = "http://www.w3.org/2000/svg";
let live = null, stats = null;

function el(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  Object.assign(e, props);
  e.append(...kids);
  return e;
}
function svg(tag, attrs = {}, text) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text !== undefined) e.textContent = text;
  return e;
}
const minutes = m => m < 1 && m > 0 ? "<1 min" : m < 60 ? `${Math.round(m)} min` : `${Math.floor(m / 60)} h ${Math.round(m % 60)} min`;
const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
function ago(s) {
  if (s < 90) return `${s} s ago`;
  if (s < 5400) return `${Math.round(s / 60)} min ago`;
  return s < 172800 ? `${Math.round(s / 3600)} h ago` : `${Math.round(s / 86400)} days ago`;
}
async function api(path, body) {
  const r = await fetch("/api" + path, body === undefined ? {} :
    { method: "POST", headers: { "Content-Type": "application/json", "X-Dora": "1" }, body: JSON.stringify(body) });
  const data = await r.json();
  if (!r.ok) throw new Error(data.error || r.status);
  return data;
}

/* ---- right now */
function segs(box, items, pick) {
  box.replaceChildren(...items.map(([v, t]) => {
    const b = el("button", { type: "button", textContent: t });
    b.dataset.v = v;
    b.onclick = () => pick(v).then(tick).catch(e => { $("doing").textContent = "Didn't work: " + e.message; });
    return b;
  }));
}
segs($("modeSeg"), [["auto", "Auto"], ...MOODS.map((m, i) => [i, m])], v => v === "auto" ? api("/auto", {}) : api("/set_mood", { mood: v }));
segs($("speedSeg"), [1, 5, 10, 20].map(v => [v, v === 1 ? "Normal" : v + "×"]), v => api("/speed", { speed: v }));
$("modeSeg").title = "A mood picked by hand holds for 30 minutes. Auto: the anger engine decides.";
$("speedSeg").title = "For trying it out. Back to normal after 30 minutes.";

const tone = ["m0", "m1", "m2", "m3"];
function showMeter(s) {
  const max = s.settings.furious + 2, box = $("meter"), at = [s.settings.annoyed, s.settings.angry, s.settings.furious];
  const level = at.filter(a => s.meter >= a).length;
  const fill = el("i", { className: tone[Math.max(level, 1)] });
  fill.style.width = Math.min(100, s.meter / max * 100) + "%";
  box.replaceChildren(fill, ...at.map(a => { const u = el("u"); u.style.left = a / max * 100 + "%"; return u; }));
  const next = at.find(a => a > s.meter);
  $("meterText").textContent = `Anger ${s.meter.toFixed(1)} min. ` + (next ? `${MOODS[at.indexOf(next) + 1]} at ${next}.` : "It doesn't get worse than this.");
  box.setAttribute("aria-label", $("meterText").textContent);
}

function showStrip(s) {
  const box = $("strip"), w = box.clientWidth || 600, h = 56, bins = 120, bw = w / bins;
  const now = s.trace.length ? s.trace[s.trace.length - 1][0] : Math.floor(Date.now() / 1000);
  const kb = new Float64Array(bins);
  for (const [t, ig, tt] of s.trace) {
    const i = bins - 1 - Math.floor((now - t) / 5);
    if (i >= 0) kb[i] += Math.max(0, ig + tt) / 5000;
  }
  const y = v => v < 0.3 ? 0 : Math.max(2, Math.min(1, Math.log10(v / 0.1) / 5) * h);
  const g = svg("svg", { viewBox: `0 0 ${w} ${h + 16}`, height: h + 16, "shape-rendering": "crispEdges", role: "img", "aria-label": "Instagram and TikTok traffic in the last ten minutes" });
  kb.forEach((v, i) => { if (y(v)) g.append(svg("rect", { x: Math.round(i * bw), y: h - Math.round(y(v)), width: Math.max(1, Math.floor(bw) - 1), height: Math.round(y(v)), fill: v >= 20 / 5 ? "var(--ink)" : "var(--muted)" })); });
  g.append(svg("line", { x1: 0, x2: w, y1: h + 1, y2: h + 1, stroke: "var(--ink)", "stroke-width": 2 }));
  for (const [m, x, a] of [[10, 0, "start"], [5, w / 2, "middle"], [0, w, "end"]])
    g.append(svg("text", { x, y: h + 15, "text-anchor": a, style: "font:11px var(--ui);fill:var(--muted)" }, m ? `${m} min ago` : "now"));
  box.replaceChildren(g);
}

function setStatus(id, ok, text) { $(id).textContent = text; $(id).className = ok ? "" : "bad"; }

function showLive(s) {
  if (!live || live.mood !== s.mood) document.title = `DORA: ${MOODS[s.mood].toLowerCase()}`;
  live = s;
  setFace(s.mood);
  $("mood").textContent = MOODS[s.mood];
  const d = $("doing");
  if (!s.auto) d.textContent = "Mood picked by hand";
  else if (s.app) d.replaceChildren("Scrolling ", el("b", { textContent: APPS[s.app] }), ` for ${clock(s.session_s)}`);
  else d.textContent = s.last_s === null ? "Not scrolling" : `Not scrolling. Last seen ${ago(s.last_s)}`;
  showMeter(s); showStrip(s);
  document.querySelectorAll("#modeSeg button").forEach(b => b.setAttribute("aria-pressed", s.auto ? b.dataset.v === "auto" : b.dataset.v === String(s.mood)));
  document.querySelectorAll("#speedSeg button").forEach(b => b.setAttribute("aria-pressed", b.dataset.v === String(s.speed)));
  setStatus("sDora", s.online, s.online ? "DORA: online" : "DORA: not connected");
  const phone = s.phone_s !== null && s.phone_s < 600;
  setStatus("sPhone", phone, phone ? "Phone: on the exit node" : "Phone: no traffic" + (s.phone_s === null ? "" : `, last ${ago(s.phone_s)}`));
  setStatus("sFeed", s.feed, s.feed ? "Counters: running" : "Counters: not running");
  LIMITS = s.limits;
  const same = a => Object.keys(LIMITS).every(k => a[k] === form.saved[k]);
  if (!form.ready || (!same(s.settings) && same(form.now))) buildForm(s.settings); // also when another device saved
}

/* ---- tooltip */
function tipOn(target, text) {
  const tip = $("tip");
  target.addEventListener("pointerenter", () => { tip.textContent = text; tip.hidden = false; place(); });
  target.addEventListener("pointerleave", () => { tip.hidden = true; });
  target.addEventListener("focus", () => { tip.textContent = text; tip.hidden = false; place(); });
  target.addEventListener("blur", () => { tip.hidden = true; });
  function place() {
    const r = target.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.max(8, Math.min(innerWidth - w - 12, r.left + r.width / 2 - w / 2)) + "px";
    tip.style.top = Math.max(48, r.top - h - 8) + "px";
  }
}

/* ---- column charts. series: [{name, fill, values}], stacked from the bottom */
function niceMax(v) {
  for (const s of [5, 10, 20, 30, 60, 90, 120, 180, 240, 300, 360, 480, 600, 720]) if (v <= s) return s;
  return Math.ceil(v / 120) * 120;
}
function columns(box, { series, labels, tips, every, now, height }) {
  const w = box.clientWidth, L = 34, B = 22, T = 8, h = height, n = labels.length;
  const max = niceMax(Math.max(1, ...labels.map((_, i) => series.reduce((a, s) => a + s.values[i], 0))));
  const band = (w - L) / n, bw = Math.max(3, Math.min(24, Math.floor(band * 0.66))), Y = v => T + (h - T - B) * (1 - v / max);
  const g = svg("svg", { viewBox: `0 0 ${w} ${h}`, height: h, "shape-rendering": "crispEdges" });
  const defs = svg("defs"), p = svg("pattern", { id: box.id + "-d50", width: 4, height: 4, patternUnits: "userSpaceOnUse" });
  p.append(svg("rect", { width: 2, height: 2, fill: "var(--ink)" }), svg("rect", { x: 2, y: 2, width: 2, height: 2, fill: "var(--ink)" }));
  defs.append(p); g.append(defs);
  for (const t of [0.5, 1]) {
    const y = Math.round(Y(max * t)) + 0.5;
    g.append(svg("line", { class: "grid", x1: L, x2: w, y1: y, y2: y }), svg("text", { x: L - 6, y: y + 4, "text-anchor": "end" }, max * t));
  }
  g.append(svg("text", { x: L - 6, y: Y(0) + 4, "text-anchor": "end" }, 0));
  labels.forEach((lab, i) => {
    const x = Math.round(L + band * i + (band - bw) / 2);
    let base = 0;
    for (const s of series) {
      const v = s.values[i];
      if (v <= 0) continue;
      const y0 = Math.round(Y(base)) - (base ? 2 : 0), y1 = Math.round(Y(base + v));
      const hh = Math.max(2, y0 - y1);
      g.append(svg("rect", { x, y: y0 - hh, width: bw, height: hh, fill: s.dither ? `url(#${box.id}-d50)` : "var(--ink)" }));
      base += v;
    }
    if ((now < 0 ? i : now - i) % every === 0) g.append(svg("text", { x: L + band * (i + 0.5), y: h - 5, "text-anchor": "middle", class: i === now ? "now" : "" }, lab));
    const hit = svg("rect", { class: "hit", x: L + band * i, y: T, width: band, height: h - T - B, tabindex: 0, role: "img", "aria-label": tips[i].replace(/\n/g, ", ") });
    tipOn(hit, tips[i]);
    g.append(hit);
  });
  if (now >= 0) g.append(svg("rect", { x: Math.round(L + band * now + (band - bw) / 2), y: h - 3, width: bw, height: 2, fill: "var(--red)" }));
  g.append(svg("line", { class: "base", x1: L, x2: w, y1: Y(0) + 1, y2: Y(0) + 1 }));
  box.replaceChildren(g);
}
function table(head, rows) {
  const t = el("table"), tr = el("tr");
  head.forEach((h, i) => tr.append(el("th", { textContent: h, className: i ? "n" : "" })));
  t.append(el("thead", {}, tr), el("tbody", {}, ...rows.map(r => el("tr", {}, ...r.map((c, i) => el("td", { textContent: c, className: i ? "n" : "" }))))));
  return el("div", { className: "scroll" }, t);
}
const asTable = { days: false, hours: false };
document.querySelectorAll("[data-table]").forEach(b => b.onclick = () => {
  asTable[b.dataset.table] = !asTable[b.dataset.table];
  b.setAttribute("aria-pressed", asTable[b.dataset.table]);
  if (stats) showStats(stats);
});

/* ---- stats */
const dayName = (iso, opt) => new Date(iso + "T12:00").toLocaleDateString("en-GB", opt);
function showStats(s) {
  stats = s;
  const total = d => d.instagram + d.tiktok, today = s.days[s.days.length - 1];
  $("tMin").textContent = Math.round(total(today));
  $("tIg").textContent = minutes(today.instagram);
  $("tTt").textContent = minutes(today.tiktok);
  $("tOpens").textContent = today.opens === 1 ? "once" : `${today.opens} times`;
  $("tLong").textContent = minutes(today.longest);
  $("tFur").textContent = today.furious === 1 ? "once" : `${today.furious} times`;
  const sum = a => a.reduce((x, d) => x + total(d), 0), week = sum(s.days.slice(-7)), prev = sum(s.days.slice(0, 7));
  $("tWeek").textContent = minutes(week) + (prev > 0 && s.days_seen >= 14 ? ` (${week >= prev ? "+" : "−"}${Math.abs(Math.round((week / prev - 1) * 100))}%)` : "");

  const none = !s.days.some(total), days = $("days"), hours = $("hours");
  const empty = () => el("div", { className: "empty", textContent: "Nothing yet. DORA is waiting." });
  if (none) { days.replaceChildren(empty()); hours.replaceChildren(empty()); }
  else {
    if (asTable.days) days.replaceChildren(table(["Day", "Instagram", "TikTok", "Opens", "Furious"],
      [...s.days].reverse().map(d => [dayName(d.date, { weekday: "short", day: "numeric", month: "short" }), minutes(d.instagram), minutes(d.tiktok), d.opens, d.furious])));
    else columns(days, {
      height: 230, now: s.days.length - 1, every: days.clientWidth < 480 ? 2 : 1,
      series: [{ values: s.days.map(d => d.instagram) }, { values: s.days.map(d => d.tiktok), dither: true }],
      labels: s.days.map(d => dayName(d.date, { weekday: "short" }).slice(0, 2) + " " + dayName(d.date, { day: "numeric" })),
      tips: s.days.map(d => `${dayName(d.date, { weekday: "long", day: "numeric", month: "short" })}\nInstagram ${minutes(d.instagram)}\nTikTok ${minutes(d.tiktok)}\nOpened ${d.opens}×, furious ${d.furious}×`) });
    $("hoursSub").textContent = `Min per hour, ${s.days_seen}-day average`;
    const hh = i => String(i).padStart(2, "0");
    if (asTable.hours) hours.replaceChildren(table(["Hour", "Minutes"], s.hours.map((v, i) => [`${hh(i)}:00`, v.toFixed(1)])));
    else columns(hours, { height: 230, now: -1, every: 6, series: [{ values: s.hours }], labels: s.hours.map((_, i) => hh(i)),
      tips: s.hours.map((v, i) => `${hh(i)}:00 to ${hh((i + 1) % 24)}:00\n${v.toFixed(1)} min`) });
  }

  const tb = document.querySelector("#sessions tbody");
  tb.replaceChildren(...s.sessions.map(x => {
    const d = new Date(x.start * 1000), same = d.toDateString() === new Date().toDateString();
    const when = (same ? "Today" : d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric" })) + " " + d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
    const app = x.instagram && x.tiktok ? "Both" : x.tiktok ? "TikTok" : "Instagram";
    return el("tr", {}, el("td", { textContent: when }), el("td", { textContent: app }),
      el("td", { className: "n", textContent: clock(x.instagram + x.tiktok) }), el("td", { className: "n", textContent: x.opens }),
      el("td", {}, el("span", { className: "badge" }, el("i", { className: tone[x.peak] }), MOODS[x.peak] + (x.speed > 1 ? ` (${x.speed}×)` : ""))));
  }));
  if (!s.sessions.length) tb.append(el("tr", {}, el("td", { colSpan: 5, className: "muted", textContent: "No sessions yet." })));
  $("sessCount").textContent = `${s.sessions.length} session${s.sessions.length === 1 ? "" : "s"} in 14 days` + (s.sessions.length === 40 ? " (newest 40)" : "");
}

/* ---- settings */
const FIELDS = [
  ["How fast she gets mad", [
    ["annoyed", "Annoyed after"], ["angry", "Angry after"], ["furious", "Furious after"], ["cool", "Calms down by"]]],
  ["Opening the app again and again", [
    ["free_opens", "Opens per day she forgives"], ["open_cost", "Anger for the 1st one after that, twice for the 2nd… (3 min at most)"]]],
  ["How often she says something", [
    ["nag1", "While annoyed, every"], ["nag2", "While angry, every"], ["nag3", "While furious, every"]]],
  ["Noticing that you stopped", [["hold", "After this much silence"]]],
];
// the number fields allow more; the sliders stay useful near the usual values
const SLIDER_MAX = { annoyed: 10, angry: 20, furious: 30, free_opens: 20, nag1: 240, nag2: 240, nag3: 240 };
let LIMITS = {}; // key: [default, min, max, step, unit], from the server
const form = { ready: false, saved: {}, now: {} };

function buildForm(saved) {
  form.ready = true; form.saved = { ...saved }; form.now = { ...saved };
  $("fields").replaceChildren(...FIELDS.map(([title, keys]) => {
    const fs = el("fieldset", {}, el("legend", { textContent: title }));
    for (const [k, label] of keys) {
      const [, min, max, step, unit] = LIMITS[k];
      const num = el("input", { type: "number", id: "f-" + k, min, max, step }), range = el("input", { type: "range", min, max: SLIDER_MAX[k] || max, step, tabIndex: -1 });
      range.setAttribute("aria-hidden", "true");
      const row = el("div", { className: "field" }, el("label", { htmlFor: "f-" + k, textContent: label }), range,
        el("span", { className: "unit" }, num, el("span", { textContent: unit === "min/min" ? "per min" : unit })));
      row.dataset.k = k;
      num.oninput = () => change(k, num.value === "" ? NaN : +num.value);
      range.oninput = () => change(k, +range.value);
      fs.append(row);
    }
    return fs;
  }));
  fillForm();
}
function change(k, v) { form.now[k] = v; fillForm(k); }
function problem() {
  for (const k in LIMITS) {
    const [, min, max] = LIMITS[k], v = form.now[k];
    if (!(v >= min && v <= max)) return `"${FIELDS.flatMap(f => f[1]).find(f => f[0] === k)[1]}" must be ${min} to ${max}.`;
  }
  if (!(form.now.annoyed < form.now.angry && form.now.angry < form.now.furious)) return "Annoyed must come before angry, and angry before furious.";
  return "";
}
function fillForm(typing) {
  document.querySelectorAll(".field").forEach(row => {
    const k = row.dataset.k, num = row.querySelector("[type=number]"), range = row.querySelector("[type=range]"), v = form.now[k];
    if (!(typing === k && document.activeElement === num)) num.value = Number.isNaN(v) ? "" : v;
    if (!Number.isNaN(v)) range.value = v;
    row.classList.toggle("changed", v !== form.saved[k]);
  });
  const bad = problem(), dirty = Object.keys(LIMITS).some(k => form.now[k] !== form.saved[k]);
  $("save").disabled = !dirty || !!bad;
  message(bad, true);
  const s = form.now, box = $("preview");
  if (!bad) {
    const end = s.furious * 1.25, parts = [["Happy", s.annoyed], ["Annoyed", s.angry - s.annoyed], ["Angry", s.furious - s.angry], ["Furious", end - s.furious]];
    box.replaceChildren(...parts.map(([name, len], i) => { const d = el("div", { className: tone[i], title: name }); d.style.flex = `${len} 0 0`; if (box.clientWidth * len / end > 78) d.append(el("span", { textContent: name })); return d; }));
    box.setAttribute("aria-label", `Annoyed after ${s.annoyed}, angry after ${s.angry}, furious after ${s.furious} minutes`);
  }
}
function message(t, bad) { $("msg").textContent = t; $("msg").className = "form-msg" + (bad ? " bad" : ""); }
$("form").onsubmit = async e => {
  e.preventDefault();
  if ($("save").disabled) return;
  try {
    form.saved = await api("/settings", form.now); form.now = { ...form.saved };
    fillForm(); message("Saved. DORA uses it right away.");
  } catch (err) { message("Not saved: " + err.message, true); }
};
$("defaults").onclick = () => { for (const k in LIMITS) form.now[k] = LIMITS[k][0]; fillForm(); if (!$("save").disabled) message("These are the defaults. Save to use them."); };

/* ---- loops */
async function tick() {
  try { showLive(await api("/live")); }
  catch { $("doing").textContent = "The server doesn't answer"; setStatus("sFeed", false, "Server: not reachable"); }
}
async function tickStats() { try { showStats(await api("/stats")); } catch {} }
setInterval(() => { if (!document.hidden) tick(); }, 1000);
setInterval(() => { if (!document.hidden) tickStats(); }, 20000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) { tick(); tickStats(); } });
addEventListener("resize", () => { if (stats) showStats(stats); if (live) showStrip(live); });
tick(); tickStats();
