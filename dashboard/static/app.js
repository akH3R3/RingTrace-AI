"use strict";
const $ = (id) => document.getElementById(id),
  esc = (s) =>
    String(s ?? "").replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
const shapes = {
  upload: "M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5",
  download: "M12 3v13m-5-5 5 5 5-5M4 16v5h16v-5",
  apps: "M5 3h10l4 4v14H5ZM14 3v6h5M8 12h8m-8 4h6",
  alert: "M12 3 2 20h20ZM12 9v5m0 3v.3",
  network:
    "M9 5a3 3 0 1 0 6 0 3 3 0 1 0-6 0M2 18a3 3 0 1 0 6 0 3 3 0 1 0-6 0M16 18a3 3 0 1 0 6 0 3 3 0 1 0-6 0M11 8l-5 7m7-7 5 7M8 18h8",
  rupee: "M6 4h13M6 9h13M7 4h3a5 5 0 0 1 0 10H7l8 7",
  search: "M3 10a7 7 0 1 0 14 0 7 7 0 1 0-14 0M15 15l6 6",
  expand: "M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6",
  plus: "M12 5v14M5 12h14",
  minus: "M5 12h14",
  close: "M5 5l14 14M19 5 5 19",
  check: "M4 12l5 5L20 6",
  payout: "M2 9l10-6 10 6H2Zm2 9h16M2 21h20M6 12v4m6-4v4m6-4v4",
  device: "M6 3h12v18H6ZM11 18h2",
  sim: "M5 8l5-5h9v18H5ZM9 11h6v6H9Z",
  identity: "M8 8a4 4 0 1 0 8 0 4 4 0 1 0-8 0M5 21v-2a7 6 0 0 1 14 0v2",
  time: "M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M12 7v5l3 2",
  right: "M9 5l7 7-7 7",
  left: "M15 5l-7 7 7-7",
  reset: "M4 9a8 8 0 1 1 0 6M4 4v5h5",
};
const icon = (k) =>
  `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${shapes[k]}"/></svg>`;
const num = (n) => n.toLocaleString("en-IN"),
  money = (n) => "₹" + n.toLocaleString("en-IN", { maximumFractionDigits: 2 });
const short = (s) => (s.length > 12 ? s.slice(0, 5) + "…" + s.slice(-5) : s);
const fmt = (n) => n.toFixed(2),
  id = (r) => r.application_id,
  initials = (s) =>
    s
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((v) => v[0])
      .join("")
      .toUpperCase();
const dateTime = (s) =>
  new Date(s).toLocaleString("en-GB", {
    timeZone: "Asia/Kolkata",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
const tag = (s, k = "gray") => `<span class="tag ${k}">${esc(s)}</span>`;
const empty = (s) => `<div class="empty">${esc(s)}</div>`;
const fields = ["device", "sim", "payout"],
  types = {
    payout: "Payout",
    device: "Device",
    sim: "SIM",
    identity: "Profile links",
  };
const colors = {
  payout: "#6954bb",
  device: "#336dbb",
  sim: "#b87516",
  identity: "#64748b",
};
const sum = (a) => a.reduce((s, r) => s + r.amount, 0);
let causal = false;
let rows = [],
  rings = [],
  lookup = new Map(),
  byRing = new Map(),
  chosen,
  active,
  reviewed = new Set(),
  tab = "rings",
  dataset = "cases",
  file = "",
  scale = 1,
  expanded = false,
  perf = [],
  page = 0,
  q = "",
  filter = "",
  timer;
const message = (s) => {
  clearTimeout(timer);
  $("toast").textContent = s;
  $("toast").hidden = false;
  timer = setTimeout(() => ($("toast").hidden = true), 3800);
};
const modal = (title, html) => {
  $("content").innerHTML =
    `<div class="head between"><h2>${esc(title)}</h2><button aria-label="Close" class="square" data-act="close">${icon("close")}</button></div><div class="pad">${html}</div>`;
  $("dialog").showModal();
};
function entities(list) {
  const result = [];
  for (const k of fields) {
    const sets = new Map();
    for (const r of list) {
      if (!sets.has(r[k])) sets.set(r[k], []);
      sets.get(r[k]).push(r);
    }
    for (const [key, members] of sets)
      if (members.length > 1) result.push({ k, key, members });
  }
  return result.sort((a, b) => b.members.length - a.members.length);
}
function groupRows() {
  lookup = new Map(rows.map((r) => [id(r), r]));
  const grouped = new Map();
  for (const r of rows)
    if (r.review_ring) {
      if (!grouped.has(r.review_ring)) grouped.set(r.review_ring, []);
      grouped.get(r.review_ring).push(r);
    }
  rings = Array.from(grouped, ([key, list]) => {
    const links = entities(list),
      peak = list.reduce((a, b) => (a.score > b.score ? a : b)),
      alerts = list.filter((r) => r.alert).length;
    const type = key.startsWith("P")
      ? "Sparse chain"
      : key.startsWith("B")
        ? "Rapid turnover"
        : !links.length
          ? "Identity variation"
          : links.length > 1
            ? "Linked identifiers"
            : {
                payout: "Payout reuse",
                device: "Shared device",
                sim: "SIM reuse",
              }[links[0].k];
    return { key, list, links, type, peak, alerts, total: sum(list) };
  }).sort(
    (a, b) =>
      b.peak.score - a.peak.score ||
      b.list.length - a.list.length ||
      a.key.localeCompare(b.key),
  );
  rings.forEach((g, i) => (g.label = "RT-" + String(i + 1).padStart(3, "0")));
  byRing = new Map(rings.map((g) => [g.key, g]));
  chosen = rings[0];
  active = chosen?.peak;
}
async function request(path, options) {
  const res = await fetch(path, options);
  const data = await res.json();
  if (!res.ok) throw Error(data.error || "Request failed");
  return data;
}
async function load(key, upload) {
  $("busy").hidden = false;
  try {
    const data = upload
      ? await request("/api/analyze", {
          method: "POST",
          headers: { "X-RingTrace": "analyze" },
          body: upload,
        })
      : await request("/api/" + key);
    rows = data.rows;
    dataset = key;
    file = upload?.name || "";
    reviewed.clear();
    causal = false;
    groupRows();
    if (upload) {
      $("dataset").querySelector('[value="upload"]')?.remove();
      $("dataset").add(new Option("Uploaded file", "upload"));
    } else $("dataset").querySelector('[value="upload"]')?.remove();
    $("dataset").value = key;
    setTab(rings.length ? "rings" : "apps");
  } catch (e) {
    $("dataset").value = dataset;
    message(e.message);
    if (!rows.length)
      $("stage").innerHTML = empty(
        "Could not load applications. Reload this page to try again.",
      );
  } finally {
    $("busy").hidden = true;
  }
}
function stat(k, label, value) {
  return `<div class="stat"><span class="tile">${icon(k)}</span><div><small>${label}</small><strong>${value}</strong></div></div>`;
}
function setTab(next) {
  tab = next;
  page = 0;
  q = "";
  filter = "";
  scale = 1;
  expanded = false;
  document.querySelectorAll("[data-tab]").forEach((b) => {
    b.classList.toggle("on", b.dataset.tab === tab);
    b.setAttribute("aria-pressed", String(b.dataset.tab === tab));
  });
  $("title").textContent = {
    rings: "Ring investigations",
    apps: "Applications",
    metrics: "Detection performance",
  }[tab];
  $("actions").style.display = tab === "metrics" ? "none" : "flex";
  if (tab === "metrics") {
    metrics();
    return;
  }
  $("subtitle").textContent =
    (file || "Synthetic loan applications") +
    "  ·  " +
    dateTime(rows[0].time).slice(0, 6) +
    " – " +
    dateTime(rows.at(-1).time).slice(0, 6) +
    " " +
    rows.at(-1).time.slice(0, 4) +
    "  ·  IST";
  $("stats").innerHTML =
    stat("apps", "Applications", num(rows.length)) +
    stat(
      "alert",
      "Application alerts",
      num(rows.filter((r) => r.alert).length),
    ) +
    stat("network", "Review rings", num(rings.length)) +
    stat(
      "rupee",
      "Amount in rings",
      money(sum(rows.filter((r) => r.review_ring))),
    );
  if (tab === "rings") investigate();
  else applications();
}
const search = (placeholder) =>
  `<label class="search">${icon("search")}<input type="search" id="search" aria-label="${placeholder}" placeholder="${placeholder}"></label>`;
const matches = (r) =>
  [r.name, id(r), ...fields.map((k) => r[k]), r.pin, r.review_ring].some((s) =>
    s.toLowerCase().includes(q),
  );
function controls(update) {
  $("search").oninput = (e) => {
    q = e.target.value.trim().toLowerCase();
    page = 0;
    update();
  };
  $("filter").onchange = (e) => {
    filter = e.target.value;
    page = 0;
    update();
  };
}
function investigate() {
  if (!rings.length) {
    $("stage").innerHTML =
      '<div class="card">' +
      empty(
        "No review rings found. Check Applications for individual alerts.",
      ) +
      "</div>";
    return;
  }
  $("stage").innerHTML =
    `<div class="grid"><aside class="card queueCard"><div class="queueTop"><div class="between"><h2>Review queue</h2><span class="count" id="count"></span></div>${search("Search rings")}<select id="filter" aria-label="Filter rings"><option value="">All rings</option><option value="open">Unreviewed</option><option value="done">Reviewed</option><option value="alerts">With alerts</option><option value="quiet">No alerts</option>${[...new Set(rings.map((g) => g.type))].map((t) => `<option>${t}</option>`).join("")}</select></div><div id="queue" class="queue"></div></aside><div class="stack"><section class="card network" id="network"></section><section class="card timeline" id="timeline"></section></div><aside id="details" class="card detail"></aside></div>`;
  controls(queue);
  queue();
  draw();
}
function queue() {
  const visible = rings.filter(
    (g) =>
      (!filter ||
        filter === g.type ||
        (filter === "open" && !reviewed.has(g.key)) ||
        (filter === "done" && reviewed.has(g.key)) ||
        (filter === "alerts" && g.alerts) ||
        (filter === "quiet" && !g.alerts)) &&
      (!q ||
        g.label.toLowerCase().includes(q) ||
        g.type.toLowerCase().includes(q) ||
        g.list.some(matches)),
  );
  $("count").textContent = visible.length;
  $("queue").innerHTML =
    visible
      .map(
        (g) =>
          `<button data-ring="${g.key}" class="case ${g === chosen ? "on" : ""}" aria-pressed="${g === chosen}"><div class="between"><b>${g.label}</b>${reviewed.has(g.key) ? tag("Reviewed", "green") : g.alerts ? tag(g.alerts + " alert" + (g.alerts === 1 ? "" : "s"), "red") : tag("Review only", "amber")}</div><div class="type">${g.type}</div><div class="between muted"><span>${g.list.length} applications</span><span>${money(g.total)}</span></div></button>`,
      )
      .join("") || empty("No matching rings.");
}
function choose(g, r) {
  chosen = g;
  active = r || g.peak;
  scale = 1;
  causal = false;
  if (tab !== "rings") setTab("rings");
  else {
    queue();
    draw();
  }
  $("queue").querySelector(".on")?.scrollIntoView({ block: "nearest" });
}
function draw() {
  const g = chosen;
  const timeline = causal
    ? [...active.prior_ids.map((i) => lookup.get(i)), active].sort((a, b) =>
        a.ts.localeCompare(b.ts),
      )
    : g.list;
  $("network").classList.toggle("expanded", expanded);
  $("network").innerHTML =
    `<div class="head between"><div><div class="row"><h2>${g.label} · ${g.type}</h2>${reviewed.has(g.key) ? tag("Reviewed", "green") : ""}</div><div class="muted">${g.list.length} applications &nbsp;·&nbsp; ${money(g.total)} requested &nbsp;·&nbsp; ${g.alerts} alerts</div></div><div class="tools">${[
      ["minus", "Zoom out"],
      ["plus", "Zoom in"],
      ["reset", "Fit graph"],
      ["expand", expanded ? "Exit full screen" : "Expand graph"],
    ]
      .map(
        ([k, t]) =>
          `<button data-act="${k}" title="${t}" aria-label="${t}">${icon(k)}</button>`,
      )
      .join(
        "",
      )}</div></div><div class="lens"><div class="seg"><button class="${causal ? "" : "on"}" data-act="reviewMap" aria-pressed="${!causal}">Ring view</button><button class="${causal ? "on" : ""}" data-act="decisionMap" aria-pressed="${causal}">At decision</button></div><small>${causal ? active.prior_ids.length + " earlier links" : "Retrospective links"}</small></div><div id="map" class="map"></div><div class="legend"><span><i class="dot" style="background:#db5659"></i>Alert</span><span><i class="dot" style="background:#899ab1"></i>No alert</span><span><i class="dot" style="background:#007669"></i>Selected</span><span class="muted">Select a node to inspect</span></div>`;
  graph();
  $("timeline").innerHTML =
    `<div class="head between"><h2>${causal ? "Decision timeline" : "Application timeline"}</h2><small>IST · Earliest first</small></div><div class="tablewrap"><table><thead><tr><th>Submitted</th><th>Applicant</th><th>Amount</th><th>Score</th></tr></thead><tbody>${timeline.map((r) => `<tr data-id="${id(r)}" class="${r === active ? "selected" : ""}"><td class="muted">${dateTime(r.time)}</td><td><button class="plain">${esc(r.name)}</button></td><td>${money(r.amount)}</td><td class="score ${r.alert ? "" : "low"}">${fmt(r.score)}</td></tr>`).join("")}</tbody></table></div>`;
  $("details").innerHTML = detail(active, true);
}
function graph() {
  const g = chosen,
    map = $("map");
  if (!map) return;
  const pool = causal
    ? [...active.prior_ids.map((i) => lookup.get(i)), active]
    : g.list;
  if (pool.length === 1) {
    map.innerHTML =
      '<div class="empty"><b>No earlier links</b>Phase 5C found no qualifying earlier connection for ' +
      esc(active.name) +
      ". Switch to Ring view to see later evidence.</div>";
    return;
  }
  const links = causal
      ? entities(pool).filter((e) => e.members.includes(active))
      : [...g.links],
    linked = new Set(links.flatMap((e) => e.members));
  if (linked.size < pool.length)
    links.push({
      k: "identity",
      key: "Profile evidence",
      members: pool.filter((r) => !linked.has(r) || r === active || !causal),
    });
  let list = pool;
  if (g.type === "Sparse chain" && !causal) {
    const ordered = [],
      path = [],
      remaining = new Set(links);
    let node = list.find(
      (r) => links.filter((e) => e.members.includes(r)).length === 1,
    );
    while (node && !path.includes(node)) {
      path.push(node);
      const edge = [...remaining].find((e) => e.members.includes(node));
      if (!edge) break;
      ordered.push(edge);
      remaining.delete(edge);
      node = edge.members.find((v) => v !== node);
    }
    if (path.length === list.length && !remaining.size) {
      list = path
        .filter((_, i) => i % 2 === 0)
        .concat(path.filter((_, i) => i % 2));
      links.splice(0, links.length, ...ordered);
    }
  }
  const many = links.length > 1;
  const W = 600,
    H = Math.max(
      337,
      Math.ceil(list.length / 2) * 74 + 24,
      links.length * 91 + 30,
    );
  const pos = new Map(),
    half = Math.ceil(list.length / 2);
  list.forEach((r, i) => {
    let left = i < half;
    pos.set(r, [
      left ? 104 : 496,
      ((H - 28) * ((left ? i : i - half) + 0.5)) /
        (left ? half : list.length - half) +
        14,
    ]);
  });
  const nodeY = (j) => (H * (j + 0.5)) / links.length;
  let lines = "",
    centers = "",
    nodes = "";
  links.forEach((e, j) => {
    const y = nodeY(j),
      c = colors[e.k];
    for (const r of e.members) {
      const [x, v] = pos.get(r),
        left = x < 300,
        sx = left ? 183 : 417,
        dx = left ? 265 : 335;
      lines += `<path d="M${sx} ${v} C${left ? 233 : 367} ${v},${left ? 222 : 378} ${y},${dx} ${y}" class="link ${r === active ? "activeLine" : ""} ${e.k === "identity" ? "dashed" : ""}"/>`;
    }
    const title =
      e.k === "identity"
        ? "Profile links"
        : many
          ? types[e.k]
          : "Shared " + (e.k === "sim" ? "SIM" : types[e.k].toLowerCase());
    centers += `<g class="vertex" role="button" tabindex="0" data-entity="${j}" aria-label="${title}" transform="translate(300 ${y})"><title>${title} · ${esc(e.key)}</title><circle r="36" fill="${c}" opacity=".09"/><circle class="nodeBox" r="27" fill="${c}" stroke="white" stroke-width="3"/><path transform="translate(-13 -13) scale(1.08)" d="${shapes[e.k]}" stroke="white" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/><rect x="-56" y="33" width="112" height="21" rx="5" fill="#fafcfe"/><text y="47" text-anchor="middle" font-size="13" fill="${c}" font-weight="650">${title}</text>${many ? "" : `<text y="64" fill="#64748b" font-size="11.5" text-anchor="middle">${esc(short(e.key))}</text>`}</g>`;
  });
  for (const r of list) {
    const [x, y] = pos.get(r),
      on = r === active,
      name = r.name.length > 15 ? r.name.slice(0, 14) + "…" : r.name;
    nodes += `<g class="vertex" role="button" tabindex="0" data-id="${id(r)}" aria-label="${esc(r.name)} score ${fmt(r.score)}" transform="translate(${x} ${y})"><title>${esc(r.name)} · ${fmt(r.score)}</title><rect class="nodeBox" x="-80" y="-25" width="160" height="50" rx="10" stroke="${on ? "#008675" : "#ced9e7"}" stroke-width="${on ? 2.3 : 1.3}" fill="${on ? "#e2f7f1" : "white"}"/><circle cx="-57" r="15" fill="${on ? "#007669" : "#edf2fa"}"/><text x="-57" y="4" fill="${on ? "white" : "#425979"}" text-anchor="middle" font-size="11" font-weight="650">${esc(initials(r.name))}</text><text x="-35" y="-4" font-size="12.8" font-weight="620" fill="#192b44">${esc(name)}</text><circle cx="-31" cy="11" r="3.5" fill="${r.alert ? "#db5659" : "#899ab1"}"/><text x="-22" y="15" font-size="11.8" fill="${r.alert ? "#bd3e43" : "#596e89"}">${fmt(r.score)} ${r.alert ? "· Alert" : ""}</text></g>`;
  }
  const fit = Math.min(map.clientWidth - 2, ((map.clientHeight - 6) * W) / H);
  const width =
    scale === 0
      ? fit
      : Math.max(Math.min(map.clientWidth - 2, 425), fit) * scale;
  map.innerHTML = `<svg class="scene" width="${width}" height="${Math.max(map.clientHeight - 5, (width * H) / W)}" viewBox="0 0 ${W} ${H}" role="group" aria-label="Ring relationship graph">${lines + centers + nodes}</svg>`;
  map._links = links;
}
function detail(r, inRing = false) {
  const g = byRing.get(r.review_ring);
  const pair = (k, v) =>
    `<div class="kv"><span>${k}</span><b>${esc(v)}</b></div>`;
  const advice = !g
    ? "Check the original identifiers and linked records before acting."
    : g.type === "Payout reuse"
      ? "Verify account ownership. Check for a legitimate repeat applicant before escalating."
      : g.type === "Identity variation"
        ? "Compare name variants and dates of birth. Rule out spelling corrections."
        : g.type === "Sparse chain"
          ? "Verify each link separately. A shared device can bridge unrelated people."
          : "Check for an assisted service desk or family device before escalating.";
  return `<div class="pad">${inRing ? "<h2>Application detail</h2>" : ""}<div class="person flex"><div class="avatar">${esc(initials(r.name))}</div><div><b>${esc(r.name)}</b><span class="mono">${id(r)}</span></div></div>
 <div class="between"><strong style="font-size:13px">Risk at application</strong>${tag(r.alert ? "Alert" : "No alert", r.alert ? "red" : "gray")}</div>
 <div class="between"><span class="risk" style="color:${r.alert ? "" : "var(--ink)"}">${fmt(r.score)}</span><small>Alert above 0.54</small></div>
 <div class="meter"><div style="width:${r.score * 100}%;background:${r.alert ? "" : "#7991ac"}"></div></div>
 <div class="explain"><strong>Why this score?</strong>${esc(r.explanation)}
 ${r.prior_ids.length ? `<button class="plain" data-prior="${id(r)}">${r.prior_ids.length} earlier link${r.prior_ids.length === 1 ? "" : "s"} ${icon("right")}</button>` : ""}</div>
 ${pair("Requested", money(r.amount))}${pair("Submitted", dateTime(r.time) + " IST")}${pair("Channel", r.channel)}${pair("Date of birth", r.dob)}${pair("PIN code", r.pin)}
 <div class="rule"><h3>Identifiers</h3>${fields.map((k) => `<div class="kv"><span class="flex">${icon(k)}${types[k]}</span><button class="plain mono" data-token="${k}" data-for="${id(r)}">${esc(short(r[k]))}</button></div>`).join("")}</div>
 <div class="rule"><h3>Review guidance</h3>${g ? '<div class="mono">Ring ID · ' + esc(g.key) + "</div>" : ""}<p class="recommend">${advice}</p>
 ${inRing ? `<button class="wide ${reviewed.has(g.key) ? "" : "primary"}" data-act="review">${icon("check")}${reviewed.has(g.key) ? "Reopen ring" : "Mark ring reviewed"}</button>` : g ? `<button class="wide primary" data-ring="${g.key}" data-for="${id(r)}">View ${g.label} ${icon("right")}</button>` : tag("No review ring")}</div></div>`;
}
function applications() {
  $("stage").innerHTML =
    `<section class="card"><div class="head between"><div class="row">${search("Search name, ID or token")}<select id="filter" aria-label="Application filter"><option value="">All applications</option><option value="alert">Alerts only</option><option value="ring">In a review ring</option><option value="later">In ring without alert</option><option value="solo">Alerts outside rings</option></select></div><select id="sort" aria-label="Sort applications"><option>Highest score</option><option>Newest first</option><option>Largest amount</option></select></div><div id="data"></div></section>`;
  controls(table);
  $("sort").onchange = () => {
    page = 0;
    table();
  };
  table();
}
function table() {
  const list = rows.filter(
    (r) =>
      (!q ||
        matches(r) ||
        byRing.get(r.review_ring)?.label.toLowerCase().includes(q)) &&
      (!filter ||
        {
          alert: r.alert,
          ring: r.review_ring,
          later: r.review_ring && !r.alert,
          solo: r.alert && !r.review_ring,
        }[filter]),
  );
  const sort = $("sort").selectedIndex;
  if (sort === 1) list.reverse();
  else
    list.sort((a, b) => (sort === 2 ? b.amount - a.amount : b.score - a.score));
  const start = page * 15;
  $("data").innerHTML = list.length
    ? `<div class="tablewrap"><table><thead><tr><th>Applicant</th><th>Application ID</th><th>Submitted · IST</th><th>Channel</th><th>Amount</th><th>Risk score</th><th>Alert</th><th>Review ring</th></tr></thead><tbody>${list
        .slice(start, start + 15)
        .map(
          (r) =>
            `<tr data-open="${id(r)}"><td><button class="plain">${esc(r.name)}</button></td><td class="mono">${short(id(r))}</td><td>${dateTime(r.time)}</td><td>${r.channel}</td><td>${money(r.amount)}</td><td class="score ${r.alert ? "" : "low"}">${fmt(r.score)}</td><td>${tag(r.alert ? "Alert" : "No alert", r.alert ? "red" : "gray")}</td><td>${byRing.get(r.review_ring)?.label || "—"}</td></tr>`,
        )
        .join(
          "",
        )}</tbody></table></div><div class="head between"><small>${start + 1}–${Math.min(start + 15, list.length)} of ${num(list.length)}</small><div class="tools"><button data-act="prev" aria-label="Previous page" ${!page ? "disabled" : ""}>${icon("left")}</button><button data-act="next" aria-label="Next page" ${start + 15 >= list.length ? "disabled" : ""}>${icon("right")}</button></div></div>`
    : empty("No applications match this search.");
}
async function metrics() {
  $("subtitle").textContent =
    "Recorded internal benchmark · 8 synthetic datasets · 40,000 applications";
  $("stage").innerHTML = empty("Loading benchmark…");
  $("stats").innerHTML = "";
  try {
    if (!perf.length) perf = await request("/api/performance");
  } catch (e) {
    $("stage").innerHTML = empty("Recorded benchmark unavailable.");
    return;
  }
  if (tab !== "metrics") return;
  const get = (m) => perf.filter((x) => x.mode === m),
    avg = (m, k) =>
      get(m).reduce((s, x) => s + Number(x[k]), 0) / get(m).length;
  const pc = (n) => (100 * n).toFixed(2) + "%";
  $("stats").innerHTML =
    stat("apps", "Mean score / 100", fmt(avg("sustained", "score"))) +
    stat(
      "alert",
      "Fixed false positive rate",
      pc(avg("sustained", "fixed_fpr")),
    ) +
    stat("network", "Ring precision", pc(avg("sustained", "ring_precision"))) +
    stat("check", "Ring recall", pc(avg("sustained", "ring_recall")));
  // Seed-to-scenario assignments in evaluation/sustained_check.py.
  const scenario = {
    55201: "Balanced addresses", 55202: "Local addresses",
    55203: "Busy desks", 55204: "Paired lookalikes",
    55205: "Balanced addresses", 55206: "Local addresses",
    55207: "Busy desks", 55208: "Paired lookalikes"
  };
  const names = {
    graph: "Phase 4 graph",
    strict: "Phase 5 strict",
    fast: "Phase 5B fast",
    sustained: "Phase 5C sustained",
  };
  $("stage").innerHTML =
    `<div class="stack"><div class="two"><div class="card pad"><h2>Mean checker score</h2><br>${Object.entries(
      names,
    )
      .map(
        ([m, n]) =>
          `<div class="method"><div class="between"><span>${n}</span><b>${fmt(avg(m, "score"))}</b></div><div class="metricBar"><div style="width:${avg(m, "score")}%;background:${m === "sustained" ? "#008776" : "#91a3bd"}"></div></div></div>`,
      )
      .join(
        "",
      )}</div><div class="card pad"><h2>What the benchmark measures</h2><br><p class="notice">These results come from eight recorded simulations. Uploading a file does not change them. Inference never receives fraud labels.</p><br><p class="notice">The checker sets a new cutoff per file. The operational simulation uses a fixed score above 0.54. Phase 5C caught 53 of 72 burst rings in review, but no burst application crossed the fixed cutoff.</p><br><p class="notice">59 of 88 legitimate lookalikes also appeared in review groups. Verify evidence before taking action.</p></div></div><div class="card"><div class="head"><h2>Phase 5C by scenario</h2></div><div class="tablewrap"><table><thead><tr><th>Scenario</th><th>Seed</th><th>Score</th><th>Recall at 2% FPR</th><th>Ring precision</th><th>Ring recall</th><th>False alerts</th><th>Fixed FPR</th></tr></thead><tbody>${get(
      "sustained",
    )
      .map(
        (r) =>
          `<tr><td>${esc(scenario[r.seed] || r.scenario || "Internal")}</td><td>${esc(r.seed)}</td><td>${fmt(+r.score)}</td><td>${pc(+r.recall_at_2pct_fpr)}</td><td>${pc(+r.ring_precision)}</td><td>${pc(+r.ring_recall)}</td><td>${num(+r.fixed_fp)}</td><td>${pc(+r.fixed_fpr)}</td></tr>`,
      )
      .join("")}</tbody></table></div></div></div>`;
}
function inspectList(title, desc, list) {
  modal(
    title,
    `<p class="notice">${esc(desc)}</p><div class="linkList">${list.map((r) => `<button data-open="${id(r)}">${esc(r.name)}<small>${dateTime(r.time)} · ${fmt(r.score)}</small></button>`).join("")}</div>`,
  );
}
$("help").onclick = () =>
  modal(
    "Reading RingTrace",
    `<p><b>Application alerts</b> use evidence available at submission. A score above 0.54 triggers a review alert. Scores rank risk and do not estimate fraud probability.</p><p><b>Review rings</b> can include later discoveries. Amounts are requested loan totals, not losses. RT numbers are display aliases for this dataset.</p><p>Solid edges show exact shared identifiers. Dashed edges indicate inferred profile membership. At decision limits the graph and timeline to earlier links supplied by the engine. The queue, ring summary and identifier searches cover the full file.</p><p>Review marks stay in this tab until you reload or switch datasets. No lending action is taken.</p>`,
  );
$("dataset").onchange = (e) => load(e.target.value);
$("upload").onclick = () => {
  modal(
    "Analyse a CSV",
    `<p>Choose a synthetic PS-02 applications file with the 11 official columns. Leave labels and metadata out.</p><p class="notice">1–5,000 rows · UTF-8 · up to 8 MiB. Processing stays on this computer. Switching datasets clears review marks.</p><input type="file" id="file" accept=".csv,text/csv" aria-label="Applications CSV"><div id="error" class="error"></div><div class="row right"><button data-act="close">Cancel</button><button class="primary" id="analyse">Run Phase 5C</button></div>`,
  );
  $("analyse").onclick = () => {
    const f = $("file").files[0];
    if (!f || !f.size || f.size > 8388608) {
      $("error").textContent = "Select a non-empty CSV up to 8 MiB.";
      return;
    }
    $("dialog").close();
    load("upload", f);
  };
};
$("download").onclick = () => {
  const csv =
    "application_id,fraud_score,ring_id\r\n" +
    [...rows]
      .sort((a, b) => (id(a) < id(b) ? -1 : id(a) > id(b) ? 1 : 0))
      .map((r) => [id(r), r.score.toFixed(6), r.review_ring].join(","))
      .join("\r\n") +
    "\r\n";
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = "scores.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
document.addEventListener("click", (e) => {
  const el = e.target.closest(
    "[data-tab],[data-act],[data-ring],[data-id],[data-open],[data-entity],[data-token],[data-prior]",
  );
  if (!el) return;
  const d = el.dataset;
  if (d.tab) {
    if (rows.length) {
      causal = false;
      setTab(d.tab);
    }
    return;
  }
  if (d.ring) {
    $("dialog").close();
    if (tab === "rings" && d.for) {
      q = "";
      filter = "";
      $("search").value = "";
      $("filter").value = "";
    }
    choose(byRing.get(d.ring), lookup.get(d.for));
    return;
  }
  if (d.open) {
    const r = lookup.get(d.open);
    modal("Application detail", detail(r));
    return;
  }
  if (d.id) {
    const r = lookup.get(d.id);
    if (!chosen.list.includes(r)) {
      modal("Earlier application", detail(r));
      return;
    }
    active = r;
    const m = $("map"),
      x = m.scrollLeft,
      y = m.scrollTop;
    draw();
    $("map").scrollTo(x, y);
    if (expanded || innerWidth <= 959) modal("Application detail", detail(r));
    return;
  }
  if (d.entity) {
    const v = $("map")._links[Number(d.entity)];
    inspectList(
      types[v.k],
      v.k === "identity"
        ? "Inferred review membership. No single exact identifier connects all profiles."
        : v.key +
            (causal ? " · Earlier evidence" : " · Shared within this ring"),
      v.members,
    );
    return;
  }
  if (d.token) {
    const r = lookup.get(d.for);
    inspectList(
      types[d.token],
      r[d.token] + " · Across all applications",
      rows.filter((a) => a[d.token] === r[d.token]),
    );
    return;
  }
  if (d.prior) {
    inspectList(
      "Earlier evidence",
      "Only applications observed before this decision.",
      lookup.get(d.prior).prior_ids.map((i) => lookup.get(i)),
    );
    return;
  }
  switch (d.act) {
    case "close":
      $("dialog").close();
      break;
    case "review":
      if (reviewed.has(chosen.key)) reviewed.delete(chosen.key);
      else reviewed.add(chosen.key);
      queue();
      draw();
      message("Review status updated for this session.");
      break;
    case "reviewMap":
    case "decisionMap":
      causal = d.act === "decisionMap";
      scale = 1;
      draw();
      break;
    case "expand":
      expanded = !expanded;
      scale = 1;
      draw();
      break;
    case "reset":
      scale = 0;
      graph();
      $("map").scrollTo(0, 0);
      break;
    case "minus":
    case "plus":
      scale = Math.min(
        2.5,
        Math.max(0.6, (scale || 0.8) + (d.act === "plus" ? 0.2 : -0.2)),
      );
      graph();
      break;
    case "next":
    case "prev":
      page += d.act === "next" ? 1 : -1;
      table();
      break;
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && expanded && !$("dialog").open) {
    expanded = false;
    draw();
  }
  if (["Enter", " "].includes(e.key) && e.target.classList.contains("vertex")) {
    e.preventDefault();
    e.target.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  }
});
window.addEventListener("resize", () => {
  if (tab === "rings" && chosen) graph();
});
for (const k of ["upload", "download"])
  $(k).insertAdjacentHTML("afterbegin", icon(k));
load("cases");
