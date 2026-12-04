/* India day-trader dashboard: renders /api/state. Read-only: no forms, no buttons that change anything.
   All text goes in with textContent, never parsed as markup, so data from files cannot inject markup. */
"use strict";

var STATE = null, TAB = "today", TIMER = null, LAST_OK = null, PROFILE_DRAFT = null;

/* ------------------------------------------------------------ small DOM helpers */
function h(tag, attrs, kids) {
  var el = document.createElement(tag);
  setAttrs(el, attrs);
  add(el, kids);
  return el;
}
function s(tag, attrs, kids) {
  var el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  setAttrs(el, attrs);
  add(el, kids);
  return el;
}
function setAttrs(el, attrs) {
  if (!attrs) return;
  Object.keys(attrs).forEach(function (k) {
    var v = attrs[k];
    if (v === null || v === undefined || v === false) return;
    if (k === "text") el.textContent = String(v);
    else if (k === "cls") el.setAttribute("class", v);
    else if (k.slice(0, 2) === "on") el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, String(v));
  });
}
function add(el, kids) {
  if (kids === null || kids === undefined) return;
  if (!Array.isArray(kids)) kids = [kids];
  kids.forEach(function (k) {
    if (k === null || k === undefined || k === false) return;
    el.appendChild(typeof k === "object" ? k : document.createTextNode(String(k)));
  });
}
function clear(el) { while (el.firstChild) el.removeChild(el.firstChild); return el; }

/* ------------------------------------------------------------ formatting */
function num(v, d) {
  if (v === null || v === undefined || v === "" || isNaN(Number(v))) return "-";
  return Number(v).toLocaleString("en-IN", { minimumFractionDigits: d || 0, maximumFractionDigits: d === undefined ? 2 : d });
}
function inr(v) { return !hasVal(v) || isNaN(Number(v)) ? "-" : "₹" + num(v, 2); }
function pct(v) { return (v === null || v === undefined || isNaN(Number(v))) ? "-" : num(Number(v) * 100, 1) + "%"; }
function r3(v) { return !hasVal(v) || isNaN(Number(v)) ? "-" : (Number(v) >= 0 ? "+" : "") + Number(v).toFixed(3) + " R"; }
function age(info) {
  if (!info || !info.exists) return "missing";
  var a = info.age_s, t = a < 90 ? a + " s" : a < 5400 ? Math.round(a / 60) + " min" : a < 172800 ? Math.round(a / 3600) + " h" : Math.round(a / 86400) + " d";
  return t + " ago";
}
function pill(status, text) { return h("span", { cls: "pill st-" + status, text: text || status }); }
function statusWord(st) { return { ok: "OK", warn: "Check", bad: "Problem", info: "Info" }[st] || st; }
function hasVal(v) { return v !== null && v !== undefined && v !== ""; }
function firstVal() { for (var i = 0; i < arguments.length; i++) if (hasVal(arguments[i])) return arguments[i]; return null; }
function symbolOf(x) { return String((x && (x.symbol || x.ticker || x.tradingsymbol)) || "").toUpperCase(); }
function latestBy(items, symbol, replay) {
  return (items || []).filter(function (x) { return String(x.symbol || "").toUpperCase() === symbol && !!x.replay === !!replay; })
    .slice().sort(function (a, b) { return String(b.date || "") .localeCompare(String(a.date || "")) || String(b.time || "").localeCompare(String(a.time || "")); })[0] || null;
}
function orderRows(value) { return Array.isArray(value) ? value : (value && Array.isArray(value.orders) ? value.orders : []); }
function openPositions(st) {
  var out = [];
  Object.keys(st.holdings || {}).forEach(function (lane) {
    st.holdings[lane].positions.forEach(function (p) { out.push({ lane: lane, position: p }); });
  });
  return out;
}
function journalTaken(row) { return /^(1|yes|true|y)$/i.test(String(row.taken || "").trim()); }
function signalCode(entry) { return String(entry.status || "").trim().toUpperCase().replace(/[_-]+/g, " "); }
function signalBadge(entry) {
  if (entry.late) return pill("bad", "Late signal");
  var code = signalCode(entry);
  if (code === "TRIGGERED") return pill("warn", "Signal triggered");
  if (code === "WAITING") return pill("info", "Waiting for signal");
  if (code === "EXPIRED") return pill("muted", "Signal window ended");
  if (code === "NO DATA") return pill("warn", "Data unavailable");
  return pill("muted", code || "Result unavailable");
}
function recordedSignal(entry) {
  if (!entry) return "No entry check recorded";
  var st = signalCode(entry);
  if (entry.late) return "Original signal time: " + (entry.signal_time || entry.time || "unknown");
  if (st === "TRIGGERED") return "The entry rule matched a completed candle.";
  if (st === "WAITING") return "The entry rule has yet to trigger.";
  if (st === "EXPIRED") return "The window closed without a trigger.";
  if (st === "NO DATA") return "The watcher could not evaluate the rule.";
  return "See the saved entry check for the reason.";
}
function tradeBoard(st) {
  var symbols = {};
  function addSymbol(v) { if (v) symbols[String(v).toUpperCase()] = true; }
  ((st.watchlist || {}).hits || []).forEach(function (x) { addSymbol(symbolOf(x)); });
  (st.entries || []).filter(function (x) { return !x.replay; }).forEach(function (x) { addSymbol(symbolOf(x)); });
  (st.plans || []).filter(function (x) { return !x.replay; }).forEach(function (x) { addSymbol(symbolOf(x)); });
  (st.timemachine || []).filter(function (x) { return !x.replay; }).forEach(function (x) { addSymbol(symbolOf(x)); });
  orderRows(st.orders).forEach(function (x) { addSymbol(symbolOf(x)); });
  ((st.broker_log || {}).orders || []).forEach(function (x) { addSymbol(symbolOf(x)); });
  openPositions(st).forEach(function (x) { addSymbol(symbolOf(x.position)); });
  (st.journal.rows || []).forEach(function (x) { addSymbol(symbolOf(x)); });
  return Object.keys(symbols).sort().map(function (symbol) {
    var hit = ((st.watchlist || {}).hits || []).filter(function (x) { return symbolOf(x) === symbol; })[0] || null;
    var entry = latestBy(st.entries, symbol, false), plan = latestBy(st.plans, symbol, false), tm = latestBy(st.timemachine, symbol, false);
    var orders = orderRows(st.orders).filter(function (x) { return symbolOf(x) === symbol; });
    var broker = ((st.broker_log || {}).orders || []).filter(function (x) { return symbolOf(x) === symbol; });
    var positions = openPositions(st).filter(function (x) { return symbolOf(x.position) === symbol; });
    var journal = (st.journal.rows || []).filter(function (x) { return symbolOf(x) === symbol; });
    var riskData = st.risk || {}, riskRows = Array.isArray(riskData) ? riskData : (riskData.results || riskData.verdicts || riskData.checks || []);
    var risk = riskRows.filter(function (x) { return symbolOf(x) === symbol; });
    return { symbol: symbol, hit: hit, entry: entry, plan: plan, tm: tm, orders: orders, broker: broker, positions: positions, journal: journal, risk: risk };
  });
}
function lifecycleCard(item) {
  var stages = [];
  stages.push(h("div", { cls: "stage" }, [pill(item.hit ? "info" : "muted", item.hit ? "Candidate" : "Not on current watchlist"),
    h("div", { text: item.hit ? ((item.hit.setups || []).join(", ") || "Scanner hit") : "No current scanner hit" }),
    item.hit ? h("div", { cls: "small muted", text: "Scan " + firstVal((STATE.watchlist || {}).as_of, "time unavailable") + " · " + inr(item.hit.price) + (item.hit.band ? " · band " + item.hit.band : "") }) : null]));
  stages.push(h("div", { cls: "stage" }, [item.entry ? signalBadge(item.entry) : pill("muted", "No entry check"),
    h("div", { text: recordedSignal(item.entry) }),
    item.entry ? h("div", { cls: "small muted", text: [item.entry.date, item.entry.setup, item.entry.reason].filter(Boolean).join(" · ") || item.entry.file }) : null]));
  var gateText = item.tm ? (item.tm.gate && item.tm.gate.pass ? "Historical gate passed" : "Historical gate not passed") : "No Time Machine gate saved";
  stages.push(h("div", { cls: "stage" }, [pill(item.tm ? (item.tm.gate && item.tm.gate.pass ? "ok" : "bad") : "muted", item.tm ? "Replay gate" : "Replay gate"),
    h("div", { text: gateText }), item.tm ? h("div", { cls: "small muted", text: "Net replay " + r3(item.tm.avg_R_net) + " · " + num(item.tm.history && item.tm.history.triggered, 0) + " past triggers" }) : null]));
  stages.push(h("div", { cls: "stage" }, [pill("info", item.plan ? "Saved plan" : "Plan"),
    item.plan ? h("div", { cls: "levels" }, [h("span", null, [h("b", { text: "Entry " }), inr(item.plan.entry)]), h("span", null, [h("b", { text: "Stop " }), inr(item.plan.stop)]),
      h("span", null, [h("b", { text: "Target " }), inr(item.plan.target)]), h("span", null, [h("b", { text: "Risk/share " }), inr(item.plan.risk_per_share)]),
      h("span", null, [h("b", { text: "Target R " }), hasVal(item.plan.target_r) ? num(item.plan.target_r, 2) + " R" : "-"]), h("span", null, [h("b", { text: "Flat by " }), item.plan.flat_by || "-"])]) : h("div", { text: "No entry, stop or target levels saved" }),
    item.plan ? h("div", { cls: "small muted", text: "Source: " + item.plan.file + " · " + age(item.plan.age) }) : null]));
  var riskResult = item.risk.length ? item.risk[item.risk.length - 1] : null;
  var riskPassed = riskResult && String(riskResult.verdict || "").toUpperCase() === "PASS";
  var riskBlocked = riskResult && String(riskResult.verdict || "").toUpperCase() === "BLOCK";
  stages.push(h("div", { cls: "stage" }, [pill(riskPassed ? "ok" : riskBlocked ? "bad" : "info", "Risk check"),
    h("div", { text: riskResult ? (riskResult.verdict || "Verdict recorded") : "No matching risk verdict" }),
    riskResult ? h("div", { cls: "small muted", text: (riskResult.reasons || []).join(" · ") || "Check details in Orders and risk." }) : h("div", { cls: "small muted", text: "No verdict found for this symbol; no approval is implied." })]));
  var activity = item.orders.concat(item.broker);
  var held = item.positions.length > 0;
  var taken = item.journal.some(journalTaken);
  var filled = item.broker.filter(function (o) { return /^filled$/i.test(String(o.status || "")); });
  var tradeLabel = held ? "Holding recorded" : filled.length ? "Past fill recorded" : taken ? "Journal says taken" : activity.length ? "Order activity only" : "No trade record found";
  var tradeTone = held || taken || filled.length ? "ok" : activity.length ? "warn" : "muted";
  var detail = [];
  if (held) detail.push(item.positions.map(function (x) {
    var p = x.position;
    return holdingLane(x.lane) + " · " + num(p.shares) + " shares" + (hasVal(p.value_inr) ? " · " + inr(p.value_inr) + " at saved quote" : "");
  }).join(" · "));
  activity.slice(-3).forEach(function (o) { detail.push([o.at, o.side ? String(o.side).toUpperCase() : "", o.qty ? "qty " + o.qty : "", o.price ? "at " + inr(o.price) : "", o.status, o.paper_fill ? "simulated fill" : ""].filter(Boolean).join(" · ")); });
  if (taken) detail.push("Journal records a taken trade");
  if (!detail.length) detail.push("No matching order, position or taken journal row is recorded.");
  stages.push(h("div", { cls: "stage" }, [pill("info", "Execution"), h("div", { cls: "small muted", text: detail.join(" | ") })]));
  return h("article", { cls: "card lifecycle" }, [h("div", { cls: "lifecycle-head" }, [h("div", null, [h("strong", { cls: "symbol", text: item.symbol }), h("div", { cls: "small muted", text: "Recorded information · read-only" })]),
    pill(tradeTone, tradeLabel)]),
    h("div", { cls: "stages" }, stages)]);
}

/* ------------------------------------------------------------ building blocks */
function tile(label, value, sub) {
  return h("div", { cls: "card tile" }, [h("div", { cls: "label", text: label }), h("div", { cls: "value", text: value }),
    sub ? h("div", { cls: "sub", text: sub }) : null]);
}
function empty(text) { return h("div", { cls: "empty", text: text }); }
function table(cols, rows, opts) {
  opts = opts || {};
  if (!rows || !rows.length) return empty(opts.empty || "Nothing yet.");
  var thead = h("tr", null, cols.map(function (c) { return h("th", { cls: c.num ? "num" : null, scope: "col", text: c.label }); }));
  var body = rows.map(function (r) {
    return h("tr", null, cols.map(function (c) {
      var v = c.get ? c.get(r) : r[c.key];
      return h("td", { cls: c.num ? "num" : null }, v === null || v === undefined || v === "" ? "-" : v);
    }));
  });
  return h("div", { cls: "tablewrap" }, h("table", null, [h("thead", null, thead), h("tbody", null, body)]));
}
/* a table for any list of objects: scalar keys only */
function autoTable(rows, emptyText) {
  if (!rows || !rows.length) return empty(emptyText || "Nothing yet.");
  var keys = [];
  rows.slice(0, 20).forEach(function (r) {
    Object.keys(r).forEach(function (k) {
      var v = r[k];
      if (keys.indexOf(k) < 0 && (v === null || typeof v !== "object")) keys.push(k);
    });
  });
  return table(keys.slice(0, 12).map(function (k) {
    return { label: k, key: k, num: typeof rows[0][k] === "number" };
  }), rows);
}
function legend(items) {
  return h("div", { cls: "legend" }, items.map(function (it) {
    return h("span", null, [h("span", { cls: "sw " + it[0] }), it[1]]);
  }));
}

/* ------------------------------------------------------------ tooltip */
var tipEl = null;
function showTip(ev, text) {
  tipEl = tipEl || document.getElementById("tip");
  tipEl.textContent = text;
  tipEl.hidden = false;
  var x = ev.clientX + 14, y = ev.clientY + 14;
  if (x + 330 > window.innerWidth) x = ev.clientX - 340;
  tipEl.style.left = x + "px";
  tipEl.style.top = y + "px";
}
function hideTip() { if (tipEl) tipEl.hidden = true; }

/* ------------------------------------------------------------ charts (SVG, one y axis each) */
function scale(d0, d1, r0, r1) {
  var k = (d1 - d0) === 0 ? 0 : (r1 - r0) / (d1 - d0);
  return function (v) { return r0 + (v - d0) * k; };
}
function niceTicks(lo, hi, n) {
  var span = hi - lo || 1, step = Math.pow(10, Math.floor(Math.log10(span / n))), err = span / n / step;
  step *= err >= 7.5 ? 10 : err >= 3.5 ? 5 : err >= 1.5 ? 2 : 1;
  var out = [];
  for (var v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(Number(v.toFixed(6)));
  return out;
}

/* Time Machine fan: percentile bands of the replayed price path, with entry, stop and target lines */
function fanChart(tm) {
  var b = tm.bands || [];
  if (!b.length) return empty("No replay paths in this file.");
  var W = 560, H = 230, L = 58, R = 96, T = 10, B = 24;
  var vals = [];
  b.forEach(function (q) { vals.push(q[0], q[4]); });
  [tm.entry, tm.stop, tm.target].forEach(function (v) { if (typeof v === "number") vals.push(v); });
  var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals), pad = (hi - lo) * 0.06 || 1;
  lo -= pad; hi += pad;
  var x = scale(0, b.length - 1, L, W - R), y = scale(lo, hi, H - B, T);
  var svg = s("svg", { cls: "chart", viewBox: "0 0 " + W + " " + H, role: "img",
    "aria-label": "Replayed price paths for " + tm.symbol + ": 5 to 95 and 25 to 75 percentile bands, median line, entry, stop and target." });
  var g = s("g", { cls: "grid" });
  niceTicks(lo, hi, 5).forEach(function (t) {
    g.appendChild(s("line", { x1: L, x2: W - R, y1: y(t), y2: y(t) }));
    svg.appendChild(s("text", { x: L - 6, y: y(t) + 4, "text-anchor": "end", text: num(t, 1) }));
  });
  svg.insertBefore(g, svg.firstChild);
  function area(i0, i1, cls) {
    var top = b.map(function (q, i) { return x(i) + "," + y(q[i1]); });
    var bot = b.map(function (q, i) { return x(i) + "," + y(q[i0]); }).reverse();
    svg.appendChild(s("polygon", { cls: cls, points: top.concat(bot).join(" ") }));
  }
  area(0, 4, "band-outer");
  area(1, 3, "band-inner");
  svg.appendChild(s("polyline", { cls: "line1", points: b.map(function (q, i) { return x(i) + "," + y(q[2]); }).join(" ") }));
  [["target", tm.target, "ref-target"], ["entry", tm.entry, "ref-entry"], ["stop", tm.stop, "ref-stop"]].forEach(function (r) {
    if (typeof r[1] !== "number") return;
    svg.appendChild(s("line", { cls: r[2], x1: L, x2: W - R, y1: y(r[1]), y2: y(r[1]) }));
    svg.appendChild(s("text", { cls: "lbl", x: W - R + 6, y: y(r[1]) + 4, text: r[0] + " " + num(r[1], 1) }));
  });
  svg.appendChild(s("text", { x: L, y: H - 6, text: "entry" }));
  svg.appendChild(s("text", { x: W - R, y: H - 6, "text-anchor": "end", text: "flat-by " + (tm.flat_by || "") }));
  /* crosshair + tooltip */
  var cross = s("line", { cls: "cross", y1: T, y2: H - B, visibility: "hidden" });
  svg.appendChild(cross);
  var hit = s("rect", { cls: "hit", x: L, y: T, width: W - R - L, height: H - B - T });
  hit.addEventListener("mousemove", function (ev) {
    var box = svg.getBoundingClientRect(), px = (ev.clientX - box.left) * W / box.width;
    var i = Math.max(0, Math.min(b.length - 1, Math.round((px - L) / ((W - R - L) / Math.max(1, b.length - 1)))));
    cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible");
    var q = b[i];
    showTip(ev, "Step " + (i + 1) + " of " + b.length + "\nmedian " + num(q[2], 2) + "\n25-75%: " + num(q[1], 2) + " to " + num(q[3], 2) +
      "\n5-95%: " + num(q[0], 2) + " to " + num(q[4], 2));
  });
  hit.addEventListener("mouseleave", function () { cross.setAttribute("visibility", "hidden"); hideTip(); });
  svg.appendChild(hit);
  return h("div", null, [svg, legend([["band", "5-95% and 25-75% of replays"], ["s1", "median path"], ["s3", "target"], ["n", "entry"], ["s2", "stop"]])]);
}

/* Outcome split: one stacked bar, target / neither / stop, 2px gaps, labels in text ink */
function outcomeBar(tm) {
  var parts = [["Target first", tm.p_target, "seg-target"], ["Neither (closed at flat-by)", tm.p_neither, "seg-neither"], ["Stop first", tm.p_stop, "seg-stop"]]
    .filter(function (p) { return typeof p[1] === "number" && p[1] > 0; });
  if (!parts.length) return null;
  var W = 560, H = 34, x0 = 0, gap = 2, total = parts.reduce(function (a, p) { return a + p[1]; }, 0);
  var usable = W - gap * (parts.length - 1);
  var svg = s("svg", { cls: "chart", viewBox: "0 0 " + W + " " + H, role: "img",
    "aria-label": parts.map(function (p) { return p[0] + " " + pct(p[1]); }).join(", ") });
  parts.forEach(function (p, i) {
    var w = usable * p[1] / total;
    var rect = s("rect", { cls: p[2], x: x0, y: 4, width: Math.max(1, w), height: 14, rx: (i === 0 || i === parts.length - 1) ? 4 : 0 });
    rect.addEventListener("mousemove", function (ev) { showTip(ev, p[0] + ": " + pct(p[1]) + " of " + num(tm.replays, 0) + " replays"); });
    rect.addEventListener("mouseleave", hideTip);
    svg.appendChild(rect);
    if (w > 60) svg.appendChild(s("text", { cls: "lbl", x: x0 + 2, y: 31, text: p[0].split(" (")[0] + " " + pct(p[1]) }));
    x0 += w + gap;
  });
  return svg;
}

/* Equity curve: cumulative net rupees after charges, one line, crosshair */
function equityChart(curve) {
  if (!curve || curve.length < 2) return empty("The equity curve appears after two taken trades in trader-in/journal.csv.");
  var W = 760, H = 240, L = 70, R = 16, T = 10, B = 26;
  var ys = curve.map(function (p) { return p.cum; }).concat([0]);
  var lo = Math.min.apply(null, ys), hi = Math.max.apply(null, ys), pad = (hi - lo) * 0.08 || 1;
  lo -= pad; hi += pad;
  var x = scale(0, curve.length - 1, L, W - R), y = scale(lo, hi, H - B, T);
  var svg = s("svg", { cls: "chart", viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Cumulative net profit after charges, " + curve.length + " trades." });
  var g = s("g", { cls: "grid" });
  niceTicks(lo, hi, 5).forEach(function (t) {
    g.appendChild(s("line", { x1: L, x2: W - R, y1: y(t), y2: y(t) }));
    svg.appendChild(s("text", { x: L - 6, y: y(t) + 4, "text-anchor": "end", text: inr(t).replace(".00", "") }));
  });
  svg.appendChild(g);
  svg.appendChild(s("line", { cls: "ref-entry", x1: L, x2: W - R, y1: y(0), y2: y(0) }));
  svg.appendChild(s("polyline", { cls: "line1", points: curve.map(function (p, i) { return x(i) + "," + y(p.cum); }).join(" ") }));
  svg.appendChild(s("text", { x: L, y: H - 6, text: curve[0].date || "" }));
  svg.appendChild(s("text", { x: W - R, y: H - 6, "text-anchor": "end", text: curve[curve.length - 1].date || "" }));
  var last = curve[curve.length - 1];
  svg.appendChild(s("circle", { cls: "dot", cx: x(curve.length - 1), cy: y(last.cum), r: 4 }));
  var cross = s("line", { cls: "cross", y1: T, y2: H - B, visibility: "hidden" });
  var dot = s("circle", { cls: "dot", r: 4, visibility: "hidden" });
  svg.appendChild(cross); svg.appendChild(dot);
  var hit = s("rect", { cls: "hit", x: L, y: T, width: W - R - L, height: H - B - T });
  hit.addEventListener("mousemove", function (ev) {
    var box = svg.getBoundingClientRect(), px = (ev.clientX - box.left) * W / box.width;
    var i = Math.max(0, Math.min(curve.length - 1, Math.round((px - L) / ((W - R - L) / Math.max(1, curve.length - 1)))));
    var p = curve[i];
    cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible");
    dot.setAttribute("cx", x(i)); dot.setAttribute("cy", y(p.cum)); dot.setAttribute("visibility", "visible");
    showTip(ev, "Trade " + (i + 1) + ": " + (p.date || "") + " " + (p.symbol || "") + "\nthis trade " + inr(p.net) + "\ntotal " + inr(p.cum));
  });
  hit.addEventListener("mouseleave", function () { cross.setAttribute("visibility", "hidden"); dot.setAttribute("visibility", "hidden"); hideTip(); });
  svg.appendChild(hit);
  return svg;
}

/* ------------------------------------------------------------ tabs */
function holdingLane(lane) {
  return { current: "Local portfolio", paper: "Paper portfolio", live: "Live portfolio" }[lane] || lane;
}

function quoteDetails(quote) {
  if (!quote) return pill("muted", "No saved quote");
  var source = { broker: "Broker", yahoo: "Yahoo (may be delayed)", flags: "Entered price" }[quote.source] || quote.source || "Source unavailable";
  return h("div", { cls: "quote-detail" }, [
    h("span", { text: source }),
    h("span", { cls: "muted small", text: quote.as_of_ist || "Quote time unavailable" }),
    quote.stale ? pill("warn", "Stale quote") : null
  ]);
}

function renderHoldings(st, showCash) {
  var lanes = st.holdings || {};
  var keys = Object.keys(lanes).filter(function (lane) { return showCash || lanes[lane].positions.length; });
  return h("section", { cls: "holdings" }, [
    h("h2", { text: "Open holdings" }),
    h("p", { cls: "muted small", text: "Market value uses the last saved quote. Gain or loss is before charges. One R equals the amount from the position's buy cost to its recorded stop." }),
    keys.length ? null : empty("No open holdings recorded. Positions appear here once a buy fill is recorded in the portfolio."),
    keys.length ? h("div", null, keys.map(function (lane) {
      var book = lanes[lane], positions = book.positions;
      var staleCount = positions.filter(function (row) { return row.quote && (row.quote.stale || !row.quote.as_of_ist); }).length;
      var name = holdingLane(lane);
      var coverage = num(book.priced_count, 0) + " of " + num(positions.length, 0) + " holdings priced";
      if (staleCount) coverage += " · " + num(staleCount, 0) + " stale or undated";
      return h("div", { cls: "card holdings-book" }, [
        h("div", { cls: "holdings-head" }, [
          h("h3", { text: name }),
          showCash && hasVal(book.cash) ? h("span", { cls: "small muted", text: "Cash " + inr(book.cash) }) : null,
          positions.length ? h("div", { cls: "holdings-value" }, [
            h("div", { cls: "small muted", text: "Value at saved quotes" }),
            h("strong", { text: hasVal(book.quoted_value_inr) ? inr(book.quoted_value_inr) : "Price unavailable" }),
            h("div", { cls: "small muted", text: coverage })
          ]) : null,
        ]),
        table([
          { label: "Stock", get: function (row) { return row.exchange + ":" + row.symbol; } },
          { label: "Shares", num: true, get: function (row) { return num(row.shares); } },
          { label: "Avg. buy price", num: true, get: function (row) { return inr(row.average_buy_price); } },
          { label: "Cost of shares held", num: true, get: function (row) { return inr(row.cost_inr); } },
          { label: "Last saved price", num: true, get: function (row) { return inr(row.quote && row.quote.price); } },
          { label: "Market value", num: true, get: function (row) { return h("strong", { text: inr(row.value_inr) }); } },
          { label: "Exit plan", get: function (row) {
            var flatBy = row.flat_by && row.flat_by !== "auto" ? row.flat_by : null;
            if (!hasVal(row.stop) && !hasVal(row.target) && !flatBy) return "Unavailable";
            return h("div", { cls: "quote-detail" }, [
              hasVal(row.stop) ? h("span", { text: "Stop " + inr(row.stop) }) : null,
              hasVal(row.target) ? h("span", { text: "Target " + inr(row.target) }) : null,
              flatBy ? h("span", { cls: "muted small", text: "Flat by " + flatBy + " IST" }) : null
            ]);
          } },
          { label: "Unrealized gain / loss", num: true, get: function (row) {
            if (!hasVal(row.unrealized_inr)) return "-";
            var amount = row.unrealized_inr;
            return h("span", { cls: amount < 0 ? "value-loss" : amount > 0 ? "value-gain" : "", text: (amount > 0 ? "+" : "") + inr(amount) });
          } },
          { label: "Unrealized R", num: true, get: function (row) { return r3(row.unrealized_r); } },
          { label: "Quote source and time", get: function (row) { return quoteDetails(row.quote); } }
        ], positions, { empty: "No open holdings recorded in this portfolio." })
      ]);
    })) : null
  ]);
}

function renderToday(root, st) {
  var se = st.session, wl = st.watchlist;
  var autopilot = st.autopilot || {}, heartbeat = autopilot.heartbeat;
  var todayEntries = st.entries.filter(function (e) { return !e.replay && e.date === se.date; });
  var triggered = todayEntries.filter(function (e) { return !e.late && signalCode(e) === "TRIGGERED"; });
  var replayCount = st.entries.filter(function (e) { return e.replay; }).length;
  var buys = orderRows(st.broker_log).filter(function (o) {
    return o.date === se.date && String(o.status).toLowerCase() === "filled" && String(o.side).toLowerCase() === "buy";
  });
  var paperBuys = buys.filter(function (o) { return o.paper_fill === true || o.paper === true; }).length;
  var board = tradeBoard(st), openCount = openPositions(st).length;
  var orders = orderRows(st.orders), j = st.journal.stats;
  var passed = st.timemachine.filter(function (tm) { return !tm.replay && tm.gate && tm.gate.pass; }).length;
  add(root, [
    h("section", { cls: "hero" }, [h("div", null, [h("div", { cls: "eyebrow", text: "TRADING WORKSPACE · " + (se.date || "") }),
      h("h1", { text: se.state || "Session status unavailable" }), h("p", { cls: "hero-copy", text: "See what was scanned, analyzed, planned and recorded as a trade. Each stage below comes from saved dashboard data; a candidate or historical replay is not a live instruction." })]),
      h("div", { cls: "hero-side" }, [pill(st.mode.mode === "live" ? "bad" : st.mode.mode === "paper" ? "ok" : "warn", (st.mode.mode || "unknown").toUpperCase() + " MODE"),
        h("div", { cls: "small muted", text: "Market clock " + (se.now || "-") }), h("div", { cls: "small muted", text: "Updated " + (st.meta.generated || "-") })])]),
    h("div", { cls: "grid overview" }, [
      tile("Scanner candidates", wl ? num(wl.hit_count, 0) : "—", wl ? (wl.mode + " scan · " + age(wl.file)) : "No watchlist file"),
      tile("Entry checks today", num(todayEntries.length, 0), num(triggered.length, 0) + " signals triggered · " + num(replayCount, 0) + " historical replays below"),
      tile("Buy fills today", num(buys.length, 0), num(paperBuys, 0) + " paper fills · see Orders and risk"),
      tile("Open holdings", num(openCount, 0), openCount ? "Recorded positions across portfolios" : "No open holdings recorded"),
      tile("Historical gates", num(st.timemachine.filter(function (tm) { return !tm.replay; }).length, 0), num(passed, 0) + " passed · past-data analysis only"),
      tile("Saved plans", num(st.plans.filter(function (p) { return !p.replay; }).length, 0), "Includes saved entry, stop and target levels"),
      tile("Order tickets", num(orders.length, 0), "Saved proposals"),
      tile("Next market event", se.next_event ? se.next_event.at + " IST" : "No more today", se.next_event ? se.next_event.what : "See the full session timetable below"),
      tile("Autopilot checkpoint", heartbeat ? String(heartbeat.step || autopilot.step || "Recorded").replace(/_/g, " ") : "No heartbeat",
        heartbeat ? [heartbeat.heartbeat_ist, autopilot.missed_or_failed_run ? "Missed or failed run recorded" : null].filter(Boolean).join(" · ") : null),
      tile("Journal", j ? num(j.taken, 0) + " taken" : "No journal", j ? num(j.skipped, 0) + " skipped · " + num(j.unrecorded, 0) + " unrecorded" : null)
    ]),
    st.progress ? h("p", { cls: "muted small roadmap-summary" }, [
      h("a", { href: "#roadmap", onclick: function (event) {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        document.querySelector('.tabs button[data-tab="roadmap"]').click();
      }, text: "Requirements status" }),
      " · " + st.progress.done + " complete · " + st.progress.partial + " in progress · " + st.progress.pending + " pending"
    ]) : null,
    renderHoldings(st, false),
    h("h2", { text: "Alerts that rang today" }), table([
      { label: "Alert", key: "label" }, { label: "Symbol", key: "symbol" }, { label: "Rang at", key: "at" }
    ], alertsRung(st.alerts, se.date), { empty: "No alerts recorded today." }),
    h("h2", { text: "Recent autopilot notifications" }), table([
      { label: "Recorded at (IST)", get: function (row) { return row.at.slice(0, 19).replace("T", " "); } },
      { label: "Event", get: function (row) { return ({ login_now: "Login reminder", trigger_and_ticket: "Paper ticket",
        live_approval_waiting: "Approval requested", stop_or_target_hit: "Stop or target hit", limit_reached: "Limit reached",
        incident: "Incident", report_ready: "Report ready", late_trigger: "Late signal" })[row.kind] || row.kind; } },
      { label: "Details", key: "message" }
    ], autopilot.notifications || [], { empty: "No autopilot notifications saved in this working directory." }),
    h("div", { cls: "section-heading" }, [h("div", null, [h("h2", { text: "Trade journey by symbol" }), h("p", { cls: "muted small", text: "A missing stage means no matching record was found. Not recorded does not prove an event did not happen." })]),
      h("span", { cls: "source-note", text: "SOURCE: trader-in records" })]),
    board.length ? h("div", { cls: "lifecycle-list" }, board.map(lifecycleCard)) : empty("No candidates or trade records yet. Run the scanner or review the data health tab for missing files."),
    h("h2", { text: "Today's timetable (IST)" }),
    table([{ label: "Time", key: "at" }, { label: "What happens", key: "what" },
      { label: "Status", get: function (e) { var now = (se.now || "").slice(11, 16); return e.at <= now && se.date ? pill("info", "passed") : pill("info", "upcoming"); } }], se.events),
    h("h2", { text: "Entry signal checks" }),
    h("p", { cls: "muted small", text: "A triggered signal means the entry rule matched. Check Orders and risk for buy fills and Open holdings for shares still held. Paper fills are simulated." }),
    table([{ label: "Symbol", key: "symbol" }, { label: "Signal result", get: signalBadge },
      { label: "Setup", key: "setup" }, { label: "Signal time (IST)", get: function (e) {
        var time = e.signal_time || e.time;
        return time ? [e.date, time].filter(Boolean).join(" ") : "-";
      } },
      { label: "Checked at", key: "checked_at_ist" },
      { label: "Signal price", num: true, get: function (e) { return inr(e.price); } },
      { label: "Trigger level", num: true, get: function (e) { return inr(e.level); } },
      { label: "Distance to level", num: true, get: function (e) {
        return signalCode(e) === "WAITING" && hasVal(e.level) && hasVal(e.price) ? inr(Math.abs(e.level - e.price)) : "-";
      } },
      { label: "Recorded reason", get: function (e) { return e.reason || recordedSignal(e); } },
      { label: "Check type", get: function (e) { return e.replay ? pill("info", "Historical replay") : "Saved entry check"; } }],
      st.entries, { empty: "No entry signal checks saved." }),
    h("h2", { text: "Logs (entry watches and archive)" }),
    st.logs.length ? h("div", null, st.logs.map(function (l) {
      return h("div", null, [h("div", { cls: "small muted", text: l.file + "  (" + age(l.age) + ")" }), h("pre", { cls: "log", text: l.tail.join("\n") || "(empty)" })]);
    })) : empty("No watch logs in trader-in/logs yet. The scheduled entry watch writes one per stock per day.")
  ]);
}

function alertsRung(alerts, date) {
  var rung = alerts.state && alerts.state.rung || {};
  return Object.keys(rung).filter(function (id) { return String(rung[id]).slice(0, 10) === date; }).map(function (id) {
    var rule = alerts.rules.find(function (row) { return row.id === id; }) || {};
    return { label: rule.label || id, symbol: rule.symbol, at: rung[id] };
  }).sort(function (a, b) { return String(b.at).localeCompare(String(a.at)); });
}

function renderCandidates(root, st) {
  var allocation = st.allocation;
  var allocations = allocation && Array.isArray(allocation.allocations) ? allocation.allocations : [];
  var allocatedCapital = allocations.reduce(function (sum, row) { return sum + (Number(row.amount_inr) || 0); }, 0);
  add(root, [h("h2", { text: "Candidate allocation" }), allocations.length ? h("div", null, [
    h("p", { cls: "muted small", text: [allocation.date, "Risk allocated " + inr(allocation.total_risk_allocated_inr),
      "Risk budget " + inr(allocation.daily_risk_budget_inr)].filter(Boolean).join(" · ") }),
    table([
      { label: "Symbol", key: "symbol" }, { label: "Tier", key: "tier" },
      { label: "Expected net R", get: function (r) { return r3(r.expected_net_r); } },
      { label: "80% range", get: function (r) { return Array.isArray(r.range_80) ? r.range_80.map(r3).join(" to ") : "-"; } },
      { label: "Evidence", get: function (r) {
        var e = r.evidence || {};
        return [hasVal(e.trade_count) ? num(e.trade_count, 0) + " trades" : null,
          hasVal(e.tm_net_r) ? "Replay " + r3(e.tm_net_r) : null,
          hasVal(e.cost_share_pct) ? "Cost share " + num(e.cost_share_pct, 1) + "%" : null].filter(Boolean).join(" · ");
      } },
      { label: "Size multiplier", key: "multiplier", num: true }, { label: "Shares", key: "qty", num: true },
      { label: "Capital allocated", get: function (r) {
        return h("div", { cls: "quote-detail" }, [inr(r.amount_inr), allocatedCapital > 0 ?
          h("meter", { min: 0, max: allocatedCapital, value: r.amount_inr, "aria-label": r.symbol + " share of allocated capital" }) : null]);
      } },
      { label: "Caps and skip reason", get: function (r) { return (r.caps_that_bit || []).concat(r.skip_reason || []).join(" · "); } }
    ], allocations)
  ]) : empty("Allocation not available yet. No saved allocation batch.")]);
  add(root, h("h2", { text: "Time Machine gate" }));
  add(root, h("p", { cls: "muted small", text: "A setup passes when the replay's net average R (after charges) is zero or more and it fired at least 20 times in the past. Replays under trader-in/eval/ are practice runs on past days." }));
  if (!st.timemachine.length) add(root, empty("No Time Machine runs yet. /india-timemachine writes trader-in/timemachine-<SYMBOL>.json."));
  add(root, h("div", { cls: "grid wide" }, st.timemachine.map(function (tm) {
    return h("div", { cls: "card" }, [
      h("div", { cls: "panel-head" }, [h("strong", { text: (tm.symbol || "?") + "  " }), pill(tm.gate.pass ? "ok" : "bad", tm.gate.pass ? "passes the gate" : "fails the gate"),
        h("span", { cls: "muted small", text: "  " + (tm.date || "") + (tm.replay ? "  replay" : "") })]),
      h("div", { cls: "small", text: "entry " + inr(tm.entry) + "  stop " + inr(tm.stop) + "  target " + inr(tm.target) + "  flat-by " + (tm.flat_by || "-") }),
      h("div", { cls: "small", text: "replay net " + r3(tm.avg_R_net) + " (gross " + r3(tm.avg_R) + "), history net " + r3(tm.history.avg_R_net) +
        " over " + num(tm.history.triggered, 0) + " firings in " + num(tm.history.sessions, 0) + " sessions" }),
      h("div", { cls: "small muted", text: tm.rule_versions ? "Charge model " + tm.rule_versions.charges : "Charge model version was not recorded" }),
      tm.gate.reasons.length ? h("ul", { cls: "small" }, tm.gate.reasons.map(function (r) { return h("li", { text: r }); })) : null,
      outcomeBar(tm), fanChart(tm),
      h("details", null, [h("summary", { text: "Numbers (table view)" }), table([{ label: "Measure", key: 0 }, { label: "Value", key: 1, num: true }], [
        ["Target first", pct(tm.p_target)], ["Stop first", pct(tm.p_stop)], ["Neither", pct(tm.p_neither)],
        ["Replays", num(tm.replays, 0)], ["Median close", inr(tm.median_close)], ["5% close", inr(tm.p5_close)], ["95% close", inr(tm.p95_close)],
        ["History: target / stop / close", [tm.history.target, tm.history.stop, tm.history.close].map(function (v) { return num(v, 0); }).join(" / ")],
        ["Verdict", tm.verdict || "-"]])])
    ]);
  })));
  add(root, h("h2", { text: "Trade plans" }));
  add(root, table([{ label: "Symbol", key: "symbol" }, { label: "Date", key: "date" }, { label: "Entry", num: true, get: function (p) { return inr(p.entry); } },
    { label: "Stop", num: true, get: function (p) { return inr(p.stop); } }, { label: "Target", num: true, get: function (p) { return inr(p.target); } },
    { label: "Risk/share", num: true, get: function (p) { return inr(p.risk_per_share); } }, { label: "Flat by", key: "flat_by" },
    { label: "Product", key: "product" }, { label: "Kind", get: function (p) { return p.replay ? "replay" : "live"; } }], st.plans,
    { empty: "No plans yet. /india-exit writes trader-in/plan-<SYMBOL>.json." }));
  var wl = st.watchlist;
  add(root, h("h2", { text: "Watchlist" + (wl ? " (" + wl.mode + ", " + wl.hit_count + " stocks, as of " + (wl.as_of || "?") + ")" : "") }));
  if (!wl) { add(root, empty("No watchlist. /india-scanner writes trader-in/watchlist.json.")); return; }
  add(root, h("div", { cls: "small muted", text: "Setups: " + Object.keys(wl.setup_counts).map(function (k) { return k + " " + wl.setup_counts[k]; }).join(", ") }));
  add(root, table([{ label: "Symbol", key: "symbol" }, { label: "Setups", get: function (r) { return (r.setups || []).join(", "); } },
    { label: "Price", num: true, get: function (r) { return inr(r.price); } }, { label: "RSI", num: true, get: function (r) { return num(r.rsi, 1); } },
    { label: "Volume", num: true, get: function (r) { return num(r.volume, 0); } }, { label: "Band", key: "band" },
    { label: "F&O (CAS)", get: function (r) { return r.cas ? "yes" : "no"; } }], wl.hits));
}

function renderOrders(root, st) {
  var risk = st.risk_overview;
  if (risk) {
    var recent = st.risk && Array.isArray(st.risk.results) ? st.risk.results.filter(function (row) { return row.verdict === "BLOCK"; }) : [];
    add(root, [h("h2", { text: "Risk overview" }), h("div", { cls: "grid overview" }, [
      tile("Execution mode", st.mode.mode.toUpperCase(), "Limits shown for the " + risk.lane + " lane"),
      tile("Kill switch", risk.stop_active ? "STOP active" : "Clear", risk.stop_active ? "New entries blocked" : "STOP file absent"),
      tile("Positions missing cost or stop", num(risk.risk_positions_missing, 0), "See open holdings below")
    ]), table([
      { label: "Limit", key: "label" }, { label: "Used", num: true, get: function (row) { return row.money ? inr(row.used) : num(row.used); } },
      { label: "Configured cap", num: true, get: function (row) { return row.money ? inr(row.cap) : num(row.cap); } },
      { label: "Usage", get: function (row) {
        if (!hasVal(row.used) || !(row.cap > 0)) return "-";
        return h("div", { cls: "quote-detail" }, [pct(row.used / row.cap), h("meter", {
          min: 0, max: row.cap, value: Math.min(row.used, row.cap), "aria-label": row.label + " usage"
        })]);
      } }
    ], risk.limits), h("h3", { text: "Blocked orders from the last risk check" }),
    risk.checked_at ? h("p", { cls: "muted small", text: "Checked " + risk.checked_at + " IST" }) : null,
    table([{ label: "Symbol", key: "symbol" }, { label: "Side", key: "side" },
      { label: "Reasons", get: function (row) { return (row.reasons || []).join(" · "); } }], recent,
    { empty: "No blocked orders recorded in the latest risk file." })]);
  }
  add(root, renderHoldings(st, true));
  var o = st.orders, ords = o ? (Array.isArray(o) ? o : (o.orders || [])) : [];
  add(root, [h("h2", { text: "Order tickets (trader-in/orders.json)" }), autoTable(ords, "No order tickets. /india-broker writes them; in paper mode they are simulated fills.")]);
  var bl = st.broker_log, blo = bl ? (bl.orders || []) : [];
  add(root, [h("h2", { text: "Broker log (state/broker.json)" }),
    table([{ label: "At", key: "at" }, { label: "Symbol", key: "symbol" }, { label: "Side", key: "side" }, { label: "Qty", key: "qty", num: true },
      { label: "Price", num: true, get: function (r) { return inr(r.price); } },
      { label: "Status", get: function (r) { return pill(/reject|fail/i.test(r.status || "") ? "bad" : "info", r.status || "-"); } },
      { label: "Account", get: function (r) { return r.paper_fill === true || r.paper === true ? "Paper" : r.paper === false ? "Live" : "Mode unrecorded"; } },
      { label: "Note", key: "plain" }], blo.slice().reverse(),
      { empty: "No broker activity logged." })]);
  var rk = st.risk;
  add(root, h("h2", { text: "Risk checks (state/risk.json)" }));
  if (!rk) add(root, empty("No risk verdicts yet. /india-risk writes them before every order."));
  else {
    var list = Array.isArray(rk) ? rk : (rk.results || rk.verdicts || rk.checks || null);
    if (list) add(root, autoTable(list));
    else add(root, table([{ label: "Field", key: 0 }, { label: "Value", key: 1 }], Object.keys(rk).filter(function (k) { return typeof rk[k] !== "object"; })
      .map(function (k) { return [k, String(rk[k])]; })));
  }
  var al = st.alerts;
  add(root, [h("h2", { text: "Alert rules" }), autoTable(al.rules, "No alert rules (trader-in/alerts.json)."),
    al.state ? h("div", { cls: "small muted", text: "Alerts last checked " + (al.state.last_check || "-") + ", rung " + (al.state.rung === undefined ? "-" : al.state.rung) }) : null]);
}

function renderPerformance(root, st) {
  var series = st.performance || {};
  var lanes = ["paper", "live"].filter(function (lane) { return series[lane] && series[lane].stats.closed_count; });
  add(root, h("h2", { text: "Performance by account" }));
  if (lanes.length) {
    add(root, [h("h3", { text: "Equity change after charges" }), performanceChart(series, lanes, "cum", "Cumulative net profit"),
      h("h3", { text: "Drawdown from peak" }), performanceChart(series, lanes, "drawdown_inr", "Drawdown from peak")]);
  }
  ["paper", "live"].forEach(function (lane) {
    var data = series[lane], label = lane === "paper" ? "Paper" : "Live";
    add(root, h("h3", { text: label + " closed trades" }));
    if (!data || !data.stats.closed_count) { add(root, empty(label + " results not available yet.")); return; }
    var stats = data.stats;
    add(root, [h("div", { cls: "grid overview" }, [
      tile("Net after charges", inr(stats.net_inr), num(stats.closed_count, 0) + " closed trades"),
      tile("Win rate", pct(stats.win_rate), "Trades with positive net P&L"),
      tile("Average net R", r3(stats.avg_r), "Trades with a recorded R"),
      tile("Max drawdown", inr(stats.max_drawdown_inr), "Peak to trough")
    ]), h("h4", { text: "By setup" }), table([
      { label: "Setup", key: "setup" }, { label: "Trades", key: "count", num: true },
      { label: "Net P&L", get: function (r) { return inr(r.net_inr); }, num: true },
      { label: "Win rate", get: function (r) { return pct(r.win_rate); }, num: true },
      { label: "Average R", get: function (r) { return r3(r.avg_r); }, num: true }
    ], data.setups), h("h4", { text: "R distribution" }), table([
      { label: "Net R range", key: "range" }, { label: "Trades", key: "count", num: true }
    ], data.r_distribution, { empty: "No closed trades with a recorded R." }),
    h("h4", { text: "Monthly profit vs profile target" }),
    h("p", { cls: "muted small", text: data.projection ? "Estimated monthly 10th–90th percentile " +
      inr(data.projection.p10_inr) + " to " + inr(data.projection.p90_inr) + " · " +
      data.projection.trades_sample + " trades with recorded risk from " + data.projection.months + " completed months" :
      "Expected range not available yet. At least 30 closed trades with recorded risk from completed months are needed." }),
    table([
      { label: "Month", key: "month" }, { label: "Net P&L", get: function (r) { return inr(r.net_inr); }, num: true },
      { label: "Current profile target", get: function () { return inr(st.monthly_target_inr); }, num: true },
      { label: "Difference", get: function (r) { return hasVal(st.monthly_target_inr) ? inr(r.net_inr - st.monthly_target_inr) : "-"; }, num: true }
    ], data.monthly)]);
  });
  var j = st.journal, k = j.stats;
  add(root, h("h2", { text: "Journal summary" }));
  if (!k || !k.triggers) { add(root, empty("No journal results yet.")); return; }
  add(root, h("div", { cls: "grid" }, [
    tile("Net after charges", inr(k.net_inr), num(k.taken, 0) + " taken, " + num(k.skipped, 0) + " skipped"),
    tile("Win rate", pct(k.win_rate), "share of taken trades with net > 0"),
    tile("Average R", k.avg_r === null ? "-" : r3(k.avg_r), "per taken trade"),
    tile("Profit factor", k.profit_factor === null ? "-" : num(k.profit_factor, 2), "gross wins / gross losses"),
    tile("Max drawdown", inr(k.max_drawdown_inr), "peak to trough of the curve"),
    tile("Taken triggers", num(k.taken, 0), num(k.triggers, 0) + " total journal records")
  ]));
  add(root, [h("h2", { text: "Equity curve" }), equityChart(j.curve),
    h("details", null, [h("summary", { text: "Table view" }), table([{ label: "#", get: function (p) { return j.curve.indexOf(p) + 1; } }, { label: "Date", key: "date" },
      { label: "Symbol", key: "symbol" }, { label: "Net", num: true, get: function (p) { return inr(p.net); } }, { label: "Total", num: true, get: function (p) { return inr(p.cum); } }], j.curve)])]);
}

function performanceChart(series, lanes, field, label) {
  var points = lanes.map(function (lane) { return series[lane].curve.filter(function (p) { return p.date; }); });
  var all = [].concat.apply([], points);
  if (!all.length) return empty("Trade dates not available yet.");
  var moments = all.map(function (p) { return Date.parse(p.date); }).filter(Number.isFinite);
  if (!moments.length) return empty("Trade dates not available yet.");
  var first = Math.min.apply(null, moments), last = Math.max.apply(null, moments);
  var low = all.reduce(function (low, p) { return Math.min(low, p[field]); }, 0);
  var high = all.reduce(function (high, p) { return Math.max(high, p[field]); }, 0);
  var pad = (high - low) * 0.08 || 1, x = scale(first, last, first === last ? 380 : 80, 736), y = scale(low - pad, high + pad, 185, 15);
  var svg = s("svg", { cls: "chart", viewBox: "0 0 760 210", role: "img", "aria-label": label + " by account and date" });
  niceTicks(low - pad, high + pad, 4).forEach(function (tick) {
    svg.appendChild(s("line", { cls: "axis", x1: 80, x2: 736, y1: y(tick), y2: y(tick) }));
    svg.appendChild(s("text", { x: 75, y: y(tick) + 4, "text-anchor": "end", text: inr(tick) }));
  });
  lanes.forEach(function (lane, index) {
    var values = points[index].filter(function (p) { return Number.isFinite(Date.parse(p.date)); });
    var style = lane === "paper" ? "line1" : "line-live";
    if (!values.length) return;
    svg.appendChild(s("polyline", { cls: style, points: values.map(function (p) { return x(Date.parse(p.date)) + "," + y(p[field]); }).join(" ") }));
    var end = values[values.length - 1];
    svg.appendChild(s("circle", { cls: style + " endpoint", cx: x(Date.parse(end.date)), cy: y(end[field]), r: 3 },
      s("title", { text: lane + " · " + end.date + " · " + inr(end[field]) })));
  });
  svg.appendChild(s("text", { x: x(first), y: 202, text: new Date(first).toISOString().slice(0, 10), "text-anchor": "middle" }));
  if (first !== last) svg.appendChild(s("text", { x: 752, y: 202, "text-anchor": "end", text: new Date(last).toISOString().slice(0, 10) }));
  return h("div", { cls: "card" }, [legend(lanes.map(function (lane) { return lane === "paper" ? ["s1", "Paper"] : ["s3", "Live"]; })), svg]);
}

var JOURNAL_FILTERS = { date: "", symbol: "", setup: "", taken: "" };
var JOURNAL_PAGE = 0;

function renderJournal(root, st) {
  add(root, h("h2", { text: "Trade journal" }));
  var rows = st.journal.rows.slice().reverse();
  if (!rows.length) { add(root, empty("No journal rows yet.")); return; }
  var results = h("div"), fields = [["date", "Day"], ["symbol", "Stock"], ["setup", "Setup"], ["taken", "Outcome"]];
  function update() {
    var matches = rows.filter(function (row) {
      return fields.every(function (field) {
        var key = field[0], selected = JOURNAL_FILTERS[key];
        return !selected || (key === "taken" ? journalOutcome(row) : row[key]) === selected;
      });
    });
    var size = 50, pages = Math.max(1, Math.ceil(matches.length / size));
    JOURNAL_PAGE = Math.min(JOURNAL_PAGE, pages - 1);
    var start = JOURNAL_PAGE * size;
    clear(results);
    add(results, [h("p", { cls: "muted small", "aria-live": "polite", text: num(matches.length, 0) + " of " + num(rows.length, 0) + " triggers" }),
      table([{ label: "Day", key: "date" }, { label: "Stock", key: "symbol" }, { label: "Setup", key: "setup" },
        { label: "Signal time", key: "signal_time" }, { label: "Outcome", get: journalOutcome },
        { label: "Entry fill", get: function (row) { return inr(row.entry_fill); } },
        { label: "Exit", get: function (row) { return [inr(row.exit_price), row.exit_reason].filter(Boolean).join(" · "); } },
        { label: "Net", get: function (row) { return inr(row.net_inr); } },
        { label: "R", get: function (row) { return r3(row.r_multiple); } },
        { label: "Reason and notes", get: function (row) {
          return h("div", { cls: "quote-detail" }, [row.why || null, row.lesson || null,
            row.override ? "Override " + row.override : null, row.rule_adherence ? "Rule adherence " + row.rule_adherence : null,
            row.urge ? "Urge " + row.urge : null]);
        } }
      ], matches.slice(start, start + size), { empty: "No triggers match these filters." }),
      pages > 1 ? h("div", { cls: "status-filter journal-pagination" }, [
        h("button", { type: "button", disabled: JOURNAL_PAGE === 0, text: "Previous", onclick: function () { JOURNAL_PAGE--; update(); } }),
        h("span", { text: "Page " + (JOURNAL_PAGE + 1) + " of " + pages }),
        h("button", { type: "button", disabled: JOURNAL_PAGE + 1 === pages, text: "Next", onclick: function () { JOURNAL_PAGE++; update(); } })
      ]) : null]);
  }
  add(root, [h("div", { cls: "status-filter" }, fields.map(function (field) {
    var key = field[0], id = "journal-filter-" + key;
    var values = Array.from(new Set(rows.map(function (row) { return key === "taken" ? journalOutcome(row) : row[key]; }).filter(Boolean))).sort();
    if (key === "date") values.reverse();
    if (values.indexOf(JOURNAL_FILTERS[key]) < 0) JOURNAL_FILTERS[key] = "";
    var select = h("select", { id: id, onchange: function () { JOURNAL_FILTERS[key] = select.value; JOURNAL_PAGE = 0; update(); } },
      [h("option", { value: "", text: "All" })].concat(values.map(function (value) { return h("option", { value: value, text: value }); })));
    select.value = JOURNAL_FILTERS[key];
    return h("div", { cls: "filter-field" }, [h("label", { for: id, text: field[1] }), select]);
  })), results]);
  update();
}

function journalOutcome(row) {
  if (journalTaken(row)) return "Taken";
  return /^(0|no|false|n)$/i.test(String(row.taken || "").trim()) ? "Skipped" : "Unrecorded";
}

function renderHealth(root, st) {
  var files = st.files.slice().sort(function (a, b) { return (b.exists - a.exists) || a.name.localeCompare(b.name); });
  add(root, [h("h2", { text: "Saved quote coverage" }), table([
    { label: "Symbol", get: function (row) { return row.exchange + ":" + row.symbol; } },
    { label: "Last price", get: function (row) { return inr(row.price); }, num: true },
    { label: "Source and time", get: function (row) { return hasVal(row.price) ? quoteDetails(row) : pill("warn", "No saved quote"); } },
    { label: "Age", get: function (row) { return hasVal(row.age_s) && row.age_s >= 0 ? num(row.age_s, 0) + " s" : "-"; } }
  ], st.quotes || [], { empty: "No saved quotes yet." }),
  h("h2", { text: "Recent preflight checks" }), table([
    { label: "Checked at (UTC)", key: "checked_at" }, { label: "Symbol", key: "symbol" }, { label: "Kind", key: "kind" },
    { label: "Result", get: function (row) { return pill(row.verdict === "PASS" ? "ok" : "bad", row.verdict); } },
    { label: "Reasons and warnings", get: function (row) { return (row.reasons || []).concat(row.warnings || []).join(" · "); } }
  ], st.preflights || [], { empty: "No saved preflight checks yet." }), h("h2", { text: "Data files" }),
    h("p", { cls: "muted small", text: "Freshness limits are tighter while the market is open. Missing is normal for a skill not run yet." }),
    table([{ label: "File", key: "name" }, { label: "Kind", key: "kind" },
      { label: "State", get: function (f) { return !f.exists ? pill("info", "missing") : f.stale ? pill("warn", "stale") : pill("ok", "fresh"); } },
      { label: "Updated (IST)", key: "modified" }, { label: "Age", get: age },
      { label: "Size", num: true, get: function (f) { return f.size === null || f.size === undefined ? "-" : num(f.size / 1024, 1) + " KB"; } }], files)]);
  var m = st.meta;
  if (m.problems && m.problems.length) add(root, [h("h2", { text: "Settings problems" }), h("ul", null, m.problems.map(function (p) { return h("li", { text: p }); }))]);
}

function renderCalibration(root, st) {
  add(root, h("h2", { text: "Confidence calibration" }));
  if (!st.tier_stats || !st.calibration_gate) { add(root, empty("Calibration not available yet. No saved tier statistics.")); return; }
  var tiers = ["high", "medium", "low"].map(function (tier) {
    return Object.assign({ tier: tier }, st.tier_stats[tier] || {});
  });
  var gate = st.calibration_gate;
  add(root, [h("p", null, [pill(gate.active ? "ok" : "warn", gate.active ? "Calibration gate passed" : "Calibration gate blocked"), " " + gate.reason]),
    st.tier_stats.as_of ? h("p", { cls: "muted", text: "Paper results through " + st.tier_stats.as_of }) : null,
    table([{ label: "Tier", key: "tier" }, { label: "Closed trades", key: "trades", num: true },
      { label: "Predicted average R", get: function (row) { return r3(row.predicted_avg_r); }, num: true },
      { label: "Realized average R", get: function (row) { return r3(row.avg_r); }, num: true }], tiers)]);
}

function renderComparison(root, st) {
  add(root, [h("h2", { text: "Paper vs live fills" }), table([
    { label: "Date", key: "date" }, { label: "Stock", key: "symbol" }, { label: "Shared signal or order ID", key: "signal" },
    { label: "Paper fills", get: function (row) { return comparisonFills(row.paper); } },
    { label: "Live fills", get: function (row) { return comparisonFills(row.live); } },
    { label: "Paper net", get: function (row) { return inr(row.paper.net_inr); }, num: true },
    { label: "Live net", get: function (row) { return inr(row.live.net_inr); }, num: true },
    { label: "Live minus paper", get: function (row) { return inr(row.net_difference); }, num: true }
  ], st.trade_comparison || [], { empty: "Comparison not available yet. No unambiguous paper and live closed trades share an ID." })]);
}

function comparisonFills(fill) {
  return h("div", { cls: "quote-detail" }, [
    "Entry " + inr(fill.entry_price) + " · Exit " + inr(fill.exit_price),
    hasVal(fill.qty) ? num(fill.qty, 0) + " shares" : null,
    "Slippage (ticks) " + num(fill.entry_slippage_ticks) + " in / " + num(fill.exit_slippage_ticks) + " out"
  ]);
}

function renderSwing(root, st) {
  var rows = st.swing && Array.isArray(st.swing.positions) ? st.swing.positions : [];
  add(root, [h("h2", { text: "Swing portfolio" }), table([
    { label: "Stock", get: symbolOf }, { label: "Shares", get: function (row) { return num(firstVal(row.qty, row.shares)); }, num: true },
    { label: "Held since", get: function (row) { return String(row.entry_time || row.entry_date || "").slice(0, 10); } },
    { label: "Calendar days held", get: function (row) {
      var opened = Date.parse(String(row.entry_time || row.entry_date || "").slice(0, 10));
      var days = (Date.parse(st.session.date) - opened) / 86400000;
      return days >= 0 ? num(days, 0) : "-";
    }, num: true },
    { label: "Stop", get: function (row) { return inr(row.stop); }, num: true },
    { label: "Distance above stop", get: function (row) {
      var quote = (st.quotes || []).find(function (q) { return q.symbol === symbolOf(row) && q.exchange === (row.exchange || "NSE"); });
      return quote && hasVal(row.stop) ? inr(quote.price - row.stop) + (quote.stale ? " · stale quote" : "") : "-";
    } },
    { label: "Target", get: function (row) { return inr(row.target); }, num: true },
    { label: "GTT status", key: "gtt_status" }, { label: "Next results date", key: "next_results_date" }
  ], rows, { empty: st.swing ? "No open swing positions recorded." : "Swing portfolio not available yet." })]);
}

function renderBoard(root, st) {
  var board = st.board;
  var open = (board.actions || []).filter(function (row) { return !/^(closed|resolved|done)$/i.test(row.status); });
  add(root, [h("h2", { text: board.latest_report ? "Board scorecard · " + board.latest_report : "Board scorecard" }),
    table([{ label: "Seat", key: "seat" }, { label: "Member", key: "member" }, { label: "Score / 10", key: "score", num: true }],
      board.scores || [], { empty: "Board scorecard not available yet." }),
    h("h2", { text: "Open board actions" }), table([
      { label: "Action", key: "id" }, { label: "Priority", key: "priority" }, { label: "Finding", key: "title" },
      { label: "Seats", key: "seats" }, { label: "Area", key: "area" }, { label: "Requirement", key: "requirement" },
      { label: "Status", key: "status" }, { label: "Last checked", key: "checked" }, { label: "Notes", key: "note" }
    ], open, { empty: board.tracker ? "No open actions recorded." : "Board action tracker not available yet." })]);
}

function renderSettings(root, st) {
  add(root, [h("h2", { text: "Is everything connected?" }),
    h("p", { cls: "muted small", text: "Status only. Credentials are never entered or shown here: see docs/configuration.md for where each one goes." }),
    h("div", { cls: "grid wide" }, st.connections.map(function (p) {
      return h("div", { cls: "card panel " + p.status }, [
        h("div", { cls: "head" }, [h("span", { text: p.name }), pill(p.status, statusWord(p.status))]),
        h("div", { cls: "summary", text: p.summary }),
        p.details.length ? h("ul", null, p.details.map(function (d) { return h("li", { text: d }); })) : null]);
    }))]);
  var c = st.rules.config || {};
  var versions = st.rules.market_versions || {};
  add(root, [h("h2", { text: "Market rule versions" }),
    table([{ label: "Table", key: 0 }, { label: "Active version", key: 1 }], [
      ["Cash equity session", versions.sessions], ["Pre-open", versions.pre_open],
      ["Tick size fallback", versions.ticks], ["Charge estimate", versions.charges]
    ])]);
  add(root, [h("h2", { text: "Trading rules" }), h("div", { cls: "small muted", text: "From " + st.rules.source }),
    table([{ label: "Rule", key: 0 }, { label: "Value", key: 1 }], Object.keys(c).filter(function (k) { return k.charAt(0) !== "_" && typeof c[k] !== "object"; })
      .map(function (k) { return [k, String(c[k])]; }))]);
  var sc = st.schedule;
  add(root, [h("h2", { text: "Scheduled tasks (\\india-trader\\)" }), sc.available ? table([{ label: "Task", key: "name" }, { label: "Next run", key: "next_run" },
    { label: "Status", key: "status" }, { label: "Last run", key: "last_run" }, { label: "Last result", key: "last_result" }], sc.tasks,
    { empty: "No india-trader tasks registered." }) : empty(sc.note || "Task Scheduler not available.")]);
  add(root, [h("h2", { text: "Dashboard" }), h("div", { cls: "small", text: "Settings from " + st.meta.settings_source + "; working folder " + st.meta.working + "; refresh every " +
    st.meta.refresh_seconds + " s; controls: " + st.meta.controls + "." })]);
  add(root, renderProfileEditor(st.profile_editor));
}

function renderProfileEditor(editor) {
  var panel = h("section", { cls: "profile-editor" }, h("h2", { text: "Trading profile draft" }));
  if (!editor) { add(panel, empty("The profile file could not be read. Correct it before preparing a draft.")); return panel; }
  var active = editor.values, split = active.style_split || {}, limits = active.loss_limits || {};
  var fields = [
    { key: "capital_total_inr", label: "Total capital (INR)", type: "number", min: 1000, value: active.capital_total_inr },
    { key: "capital_trading_inr", label: "Trading capital (INR)", type: "number", min: 1000, value: active.capital_trading_inr },
    { key: "target_return_pct", label: "Monthly return target (%)", type: "number", min: 0, value: active.target_return_pct },
    { key: "max_drawdown_pct", label: "Maximum drawdown (%)", type: "number", min: 1, max: 25, value: active.max_drawdown_pct },
    { key: "day", label: "Daily loss limit (INR)", type: "number", min: 0.01, value: limits.day },
    { key: "week", label: "Weekly loss limit (INR)", type: "number", min: 0.01, value: limits.week },
    { key: "month", label: "Monthly loss limit (INR)", type: "number", min: 0.01, value: limits.month },
    { key: "style", label: "Trading style", value: active.style },
    { key: "swing", label: "Swing allocation (%)", type: "number", min: 0, max: 100, value: hasVal(split.swing) ? split.swing * 100 : null },
    { key: "attention", label: "Attention", value: active.attention },
    { key: "experience", label: "Experience", value: active.experience },
    { key: "exclusions", label: "Excluded symbols (comma-separated)", value: Array.isArray(active.exclusions) ? active.exclusions.join(", ") : "" },
    { key: "autonomy", label: "Autonomy level (0–2)", type: "number", min: 0, max: 2, step: 1, value: active.autonomy }
  ];
  if (!PROFILE_DRAFT) PROFILE_DRAFT = { revision: editor.base_revision, changes: {} };
  var draft = PROFILE_DRAFT, stale = draft.revision !== editor.base_revision;
  if (stale && !Object.keys(draft.changes).length) { draft.revision = editor.base_revision; stale = false; }
  var message = h("p", { cls: "small muted", "aria-live": "polite" });
  var form = h("form", { id: "profile-draft-form", onsubmit: function (event) {
    event.preventDefault();
    var current = STATE.profile_editor;
    if (!current || current.base_revision !== draft.revision) {
      message.textContent = "The active profile changed. Reset the draft to load the current values.";
      return;
    }
    var changes = {}, lossLimits = {};
    for (const field of fields) {
      if (!Object.prototype.hasOwnProperty.call(draft.changes, field.key)) continue;
      var value = draft.changes[field.key].trim();
      if (field.key === "exclusions") {
        changes.exclusions = value.split(",").map(function (symbol) { return symbol.trim(); }).filter(Boolean);
      } else if (!value) {
        continue;
      } else if (field.key === "swing") {
        changes.style_split = { intraday: (100 - Number(value)) / 100, swing: Number(value) / 100 };
      } else if (["day", "week", "month"].includes(field.key)) {
        lossLimits[field.key] = Number(value);
      } else {
        changes[field.key] = field.type === "number" ? Number(value) : value;
      }
    }
    if (Object.keys(lossLimits).length) changes.loss_limits = lossLimits;
    if (!Object.keys(changes).length) { message.textContent = "Change a field to prepare a draft."; return; }
    var payload = { version: 1, base_revision: draft.revision, changes: changes };
    var url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2) + "\n"], { type: "application/json" }));
    var link = h("a", { href: url, download: "profile-draft.json" });
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    message.textContent = "Draft downloaded. Review it at the command line before applying it.";
  } });
  add(form, [h("div", { cls: "profile-fields" }, fields.map(function (field) {
    var id = "profile-field-" + field.key;
    var value = Object.prototype.hasOwnProperty.call(draft.changes, field.key) ? draft.changes[field.key] : field.value;
    var input = h("input", { id: id, type: field.type || "text", value: value, min: field.min, max: field.max,
      step: field.type === "number" ? field.step || "any" : null, disabled: stale,
      oninput: function () { draft.changes[field.key] = input.value; } });
    return h("div", null, [h("label", { for: id, text: field.label }), input]);
  })), h("div", { cls: "status-filter profile-buttons" }, [
    h("button", { type: "submit", disabled: stale, text: "Download profile draft" }),
    h("button", { type: "button", text: "Reset draft", onclick: function () { PROFILE_DRAFT = null; render(); } })
  ]), message]);
  add(panel, [h("p", { cls: "small muted", text: "Edits stay in the browser until you download and confirm the draft at the command line." }),
    stale ? h("p", { cls: "small", text: "The active profile changed. Reset the draft to load the current values." }) : null,
    form, h("pre", { cls: "log", text: "python india-profile/profile.py apply-draft <path-to-profile-draft.json>\npython india-profile/profile.py apply-draft <path-to-profile-draft.json> --confirm" })]);
  return panel;
}

function renderStorage(root, st) {
  var a = st.storage;
  add(root, [h("h2", { text: "Where the data is kept" }),
    h("div", { cls: "grid wide" }, [
      h("div", { cls: "card panel ok" }, [h("div", { cls: "head", text: "1. Working data (live, local disk)" }), h("div", { cls: "summary", text: st.meta.working }),
        h("ul", null, [h("li", { text: "Every skill reads and writes here during the day." }), h("li", { text: "Never inside Google Drive, OneDrive or Dropbox." })])]),
      h("div", { cls: "card panel " + (a.days ? (a.last_ok ? "ok" : "bad") : "warn") }, [h("div", { cls: "head", text: "2. Daily archive (" + (a.sync_folder ? "synced" : "local for now") + ")" }),
        h("div", { cls: "summary", text: a.archive }),
        h("ul", null, [h("li", { text: "After the close: one folder per day with a zip of trader-in and a SHA-256 manifest." }),
          h("li", { text: "Set by " + a.archive_from + "." }), h("li", { text: "Secrets, tokens and lock files are never copied." })])]),
      h("div", { cls: "card panel " + (a.drive_connected ? "ok" : "info") }, [h("div", { cls: "head", text: "3. Google Drive (" + (a.drive_connected ? "drive present" : "not connected yet") + ")" }),
        h("div", { cls: "summary", text: a.drive_target }),
        h("ul", null, [h("li", { text: "After installing Google Drive for desktop: python india-dashboard\\archive.py migrate --to \"" + a.drive_target + "\"" }),
          h("li", { text: "It copies and verifies every day, then prints the TRADER_ARCHIVE command to switch over." })])])
    ]),
    h("h2", { text: "Archive" }),
    h("div", { cls: "grid" }, [tile("Days archived", num(a.days, 0), a.first ? a.first + " to " + a.last : "none yet"),
      tile("Last day", a.last || "-", a.days ? (a.last_ok ? "manifest verified" : "PROBLEM: " + (a.last_problems || []).join("; ")) : "run archive.py run"),
      tile("Files in last day", a.last_file_count === undefined ? "-" : num(a.last_file_count, 0), a.last_created_at || ""),
      tile("Size", a.size_bytes === undefined ? "-" : num(a.size_bytes / 1048576, 2) + " MB", a.sync_folder ? "in a synced folder" : "local disk")]),
    h("h3", { text: "Commands" }),
    h("pre", { cls: "log", text: "python india-dashboard\\archive.py run        # archive today (scheduled 16:00 Mon-Fri)\npython india-dashboard\\archive.py status\npython india-dashboard\\archive.py verify     # check every day's checksums\npython india-dashboard\\archive.py migrate --to \"" + a.drive_target + "\"" })]);
}

var ROADMAP_FILTER = "in_progress";
var REQUIREMENT_STATUS = { completed: ["ok", "Completed"], in_progress: ["warn", "In progress"], pending: ["muted", "Pending"] };

function renderRequirementStatus(progress) {
  var results = h("div");
  var count = h("span", { cls: "small muted", role: "status" });
  var options = [["all", "All requirements"], ["completed", "Completed"], ["in_progress", "In progress"], ["pending", "Pending"]];
  var filter = h("select", { id: "requirements-filter", onchange: function () {
    ROADMAP_FILTER = filter.value;
    update();
  } }, options.map(function (option) { return h("option", { value: option[0], text: option[1] }); }));
  filter.value = ROADMAP_FILTER;

  function update() {
    var rows = (progress.items || []).filter(function (item) { return ROADMAP_FILTER === "all" || item.status === ROADMAP_FILTER; });
    count.textContent = rows.length + " of " + progress.total + " requirements";
    add(clear(results), table([
      { label: "ID", key: "id" }, { label: "Requirement", key: "title" }, { label: "Phase", key: "phase" },
      { label: "Status", get: function (row) {
        var status = REQUIREMENT_STATUS[row.status];
        return pill(status[0], status[1]);
      } },
      { label: "Latest notes", get: function (row) {
        return (row.detail || "").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").replace(/`/g, "");
      } }
    ], rows, { empty: "No requirements match this status." }));
  }

  update();
  return h("section", null, [h("h2", { text: "Requirement status" }),
    h("div", { cls: "status-filter" }, [h("label", { for: "requirements-filter", text: "Show" }), filter, count]), results]);
}

function renderRoadmap(root, st) {
  var p = st.progress;
  add(root, h("h2", { text: "Requirements progress (docs/requirements.md)" }));
  if (!p) { add(root, empty("docs/requirements.md not found.")); return; }
  var bar = h("div", { cls: "progress", role: "progressbar", "aria-label": "Requirements completed",
    "aria-valuenow": p.done, "aria-valuemin": 0, "aria-valuemax": p.total }, h("div"));
  bar.firstChild.style.width = (p.total ? 100 * p.done / p.total : 0) + "%";
  add(root, [h("div", { cls: "grid overview" }, [
    tile("Completed", p.done + " of " + p.total, pct(p.total ? p.done / p.total : 0)),
    tile("In progress", num(p.partial, 0), "Implementation or acceptance is pending"),
    tile("Pending", num(p.pending, 0), "No progress recorded")]), h("div", { cls: "card" }, bar),
    h("h2", { text: "By phase" }),
    table([{ label: "Phase", key: "phase" }, { label: "Completed", num: true, get: function (r) { return r.done + " / " + r.total; } },
      { label: "In progress", num: true, key: "partial" }, { label: "Pending", num: true, key: "pending" }], p.phases),
    renderRequirementStatus(p),
    h("h2", { text: "Review board" }),
    table([{ label: "Seat", key: "seat" }, { label: "Code", key: "code" }, { label: "Member", key: "member" },
      { label: "Skill", key: "skill" }, { label: "Responsible for", key: "role" }], st.board.members || [],
      { empty: "No members yet (docs/board-reviews/MEMBERS.md)." }),
    h("h3", { text: "Reviews" }),
    st.board.reviews && st.board.reviews.length ? h("ul", null, st.board.reviews.map(function (r) { return h("li", { text: r }); })) : empty(st.board.note || "No reviews yet.")]);
}

var RENDER = { today: renderToday, candidates: renderCandidates, orders: renderOrders, performance: renderPerformance, journal: renderJournal,
  calibration: renderCalibration, comparison: renderComparison, swing: renderSwing, board: renderBoard,
  health: renderHealth, settings: renderSettings, storage: renderStorage, roadmap: renderRoadmap };

/* ------------------------------------------------------------ page */
function render() {
  if (!STATE) return;
  var m = STATE.mode.mode, badge = document.getElementById("mode");
  badge.textContent = { paper: "PAPER", shadow: "SHADOW", live: "LIVE, REAL MONEY" }[m] || m;
  badge.className = "mode-badge mode-" + m;
  badge.title = STATE.mode.source;
  document.getElementById("clock").textContent = STATE.session.now + "  " + STATE.session.state;
  var el = clear(document.getElementById("tab-" + TAB));
  try { RENDER[TAB](el, STATE); } catch (e) { add(el, empty("Could not draw this tab: " + e.message)); }
}
function banner(text) {
  var b = document.getElementById("banner");
  b.hidden = !text; b.textContent = text || "";
}
function load() {
  fetch("/api/state", { cache: "no-store" }).then(function (r) {
    return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; });
  }).then(function (j) {
    STATE = j; LAST_OK = new Date();
    banner(j.mode.mode === "live" ? "LIVE mode: orders are real money. This page cannot place, change or approve them." : null);
    if (!(TAB === "settings" && document.activeElement && document.activeElement.closest("#profile-draft-form"))) render();
    document.getElementById("refresh").textContent = "updated " + LAST_OK.toLocaleTimeString();
    schedule(j.meta.refresh_seconds);
  }).catch(function (e) {
    banner("Cannot read the dashboard data (" + e.message + "). Is serve.py still running? Showing the last good data" + (LAST_OK ? " from " + LAST_OK.toLocaleTimeString() : "") + ".");
    schedule(15);
  });
}
function schedule(sec) { clearTimeout(TIMER); TIMER = setTimeout(load, Math.max(5, sec || 10) * 1000); }

document.querySelectorAll(".tabs button").forEach(function (btn) {
  btn.addEventListener("click", function () {
    TAB = btn.getAttribute("data-tab");
    document.querySelectorAll(".tabs button").forEach(function (b) { b.setAttribute("aria-selected", b === btn ? "true" : "false"); });
    document.querySelectorAll(".tab").forEach(function (t) { t.hidden = t.id !== "tab-" + TAB; });
    if (location.hash !== "#" + TAB) history.replaceState(null, "", "#" + TAB);
    render();
  });
});
if (location.hash && RENDER[location.hash.slice(1)]) {
  var pre = document.querySelector('.tabs button[data-tab="' + location.hash.slice(1) + '"]');
  if (pre) pre.click();
}
load();
