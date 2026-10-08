/* TasMap frontend — drill-down map + five lenses panel. */
"use strict";

const LENS_ORDER = [
  ["geography", "Geography", "Where it is"],
  ["people", "People", "Who lives there"],
  ["businesses", "Businesses", "What trades there"],
  ["challenges", "Challenges", "What's missing"],
  ["opportunities", "Opportunities", "Where the money is"],
];

const state = { level: "island", region: null, suburb: null, street: null, business: null };
let viewSeq = 0;  // every view render takes a ticket; stale renders discard themselves
const ISLAND_VIEW = { center: [-42.05, 146.7], zoom: 7 };
let map, markerLayer, islandCache = null, patternsCache = null;

const $ = (id) => document.getElementById(id);

async function jsonResponse(res) {
  const raw = await res.text();
  let body;
  try { body = JSON.parse(raw); }
  catch (_) { throw new Error(`Server returned an unexpected response (${res.status})`); }
  if (!res.ok || !body.success) throw new Error(body.error || `Request failed (${res.status})`);
  return body.data;
}

async function api(path) {
  try { return await jsonResponse(await fetch(path)); }
  catch (err) {
    if (err instanceof TypeError) throw new Error("Cannot reach TasMap — check the server connection");
    throw err;
  }
}

function stageColor(stage) {
  return { TEACH: "#e4572e", BUILD: "#f4a259", GROW: "#7fb069" }[stage] || "#93a8a4";
}

/* ---------- map ---------- */
function initMap() {
  map = L.map("map", { zoomControl: true, preferCanvas: true })
    .setView(ISLAND_VIEW.center, ISLAND_VIEW.zoom);
  // Esri World Dark Gray Canvas — keyless dark basemap (base + labels).
  // native tiles to z16; Leaflet upscales beyond for deep street drilling.
  const esri = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas";
  const esriAttr = '&copy; <a href="https://www.esri.com">Esri</a> &copy; OpenStreetMap';
  L.tileLayer(esri + "/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}", {
    attribution: esriAttr, maxNativeZoom: 16, maxZoom: 19,
  }).addTo(map);
  L.tileLayer(esri + "/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}", {
    maxNativeZoom: 16, maxZoom: 19, pane: "overlayPane",
  }).addTo(map);
  markerLayer = L.layerGroup().addTo(map);
}

/* ---------- map search (Google-Maps-style) ---------- */
let searchTimer = null, searchSel = -1, searchItems = [];

function searchInput() {
  clearTimeout(searchTimer);
  const q = $("mapsearch").value.trim();
  if (q.length < 2) { closeSearch(); return; }
  searchTimer = setTimeout(() => runSearch(q), 250);
}

let searchSeq = 0;

async function runSearch(q) {
  const seq = ++searchSeq;
  let data;
  try { data = await api(`/api/search?q=${encodeURIComponent(q)}`); }
  catch (_) { return; }
  if (seq !== searchSeq) return;  // a newer search superseded this one
  searchItems = [];
  let html = "";
  if (data.categories && data.categories.length) {
    html += `<div class="sr-head">Categories</div>`;
    data.categories.forEach((c) => {
      const idx = searchItems.length;
      searchItems.push({ type: "cat", name: c.category });
      const mapPart = c.n ? `${c.n} on map` : "";
      const regPart = c.reg_n ? `+${c.reg_n} registered` : "";
      const meta = [mapPart, regPart].filter(Boolean).join(" · ");
      html += `<div class="sr-item" data-i="${idx}" onclick="pickSearch(${idx})">
        <i class="dot" style="background:var(--sea)"></i>
        <span>${c.category}</span>
        <span class="sr-meta">${meta}</span></div>`;
    });
  }
  if (data.mapped.length) {
    html += `<div class="sr-head">On the map</div>`;
    data.mapped.forEach((m) => {
      const idx = searchItems.length;
      searchItems.push({ type: "biz", id: m.id });
      html += `<div class="sr-item" data-i="${idx}" onclick="pickSearch(${idx})">
        <i class="dot" style="background:${stageColor(m.ladder_stage)}"></i>
        <span>${m.name}</span>
        <span class="sr-meta">${m.suburb} · ${m.digital_score}/100</span></div>`;
    });
  }
  if (data.registered.length) {
    html += `<div class="sr-head">Registered — not yet mapped (ABR)</div>`;
    data.registered.forEach((r) => {
      const idx = searchItems.length;
      searchItems.push({ type: "abr", abn: r.abn, pc: r.postcode, jumpable: r.jumpable });
      html += `<div class="sr-item" data-i="${idx}" onclick="pickSearch(${idx})">
        <i class="dot" style="background:#9b5de5"></i>
        <span>${r.name}</span>
        <span class="sr-meta">${r.postcode || "?"} · ABN ${r.abn}</span></div>`;
    });
  }
  if (!html) html = `<div class="sr-empty">No business found for "${q}"</div>`;
  searchSel = -1;
  $("searchresults").innerHTML = html;
  $("searchresults").classList.add("open");
}

async function pickSearch(idx) {
  const item = searchItems[idx];
  if (!item) return;
  closeSearch(true);
  if (item.type === "biz") {
    setActiveView("btn-map");
    $("panel").classList.remove("oracle-wide");
    await openBusiness(item.id);
  } else if (item.type === "cat") {
    setActiveView("btn-map");
    $("panel").classList.remove("oracle-wide");
    await showCategory(item.name);
  } else if (item.type === "abr") {
    setActiveView("btn-map");
    $("panel").classList.remove("oracle-wide");
    await showAbrEntity(item.abn);
  }
}

function searchKeys(ev) {
  const items = [...document.querySelectorAll(".sr-item")];
  if (ev.key === "Escape") { closeSearch(true); return; }
  if (ev.key === "Enter") {
    ev.preventDefault();
    pickSearch(searchSel >= 0 ? searchSel : 0);
    return;
  }
  if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
    ev.preventDefault();
    if (!items.length) return;
    searchSel = ev.key === "ArrowDown"
      ? Math.min(searchSel + 1, items.length - 1)
      : Math.max(searchSel - 1, 0);
    items.forEach((el, i) => el.classList.toggle("sel", i === searchSel));
    items[searchSel].scrollIntoView({ block: "nearest" });
  }
}

function closeSearch(clearInput) {
  $("searchresults").classList.remove("open");
  $("searchresults").innerHTML = "";
  if (clearInput) $("mapsearch").value = "";
  searchSel = -1;
}

document.addEventListener("click", (ev) => {
  if (!ev.target.closest("#searchwrap")) closeSearch(false);
});

/* ---------- high-income companies layer (ATO transparency) ---------- */
let incomeLayer = null, incomeVisible = false;

async function toggleIncome() {
  const btn = $("btn-income");
  if (incomeVisible) {
    map.removeLayer(incomeLayer);
    incomeVisible = false;
    btn.classList.remove("on");
    return;
  }
  if (!incomeLayer) {
    const d = await api("/api/tax_map");
    incomeLayer = L.layerGroup();
    const placed = d.entities.filter((e) => e.lat);
    const maxInc = Math.max(1, ...placed.map((e) => e.total_income || 0));
    placed.forEach((e) => {
      const c = L.circleMarker([e.lat, e.lon], {
        radius: 9 + 24 * Math.sqrt((e.total_income || 0) / maxInc),
        color: "#f4a259", fillColor: "#f4a259", fillOpacity: 0.32, weight: 2,
      });
      c.bindTooltip(`${e.name} — income ${fmtMoney(e.total_income)}, tax ${fmtMoney(e.tax_payable)} (${e.locality || e.postcode})`);
      c.on("click", () => showAbrPostcode(e.postcode));
      incomeLayer.addLayer(c);
    });
  }
  incomeLayer.addTo(map);
  incomeVisible = true;
  btn.classList.add("on");
}

/* ---------- tourism prospects layer (scored operator layer, v1) ---------- */
let prospectLayer = null, prospectVisible = false;

async function toggleProspects() {
  const btn = $("btn-prospects");
  if (prospectVisible) {
    map.removeLayer(prospectLayer);
    prospectVisible = false;
    btn.classList.remove("on");
    return;
  }
  if (!prospectLayer) {
    const d = await api("/api/operators_geo");
    prospectLayer = L.layerGroup();
    const maxOpp = Math.max(1, ...d.operators.map((o) => o.opportunity_score || 0));
    d.operators.forEach((o) => {
      if (!o.lat || o.verification === "closed") return;   // dead venues aren't prospects
      const opp = o.opportunity_score || 0;
      // hotter = higher opportunity (the sell targets); moss ring = sweet spot
      const color = opp >= 60 ? "#e4572e" : opp >= 40 ? "#f4a259" : "#3d8ea9";
      const verified = o.verification === "verified";
      const c = L.circleMarker([o.lat, o.lng], {
        radius: 5 + 11 * (opp / maxOpp),
        color: o.sweet_spot ? "#7fb069" : color,
        fillColor: color, fillOpacity: verified ? 0.75 : 0.4,
        weight: o.sweet_spot ? 3 : 1,
      });
      c.bindTooltip(
        `${o.name} — opp ${opp} · demand ${o.demand_score} · visibility ${o.combined_visibility}` +
        `${o.sweet_spot ? " · sweet spot" : ""}${verified ? " · ✓ verified" : ""}`);
      if (o.business_id) c.on("click", () => openBusiness(o.business_id));
      prospectLayer.addLayer(c);
    });
  }
  prospectLayer.addTo(map);
  prospectVisible = true;
  btn.classList.add("on");
}
window.toggleProspects = toggleProspects;

/* ---------- people flow: population circles + airport arrivals ---------- */
let peopleLayer = null, peopleVisible = false;

async function togglePlanes() {
  const btn = $("btn-planes");
  if (peopleVisible) {
    map.removeLayer(peopleLayer);
    peopleVisible = false;
    btn.classList.remove("on");
    return;
  }
  if (!peopleLayer) {
    peopleLayer = L.layerGroup();
    const [flow, pop] = await Promise.all([
      api("/api/people_flow"), api("/api/population")]);
    // population circles — sized by residents, teal, sit under the planes
    const maxPop = Math.max(1, ...pop.towns.map((t) => t.population));
    pop.towns.forEach((t) => {
      const r = 6 + 34 * Math.sqrt(t.population / maxPop);
      const c = L.circleMarker([t.lat, t.lon], {
        radius: r, color: "#69a297", fillColor: "#69a297",
        fillOpacity: 0.18, weight: 1,
      });
      c.bindTooltip(`${t.town} — ${t.population.toLocaleString()} residents (Census 2021)`);
      c.on("click", () => goSuburb(t.town));
      peopleLayer.addLayer(c);
    });
    // airport markers on top
    flow.airports.forEach((a) => {
      const icon = L.divIcon({ className: "", iconSize: [46, 46],
        html: `<div class="plane-marker">✈</div>` });
      const m = L.marker([a.lat, a.lon], { icon });
      m.bindTooltip(`${a.label} — ${a.latest_pax.toLocaleString()} pax in ${a.latest_ym}` +
        (a.yoy_pct != null ? ` (${a.yoy_pct > 0 ? "+" : ""}${a.yoy_pct}% yoy)` : ""));
      m.on("click", () => showAirport(a.code));
      peopleLayer.addLayer(m);
    });
  }
  peopleLayer.addTo(map);
  peopleVisible = true;
  btn.classList.add("on");
}

async function showAirport(code) {
  const mySeq = ++viewSeq;
  const d = await api("/api/people_flow");
  if (mySeq !== viewSeq) return;
  const a = d.airports.find((x) => x.code === code);
  if (!a) return;
  $("breadcrumb").innerHTML =
    `<a onclick="goIsland()">ISLAND</a><span class="sep">›</span>` +
    `<a onclick="goRegion('${esc(a.region)}')">${a.region.toUpperCase()}</a><span class="sep">›</span>` +
    `<span class="here">✈ ${a.label.toUpperCase()}</span>`;
  const maxPax = Math.max(...a.series.map((s) => s.pax_total));
  const bars = a.series.map((s) =>
    `<div class="bar-row"><span class="lbl">${s.year}-${String(s.month).padStart(2, "0")}</span>
     <span class="bar"><i style="width:${Math.round(100 * s.pax_total / maxPax)}%"></i></span>
     <span class="val" style="width:56px">${Math.round(s.pax_total / 1000)}k</span></div>`).join("");
  $("panel-body").innerHTML = `
    <h2 class="scope">${a.label}</h2>
    <div class="scope-sub">People flow — the customer base arriving by air (BITRE official data)</div>
    <div class="lens" style="display:flex;gap:16px;align-items:center">
      <div class="scorewheel">${(a.rolling_12m / 1e6).toFixed(2)}M<small> passengers / 12 months</small></div>
    </div>
    <div class="lens"><h3><span class="n">✈</span>Latest month (${a.latest_ym})</h3>
      <div class="kv"><span>Total movements</span><b>${a.latest_pax.toLocaleString()}</b></div>
      <div class="kv"><span>Arrivals (customers landing)</span><b>${(a.latest_arrivals || 0).toLocaleString()}</b></div>
      <div class="kv"><span>Year-on-year</span><b>${a.yoy_pct != null ? (a.yoy_pct > 0 ? "+" : "") + a.yoy_pct + "%" : "n/a"}</b></div>
    </div>
    <div class="lens"><h3><span class="n">▦</span>Monthly passengers — last 13 months</h3>${bars}</div>
    <div class="next-step"><b>What this means:</b> every passenger is a potential customer
      for the businesses in ${a.region}. Rising arrivals + invisible local businesses =
      demand landing with nowhere to be found.
      <a style="color:var(--sea);cursor:pointer" onclick="showVisitorFlow()">See where the flow goes →</a></div>`;
  map.setView([a.lat, a.lon], 12);
}

/* ---------- visitor flow model (where the people go) ---------- */
function drawFlowMap(d, region) {
  markerLayer.clearLayers();
  categoryActive = "visitorflow";  // goIsland restores the normal dots
  const maxFlow = Math.max(1, ...d.flows.map((f) => f.visitors));
  d.flows.forEach((f) => {
    const dim = region && f.region !== region;
    const line = L.polyline([f.from, f.to], {
      color: "#f4a259", weight: 1.5 + 9 * (f.visitors / maxFlow),
      opacity: dim ? 0.12 : 0.55,
    });
    line.bindTooltip(`${f.airport === "HOBART" ? "Hobart" : "Launceston"} → ${f.region}: ~${f.visitors.toLocaleString()} visitors/mo`);
    markerLayer.addLayer(line);
  });
  const maxV = Math.max(1, ...d.regions.map((r) => r.est_monthly_visitors));
  d.regions.forEach((r) => {
    if (r.lat == null) return;
    const dim = region && r.region !== region;
    const bubble = L.circleMarker([r.lat, r.lon], {
      radius: 8 + 30 * Math.sqrt(r.est_monthly_visitors / maxV),
      color: "#f4a259", fillColor: "#f4a259",
      fillOpacity: dim ? 0.08 : 0.3, weight: dim ? 0.5 : 2,
    });
    bubble.bindTooltip(`${r.region} — ~${r.est_monthly_visitors.toLocaleString()} visitors/mo · ${r.invisible_visitor_biz} of ${r.visitor_businesses} visitor businesses invisible`);
    bubble.on("click", () => showVisitorFlow(r.region));
    markerLayer.addLayer(bubble);
  });
  d.airports.forEach((a) => {
    const icon = L.divIcon({ className: "", iconSize: [46, 46],
      html: `<div class="plane-marker">✈</div>` });
    const m = L.marker([a.lat, a.lon], { icon });
    m.bindTooltip(a.label);
    m.on("click", () => showAirport(a.code));
    markerLayer.addLayer(m);
  });
  map.setView(ISLAND_VIEW.center, ISLAND_VIEW.zoom);
}

async function showVisitorFlow(region) {
  const mySeq = ++viewSeq;
  const d = await api(`/api/visitor_flow${region ? `?region=${encodeURIComponent(region)}` : ""}`);
  if (mySeq !== viewSeq) return;
  drawFlowMap(d, region);
  $("breadcrumb").innerHTML =
    `<a onclick="goIsland()">ISLAND</a><span class="sep">›</span>` +
    `<span class="here">VISITOR FLOW${region ? " › " + region.toUpperCase() : ""}</span>`;
  const maxV = Math.max(1, ...d.regions.map((r) => r.est_monthly_visitors));
  const rows = d.regions.map((r) =>
    `<div class="bar-row" style="cursor:pointer" onclick="showVisitorFlow('${esc(r.region)}')">
       <span class="lbl" style="width:150px">${r.region}</span>
       <span class="bar"><i style="width:${Math.round(100 * r.est_monthly_visitors / maxV)}%;background:var(--amber)"></i></span>
       <span class="val" style="width:66px">~${(r.est_monthly_visitors / 1000).toFixed(0)}k/mo</span></div>`).join("");
  const pressure = [...d.regions].sort((a, b) => b.visitors_per_business - a.visitors_per_business)
    .slice(0, 3).map((r) =>
      `<div class="kv"><span>${r.region}</span><b>${r.visitors_per_business} visitors per business</b></div>`).join("");
  let focus = "";
  if (region && d.businesses) {
    const inflow = d.regions.find((r) => r.region === region);
    const biz = d.businesses.map((b) =>
      `<div class="rowlink" onclick="openBusiness(${b.id})">
         <span><i class="dot" style="background:${stageColor(b.ladder_stage)}"></i>${b.name}</span>
         <span class="meta">${b.category} · ${b.suburb} · ${b.digital_score}/100</span></div>`).join("");
    focus = `<div class="lens"><h3><span class="n">◎</span>${region}: businesses standing in the flow
        <span style="margin-left:auto;color:var(--amber);font-weight:bold">~${inflow ? inflow.est_monthly_visitors.toLocaleString() : "?"}/mo</span></h3>
      <p class="dim" style="font-size:12px;margin-bottom:8px">${inflow ? inflow.invisible_visitor_biz : "?"} of ${inflow ? inflow.visitor_businesses : "?"} visitor-facing businesses here can't be found online — the flow walks past them. Most invisible first:</p>
      ${biz}</div>`;
  }
  $("panel-body").innerHTML = `
    <h2 class="scope">Where the visitors go</h2>
    <div class="scope-sub">${d.total_monthly_arrivals.toLocaleString()} real air arrivals/month, distributed by tourism-business geography — a transparent model, not tracking</div>
    <div class="lens"><h3><span class="n">≈</span>Estimated monthly visitor exposure — click a region</h3>${rows}</div>
    <div class="lens"><h3><span class="n">▲</span>Highest pressure (visitors per visitor-business)</h3>${pressure}
      <p class="dim" style="font-size:11.5px;margin-top:8px">High pressure + high invisibility = demand walking past businesses that can't be found. As daily snapshots accumulate, the Oracle's trend cards show where this flow is rising.</p></div>
    ${focus}
    <div class="lens" style="background:var(--bg-card)"><p class="dim" style="font-size:12px">${d.note}</p></div>`;
}

/* ---------- state pulse (who's in the state) ---------- */
function drawPulseMap(d) {
  markerLayer.clearLayers();
  categoryActive = "statepulse";  // goIsland restores the normal dots
  d.gateways.forEach((g) => {
    let html, tip;
    if (g.kind === "air") {
      html = `<div class="pulse-card">
        <div class="pc-head">✈ ${g.label.replace(" Airport", "")}</div>
        <div class="pc-in">▲ ${(g.pax_in / 1000).toFixed(1)}k in</div>
        <div class="pc-out">▼ ${(g.pax_out / 1000).toFixed(1)}k out</div>
        <div class="pc-net" style="color:${g.net >= 0 ? "var(--moss)" : "var(--red)"}">net ${g.net >= 0 ? "+" : ""}${(g.net / 1000).toFixed(1)}k</div></div>`;
      tip = `${g.label} — ${g.ym}: ${g.pax_in.toLocaleString()} in, ${g.pax_out.toLocaleString()} out (${g.basis})`;
    } else if (g.kind === "cruise") {
      html = `<div class="pulse-card cruise">
        <div class="pc-head">🚢 Cruise</div>
        <div class="pc-in">~${g.ship_calls} ships</div>
        <div class="pc-out" style="color:var(--ink)">~${(g.passengers / 1000).toFixed(0)}k pax/season</div></div>`;
      tip = `${g.label} — season ${g.season}: ~${g.ship_calls} calls, ~${g.passengers.toLocaleString()} day-visitors (${g.basis})`;
    } else {
      html = `<div class="pulse-card ferry">
        <div class="pc-head">⛴ Ferry</div>
        <div class="pc-out" style="color:var(--ink)">~${(g.passengers_per_year / 1000).toFixed(0)}k pax/yr</div></div>`;
      tip = `${g.label} — ~${g.passengers_per_year.toLocaleString()} passengers/year (${g.basis})`;
    }
    const icon = L.divIcon({ className: "", iconSize: [110, 10], html });
    const m = L.marker([g.lat, g.lon], { icon });
    m.bindTooltip(tip);
    if (g.kind === "cruise") m.on("click", () => goSuburb("Battery Point / Salamanca"));
    else if (g.kind === "air") m.on("click", () => showAirport(g.code));
    else m.on("click", () => goSuburb("Devonport"));
    markerLayer.addLayer(m);
  });
  map.setView(ISLAND_VIEW.center, ISLAND_VIEW.zoom);
}

async function showStatePulse() {
  const mySeq = ++viewSeq;
  const d = await api("/api/state_pulse");
  if (mySeq !== viewSeq) return;
  drawPulseMap(d);
  $("breadcrumb").innerHTML =
    `<a onclick="goIsland()">ISLAND</a><span class="sep">›</span><span class="here">STATE PULSE — who's in Tasmania</span>`;
  const maxAbs = Math.max(1, ...d.flow.series.map((s) => Math.abs(s.net)));
  const bars = d.flow.series.map((s) => {
    const w = Math.round(48 * Math.abs(s.net) / maxAbs);
    const pos = s.net >= 0;
    return `<div class="bar-row"><span class="lbl">${s.ym}</span>
      <span class="bar" style="background:none;display:flex;justify-content:center">
        <i style="width:${w}%;background:${pos ? "var(--moss)" : "var(--red)"};border-radius:4px"></i></span>
      <span class="val" style="width:66px;color:${pos ? "var(--moss)" : "var(--red)"}">${pos ? "+" : ""}${(s.net / 1000).toFixed(1)}k</span></div>`;
  }).join("");
  const purp = Object.entries(d.reference.purpose_split.value).map(([k, v]) =>
    `<div class="kv"><span>${k}</span><b>${v}%</b></div>`).join("");
  const cruise = d.reference.cruise_hobart.value;
  $("panel-body").innerHTML = `
    <h2 class="scope">State Pulse</h2>
    <div class="scope-sub">Arrivals vs departures, locals vs visitors — computed from official data, reference figures cited</div>
    <div class="lens"><h3><span class="n">⇅</span>Net people flow by month (air) — computed, BITRE</h3>
      ${bars}
      <div class="kv" style="margin-top:8px"><span>Rolling 12 months</span>
        <b>${d.flow.annual_in.toLocaleString()} in · ${d.flow.annual_out.toLocaleString()} out (net ${d.flow.annual_net >= 0 ? "+" : ""}${d.flow.annual_net.toLocaleString()})</b></div>
      <p class="dim" style="font-size:11.5px;margin-top:6px">Green = more people arriving than leaving (holiday influx); red = net exodus. December fills the state, January empties it.</p></div>
    <div class="lens"><h3><span class="n">◐</span>Locals vs visitors — an average day</h3>
      <div class="kv"><span>Residents (Census 2021)</span><b>${d.share.residents.toLocaleString()}</b></div>
      <div class="kv"><span>Visitors in the state (derived avg.)</span><b>~${d.share.daily_visitors.toLocaleString()} (${d.share.visitor_share_pct}%)</b></div>
      <p class="dim" style="font-size:11.5px;margin-top:6px">${d.share.method}</p></div>
    <div class="lens"><h3><span class="n">🧳</span>The typical visitor — TVS published summary</h3>
      <div class="kv"><span>${d.reference.visitors_per_year.label}</span><b>${d.reference.visitors_per_year.value.toLocaleString()}</b></div>
      <div class="kv"><span>${d.reference.avg_stay_nights.label}</span><b>${d.reference.avg_stay_nights.value} nights</b></div>
      ${purp}
      <p class="dim" style="font-size:11px;margin-top:6px">${d.reference.visitors_per_year.source}</p></div>
    <div class="lens"><h3><span class="n">🚢</span>Cruise ships — Hobart</h3>
      <div class="kv"><span>Ship calls (season ${cruise.season})</span><b>~${cruise.ship_calls}</b></div>
      <div class="kv"><span>Passengers</span><b>~${cruise.passengers.toLocaleString()}</b></div>
      <p class="dim" style="font-size:11.5px;margin-top:6px">${d.reference.cruise_hobart.source}
        <a style="color:var(--sea);cursor:pointer" onclick="goSuburb('Battery Point / Salamanca')">→ see the waterfront businesses they walk past</a></p></div>
    <div class="lens" style="background:var(--bg-card)"><p class="dim" style="font-size:12px">
      Computed figures update monthly with BITRE; reference figures are published
      official summaries entered with citation — verify before quoting externally.
      Live booking/engagement data (Booking.com, taxis, tours) is commercial and
      not publicly available; TasMap models with what is real and says so.</p></div>`;
}

/* ---------- category view (like "plumbers" on Google Maps) ---------- */
let allMarkers = [];
let categoryActive = null;

async function showCategory(name) {
  const mySeq = ++viewSeq;
  const data = await api(`/api/category?name=${encodeURIComponent(name)}`);
  if (mySeq !== viewSeq) return;
  categoryActive = name;
  state.level = "island"; state.region = state.suburb = state.street = state.business = null;
  drawMarkers(data.markers);
  // purple dashed bubbles: registered-but-unmapped businesses of this
  // category, at postcode resolution
  const reg = data.registered || { total: 0, postcodes: [], sample: [] };
  if (reg.postcodes.length) {
    markerLayer.addLayer(bubbleGroup(reg.postcodes, {
      latlng: (pc) => [pc.lat, pc.lon],
      size: (pc) => pc.n,
      span: 22,
      style: { color: "#9b5de5", fillColor: "#9b5de5", fillOpacity: 0.22,
               weight: 1.5, dashArray: "4 3" },
      tip: (pc) => `${pc.postcode} ${pc.locality} — ${pc.n} registered ` +
                   `${name}${pc.n > 1 ? "s" : ""}, not yet mapped`,
      click: (pc) => showAbrPostcode(pc.postcode),
    }));
  }
  $("breadcrumb").innerHTML =
    `<a onclick="goIsland()">ISLAND</a><span class="sep">›</span>` +
    `<span class="here">CATEGORY: ${name.toUpperCase()}</span>`;
  const rows = data.businesses.map((b) =>
    `<div class="rowlink" onclick="openBusiness(${b.id})">
       <span><i class="dot" style="background:${stageColor(b.ladder_stage)}"></i>${b.name}</span>
       <span class="meta">${b.suburb} · ${b.digital_score}/100</span></div>`).join("");
  const more = data.total > data.businesses.length
    ? `<p class="dim" style="font-size:12px;margin-top:6px">Showing ${data.businesses.length} of ${data.total} — the most invisible first.</p>` : "";
  const regRows = reg.sample.map((r) =>
    `<div class="sig" style="cursor:pointer" onclick="showAbrEntity('${r.abn}')">
       <a>${r.name}</a><span class="sector-tag">${r.postcode} · ABN ${r.abn}</span></div>`).join("");
  const regSection = reg.total ? `
    <div class="lens"><h3><span class="n">◌</span>Registered ${name}s — on no map at all
      <span style="margin-left:auto;color:#b98ee8;font-weight:bold">${reg.total.toLocaleString()}</span></h3>
      <p class="dim" style="font-size:12px;margin-bottom:8px">Inferred from their registered
      names (ABR). Purple bubbles show where they are, to postcode precision.</p>
      ${regRows}${reg.total > reg.sample.length ? `<p class="dim" style="font-size:11px;margin-top:6px">…and ${(reg.total - reg.sample.length).toLocaleString()} more.</p>` : ""}</div>` : "";
  $("panel-body").innerHTML = `
    <h2 class="scope">${name}</h2>
    <div class="scope-sub">${data.total} on the map · ${reg.total.toLocaleString()} more registered (ABR) · <a style="color:var(--sea);cursor:pointer" onclick="goIsland()">show all businesses</a></div>
    ${data.total ? renderLenses(data.lenses) : ""}
    ${data.total ? `<div class="lens"><h3><span class="n">▤</span>On the map (most invisible first)</h3>${rows}${more}</div>` : ""}
    ${regSection}`;
  const lats = data.markers.map((m) => m.lat).concat(reg.postcodes.map((p) => p.lat));
  const lons = data.markers.map((m) => m.lon).concat(reg.postcodes.map((p) => p.lon));
  if (lats.length > 1) {
    map.fitBounds([[Math.min(...lats), Math.min(...lons)], [Math.max(...lats), Math.max(...lons)]],
      { padding: [40, 40], maxZoom: 13 });
  }
}

/* ---------- ABR registered layer (postcode bubbles) ---------- */
let abrLayer = null, abrVisible = false;

async function toggleAbrLayer() {
  const btn = $("btn-abr-layer");
  if (abrVisible) {
    map.removeLayer(abrLayer);
    abrVisible = false;
    btn.classList.remove("on");
    return;
  }
  if (!abrLayer) {
    const data = await api("/api/abr_layer");
    abrLayer = bubbleGroup(data.postcodes, {
      latlng: (p) => [p.lat, p.lon],
      size: (p) => p.unmapped_count,
      base: 8, span: 34,
      style: { color: "#9b5de5", fillColor: "#9b5de5", fillOpacity: 0.25,
               weight: 1.5, dashArray: "4 3" },
      tip: (p) => `${p.postcode} ${p.locality} — ` +
                  `${p.unmapped_count.toLocaleString()} registered, not yet mapped`,
      click: (p) => showAbrPostcode(p.postcode),
    });
  }
  abrLayer.addTo(map);
  abrVisible = true;
  btn.classList.add("on");
}

async function showAbrPostcode(pc) {
  const mySeq = ++viewSeq;
  const d = await api(`/api/abr_postcode?pc=${pc}`);
  if (mySeq !== viewSeq) return;
  const meta = d.postcode;
  $("breadcrumb").innerHTML =
    `<a onclick="goIsland()">ISLAND</a><span class="sep">›</span>` +
    `<span class="here">POSTCODE ${meta.postcode} — REGISTERED, NOT YET MAPPED</span>`;
  const typeRows = d.entity_types.slice(0, 6).map((t) =>
    `<div class="kv"><span>${t.entity_type}</span><b>${t.n.toLocaleString()}</b></div>`).join("");
  const names = d.sample.map((s) =>
    `<div class="sig"><a>${s.display_name}</a>
     <span class="sector-tag">${s.entity_type || ""} · ABN ${s.abn}</span></div>`).join("");
  $("panel-body").innerHTML = `
    <h2 class="scope">${meta.postcode} · ${meta.locality}</h2>
    <div class="scope-sub">${meta.town || ""} — ${meta.region || ""}</div>
    <div class="lens"><h3><span class="n">◌</span>The dark part of the map</h3>
      <div class="kv"><span>Registered &amp; trading (GST-active)</span><b>${meta.unmapped_count.toLocaleString()}</b></div>
      <p class="dim" style="margin-top:6px">These businesses exist in the Australian
      Business Register but have no shopfront on OpenStreetMap and no link to a
      mapped record — tradies, professional services, home businesses. The ABR
      publishes postcode only, so this bubble is placed at the postcode centroid.
      Field verification turns these into precise map records.</p></div>
    <div class="lens"><h3><span class="n">▦</span>By entity type</h3>${typeRows}</div>
    <div class="lens"><h3><span class="n">▤</span>Sample (first ${d.sample.length} of ${meta.unmapped_count.toLocaleString()}, A–Z)</h3>${names}</div>`;
  map.setView([meta.lat, meta.lon], 12);
}

let openNowOnly = false;

function toggleOpenNow() {
  openNowOnly = !openNowOnly;
  const btn = $("btn-opennow");
  btn.classList.toggle("on", openNowOnly);
  if (allMarkers.length && !categoryActive) drawMarkers(allMarkers);
  const shown = markerLayer.getLayers().length;
  if (openNowOnly) btn.textContent = `🕑 open now (${shown})`;
  else btn.textContent = "🕑 open now";
}

// One delegated tooltip and one delegated click for the whole layer, instead
// of binding both to each of 31,000 markers. Measured on the live map:
// 674ms to draw with per-marker tooltip + handler, 199ms without -- the
// wiring, not the drawing, was the cost. The marker's data rides on the layer.
let sharedTip = null;

function drawMarkers(markers) {
  markerLayer.clearLayers();
  const batch = [];
  for (const m of markers) {
    if (openNowOnly && openStatus(m.opening_hours).open !== true) continue;
    const colour = stageColor(m.ladder_stage);
    const dot = L.circleMarker([m.lat, m.lon], {
      radius: 5.5, color: colour, fillColor: colour,
      fillOpacity: 0.75, weight: 1,
    });
    dot.biz = m;                       // read by the delegated handlers
    batch.push(dot);
  }
  const group = L.featureGroup(batch);
  group.on("click", (e) => {
    const m = e.layer && e.layer.biz;
    if (m) openBusiness(m.id);
  });
  group.on("mouseover", (e) => {
    const m = e.layer && e.layer.biz;
    if (!m) return;
    const os = openStatus(m.opening_hours);
    const openDot = os.open === true ? " · 🟢 open" : (os.open === false ? " · 🔴 closed" : "");
    if (!sharedTip) sharedTip = L.tooltip({ sticky: true });
    sharedTip.setContent(`${m.name} · ${m.digital_score}/100${openDot}`)
             .setLatLng(e.latlng);
    map.openTooltip(sharedTip);
  });
  group.on("mouseout", () => { if (sharedTip) map.closeTooltip(sharedTip); });
  markerLayer.addLayer(group);
}

/* Proportional bubbles with ONE tooltip and ONE click handler for the set.
 *
 * Every bubble layer used to call bindTooltip() and on("click") per bubble,
 * which creates a tooltip object and a listener for each one. At 110 postcode
 * bubbles that is 220 objects built before the first frame, repeated on every
 * view switch. Leaflet already reports which child layer an event came from,
 * so the whole set needs one of each. `size` returns the value the area is
 * proportional to; radius uses sqrt so area, not radius, tracks the count. */
function bubbleGroup(items, { latlng, size, style, tip, click, base = 7, span = 26 }) {
  const values = items.map(size);
  const maxN = Math.max(1, ...values);
  const group = L.featureGroup(items.map((item, i) => {
    const bubble = L.circleMarker(latlng(item), {
      radius: base + span * Math.sqrt(values[i] / maxN), ...style,
    });
    bubble.item = item;                  // read by the delegated handlers
    return bubble;
  }));
  if (tip) {
    group.on("mouseover", (e) => {
      const item = e.layer && e.layer.item;
      if (!item) return;
      if (!sharedTip) sharedTip = L.tooltip({ sticky: true });
      sharedTip.setContent(tip(item)).setLatLng(e.latlng);
      map.openTooltip(sharedTip);
    });
    group.on("mouseout", () => { if (sharedTip) map.closeTooltip(sharedTip); });
  }
  if (click) {
    group.on("click", (e) => {
      const item = e.layer && e.layer.item;
      if (item) click(item);
    });
  }
  return group;
}

/* ---------- opening-hours: parse common OSM syntax, compute open-now ---- */
const DAY_IDX = { su: 0, mo: 1, tu: 2, we: 3, th: 4, fr: 5, sa: 6 };
const DAY_ABBR = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"];

// Returns {open: bool|null, label: str} — null when hours can't be parsed
// (e.g. "24/7", "by appointment", month-scoped rules we don't expand).
function openStatus(hours) {
  if (!hours || !hours.trim()) return { open: null, label: "" };
  const h = hours.trim();
  if (/24\s*\/\s*7|24 hours|Mo-Su 00:00-24:00/i.test(h))
    return { open: true, label: "Open 24/7" };
  // reject anything with month names or PH/keywords we don't expand
  if (/jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|ph|appointment|"/i.test(h))
    return { open: null, label: h };
  const now = new Date();
  const dow = now.getDay();            // 0=Sun
  const mins = now.getHours() * 60 + now.getMinutes();
  let matchedToday = false, isOpen = false;
  for (const rule of h.split(";")) {
    const m = rule.trim().match(/^([A-Za-z, -]+?)\s+(\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}(?:\s*,\s*\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2})*)$/);
    if (!m) continue;
    const days = expandDays(m[1]);
    if (!days.includes(dow)) continue;
    matchedToday = true;
    for (const span of m[2].split(",")) {
      const t = span.trim().match(/(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})/);
      if (!t) continue;
      let a = +t[1] * 60 + +t[2], b = +t[3] * 60 + +t[4];
      if (b === 0) b = 1440;                    // 24:00 / 00:00 end = midnight
      if (b < a) b += 1440;                     // wraps past midnight
      if (mins >= a && mins < b) isOpen = true;
    }
  }
  if (!matchedToday) return { open: false, label: "Closed today" };
  return { open: isOpen, label: isOpen ? "Open now" : "Closed now" };
}

function expandDays(spec) {
  const out = [];
  for (const part of spec.split(",")) {
    const range = part.trim().toLowerCase().match(/^([a-z]{2})\s*-\s*([a-z]{2})$/);
    if (range && range[1] in DAY_IDX && range[2] in DAY_IDX) {
      let a = DAY_IDX[range[1]], b = DAY_IDX[range[2]];
      for (let i = 0; i < 7; i++) { out.push(a); if (a === b) break; a = (a + 1) % 7; }
    } else {
      const d = part.trim().toLowerCase().slice(0, 2);
      if (d in DAY_IDX) out.push(DAY_IDX[d]);
    }
  }
  return out;
}

function hoursBadge(hours) {
  const s = openStatus(hours);
  if (s.open === null) return "";
  const col = s.open ? "var(--moss)" : "var(--red)";
  return `<span style="color:${col};font-weight:700">● ${s.label}</span>`;
}

/* ---------- rendering helpers ---------- */
function lensCard(idx, title, sub, innerHtml) {
  return `<div class="lens"><h3><span class="n">${idx}</span>${title}
    <span style="margin-left:auto;font-weight:normal;letter-spacing:0;color:var(--ink-dim);text-transform:none">${sub}</span></h3>${innerHtml}</div>`;
}

function renderLenses(lenses) {
  const g = lenses.geography, b = lenses.businesses, c = lenses.challenges, o = lenses.opportunities;
  const maxSector = Math.max(1, ...(b.by_sector.map((s) => s.count)));
  const sectorBars = b.by_sector.slice(0, 6).map((s) =>
    `<div class="bar-row"><span class="lbl">${s.sector}</span>
     <span class="bar"><i style="width:${Math.round(100 * s.count / maxSector)}%"></i></span>
     <span class="val">${s.count}</span></div>`).join("");

  return [
    lensCard(1, "Geography", "where it is",
      `<div class="kv"><span>Businesses mapped</span><b>${g.businesses_mapped}</b></div>
       <div class="kv"><span>Sectors trading</span><b>${g.sectors}</b></div>`),
    lensCard(2, "People", "who lives there",
      (lenses.people.population
        ? `<div class="kv"><span>${lenses.people.population_label}</span>
           <b>${lenses.people.population.toLocaleString()}</b></div>` : "")
      + (lenses.people.airports
        ? lenses.people.airports.map((a) =>
            `<div class="kv"><span>✈ ${a.label} (${a.latest_ym})</span>
             <b>${a.latest_pax.toLocaleString()} pax ${a.yoy_pct != null ? `· ${a.yoy_pct > 0 ? "+" : ""}${a.yoy_pct}% yoy` : ""}</b></div>`).join("")
          + `<div class="kv"><span>Rolling 12-month arrivals+departures</span>
             <b>${lenses.people.airports.reduce((s, a) => s + a.rolling_12m, 0).toLocaleString()}</b></div>
             <p class="dim" style="font-size:11px;margin-top:6px">${lenses.people.note}
             · <a style="color:var(--sea);cursor:pointer" onclick="showVisitorFlow()">where do they go? →</a>
             · <a style="color:var(--sea);cursor:pointer" onclick="showStatePulse()">state pulse →</a></p>`
        : `<p class="dim">${lenses.people.note}</p>`)),
    lensCard(3, "Businesses", "what trades there",
      sectorBars + `<div class="kv" style="margin-top:6px"><span>Avg digital score</span><b>${b.avg_digital_score}/100</b></div>`),
    lensCard(4, "Challenges", "what's missing",
      `<div class="kv"><span>Invisible — no website</span><b>${c.invisible_no_website.count} (${c.invisible_no_website.pct}%)</b></div>
       <div class="kv"><span>No opening hours online</span><b>${c.no_opening_hours.count} (${c.no_opening_hours.pct}%)</b></div>`),
    lensCard(5, "Opportunities", "where the money is",
      `<div class="kv"><span>TEACH candidates (free audit)</span><b>${o.ladder.TEACH}</b></div>
       <div class="kv"><span>BUILD candidates ($300–1.2k)</span><b>${o.ladder.BUILD}</b></div>
       <div class="kv"><span>GROW clients ($400+/mo)</span><b>${o.ladder.GROW}</b></div>`),
  ].join("");
}

function renderBreadcrumb() {
  const parts = [`<a onclick="goIsland()">ISLAND</a>`];
  if (state.region) {
    parts.push(state.level === "region"
      ? `<span class="here">${state.region.toUpperCase()}</span>`
      : `<a onclick="goRegion('${esc(state.region)}')">${state.region.toUpperCase()}</a>`);
  }
  if (state.suburb) {
    parts.push(state.level === "suburb" && !state.business
      ? `<span class="here">${state.suburb.toUpperCase()}</span>`
      : `<a onclick="goSuburb('${esc(state.suburb)}')">${state.suburb.toUpperCase()}</a>`);
  }
  if (state.street) {
    parts.push(state.level === "street" && !state.business
      ? `<span class="here">${state.street.toUpperCase()}</span>`
      : `<a onclick="goStreet('${esc(state.suburb)}','${esc(state.street)}')">${state.street.toUpperCase()}</a>`);
  }
  if (state.business) parts.push(`<span class="here">${state.business.name.toUpperCase()}</span>`);
  $("breadcrumb").innerHTML = parts.join(`<span class="sep">›</span>`);
}

function esc(s) { return String(s).replace(/'/g, "\\'").replace(/"/g, "&quot;"); }

/* ---------- views ---------- */
async function goIsland() {
  const mySeq = ++viewSeq;
  state.level = "island";
  state.region = state.suburb = state.street = state.business = null;
  if (categoryActive) {
    categoryActive = null;
    if (allMarkers.length) drawMarkers(allMarkers);  // restore the full map
  }
  const data = islandCache || (islandCache = await api("/api/island"));
  const patterns = patternsCache || (patternsCache = await api("/api/patterns"));
  if (mySeq !== viewSeq) return;  // user navigated elsewhere while we loaded
  renderBreadcrumb();

  const regionRows = data.regions.map((r) =>
    `<div class="rowlink" onclick="goRegion('${esc(r.region)}')">
       <span>${r.region}</span>
       <span class="meta">${r.businesses} biz · avg ${r.avg_score}</span></div>`).join("");

  const patternRows = patterns.patterns.slice(0, 5).map((p) =>
    `<div class="pattern"><span class="sev">${Math.round(p.severity * 100)}%</span> — ${p.signal}</div>`).join("")
    || `<p class="dim">No patterns yet — seed more data.</p>`;

  $("panel-body").innerHTML = `
    <h2 class="scope">${data.lenses.scope}</h2>
    <div class="scope-sub">One living map. Click a region, a dot, or drill from here.</div>
    ${renderLenses(data.lenses)}
    <div class="lens"><h3><span class="n">⚙</span>Engine — patterns found</h3>${patternRows}</div>
    <div class="lens"><h3><span class="n">▤</span>Drill down — regions</h3>${regionRows}</div>`;
  map.setView(ISLAND_VIEW.center, ISLAND_VIEW.zoom);
  updateStats(data, patterns);
}

async function goRegion(name) {
  const mySeq = ++viewSeq;
  state.level = "region"; state.region = name;
  state.suburb = state.street = state.business = null;
  const data = await api(`/api/region?name=${encodeURIComponent(name)}`);
  if (mySeq !== viewSeq) return;
  renderBreadcrumb();
  const townRows = data.towns.map((t) =>
    `<div class="rowlink" onclick="goSuburb('${esc(t.suburb)}')">
       <span>${t.suburb}</span>
       <span class="meta">${t.businesses} biz · avg ${t.avg_score}</span></div>`).join("");
  $("panel-body").innerHTML = `
    <h2 class="scope">${name}</h2>
    <div class="scope-sub">Region level — the same five lenses, one step closer.</div>
    ${renderLenses(data.lenses)}
    <div class="lens"><h3><span class="n">▤</span>Drill down — towns</h3>${townRows}</div>`;
  const lats = data.towns.map((t) => t.lat), lons = data.towns.map((t) => t.lon);
  if (lats.length) {
    map.fitBounds([[Math.min(...lats), Math.min(...lons)], [Math.max(...lats), Math.max(...lons)]],
      { padding: [40, 40], maxZoom: 11 });
  }
}

async function goSuburb(name) {
  const mySeq = ++viewSeq;
  state.level = "suburb"; state.suburb = name; state.street = state.business = null;
  const data = await api(`/api/suburb?name=${encodeURIComponent(name)}`);
  if (mySeq !== viewSeq) return;
  if (data.region) state.region = data.region;
  renderBreadcrumb();
  const streetRows = data.streets.map((s) =>
    `<div class="rowlink" onclick="goStreet('${esc(name)}','${esc(s.street)}')">
       <span>${s.street}</span>
       <span class="meta">${s.businesses} biz · avg ${s.avg_score}</span></div>`).join("");
  $("panel-body").innerHTML = `
    <h2 class="scope">${name}</h2>
    <div class="scope-sub">Suburb level — the same five lenses, sharper focus ·
      <a style="color:var(--sea)" href="/report?type=town&name=${encodeURIComponent(name)}" target="_blank">⎙ report ↗</a></div>
    ${renderLenses(data.lenses)}
    <div class="lens"><h3><span class="n">▤</span>Drill down — streets</h3>${streetRows}</div>`;
  const first = data.streets[0];
  if (first && first.lat) map.setView([first.lat, first.lon], 16);
}

async function goStreet(suburb, street) {
  const mySeq = ++viewSeq;
  state.level = "street"; state.suburb = suburb; state.street = street; state.business = null;
  const data = await api(`/api/street?suburb=${encodeURIComponent(suburb)}&street=${encodeURIComponent(street)}`);
  if (mySeq !== viewSeq) return;
  renderBreadcrumb();
  const bizRows = data.businesses.map((b) =>
    `<div class="rowlink" onclick="openBusiness(${b.id})">
       <span><i class="dot" style="background:${stageColor(b.ladder_stage)}"></i>${b.name}</span>
       <span class="meta">${b.digital_score}/100 · ${b.ladder_stage}</span></div>`).join("");
  $("panel-body").innerHTML = `
    <h2 class="scope">${street}</h2>
    <div class="scope-sub">${suburb} — sorted so the most invisible come first.</div>
    ${renderLenses(data.lenses)}
    <div class="lens"><h3><span class="n">▤</span>Businesses on this street</h3>${bizRows}</div>`;
  const first = data.businesses[0];
  if (first) map.setView([first.lat, first.lon], 18);
}

async function openBusiness(id) {
  const mySeq = ++viewSeq;
  const data = await api(`/api/business?id=${id}`);
  if (mySeq !== viewSeq) return;
  const b = data.business;
  window.__lastBiz = b;
  state.level = "business"; state.business = b;
  state.region = b.region || state.region;
  state.suburb = b.suburb; state.street = b.street || "(street unknown)";
  renderBreadcrumb();

  const opps = b.opportunities.length
    ? b.opportunities.map((o) => `<div class="opp">⚠ ${o}</div>`).join("")
    : `<p class="dim">No gaps found — this one is a GROW candidate.</p>`;

  const nextStep = {
    TEACH: "<b>Next step — TEACH (free):</b> show the owner exactly where they're invisible and what it costs them. Builds the trust that opens the door.",
    BUILD: "<b>Next step — BUILD ($300–$1,200):</b> fill the gaps — website, Google profile, photos. A fast win they can feel.",
    GROW: "<b>Next step — GROW ($400+/mo):</b> strong presence already. Offer the monthly engine: content, ads, patterns.",
  }[b.ladder_stage];

  $("panel-body").innerHTML = `
    <h2 class="scope">${b.name}</h2>
    <div class="scope-sub">${b.category} · ${b.sector} · ${b.street || "street unknown"}, ${b.suburb}</div>
    <span class="stage-tag stage-${b.ladder_stage}">${b.ladder_stage}</span>
    <div class="lens" style="display:flex;align-items:center;gap:16px">
      <div class="scorewheel">${b.digital_score}<small>/100 digital score</small></div>
    </div>
    <div class="lens"><h3><span class="n">✓</span>What the map knows</h3>
      <div class="kv"><span>Website</span><b>${b.website
        ? `<a href="${b.website.startsWith("http") ? b.website : "https://" + b.website}" target="_blank" rel="noopener" style="color:var(--sea)">${b.website.replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, "")} ↗</a>`
        : "—"}</b></div>
      <div class="kv"><span>Phone</span><b>${b.phone ? `<a href="tel:${b.phone}" style="color:var(--sea)">${b.phone}</a>` : "—"}</b></div>
      <div class="kv"><span>Opening hours ${hoursBadge(b.opening_hours)}</span><b style="font-size:11.5px">${b.opening_hours || "—"}</b></div>
      ${b.hours_on_google != null ? `<div class="kv"><span>Hours on Google ${b.google_checked ? `<small style="color:var(--ink-dim)">checked ${b.google_checked}</small>` : ""}</span><b style="color:${b.hours_on_google ? "var(--moss)" : "var(--red)"}">${b.hours_on_google ? "✓ listed" : "✗ not listed"}${b.hours_on_google && b.google_status ? ` <small style="color:var(--ink-dim);font-weight:normal">(${b.google_status})</small>` : ""}</b></div>` : ""}
      <div class="kv"><span>Email</span><b>${b.email ? `<a href="mailto:${b.email}" style="color:var(--sea)">${b.email}</a>` : "—"}</b></div>
      ${(() => { try {
        const s = JSON.parse(b.socials || "[]")
          .filter((u) => !/\/(\d+|pages?|sharer|plugins)\/?$/i.test(u))
          .filter((u, i, arr) => arr.findIndex((x) =>
            x.includes("facebook") === u.includes("facebook")) === i);
        return s.length ? `<div class="kv"><span>Social</span><b>${s.map((u) =>
          `<a href="${u}" target="_blank" rel="noopener" style="color:var(--sea)">${u.includes("facebook") ? "Facebook" : "Instagram"} ↗</a>`).join(" · ")}</b></div>` : ""; }
        catch (_) { return ""; } })()}
    </div>
    <div class="lens"><h3><span class="n">$</span>Hidden opportunities</h3>${opps}</div>
    <div class="next-step">${nextStep}</div>
    <div class="lens"><h3><span class="n">✚</span>Record health <a href="/methodology.html" target="_blank" style="margin-left:auto;color:var(--sea);font-weight:normal;letter-spacing:0;text-transform:none">methodology ↗</a></h3>
      <div class="kv"><span>Freshness (SLA 6 months)</span><b>${b.freshness_score ?? 0}/100</b></div>
      <div class="kv"><span>Opportunity vs peers</span><b>${b.opportunity_score ?? 0}/100</b></div>
      <div class="kv"><span>Entity ID</span><b style="font-size:11px">${b.entity_id || "—"}</b></div>
      <div class="kv"><span>ABN (ABR spine)</span><b>${b.abn ? `${b.abn} <small style="color:var(--ink-dim)">via ${b.abn_match || "exact"}</small>` : "unmatched"}</b></div>
      ${b.locality && b.locality !== b.suburb ? `<div class="kv"><span>Official locality (Overture)</span><b>${b.locality}${b.postcode ? " " + b.postcode : ""}</b></div>` : (b.postcode ? `<div class="kv"><span>Postcode</span><b>${b.postcode}</b></div>` : "")}
      ${b.brand ? `<div class="kv"><span>Brand</span><b>${b.brand}</b></div>` : ""}
      <div class="kv"><span>Field verified</span><b>${b.verified_at || "never"}</b></div>
      <div class="kv"><span>${data.chain ? "Chain" : "Competitors in town"}</span><b>${data.chain || data.competitors_same_town}</b></div>
      <div style="margin-top:10px"><b style="font-size:11px;letter-spacing:1px;color:var(--ink-dim)">PIPELINE${data.crm ? ` — ${data.crm.stage.toUpperCase()} since ${data.crm.updated_at.slice(0, 10)}` : ""}</b>
        <div style="margin-top:4px">${CRM_STAGES.map((s) =>
          `<button class="act-btn${data.crm && data.crm.stage === s ? "" : " ghost"}" style="margin-top:4px" onclick="setCrm(${b.id}, '${s}')">${s}</button>`).join("")}</div>
        <input id="crm-note" placeholder="note / next action" style="width:100%;margin-top:6px;padding:6px 8px;background:var(--bg);border:1px solid var(--line);border-radius:6px;color:var(--ink);font-size:12px">
        <input id="crm-date" placeholder="next date YYYY-MM-DD" style="width:100%;margin-top:4px;padding:6px 8px;background:var(--bg);border:1px solid var(--line);border-radius:6px;color:var(--ink);font-size:12px">
        ${data.crm && data.crm.note ? `<p class="dim" style="font-size:11.5px;margin-top:4px">latest: ${data.crm.note}</p>` : ""}
      </div>
      <a class="act-btn" style="text-decoration:none;display:inline-block" href="/audit?biz=${b.id}" target="_blank">◎ Open shareable audit</a>
      <button class="act-btn" onclick="markVerified(${b.id})">✓ Mark field-verified</button>
      <button class="act-btn ghost" onclick="toggleClaim()">✎ Suggest an update (owner)</button>
      <div id="claim-form" style="display:none;margin-top:8px">
        <input id="cf-website" placeholder="website">
        <input id="cf-phone" placeholder="phone">
        <input id="cf-hours" placeholder="opening hours">
        <button class="act-btn" onclick="submitClaim(${b.id})">Submit for review</button>
      </div>
      <div id="act-msg" class="dim" style="font-size:12px;margin-top:6px"></div>
      ${data.provenance.length ? `<div style="margin-top:8px;font-size:11.5px;color:var(--ink-dim)">
        ${data.provenance.map((p) => `<div>· ${p.created_at} — ${p.source}: ${p.method}</div>`).join("")}</div>` : ""}
    </div>`;
  map.setView([b.lat, b.lon], 18);
}

async function postJSON(path, body) {
  try {
    return await jsonResponse(await fetch(path, { method: "POST",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }));
  } catch (err) {
    if (err instanceof TypeError) throw new Error("Cannot reach TasMap — check the server connection");
    throw err;
  }
}

async function markVerified(id) {
  try {
    await postJSON("/api/verify", { business_id: id, outcome: "confirmed via dashboard" });
    islandCache = null;
    await openBusiness(id);
  } catch (err) { $("act-msg").textContent = "Error: " + err.message; }
}

function toggleClaim() {
  const f = $("claim-form");
  f.style.display = f.style.display === "none" ? "block" : "none";
}

async function submitClaim(id) {
  try {
    const changes = {
      website: $("cf-website").value, phone: $("cf-phone").value,
      opening_hours: $("cf-hours").value,
    };
    await postJSON("/api/claim", { business_id: id, changes, submitted_by: "owner-portal" });
    $("act-msg").textContent = "Submitted — a human reviews it before it changes the record (FR-21).";
    $("claim-form").style.display = "none";
  } catch (err) { $("act-msg").textContent = "Error: " + err.message; }
}

/* The header counters describe the whole island, not whichever view is open,
 * so they must not depend on goIsland() having run -- opening the page
 * straight at #view=startups left all four showing a dash. */
async function loadHeaderStats() {
  try {
    const [island, patterns] = await Promise.all([
      api("/api/island"), api("/api/patterns"),
    ]);
    updateStats(island, patterns);
  } catch (err) {
    // The counters are context, not the page. If they fail the map still works.
  }
}

function updateStats(islandData, patterns) {
  const l = islandData.lenses;
  $("stat-total").textContent = l.geography.businesses_mapped;
  $("stat-invisible").textContent = l.challenges.invisible_no_website.pct + "%";
  $("stat-patterns").textContent = patterns.total ?? patterns.patterns.length;
  $("stat-score").textContent = l.businesses.avg_digital_score;
}

/* ---------- oracle view ---------- */
let oracleCache = null;

function fmtMoney(n) {
  if (n == null) return "—";
  if (n >= 1e9) return "$" + (n / 1e9).toFixed(2) + "b";
  if (n >= 1e6) return "$" + (n / 1e6).toFixed(1) + "m";
  return "$" + Math.round(n / 1e3) + "k";
}

function predCard(p) {
  const chain = p.causal_chain.map((s) => `<li>${s}</li>`).join("");
  const votes = Object.entries(p.agent_votes || {}).map(
    ([k, v]) => `<span class="vote">${k}: <b>${Math.round(v * 100)}%</b></span>`).join("");
  const openBtn = p.kind === "spend_lead" && p.business_id
    ? ` <a style="color:var(--sea);cursor:pointer" onclick="showMap();openBusiness(${p.business_id})">→ open on map</a>` : "";
  return `<div class="pred">
    <div class="head">
      <span class="kind kind-${p.kind}">${p.kind.replace("_", " ")}</span>
      <span class="subject">${p.subject}</span>
      <span class="conf">${Math.round(p.confidence * 100)}%</span>
    </div>
    <div class="detail">${p.detail}${openBtn}</div>
    <ul class="chain">${chain}</ul>
    <div class="votes">${votes}</div>
  </div>`;
}

async function showOracle() {
  const mySeq = ++viewSeq;
  setActiveView("btn-oracle");
  $("panel").classList.add("oracle-wide");
  $("breadcrumb").innerHTML = `<span class="here">ORACLE — what the engine sees</span>`;
  let decay = null;
  try { decay = await api("/api/web_decay"); } catch (_) {}
  let data;
  try {
    data = oracleCache || (oracleCache = await api("/api/oracle"));
    if (mySeq !== viewSeq) return;
  } catch (err) {
    $("panel-body").innerHTML = `<div class="lens"><h3>⚠ Oracle not run yet</h3>
      <p>Run <code>python -m oracle.run</code> from the tasmap folder, then reload.</p>
      <p class="dim">${err.message}</p></div>`;
    return;
  }

  const byKind = (k) => data.predictions.filter((p) => p.kind === k);
  const sectorPreds = [...byKind("funding"), ...byKind("sector_growth")].slice(0, 6);
  const hidden = byKind("hidden").slice(0, 5);
  const leads = byKind("spend_lead").slice(0, 10);
  const collapse = byKind("discovery_collapse").slice(0, 8);

  const sigRows = data.signals.slice(0, 15).map((s) =>
    `<div class="sig"><span class="src-tag">${s.source.toUpperCase()}</span>
      <a href="${s.url || "#"}" target="_blank" rel="noopener">${s.title}</a>
      ${s.sector_hint ? `<span class="sector-tag">→ ${s.sector_hint}</span>` : ""}
    </div>`).join("") || `<p class="dim">No signals collected yet.</p>`;

  const taxRows = data.tax.length
    ? `<table class="tax"><tr><th>Entity</th><th>Total income</th><th>Tax paid</th></tr>` +
      data.tax.map((t) =>
        `<tr><td>${t.name}</td><td class="num">${fmtMoney(t.total_income)}</td>
         <td class="num">${fmtMoney(t.tax_payable)}</td></tr>`).join("") + `</table>
      <button class="act-btn" onclick="showHighIncomeOnMap()">⌖ Show high-income entities on the map</button>
      <p class="dim" style="margin-top:6px;font-size:11px">ATO Corporate Tax Transparency ${data.tax[0].year} — large corporates only (that's all the ATO publishes). Small-business tax data is not public.</p>`
    : `<p class="dim">Tax data not loaded — run the oracle without --skip-tax.</p>`;
  const trendPreds = byKind("trend").slice(0, 5);

  const sigChart = B(Object.entries(data.signal_counts || {})
      .map(([k, v]) => ({ label: k, value: v })),
    { limit: 6, empty: "No signals collected yet." });
  const kindChart = B(["trend", "sector", "hidden", "spend_lead", "collapse"]
      .map((k) => ({ label: k.replace("_", " "), value: byKind(k).length }))
      .filter((r) => r.value),
    { limit: 6, empty: "No predictions open." });

  $("panel-body").innerHTML = `
    <h2 class="scope">The Oracle</h2>
    <div class="scope-sub">Every prediction is written down with a check date and graded
      when it arrives${data.last_run ? ` · last auto-run ${data.last_run}` : ""}.</div>
    <div class="kpis">
      ${kpi(data.predictions.length, "open predictions")}
      ${kpi((data.signal_counts && data.signal_counts.news) || 0, "news signals watched")}
      ${kpi((data.signal_counts && data.signal_counts.grants) || 0, "grant signals")}
      ${kpi(decay ? (100 * decay.rate).toFixed(1) + "%" : null,
            "websites measured dead", decay ? "" : "")}
    </div>
    ${tabify("ora", [
      { name: "Measured", html: `${decay ? `
        <div class="lens" style="border-color:var(--moss)">
          <h3><span class="n">◉</span>Tasmania's dead-website rate</h3>
          <div class="kv"><span>Business websites we fetched ourselves</span><b>${decay.observable.toLocaleString()}</b></div>
          <div class="kv"><span>Found dead, parked or 404</span><b style="color:var(--red)">${decay.dead.toLocaleString()}</b></div>
          <div class="kv"><span>Decay rate (95% CI)</span><b>${(100*decay.rate).toFixed(1)}% [${(100*decay.ci_low).toFixed(1)}–${(100*decay.ci_high).toFixed(1)}%]</b></div>
          <div class="kv"><span>Implied statewide</span><b>${decay.implied_low.toLocaleString()}–${decay.implied_high.toLocaleString()} businesses</b></div>
          <p class="dim" style="font-size:11.5px;margin-top:7px">First-hand measurement, not
            a model — ${decay.blocked_from_view} sites we were blocked from viewing are
            excluded rather than assumed dead. ${decay.caveat}</p></div>` : ""}
        <div class="lens"><h3><span class="n">!</span>Discovery collapse — proven-dead sites in real demand</h3>
          <p class="dim" style="font-size:11.5px;margin-bottom:7px">We fetched each of these
            ourselves and it did not load. Falsifiable: re-fetch at the check date.</p>
          ${collapse.map(predCard).join("") || '<p class="dim">None — run <code>python -m operators.collect</code> to measure sites.</p>'}</div>` },
      { name: "Predictions", html: `
        <div class="lens"><h3><span class="n">▦</span>What is open, by kind</h3>${kindChart}</div>
        <div class="lens"><h3><span class="n">↗</span>Trends — where the future is moving</h3>
          ${trendPreds.length ? trendPreds.map(predCard).join("")
            : '<p class="dim">Trends unlock as daily snapshots accumulate — the system records history every morning and predicts from real deltas, never from guesses.</p>'}</div>
        <div class="lens"><h3><span class="n">⚡</span>Sector calls</h3>
          ${sectorPreds.map(predCard).join("") || '<p class="dim">No sector calls yet.</p>'}</div>
        <div class="lens"><h3><span class="n">◈</span>Hidden opportunities</h3>
          ${hidden.map(predCard).join("") || '<p class="dim">None surfaced this cycle.</p>'}</div>` },
      { name: "Warm leads", html: `
        <div class="lens"><h3><span class="n">$</span>Most likely to spend</h3>
          ${leads.map(predCard).join("") || '<p class="dim">Run the oracle first.</p>'}</div>` },
      { name: "Signals", html: `
        <div class="lens"><h3><span class="n">▦</span>Signals collected, by source</h3>${sigChart}</div>
        <div class="lens"><h3><span class="n">◉</span>Live signal feed</h3>${sigRows}</div>` },
      { name: "Tax", html: `
        <div class="lens"><h3><span class="n">₮</span>Highest tax payers anchored in Tasmania</h3>
          ${taxRows}</div>` },
    ])}`;
  wireTabs($("panel-body"));
}

function setActiveView(btn) {
  ["btn-map", "btn-oracle", "btn-council", "btn-startups", "btn-sectors",
   "btn-market", "btn-pipeline", "btn-ecosystem", "btn-sources",
   "btn-accuracy"].forEach((b) => {
    const el = document.getElementById(b);
    if (el) el.classList.toggle("active", b === btn);
  });
  // A view that takes the map over -- startup bubbles, visitor-flow lines,
  // the high-income layer -- records that in categoryActive. Only goIsland
  // undid it, so leaving Startups for any other view left its green bubbles
  // sitting under the new panel, labelling the map with the wrong thing.
  // Every view passes through here, and the ones that own the map draw
  // theirs immediately after, so this is the one place it belongs.
  if (categoryActive) {
    categoryActive = null;
    if (allMarkers.length) drawMarkers(allMarkers);
  }
}

/* ---------- CRM pipeline (FR-27) ---------- */
const CRM_STAGES = ["contacted", "quoted", "won", "lost"];
const CRM_COLORS = { contacted: "var(--sea)", quoted: "var(--amber)",
                     won: "var(--moss)", lost: "var(--red)" };

async function showPipeline() {
  const mySeq = ++viewSeq;
  setActiveView("btn-pipeline");
  $("panel").classList.add("oracle-wide");
  $("breadcrumb").innerHTML = `<span class="here">PIPELINE — the deals board</span>`;
  const d = await api("/api/pipeline");
  if (mySeq !== viewSeq) return;
  const due = d.due.map((r) =>
    `<div class="rowlink" onclick="openBusiness(${r.business_id})">
       <span><i class="dot" style="background:${CRM_COLORS[r.stage]}"></i>${r.name}</span>
       <span class="meta">${r.next_action || "follow up"} · due ${r.next_date}</span></div>`).join("")
    || `<p class="dim">Nothing due. Set next-action dates on businesses to build the cadence.</p>`;
  const cols = CRM_STAGES.map((s) => {
    const items = d.by_stage[s].slice(0, 12).map((r) =>
      `<div class="rowlink" onclick="openBusiness(${r.business_id})">
         <span>${r.name}</span><span class="meta">${r.suburb} · ${r.digital_score}/100</span></div>`).join("")
      || `<p class="dim" style="font-size:12px">empty</p>`;
    return `<div class="lens"><h3><span class="n" style="background:${CRM_COLORS[s]}">${d.counts[s]}</span>${s.toUpperCase()}</h3>${items}</div>`;
  }).join("");
  const stageChart = B(CRM_STAGES.map((s) => ({ label: s, value: d.counts[s] })),
    { limit: 6, empty: "No deals in the pipeline yet." });
  $("panel-body").innerHTML = `
    <h2 class="scope">Pipeline</h2>
    <div class="scope-sub">Won and lost outcomes feed the oracle's propensity scoring,
      so this board is training data as well as a deals list.</div>
    <div class="kpis">
      ${kpi(d.counts.contacted + d.counts.quoted, "active deals")}
      ${kpi(d.counts.won, "won")}
      ${kpi(d.counts.lost, "lost")}
      ${kpi(d.win_rate == null ? null : d.win_rate + "%", "win rate")}
    </div>
    ${tabify("pip", [
      { name: "Due now", html: `
        <div class="lens" style="border-color:var(--amber)">
          <h3><span class="n">⏰</span>Due now</h3>${due}</div>` },
      { name: "Board", html: cols },
      { name: "By stage", html: `
        <div class="lens"><h3><span class="n">▦</span>Where the deals sit</h3>${stageChart}</div>` },
    ])}`;
  wireTabs($("panel-body"));
}

async function setCrm(bizId, stage) {
  const note = $("crm-note") ? $("crm-note").value.trim() : "";
  const nextDate = $("crm-date") ? $("crm-date").value.trim() : "";
  try {
    await postJSON("/api/crm", { business_id: bizId, stage, note,
      next_action: note ? note.slice(0, 60) : null, next_date: nextDate || null });
    await openBusiness(bizId);
  } catch (err) { $("act-msg").textContent = "Error: " + err.message; }
}

/* ---------- market view: Tasmania 1/2/3 tiers, demand leaks, premium
   proxy, supply pipeline (the consumer-tier + only-optimize layers) ---- */
let marketCache = null;
async function showMarket() {
  const mySeq = ++viewSeq;
  setActiveView("btn-market");
  $("panel").classList.add("oracle-wide");
  $("breadcrumb").innerHTML = `<span class="here">MARKET — tiers, leaks &amp; supply</span>`;
  let seg, prem, sup;
  try {
    [seg, prem, sup] = marketCache || (marketCache = await Promise.all([
      api("/api/segments"), api("/api/premium_index"), api("/api/supply_pipeline")]));
  } catch (err) {
    $("panel-body").innerHTML = `<div class="lens"><p class="dim">${err.message}</p></div>`;
    return;
  }
  if (mySeq !== viewSeq) return;

  const segRow = (s) =>
    `<div class="rowlink" onclick="goSuburb('${esc(s.town)}')">
       <span>${s.town}</span>
       <span class="meta">${s.composite} · ${s.visitor_share_pct}% visitor economy ·
         ${s.businesses} businesses${s.low_confidence ? " · low sample" : ""}</span></div>`;
  const tierLens = (tier, tag, blurb) => {
    const rows = seg.segments.filter((s) => s.tier === tier).slice(0, 8);
    const total = seg.segments.filter((s) => s.tier === tier).length;
    return `<div class="lens"><h3><span class="n">${tag}</span>${tier} — ${blurb}
        <span class="meta">(${total} towns)</span></h3>
      ${rows.map(segRow).join("") || '<p class="dim">none</p>'}</div>`;
  };

  const leakRows = seg.leaks.map((l) =>
    `<tr onclick="goSuburb('${esc(l.town)}')" style="cursor:pointer">
       <td>${l.town}</td><td>${l.tier}</td>
       <td class="num">${l.invisible} / ${l.of_visitor_businesses}</td>
       <td class="num">${l.leak_score}</td></tr>`).join("");

  const solid = prem.towns.filter((t) => !t.low_confidence);
  const premList = (rows) => rows.map((t) =>
    `<div class="rowlink" onclick="goSuburb('${esc(t.town)}')">
       <span>${t.town}</span>
       <span class="meta">index ${t.index} · ${t.fnb_total} F&amp;B</span></div>`).join("");

  const supRows = sup.pipeline.slice(0, 10).map((e) =>
    `<tr><td>${e.url ? `<a href="${e.url}" target="_blank" rel="noopener">${e.title}</a>` : e.title}</td>
       <td>${e.town || "—"}</td><td class="num">${e.rooms_est ?? "—"}</td>
       <td class="num">${e.spillover ? e.spillover.jobs_model : "—"}</td></tr>`).join("");

  // Charts for the three lists that carry comparable numbers. Every one of
  // these is a PROXY, not a measurement, so each chart says so beside itself
  // rather than leaving the caveat to a note at the bottom of the page.
  const leakChart = B(seg.leaks.map((l) => ({
      label: l.town, value: l.leak_score,
      note: `${l.invisible}/${l.of_visitor_businesses}${l.low_confidence ? " low conf." : ""}`,
    })), { tone: "warn", limit: 12, empty: "No demand leaks computed." });
  const premChart = B(solid.slice(0, 10).map((t) => ({
      label: t.town, value: t.index, note: `${t.fnb_total} F&B` })),
    { limit: 10, empty: "No towns with a solid F&B sample." });
  const valueChart = B(solid.slice(-10).reverse().map((t) => ({
      label: t.town, value: t.index, note: `${t.fnb_total} F&B` })),
    { limit: 10, empty: "No towns with a solid F&B sample." });
  const tierCounts = ["Tasmania 1", "Tasmania 2", "Tasmania 3"].map((t) => ({
    label: t, value: seg.segments.filter((s) => s.tier === t).length }));

  $("panel-body").innerHTML = `
    <h2 class="scope">The market</h2>
    <div class="scope-sub">Consumer tiers, recoverable demand, the affluence proxy and the
      supply pipeline — every computed number from tasmap.db, every model labelled.</div>
    <div class="kpis">
      ${kpi(seg.segments.length, "towns segmented")}
      ${kpi(seg.leaks.length, "towns with demand leaking")}
      ${kpi(solid.length, "towns with a solid F&B sample")}
      ${kpi(sup.totals.entries, "supply-pipeline signals")}
    </div>
    ${tabify("mkt", [
      { name: "Tiers", html: `
        <div class="lens"><h3><span class="n">▦</span>How the 101 towns split</h3>
          ${B(tierCounts, { unit: "towns" })}
          <p class="dim" style="font-size:11px;margin-top:7px">${seg.note}</p></div>
        ${tierLens("Tasmania 1", "①", "consuming towns")}
        ${tierLens("Tasmania 2", "②", "serving towns")}
        ${tierLens("Tasmania 3", "③", "value-led towns")}` },
      { name: "Demand leaks", html: `
        <div class="lens"><h3><span class="n">⌁</span>Optimize here first</h3>
          ${leakChart}
          <p class="dim" style="font-size:11px;margin-top:7px">Leak score ranks invisible
            visitor-economy businesses weighted by the town's tier composite — fix
            findability where the spend is. The count behind each score is printed beside
            it. This is a ranking of opportunity, not a measurement of lost revenue.</p></div>` },
      { name: "Affluence proxy", html: `
        <div class="lens"><h3><span class="n">◆</span>Most premium towns</h3>${premChart}</div>
        <div class="lens"><h3><span class="n">◇</span>Most value-led towns</h3>${valueChart}
          <p class="dim" style="font-size:11px;margin-top:7px">${prem.note}</p></div>` },
      { name: "Supply pipeline", html: `
        <div class="lens"><h3><span class="n">⛏</span>Hospitality developments in the signals</h3>
          <table class="tax"><tr><th>Signal</th><th>Where</th><th>Rooms</th><th>Jobs (model)</th></tr>
          ${supRows || '<tr><td colspan="4" class="dim">no pipeline signals yet — the daily watch fills this</td></tr>'}</table>
          <p class="dim" style="font-size:11px;margin-top:7px">${sup.model_note}</p>
          <p class="dim" style="font-size:11px;margin-top:4px">${sup.source_note}</p></div>` },
      { name: "Method", html: `
        <div class="lens"><h3><span class="n">≣</span>What these numbers are</h3>
          <p class="dim" style="font-size:12px;line-height:1.6">${seg.note}</p>
          <p class="dim" style="font-size:12px;line-height:1.6;margin-top:8px">${prem.note}</p>
          <p class="dim" style="font-size:12px;line-height:1.6;margin-top:8px">${sup.model_note}</p>
          <p class="dim" style="font-size:12px;line-height:1.6;margin-top:8px">${sup.source_note}</p></div>` },
    ])}`;
  wireTabs($("panel-body"));
}

/* ---------- sector in-and-out pages (the 8-layer template) ---------- */
async function showSectors() {
  const mySeq = ++viewSeq;
  setActiveView("btn-sectors");
  $("panel").classList.add("oracle-wide");
  $("breadcrumb").innerHTML = `<span class="here">SECTORS — in-and-out breakdowns</span>`;
  const d = await api("/api/sector_list");
  if (mySeq !== viewSeq) return;
  const rows = d.clusters.map((c) =>
    `<div class="rowlink" onclick="showSector('${c.key}')">
       <span>${c.label}</span>
       <span class="meta">${c.sectors.join(" + ")} · ${c.businesses.toLocaleString()} businesses</span></div>`).join("");
  const total = d.clusters.reduce((n, c) => n + c.businesses, 0);
  $("panel-body").innerHTML = `
    <h2 class="scope">Sector breakdowns</h2>
    <div class="scope-sub">Each sector opens as a dashboard — size, money map, players,
      places, churn and signals — with every number computed or cited.</div>
    <div class="kpis">
      ${kpi(d.clusters.length, "sectors")}
      ${kpi(total.toLocaleString(), "businesses covered")}
      ${kpi(d.clusters[0] ? d.clusters[0].label : null, "largest sector")}
    </div>
    <div class="lens"><h3><span class="n">▦</span>Relative size</h3>
      ${B(d.clusters.map((c) => ({ label: c.label, value: c.businesses })),
          { limit: 12, empty: "No sectors defined." })}</div>
    <div class="lens"><h3><span class="n">▤</span>Pick a sector</h3>${rows}</div>`;
}

/* ---------- sector dashboard ---------- *
 * This view used to render twelve stacked panels — 52 key-value rows and
 * about 7,800 characters in one column, with a headline count styled the
 * same as a methodology note. Everything was present and nothing was
 * findable. It now opens on four figures that answer "how big, how visible,
 * how concentrated, how volatile", and the twelve analytical layers live
 * behind named tabs, in the order a reader actually asks for them.
 *
 * Nothing was deleted: every layer is still here, and the draft ones still
 * carry their warning. They are no longer all shouting at once. */
/** The shared bar chart, resolved late so figure.js load order cannot bite. */
const B = (items, opts) => window.TasFigure.bars(items, opts);

function kpi(value, label, flag) {
  const v = (value === null || value === undefined || value === "")
    ? '<em>not available</em>' : value;
  return `<div class="kpi"><b>${v}</b><span>${label}${
    flag ? ` <i style="color:var(--amber)">${flag}</i>` : ""}</span></div>`;
}

/** Tabs that reveal one pane at a time; the first is open. */
function tabify(host, panes) {
  const live = panes.filter((p) => p.html);
  if (!live.length) return "";
  const bar = live.map((p, i) =>
    `<button role="tab" data-pane="${host}-${i}" aria-selected="${i === 0}">${p.name}</button>`).join("");
  const body = live.map((p, i) =>
    `<div class="tabpane" id="${host}-${i}"${i ? " hidden" : ""}>${p.html}</div>`).join("");
  return `<div class="tabs" role="tablist" data-tabs="${host}">${bar}</div>${body}`;
}

function wireTabs(root) {
  root.querySelectorAll('[role="tablist"]').forEach((bar) => {
    bar.addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-pane]");
      if (!btn) return;
      bar.querySelectorAll("button").forEach((b) => {
        const on = b === btn;
        b.setAttribute("aria-selected", on);
        const pane = root.querySelector("#" + b.dataset.pane);
        if (pane) pane.hidden = !on;
      });
    });
  });
}

async function showSector(key) {
  const mySeq = ++viewSeq;
  const d = await api(`/api/sector?cluster=${encodeURIComponent(key)}`);
  if (mySeq !== viewSeq) return;
  $("breadcrumb").innerHTML =
    `<a onclick="showSectors()">SECTORS</a><span class="sep">›</span>` +
    `<span class="here">${d.cluster.label.toUpperCase()}</span>`;

  // Every list of numbers in this view is drawn as a chart. A column of
  // figures makes a reader do the comparing; a bar does it for them, and the
  // printed value is kept beside each bar so nothing has to be estimated.
  const regions = B(d.size.by_region.map((r) => ({ label: r.region, value: r.n })),
    { limit: 9, empty: "No regional breakdown held." });
  const chainRows = B(d.players.chains.map((c) => ({ label: c.name, value: c.outlets })),
    { unit: "outlets", limit: 8,
      empty: "No multi-outlet chains — these are independent operators." });
  // Share of the sector that cannot be found online, by town. A share is
  // the comparable figure here: 9 of 10 invisible is a worse story than
  // 40 of 400, and a raw count would rank them the other way round.
  const findChart = B(d.findability.worst_towns.map((t) => ({
      label: t.town, value: t.total ? Math.round((t.invisible / t.total) * 100) : null,
      note: `${t.invisible}/${t.total}`,
    })), { unit: "%", tone: "warn", limit: 8, ref: d.findability.invisible_pct,
           refLabel: `sector average ${d.findability.invisible_pct}% invisible`,
           empty: "No town-level findability figures." });
  const chainStages = (d.value_chain || []).map((s) =>
    `<div class="pattern"><b style="color:var(--moss)">${s.stage_order}. ${s.stage}</b> — ${s.description}
     <div class="dim" style="font-size:11.5px;margin-top:2px">↳ ${s.aggregator_note}</div></div>`).join("");
  // LQ is read against 1.0 — the point where a town has exactly its share.
  // The reference line is what makes the chart legible, so it is drawn.
  const lqRows = B(d.lq.map((l) => ({
      label: l.town, value: l.lq,
      note: (l.lq >= 1.25 ? "★" : "") + (l.low_confidence ? " low conf." : ""),
      highlight: l.lq >= 1.25 && !l.low_confidence,
    })), { limit: 10, ref: 1,
           refLabel: "1.0 = the town's fair share of this sector",
           empty: "Not enough data for location quotients." });
  const gapRows = d.gaps.slice(0, 6).map((g) =>
    `<div class="pattern">${g}</div>`).join("") || `<p class="dim">No gaps detected.</p>`;
  const outlierRows = B(d.outliers.map((o) => ({
      label: o.key, value: o.value, note: `z ${o.z}`,
    })), { unit: "%", tone: "warn", limit: 6,
           empty: "No statistical outliers at current thresholds." });
  const leadRows = d.warm_leads.slice(0, 6).map((w) =>
    `<div class="sig"><a>${w.name}</a><span class="sector-tag">${w.suburb}</span></div>`).join("")
    || `<p class="dim">Run the oracle for warm leads.</p>`;
  const seasonal = d.seasonality
    ? `<div class="kv"><span>Peak month</span><b>${d.seasonality.peak}</b></div>
       <div class="kv"><span>Trough month</span><b>${d.seasonality.trough}</b></div>
       <p class="dim" style="font-size:11px;margin-top:6px">${d.seasonality.method}</p>` : "";

  const panes = [
    { name: "Overview", html: `
      <div class="lens"><h3><span class="n">▣</span>What this sector is</h3>
        <p style="font-size:12.5px">${d.cluster.rationale}</p></div>
      <div class="lens"><h3><span class="n">▤</span>Where it trades</h3>${regions}</div>
      <div class="lens"><h3><span class="n">◉</span>Hardest to find online</h3>
        ${findChart}
        <p class="dim" style="font-size:11px;margin-top:7px">Share of the sector's
          businesses in each town with no working website. The count behind each
          share is printed beside it.</p></div>
      ${d.policy ? `<div class="lens"><h3><span class="n">§</span>The official plan</h3>
        <p style="font-size:12.5px">${d.policy.summary}</p>
        <p class="dim" style="font-size:10.5px;margin-top:4px">${d.policy.source}</p></div>` : ""}` },

    { name: "Market", html: !d.market && !chainStages ? "" : `
      ${d.market ? `<div class="lens"><h3><span class="n">$</span>Market size</h3>
        <div class="kv"><span>Visitor spend</span><b style="font-size:12px">${d.market.spend_label}</b></div>
        <div class="kv"><span>Customers</span><b style="font-size:12px">${d.market.visitors_label}</b></div>
        <div class="kv"><span>Spend per customer</span><b style="font-size:12px">${d.market.avg_spend_label}</b></div>
        <p style="font-size:12.5px;margin-top:8px">${d.market.trend_note}</p>
        <p class="dim" style="font-size:10.5px;margin-top:6px">${d.market.source}</p></div>` : ""}
      ${chainStages ? `<div class="lens"><h3><span class="n">⇢</span>Follow one dollar</h3>${chainStages}
        ${d.multiplier_note ? `<p class="dim" style="font-size:11.5px;margin-top:6px">${d.multiplier_note}</p>` : ""}</div>` : ""}
      ${seasonal ? `<div class="lens"><h3><span class="n">◷</span>Seasonality</h3>${seasonal}</div>` : ""}` },

    { name: "Players", html: `
      <div class="lens"><h3><span class="n">⬢</span>Concentration</h3>
        <div class="kv"><span>HHI (${d.players.hhi_note})</span>
          <b>${d.players.hhi} — ${d.players.concentration_label}</b></div>
        ${chainRows}</div>
      ${d.entry_barriers ? `<div class="lens"><h3><span class="n">⊘</span>Barriers to entry</h3>
        <p style="font-size:12.5px">${d.entry_barriers.content}</p></div>` : ""}
      ${d.endowment ? `<div class="lens"><h3><span class="n">◈</span>What cannot be copied</h3>
        <p style="font-size:12.5px">${d.endowment.content}</p></div>` : ""}` },

    { name: "Places", html: `
      <div class="lens"><h3><span class="n">◎</span>Where it clusters — location quotient</h3>
        ${lqRows}
        <p class="dim" style="font-size:11px;margin-top:6px">LQ &gt; 1.25 ★ = genuine
          specialization. Small towns flagged low-confidence (LQ unstable under
          ~4,100 residents).</p></div>
      ${d.ladder ? `<div class="lens"><h3><span class="n">🪜</span>The value ladder</h3>
        ${d.ladder.headline ? `<p style="font-size:13px">${d.ladder.headline}</p>` : ""}
        <div style="margin-top:6px"><b style="font-size:11px;letter-spacing:1px;color:var(--ink-dim)">ASSET + BEDS, NO EXPERIENCE DINING (COUNTRY)</b>
          ${d.ladder.beds_no_experience.filter((x) => !x.metro_artifact).map((x) =>
            `<div class="kv"><span>${x.town}</span><b>${x.attractions} attractions · ${x.beds} beds · 0 experience dining</b></div>`).join("")}</div>
        <div style="margin-top:6px"><b style="font-size:11px;letter-spacing:1px;color:var(--ink-dim)">ATTRACTIONS, NO MAPPED BEDS (COUNTRY, TOP 6)</b>
          ${d.ladder.asset_no_beds.filter((x) => !x.metro_artifact).slice(0, 6).map((x) =>
            `<div class="kv"><span>${x.town}</span><b>${x.attractions} attractions, 0 beds</b></div>`).join("")}</div>
        <p class="dim" style="font-size:10.5px;margin-top:6px">${d.ladder.tours_note}</p>
        ${d.ladder.notes.map((n) => `<p class="dim" style="font-size:10.5px">· ${n}</p>`).join("")}</div>` : ""}` },

    { name: "Churn", html: !d.churn ? "" : `
      <div class="lens"><h3><span class="n">⇄</span>The register breathing</h3>
        <p style="font-size:13px">${d.churn.headline}</p>
        <div class="kv"><span>Churn ratio (out ÷ in)</span><b>${d.churn.churn_ratio}</b></div>
        <div class="kv"><span>${d.churn.fabric.cluster} fabric: registered &lt;36 months</span>
          <b>${d.churn.fabric.young} of ${d.churn.fabric.matched} (${d.churn.fabric.young_pct}%)</b></div>
        ${d.churn.outflow_by_category ? `<div style="margin-top:10px"><b style="font-size:11px;letter-spacing:1px;color:var(--ink-dim)">TOP CLOSURES BY CATEGORY (12M)</b>
          ${B(d.churn.outflow_by_category.map((c) => ({ label: c.category, value: c.n })),
              { tone: "warn", limit: 8, empty: "No cancellations recorded." })}</div>`
          : `<p class="dim" style="font-size:11.5px">${d.churn.outflow_note}</p>`}
        ${d.churn.notes.map((n) => `<p class="dim" style="font-size:10.5px;margin-top:4px">· ${n}</p>`).join("")}</div>` },

    { name: "Signals", html: `
      <div class="lens"><h3><span class="n">◬</span>Gaps</h3>${gapRows}</div>
      <div class="lens"><h3><span class="n">⚠</span>Statistical outliers</h3>${outlierRows}
        <p class="dim" style="font-size:11.5px;margin-top:8px">${d.shift_share.note}</p></div>
      ${d.demand_codes ? `<div class="lens"><h3><span class="n">✎</span>Demand codes — who decides
        <span class="flag">draft · judgement, not queries</span></h3>
        <p style="font-size:12.5px">${d.demand_codes.who_decides}</p>
        <div style="margin-top:6px"><b style="font-size:11px;letter-spacing:1px;color:var(--ink-dim)">THE CODES</b>
          ${d.demand_codes.codes.map((c) => `<p style="font-size:12px;margin:3px 0">· ${c}</p>`).join("")}</div>
        <div style="margin-top:6px"><b style="font-size:11px;letter-spacing:1px;color:var(--ink-dim)">ARCHETYPES</b>
          ${d.demand_codes.archetypes.map((a) => `<p style="font-size:12px;margin:3px 0"><b style="color:var(--moss)">${a.name}</b> — ${a.note}</p>`).join("")}</div>
        <p class="dim" style="font-size:11.5px;margin-top:6px"><b>So what:</b> ${d.demand_codes.so_what}</p></div>` : ""}
      <div class="lens"><h3><span class="n">$</span>Warm leads in this sector</h3>${leadRows}</div>` },

    { name: "Sources", html: `
      <div class="lens"><h3><span class="n">≣</span>Where every figure came from</h3>
        ${d.sources.map((s) => `<p class="dim" style="font-size:11.5px;line-height:1.5">· ${s}</p>`).join("")}</div>` },
  ];

  $("panel-body").innerHTML = `
    <h2 class="scope">${d.cluster.label}</h2>
    <div class="scope-sub">${d.cluster.sectors.join(" + ")} ·
      <a style="color:var(--sea);cursor:pointer" onclick="showSectorStory('${key}')">read as a story →</a> ·
      <a style="color:var(--sea)" href="/report?type=sector&name=${encodeURIComponent(key)}" target="_blank">⎙ report ↗</a></div>
    <div class="kpis">
      ${kpi(d.size.businesses.toLocaleString(), "businesses on the map")}
      ${kpi(d.findability.invisible_pct + "%", "invisible online")}
      ${kpi(d.size.towns, "towns trading")}
      ${d.churn ? kpi(d.churn.churn_ratio, "churn ratio (out ÷ in)")
                : kpi(d.players.hhi, "concentration (HHI)")}
    </div>
    ${tabify("sec", panes)}`;
  wireTabs($("panel-body"));
}

async function showSectorStory(key) {
  const mySeq = ++viewSeq;
  const d = await api(`/api/sector_story?cluster=${encodeURIComponent(key)}`);
  if (mySeq !== viewSeq) return;
  const s = d.story;
  $("breadcrumb").innerHTML =
    `<a onclick="showSectors()">SECTORS</a><span class="sep">›</span>` +
    `<a onclick="showSector('${key}')">${d.cluster.label.toUpperCase()}</a><span class="sep">›</span>` +
    `<span class="here">THE STORY</span>`;
  $("panel-body").innerHTML = `
    <h2 class="scope" style="font-size:26px">${s.hook}</h2>
    <div class="lens"><h3><span class="n">?</span>Three questions</h3>
      ${s.promise.map((q) => `<p style="font-size:14px;margin:6px 0">${q}</p>`).join("")}</div>
    <div class="lens"><h3><span class="n">$</span>The money map</h3><p style="font-size:13.5px">${s.money_map}</p></div>
    <div class="lens"><h3><span class="n">♟</span>The players</h3><p style="font-size:13.5px">${s.players}</p></div>
    <div class="lens" style="border-color:var(--red)"><h3><span class="n" style="background:var(--red)">!</span>The villain</h3><p style="font-size:13.5px">${s.villain}</p></div>
    <div class="lens" style="border-color:var(--moss)"><h3><span class="n">↗</span>The opportunity</h3><p style="font-size:13.5px">${s.opportunity}</p></div>
    <div class="lens"><h3><span class="n">3</span>Three lessons</h3>
      ${s.lessons.map((l, i) => `<p style="font-size:13.5px;margin:6px 0"><b style="color:var(--moss)">${i + 1}.</b> ${l}</p>`).join("")}</div>
    <div class="lens" style="background:var(--bg-card)"><h3><span class="n">≣</span>Every number's source</h3>
      ${s.sources.map((x) => `<p class="dim" style="font-size:11px">· ${x}</p>`).join("")}</div>`;
}

/* ---------- registered-entity detail (the ABR profile page) ---------- */
async function showAbrEntity(abn) {
  const mySeq = ++viewSeq;
  const d = await api(`/api/abr_entity?abn=${abn}`);
  if (mySeq !== viewSeq) return;
  const e = d.entity;
  $("breadcrumb").innerHTML =
    `<a onclick="goIsland()">ISLAND</a><span class="sep">›</span>` +
    (e.postcode ? `<a onclick="showAbrPostcode('${e.postcode}')">POSTCODE ${e.postcode}</a><span class="sep">›</span>` : "") +
    `<span class="here">${(e.trading_names[0] || e.name || "").toUpperCase()}</span>`;
  const tn = e.trading_names.length
    ? e.trading_names.map((n) => `<div class="kv"><span>Trades as</span><b>${n}</b></div>`).join("")
    : "";
  const news = e.news_mentions.length
    ? e.news_mentions.map((m) => `<div class="sig"><a href="${m.url}" target="_blank" rel="noopener">${m.title}</a></div>`).join("")
    : `<p class="dim">No news mentions in the signal stream yet.</p>`;
  $("panel-body").innerHTML = `
    <h2 class="scope">${e.trading_names[0] || e.name}</h2>
    <div class="scope-sub">${e.category ? e.category + " · " : ""}${e.locality ? e.locality.locality + " " + e.postcode : "postcode " + (e.postcode || "?")} · ${e.entity_type_label}</div>
    <span class="stage-tag" style="background:#9b5de5;color:#fff">REGISTERED — NOT YET MAPPED</span>
    <div class="lens"><h3><span class="n">▪</span>Public record (ABR)</h3>
      <div class="kv"><span>Legal name</span><b>${e.name || "—"}</b></div>
      ${tn}
      <div class="kv"><span>ABN</span><b>${e.abn}</b></div>
      <div class="kv"><span>Entity type</span><b>${e.entity_type_label}</b></div>
      <div class="kv"><span>GST registered</span><b>${e.gst_status === "ACT" ? "✔ actively trading" : "—"}</b></div>
      <div class="kv"><span>Registered since</span><b>${e.registered_since || "—"}</b></div>
      <p class="dim" style="font-size:12px;margin-top:8px">${e.owner_note}</p>
    </div>
    <div class="lens"><h3><span class="n">◉</span>In the news</h3>${news}</div>
    <div class="next-step"><b>Next step:</b> this business exists, trades, and appears on
      no map. A field visit (or one phone call) turns this record into a precise,
      verified map entry — and a TEACH-ladder prospect.</div>`;
  if (e.locality) map.setView([e.locality.lat, e.locality.lon], 12);
}

/* ---------- startups radar ---------- */
async function showStartups() {
  const mySeq = ++viewSeq;
  setActiveView("btn-startups");
  $("panel").classList.add("oracle-wide");
  $("breadcrumb").innerHTML = `<span class="here">STARTUPS — the new-business radar</span>`;
  let d;
  try { d = await api("/api/startups?months=18"); }
  catch (err) {
    $("panel-body").innerHTML = `<div class="lens"><p class="dim">${err.message}</p></div>`;
    return;
  }
  if (mySeq !== viewSeq) return;
  // green bubbles: where the new businesses are appearing
  markerLayer.clearLayers();
  categoryActive = "startups";
  if (d.by_postcode.length) {
    markerLayer.addLayer(bubbleGroup(d.by_postcode, {
      latlng: (pc) => [pc.lat, pc.lon],
      size: (pc) => pc.n,
      style: { color: "#7fb069", fillColor: "#7fb069", fillOpacity: 0.25, weight: 1.5 },
      tip: (pc) => `${pc.postcode} ${pc.locality} — ${pc.n} new businesses (${d.months} months)`,
      click: (pc) => showAbrPostcode(pc.postcode),
    }));
  }
  const catRows = B(d.by_category.map((c) => ({ label: c.category, value: c.n })),
    { limit: 10, empty: "No category signal in names yet." });
  const whereRows = B(d.by_postcode.map((p) => ({
      label: `${p.postcode} ${p.locality}`, value: p.n })),
    { limit: 12, empty: "No postcode breakdown." });
  const newRows = d.newest.map((n) =>
    `<div class="rowlink" onclick="showAbrEntity('${n.abn}')">
       <span><i class="dot" style="background:var(--moss)"></i>${n.name}</span>
       <span class="meta">${n.registered} · ${n.category || n.entity_type || ""} · ${n.postcode || "?"}</span></div>`).join("");
  const newsRows = d.funding_news.map((f) =>
    `<div class="sig"><span class="src-tag">NEWS</span><a href="${f.url}" target="_blank" rel="noopener">${f.title}</a></div>`).join("")
    || `<p class="dim">No startup/funding headlines in the current signal window.</p>`;
  const gstPct = d.total ? Math.round((d.trading / d.total) * 100) : null;
  $("panel-body").innerHTML = `
    <h2 class="scope">Startup Radar</h2>
    <div class="scope-sub">New ABNs in the last ${d.months} months · green bubbles on the
      map show where they are appearing</div>
    <div class="kpis">
      ${kpi(d.trading.toLocaleString(), "GST-active — trading for real")}
      ${kpi(d.total.toLocaleString(), `registrations in ${d.months} months`)}
      ${kpi(gstPct === null ? null : gstPct + "%", "of registrations are trading")}
      ${kpi(d.by_postcode.length, "postcodes with a new business")}
    </div>
    ${tabify("sta", [
      { name: "Newest", html: `<div class="lens"><h3><span class="n">⭑</span>Newest
          GST-active startups (public record, ABR)</h3>${newRows}</div>` },
      { name: "What they do", html: `<div class="lens"><h3><span class="n">▦</span>Inferred
          from the registered name</h3>${catRows}
          <p class="dim" style="font-size:11px;margin-top:7px">The ABR publishes no industry
            code, so these are read from business names — a signal, not a classification.</p></div>` },
      { name: "Where", html: `<div class="lens"><h3><span class="n">◉</span>Postcodes with the
          most new businesses</h3>${whereRows}
          <p class="dim" style="font-size:11px;margin-top:7px">The ABR publishes postcode
            only, so each bubble sits at the postcode centroid, not at an address.</p></div>` },
      { name: "News", html: `<div class="lens"><h3><span class="n">◉</span>Startup &amp;
          funding headlines (live signals)</h3>${newsRows}</div>` },
      { name: "Sources", html: `<div class="lens"><h3><span class="n">≣</span>Where this
          comes from</h3>
          <p class="dim" style="font-size:12px;line-height:1.6">ABN registration dates from
          the ABR public record, plus live news signals. Private funding rounds are not
          published anywhere reliable for Tasmania — what reaches the news is what is
          knowable, so absence here is not evidence of absence.</p>
          <p class="dim" style="font-size:12px;line-height:1.6;margin-top:8px">"GST-active"
          means the business is registered for GST, which is the closest public proxy for
          actually trading. New + GST-active + invisible online is the warmest lead the
          data can produce.</p></div>` },
    ])}`;
  wireTabs($("panel-body"));
}

function showMap() {
  setActiveView("btn-map");
  $("panel").classList.remove("oracle-wide");
  goIsland();
}

/* ---------- council view (the .id-style data product) ---------- */
async function showCouncil() {
  const mySeq = ++viewSeq;
  setActiveView("btn-council");
  $("panel").classList.add("oracle-wide");
  $("breadcrumb").innerHTML = `<span class="here">COUNCIL — the data product</span>`;
  let d;
  try { d = await api("/api/council"); }
  catch (err) {
    $("panel-body").innerHTML = `<div class="lens"><p class="dim">${err.message}</p></div>`;
    return;
  }
  if (mySeq !== viewSeq) return;
  const m = d.metrics;
  const coverage = m.coverage_pct != null
    ? `${m.coverage_pct}% <small style="color:var(--ink-dim)">of ${m.abr_trading_tas.toLocaleString()} actively trading TAS ABNs (GST-registered; ${m.abr_active_tas.toLocaleString()} active total)</small>`
    : `${m.businesses_mapped.toLocaleString()} mapped <small style="color:var(--ink-dim)">(ABR spine ingesting — denominator pending)</small>`;

  const regionRows = d.regions.map((r) =>
    `<tr><td>${r.region}</td><td class="num">${r.businesses}</td>
     <td class="num">${r.avg_presence}</td><td class="num">${r.avg_freshness}</td>
     <td class="num">${r.avg_opportunity}</td><td class="num">${Math.round(100*r.invisible/r.businesses)}%</td></tr>`).join("");

  const queueRows = d.queue.map((q) =>
    `<div class="rowlink" onclick="showMap().then?.(0); openBusiness(${q.business_id}); setActiveView('btn-map'); $('panel').classList.remove('oracle-wide');">
       <span>${q.name} <span class="meta">· ${q.suburb}</span></span>
       <span class="meta">${q.reason} · p${q.priority}</span></div>`).join("")
    || `<p class="dim">Queue is empty — everything inside SLA.</p>`;

  const claimRows = d.claims.map((c) =>
    `<div class="pred"><div class="head"><span class="subject" style="font-size:14px">${c.name}</span>
       <span class="meta" style="margin-left:auto;font-size:11px;color:var(--ink-dim)">${c.submitted_by} · ${c.created_at}</span></div>
     <div class="detail" style="font-size:12px">${Object.entries(c.changes).map(([k,v])=>`${k} → ${v}`).join(" · ")}</div>
     <div style="margin-top:6px">
       <button class="act-btn" onclick="reviewClaim(${c.id}, true)">Approve</button>
       <button class="act-btn ghost" onclick="reviewClaim(${c.id}, false)">Reject</button>
     </div></div>`).join("") || `<p class="dim">No pending owner claims.</p>`;

  const fabric = d.fabric || { sources: [], connections: [], source_counts: {} };
  const statusColor = { healthy: "var(--moss)", stale: "var(--amber)",
    failed: "var(--red)", running: "var(--sea)", skipped: "var(--ink-dim)",
    observed: "var(--sea)", not_started: "var(--ink-dim)" };
  const sourceRows = fabric.sources.map((s) =>
    `<tr><td><i class="dot" style="background:${statusColor[s.status] || "var(--ink-dim)"}"></i>${s.label}</td>
       <td>${s.domain}</td><td>${s.status.replace("_", " ")}${s.detail ? ` <small style="color:var(--ink-dim)">${s.detail}</small>` : ""}</td>
       <td>${s.last_run || "—"}</td></tr>`).join("")
    || `<tr><td colspan="4" class="dim">No source runs recorded yet — run the daily pipeline to populate the ledger.</td></tr>`;
  const connectionRows = fabric.connections.map((c) =>
    `<div class="kv"><span>${c.name} <small style="color:var(--ink-dim)">${c.description}</small></span>
       <b>${c.pct}% <small style="color:var(--ink-dim)">${c.linked.toLocaleString()} / ${c.total.toLocaleString()}</small></b></div>`).join("");

  const regionChart = B(d.regions.map((r) => ({
      label: r.region, value: r.businesses,
      note: `${Math.round(100 * r.invisible / r.businesses)}% invisible` })),
    { limit: 10, empty: "No regional breakdown." });
  const invisChart = B(d.regions.map((r) => ({
      label: r.region,
      value: r.businesses ? Math.round(100 * r.invisible / r.businesses) : null,
      note: `${r.invisible}/${r.businesses}` })),
    { unit: "%", tone: "warn", limit: 10, empty: "No findability breakdown." });
  const connChart = B((fabric.connections || []).map((c) => ({
      label: c.name, value: c.pct,
      note: `${c.linked.toLocaleString()}/${c.total.toLocaleString()}` })),
    { unit: "%", limit: 8, empty: "No link coverage recorded." });
  const sourceChart = B(Object.entries(fabric.source_counts || {})
      .map(([k, v]) => ({ label: k.replace("_", " "), value: v })),
    { limit: 8, empty: "No source runs recorded." });

  $("panel-body").innerHTML = `
    <h2 class="scope">Council Dashboard</h2>
    <div class="scope-sub">Moat metrics, scoring v${m.score_version} ·
      <a style="color:var(--sea)" href="/methodology.html" target="_blank">public methodology ↗</a> ·
      <a style="color:var(--sea)" href="/api/export/businesses.csv">export CSV ↓</a></div>
    <div class="kpis">
      ${kpi(m.businesses_mapped.toLocaleString(), "businesses mapped")}
      ${kpi(m.coverage_pct == null ? null : m.coverage_pct + "%", "of trading TAS ABNs")}
      ${kpi((m.registered_unmapped || 0).toLocaleString(), "registered, not yet mapped")}
      ${kpi(m.claims_pending == null ? null : m.claims_pending.toLocaleString(),
            "owner claims awaiting review")}
    </div>
    ${tabify("cou", [
      { name: "Coverage", html: `
        <div class="lens"><h3><span class="n">◎</span>The moat, in numbers</h3>
          <div class="kv"><span>Coverage</span><b>${coverage}</b></div>
          <div class="kv"><span>ABN-linked records</span><b>${m.abn_linked.toLocaleString()}</b></div>
          <div class="kv"><span>Data fresh (source or field)</span><b>${m.fresh_pct}%</b></div>
          <div class="kv"><span>Field-verified within ${m.sla_days}-day SLA</span>
            <b>${m.verified_in_sla_pct}% (${m.field_verified} records)</b></div>
          <div class="kv"><span>Verification queue open</span><b>${m.verification_queue_open.toLocaleString()}</b></div>
          <div class="kv"><span>Chain relationships mapped</span><b>${m.chain_edges.toLocaleString()}</b></div></div>
        <div class="lens"><h3><span class="n">▦</span>Businesses by region</h3>${regionChart}</div>` },
      { name: "Findability", html: `
        <div class="lens"><h3><span class="n">◉</span>Share invisible online, by region</h3>
          ${invisChart}
          <p class="dim" style="font-size:11px;margin-top:7px">A share, not a count — so a
            small region with a bad ratio is not hidden behind a large one. The count behind
            each share is printed beside it.</p></div>
        <div class="lens"><h3><span class="n">▤</span>Region detail</h3>
          <table class="tax"><tr><th>Region</th><th>Biz</th><th>Presence</th><th>Fresh</th>
            <th>Opp.</th><th>Invisible</th></tr>${regionRows}</table></div>` },
      { name: "Data fabric", html: `
        <div class="lens"><h3><span class="n">⛓</span>How connected each record is</h3>
          ${connChart}
          <p class="dim" style="font-size:11px;margin-top:7px">Every business becomes more
            valuable as identity, contact, context and field-truth links accumulate.</p></div>
        <div class="lens"><h3><span class="n">◷</span>Source pipeline status</h3>${sourceChart}
          <table class="tax" style="margin-top:10px"><tr><th>Source</th><th>Domain</th>
            <th>Status</th><th>Last run</th></tr>${sourceRows}</table></div>` },
      { name: "Verify queue", html: `
        <div class="lens"><h3><span class="n">✓</span>Highest priority first</h3>${queueRows}</div>` },
      { name: "Claims", html: `
        <div class="lens"><h3><span class="n">✎</span>Owner claims awaiting review
          <span class="flag">human in the loop</span></h3>
          <div id="claims-box">${claimRows}</div></div>` },
    ])}`;
  wireTabs($("panel-body"));
}

async function reviewClaim(id, approve) {
  try {
    await postJSON("/api/claim/review", { id, approve });
    islandCache = null;
    await showCouncil();
  } catch (err) { alert(err.message); }
}

/* ---------- high-income layer (ATO transparency, mapped via ABR) ---------- */
async function showHighIncomeOnMap() {
  const d = await api("/api/tax_map");
  setActiveView("btn-map");
  $("panel").classList.remove("oracle-wide");
  markerLayer.clearLayers();
  categoryActive = "highincome";
  const placed = d.entities.filter((e) => e.lat);
  const maxInc = Math.max(1, ...placed.map((e) => e.total_income || 0));
  placed.forEach((e) => {
    const bubble = L.circleMarker([e.lat, e.lon], {
      radius: 9 + 24 * Math.sqrt((e.total_income || 0) / maxInc),
      color: "#f4a259", fillColor: "#f4a259", fillOpacity: 0.3, weight: 2,
    });
    bubble.bindTooltip(`${e.name} — income ${fmtMoney(e.total_income)}, tax ${fmtMoney(e.tax_payable)} (${e.locality || e.postcode})`);
    markerLayer.addLayer(bubble);
  });
  $("breadcrumb").innerHTML =
    `<a onclick="goIsland()">ISLAND</a><span class="sep">›</span><span class="here">HIGH-INCOME ENTITIES (ATO ${d.entities[0]?.year || ""})</span>`;
  const rows = d.entities.map((e) =>
    `<div class="rowlink"><span>${e.name}</span>
       <span class="meta">${fmtMoney(e.total_income)} income · ${e.lat ? (e.locality || e.postcode) : "location unmatched"}</span></div>`).join("");
  $("panel-body").innerHTML = `
    <h2 class="scope">High-income entities</h2>
    <div class="scope-sub">ATO Corporate Tax Transparency — Tasmanian-anchored large corporates, amber bubbles sized by income · <a style="color:var(--sea);cursor:pointer" onclick="goIsland()">show all businesses</a></div>
    <div class="lens"><h3><span class="n">₮</span>Ranked by total income</h3>${rows}</div>`;
  if (placed.length > 1) {
    const lats = placed.map((e) => e.lat), lons = placed.map((e) => e.lon);
    map.fitBounds([[Math.min(...lats), Math.min(...lons)], [Math.max(...lats), Math.max(...lons)]], { padding: [50, 50] });
  }
}

/* ---------- boot ---------- */
window.showOracle = showOracle;
window.showMap = showMap;
window.showCouncil = showCouncil;
window.toggleAbrLayer = toggleAbrLayer;
window.showAbrPostcode = showAbrPostcode;
window.searchInput = searchInput;
window.searchKeys = searchKeys;
window.pickSearch = pickSearch;
window.showCategory = showCategory;
window.showAbrEntity = showAbrEntity;
window.showStartups = showStartups;
window.showHighIncomeOnMap = showHighIncomeOnMap;
window.togglePlanes = togglePlanes;
window.showAirport = showAirport;
window.toggleIncome = toggleIncome;
window.toggleOpenNow = toggleOpenNow;
window.showVisitorFlow = showVisitorFlow;
window.showStatePulse = showStatePulse;
window.showSectors = showSectors;
window.showPipeline = showPipeline;
window.showEcosystem = showEcosystem;
window.runEcoSim = runEcoSim;

/* ---------- ecosystem network model (the 760-question system) ---------- */
let ecoCache = null;
async function showEcosystem() {
  const mySeq = ++viewSeq;
  setActiveView("btn-ecosystem");
  $("panel").classList.add("oracle-wide");
  $("breadcrumb").innerHTML = `<span class="here">ECOSYSTEM — the visitor-economy network</span>`;
  let d, cov;
  try {
    d = ecoCache || (ecoCache = await api("/api/ecosystem"));
    cov = await api("/api/ecosystem_coverage");
  } catch (err) {
    $("panel-body").innerHTML = `<div class="lens"><p class="dim">${err.message}</p></div>`;
    return;
  }
  if (mySeq !== viewSeq) return;
  const flow = d.intelligence.top_flow_controllers.map((x) =>
    `<div class="kv"><span>${x.node} <small style="color:var(--ink-dim)">${x.type}</small></span><b>${x.visitors_month.toLocaleString()}/mo</b></div>`).join("");
  const casc = d.cascade_hobart_air;
  const cascRows = casc.regions_hit.slice(0, 6).map((r) =>
    `<div class="kv"><span>${r.region}</span><b>−${r.visitors_lost_month.toLocaleString()} (${r.pct_of_region}%)</b></div>`).join("");
  const hidden = d.hidden_dependencies.map((h) =>
    `<div class="kv"><span>${h.gateway}</span><b>${h.co_dependent_towns} towns co-exposed</b></div>`).join("");
  const covRows = cov.sections.map((s) => {
    const c = { live: "var(--moss)", partial: "var(--amber)", data: "var(--ink-dim)" }[s.status];
    const lbl = { live: "LIVE", partial: "PARTIAL", data: "NEEDS DATA" }[s.status];
    return `<div class="pattern"><b style="color:${c}">${lbl}</b> · ${s.section}
      <span class="dim" style="font-size:11px"> Q${s.q_from}–${s.q_to} (${s.count})</span>
      <div class="dim" style="font-size:11.5px;margin-top:2px">${s.detail}</div></div>`;
  }).join("");
  const gwOpts = d.nodes.filter((n) => n.type === "gateway").map((n) =>
    `<option value="${n.id}">${n.label}</option>`).join("");
  let ans = null;
  try { ans = await api("/api/ecosystem_answers"); } catch (_) {}
  const ansHtml = ans ? `
    <div class="lens"><h3><span class="n">✓</span>Answered now — capture gaps (traffic in, spend leaking)</h3>
      <p class="dim" style="font-size:11px;margin-bottom:6px">Q158-160, 249, 636-641, 748 · attraction demand present, businesses invisible</p>
      ${ans.capture_gaps.towns.slice(0, 6).map((t) =>
        `<div class="kv"><span>${t.town} <small style="color:var(--ink-dim)">${t.attractions} attractions</small></span><b>${t.invisible_pct}% invisible</b></div>`).join("")}</div>
    <div class="lens"><h3><span class="n">✓</span>Attractions but no beds to capture the night</h3>
      <p class="dim" style="font-size:11px;margin-bottom:6px">Q33-35, 648-650 · demand driver present, overnight capacity thin</p>
      ${ans.accommodation_balance.high_demand_low_capacity.slice(0, 6).map((t) =>
        `<div class="kv"><span>${t.town}</span><b>${t.beds_businesses} beds</b></div>`).join("") || '<p class="dim">none</p>'}</div>
    <div class="lens"><h3><span class="n">✓</span>Invisible businesses in strong visitor flow</h3>
      <p class="dim" style="font-size:11px;margin-bottom:6px">Q277-278, 640, 744-745 · the highest-value fix list</p>
      ${ans.invisible_in_flow.businesses.slice(0, 8).map((b) =>
        `<div class="rowlink" style="cursor:default"><span>${b.name}</span><span class="meta">${b.suburb} · ${b.digital_score}/100</span></div>`).join("")}</div>` : "";
  const covChart = B([
    { label: "Answerable now", value: cov.question_tally.live },
    { label: "Partial — needs a feed", value: cov.question_tally.partial },
    { label: "Needs external data", value: cov.question_tally.data },
  ], { unit: "questions", empty: "No coverage tally." });
  const flowChart = B(d.intelligence.top_flow_controllers.map((x) => ({
      label: x.node, value: x.visitors_month, note: x.type })),
    { limit: 10, empty: "No flow controllers computed." });
  const cascChart = B(casc.regions_hit.map((r) => ({
      label: r.region, value: r.visitors_lost_month, note: `${r.pct_of_region}%` })),
    { tone: "warn", limit: 10, empty: "No cascade computed." });

  $("panel-body").innerHTML = `
    <h2 class="scope">The Ecosystem Graph</h2>
    <div class="scope-sub">Every edge carries weight, confidence and evidence — the model is
      the connective tissue, the feeds are the fuel.</div>
    <div class="kpis">
      ${kpi(d.counts.nodes, "nodes")}
      ${kpi(d.counts.edges, "typed edges")}
      ${kpi(cov.question_tally.live, `of ${cov.total_questions} questions answerable now`)}
      ${kpi(d.counts.gateways, "gateways")}
    </div>
    ${tabify("eco", [
      { name: "Coverage", html: `
        <div class="lens"><h3><span class="n">◆</span>Coverage of the 760 questions</h3>
          ${covChart}
          <p class="dim" style="font-size:12px;margin-top:7px">${cov.summary}</p></div>
        <div class="lens"><h3><span class="n">▦</span>Sections by status</h3>
          ${B([
            { label: "Live", value: cov.section_tally.live },
            { label: "Partial", value: cov.section_tally.partial },
            { label: "Needs a feed", value: cov.section_tally.data },
          ], { unit: "sections" })}</div>` },
      { name: "All 40 sections", html: `
        <div class="lens"><h3><span class="n">▤</span>Every section, honestly graded</h3>
          ${covRows}</div>` },
      { name: "Flow", html: `
        <div class="lens"><h3><span class="n">◉</span>Top flow controllers</h3>${flowChart}
          <p class="dim" style="font-size:11px;margin-top:7px">${d.intelligence.note}</p></div>
        <div class="lens"><h3><span class="n">◈</span>Hidden dependencies</h3>
          <p class="dim" style="font-size:12px;margin-bottom:7px">Towns that quietly share one
            gateway — co-exposed to a single shock, invisible to each business.</p>${hidden}</div>` },
      { name: "Shock", html: `
        <div class="lens"><h3><span class="n">⚡</span>Shock simulator
          <span class="flag">model, not a forecast</span></h3>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
            <select id="eco-gw" style="flex:1;min-width:150px;background:var(--bg);border:1px solid var(--line);color:var(--ink);border-radius:6px;padding:7px">${gwOpts}</select>
            <input id="eco-pct" type="number" value="10" style="width:70px;background:var(--bg);border:1px solid var(--line);color:var(--ink);border-radius:6px;padding:7px">
            <span class="dim">% arrivals</span>
            <button class="act-btn" onclick="runEcoSim('sim')">Simulate</button>
            <button class="act-btn ghost" onclick="runEcoSim('cascade')">If it fails</button>
          </div>
          <div id="eco-sim-out" style="margin-top:10px"></div></div>
        <div class="lens" style="border-color:var(--red)">
          <h3><span class="n">!</span>Cascade — if Hobart Airport fails</h3>
          <div class="kv"><span>Total visitors lost / month</span>
            <b style="color:var(--red)">${casc.total_visitors_lost_month.toLocaleString()}</b></div>
          <div class="kv"><span>Towns downstream</span><b>${casc.towns_downstream}</b></div>
          ${cascChart}</div>` },
      { name: "Questions", html: ansHtml },
    ])}`;
  wireTabs($("panel-body"));
}

async function runEcoSim(action) {
  const gw = $("eco-gw").value, pct = $("eco-pct").value;
  const out = $("eco-sim-out");
  out.innerHTML = `<p class="dim">running…</p>`;
  try {
    const d = await api(`/api/ecosystem_sim?gateway=${encodeURIComponent(gw)}&pct=${encodeURIComponent(pct)}&action=${action}`);
    if (action === "cascade") {
      out.innerHTML = `<div class="kv"><span>${d.removed} fails →</span><b style="color:var(--red)">−${d.total_visitors_lost_month.toLocaleString()} visitors/mo</b></div>` +
        d.regions_hit.slice(0, 5).map((r) => `<div class="kv"><span>${r.region}</span><b>−${r.pct_of_region}%</b></div>`).join("");
    } else {
      out.innerHTML = `<div class="kv"><span>${d.shock}</span><b style="color:var(--moss)">+${d.extra_visitors_month.toLocaleString()} visitors/mo</b></div>
        <div class="kv"><span>Extra hotel nights</span><b>${d.extra_hotel_nights_month.toLocaleString()}</b></div>
        <div class="kv"><span>Extra visitor spend</span><b>$${d.extra_visitor_spend_month.toLocaleString()}</b></div>
        <div class="kv"><span>…retained in Tasmania</span><b>$${d.extra_local_retained_month.toLocaleString()}</b></div>
        ${d.region_effects.slice(0, 5).map((r) => `<div class="kv"><span>${r.region}</span><b>+${r.extra_visitors_month.toLocaleString()} · ${r.extra_hotel_nights_month.toLocaleString()} nights</b></div>`).join("")}
        <p class="dim" style="font-size:11px;margin-top:6px">${d.caveat}</p>`;
    }
  } catch (err) { out.innerHTML = `<p class="dim">Error: ${err.message}</p>`; }
}

/* ---------- SOURCES — the sourced facts behind every model number ---------- */
let factsCache = null;
const FACT_GROUP_ICONS = { demand: "◉", economy: "$", accommodation: "▤",
                           gateways: "✈", attractions: "◆",
                           business_spine: "▦", visibility: "◈", alt_models: "≠" };
const FACT_GROUP_LABELS = { business_spine: "Business spine", visibility: "Visibility",
                            alt_models: "Alt. models — do not mix" };
function fmtFactValue(f) {
  if (f.value === null || f.value === undefined) return "—";
  const v = f.value;
  if (f.unit && f.unit.startsWith("AUD")) return "$" + v.toLocaleString();
  if (f.unit && f.unit.indexOf("%") === 0) return v + "%";
  return typeof v === "number" ? v.toLocaleString() : String(v);
}
function fmtFactUnit(f) {
  if (f.value === null || f.value === undefined) return "";
  const u = f.unit || "";
  if (u.startsWith("AUD")) return u.slice(3).trim();   // $ already shown
  if (u.indexOf("%") === 0) return u.slice(1).trim();  // % already shown
  return u;
}
async function showSources() {
  const mySeq = ++viewSeq;
  setActiveView("btn-sources");
  $("panel").classList.add("oracle-wide");
  $("breadcrumb").innerHTML = `<span class="here">SOURCES — the official numbers behind the models</span>`;
  let d;
  try {
    d = factsCache || (factsCache = await api("/api/facts"));
  } catch (err) {
    $("panel-body").innerHTML = `<div class="lens"><p class="dim">${err.message}</p></div>`;
    return;
  }
  if (mySeq !== viewSeq) return;
  const badge = (s) => {
    const c = { verified: "var(--moss)", partial: "var(--amber)", unknown: "var(--ink-dim)" }[s];
    return `<b style="color:${c};font-size:10px;letter-spacing:.5px">${s.toUpperCase()}</b>`;
  };
  const groups = Object.keys(d.groups).map((name) => {
    const rows = d.groups[name].map((f) => {
      const src = f.url
        ? `<a href="${f.url}" target="_blank" rel="noopener" style="color:var(--sea)">${f.source}</a>`
        : `<span class="dim">${f.source}</span>`;
      return `<div class="pattern">
        <div style="display:flex;justify-content:space-between;gap:8px;align-items:baseline">
          <span>${f.label}</span>
          <span style="white-space:nowrap"><b>${fmtFactValue(f)}</b>
            <small class="dim" style="font-size:10px"> ${fmtFactUnit(f)}</small></span>
        </div>
        <div class="dim" style="font-size:11px;margin-top:3px">${badge(f.status)}
          · ${f.period} · ${src}</div>
        ${f.note ? `<div class="dim" style="font-size:11px;margin-top:2px">${f.note}</div>` : ""}</div>`;
    }).join("");
    const icon = FACT_GROUP_ICONS[name] || "•";
    const title = FACT_GROUP_LABELS[name] || (name[0].toUpperCase() + name.slice(1));
    return `<div class="lens"><h3><span class="n">${icon}</span>${title}</h3>${rows}</div>`;
  }).join("");
  const statusChart = B([
    { label: "Verified", value: d.counts.verified },
    { label: "Partial", value: d.counts.partial },
    { label: "Unknown", value: d.counts.unknown },
  ], { unit: "figures", empty: "No facts compiled." });

  $("panel-body").innerHTML = `
    <h2 class="scope">Sourced Facts</h2>
    <div class="scope-sub">Official figures only, each with its publisher and period —
      compiled ${d.research_date}.</div>
    <div class="kpis">
      ${kpi(d.counts.total, "official figures")}
      ${kpi(d.counts.verified, "verified")}
      ${kpi(d.counts.partial, "partial")}
      ${kpi(d.counts.unknown, "nobody publishes it")}
    </div>
    ${tabify("src", [
      { name: "The rule", html: `
        <div class="lens" style="background:var(--bg-card)">
          <h3><span class="n">⚖</span>The rule</h3>
          <p class="dim" style="font-size:12.5px;line-height:1.65">${d.rule}</p>
          <p class="dim" style="font-size:12px;margin-top:9px"><b>Never add together:</b>
            ${d.note}</p></div>
        <div class="lens"><h3><span class="n">▦</span>How much is actually verified</h3>
          ${statusChart}
          <p class="dim" style="font-size:11px;margin-top:7px">"Unknown" means nobody
            publishes the figure — it stays blank rather than being estimated.</p></div>` },
      { name: "All figures", html: groups },
    ])}`;
  wireTabs($("panel-body"));
}
window.showSources = showSources;

/* ---------- ACCURACY — how we know what we claim ---------- */
const GRADE_COLOR = { observed: "var(--moss)", sourced: "var(--sea)",
                      third_party: "var(--violet)", modelled: "var(--amber)",
                      unknown: "var(--ink-faint)" };
const GRADE_ORDER = ["observed", "sourced", "third_party", "modelled", "unknown"];
async function showAccuracy() {
  const mySeq = ++viewSeq;
  setActiveView("btn-accuracy");
  $("panel").classList.add("oracle-wide");
  $("breadcrumb").innerHTML = `<span class="here">ACCURACY — how we know what we claim</span>`;
  let d;
  try { d = await api("/api/accuracy"); }
  catch (err) {
    $("panel-body").innerHTML = `<div class="lens"><p class="dim">${err.message}</p></div>`;
    return;
  }
  if (mySeq !== viewSeq) return;
  const allPass = d.checks_passed === d.checks_total;

  const ledger = d.evidence.map((r) => {
    const seg = GRADE_ORDER.map((g) => {
      const pct = r.total ? (100 * r[g]) / r.total : 0;
      return pct <= 0 ? "" :
        `<i style="width:${pct}%;background:${GRADE_COLOR[g]}" title="${g}: ${r[g].toLocaleString()}"></i>`;
    }).join("");
    return `<div class="pattern">
      <div style="display:flex;justify-content:space-between;align-items:baseline">
        <span>${r.claim}</span>
        <b style="font-family:var(--mono);color:${r.observed_pct > 0 ? "var(--moss)" : "var(--ink-faint)"}">${r.observed_pct}% observed</b>
      </div>
      <div style="display:flex;height:8px;border-radius:4px;overflow:hidden;margin:7px 0 5px;background:var(--bg-inset)">${seg}</div>
      <div class="dim" style="font-size:11.5px">${r.note}</div></div>`;
  }).join("");

  const checks = d.checks.map((c) =>
    `<div class="kv"><span>${c.passed ? "✓" : "✗"} ${c.check}
       <small class="dim" style="font-size:11px">${c.detail}</small></span>
     <b style="color:${c.passed ? "var(--moss)" : "var(--red)"}">${c.passed ? "PASS" : "FAIL"}</b></div>`).join("");

  const gapRows = d.gaps.map((g) =>
    `<div class="kv"><span>${g.gap} <small class="dim" style="font-size:11px">${g.unlock}</small></span>
     <b>${g.have.toLocaleString()} / ${g.of.toLocaleString()}</b></div>`).join("");

  // The share of each claim that rests on something we measured ourselves is
  // the single most important number on this page, so it gets a chart.
  const observedChart = B(d.evidence.map((r) => ({
      label: r.claim, value: r.observed_pct,
      note: `${r.total.toLocaleString()} records` })),
    { unit: "%", limit: 10, empty: "No evidence ledger yet." });
  const gapChart = B(d.gaps.map((g) => ({
      label: g.gap, value: g.of ? Math.round(100 * g.have / g.of) : null,
      note: `${g.have.toLocaleString()}/${g.of.toLocaleString()}` })),
    { unit: "%", tone: "warn", limit: 8, empty: "No gaps recorded." });

  $("panel-body").innerHTML = `
    <h2 class="scope">Evidence &amp; Integrity</h2>
    <div class="scope-sub">${d.principle}</div>
    <div class="kpis">
      ${kpi(`${d.checks_passed} / ${d.checks_total}`, "integrity checks passing")}
      ${kpi(d.failed.length, "checks failing")}
      ${kpi(d.evidence.length, "claims graded")}
      ${kpi(d.gaps.length, "known gaps")}
    </div>
    ${tabify("acc", [
      { name: "Checks", html: `
        <div class="lens" style="border-color:${allPass ? "var(--moss)" : "var(--red)"}">
          <h3><span class="n">${allPass ? "✓" : "!"}</span>Integrity checks</h3>
          <p class="dim" style="font-size:11.5px;margin-bottom:8px">Arithmetic reconciliation
            of the sourced figures and the operator layer's honesty rules. A check that
            cannot fail proves nothing.</p>
          ${checks}</div>` },
      { name: "Evidence ledger", html: `
        <div class="lens"><h3><span class="n">◎</span>How much of each claim we observed</h3>
          ${observedChart}
          <p class="dim" style="font-size:11px;margin-top:7px">"Observed" means TasMap
            measured it directly. Everything else leans on a source, a directory or a
            model — which is fine, as long as it is labelled.</p></div>
        <div class="lens"><h3><span class="n">▤</span>Full grade mix per claim</h3>
          <p class="dim" style="font-size:11.5px;margin-bottom:8px">
            <span style="color:var(--moss)">■</span> observed ·
            <span style="color:var(--sea)">■</span> sourced ·
            <span style="color:var(--violet)">■</span> third-party ·
            <span style="color:var(--amber)">■</span> modelled ·
            <span style="color:var(--ink-faint)">■</span> unknown</p>
          ${ledger}</div>` },
      { name: "Gaps", html: `
        <div class="lens"><h3><span class="n">→</span>What would make it more accurate</h3>
          ${gapChart}
          <div style="margin-top:12px">${gapRows}</div></div>` },
      { name: "Principle", html: `
        <div class="lens"><h3><span class="n">≣</span>How grading works</h3>
          <p class="dim" style="font-size:12.5px;line-height:1.7">${d.principle}</p>
          <p class="dim" style="font-size:11.5px;margin-top:10px">Generated
            ${d.generated_at}.</p></div>` },
    ])}`;
  wireTabs($("panel-body"));
}
window.showAccuracy = showAccuracy;
window.setCrm = setCrm;
window.showSector = showSector;
window.showSectorStory = showSectorStory;
window.reviewClaim = reviewClaim;
window.markVerified = markVerified;
window.toggleClaim = toggleClaim;
window.submitClaim = submitClaim;
window.goIsland = goIsland;
window.goRegion = goRegion;
window.goSuburb = goSuburb;
window.goStreet = goStreet;
window.openBusiness = openBusiness;

/* ---------- deep links (#view=…, #business=…, #abn=…) ---------- *
 * Every view used to be reachable only by clicking through this page, so a
 * view could not be linked to, bookmarked, or opened from the command
 * palette on another page -- and the browser's back button did nothing. The
 * hash is the whole route; nothing else about navigation changes. */
const HASH_VIEWS = {
  map: () => showMap(),
  island: () => showMap(),
  startups: () => showStartups(),
  sectors: () => showSectors(),
  council: () => showCouncil(),
  ecosystem: () => showEcosystem(),
  pipeline: () => showPipeline(),
  pulse: () => showStatePulse(),
  oracle: () => showOracle(),
  accuracy: () => showAccuracy(),
};

function routeFromHash() {
  const raw = location.hash.replace(/^#/, "");
  if (!raw) return false;
  const [key, value] = raw.split("=");
  if (key === "view" && HASH_VIEWS[value]) { HASH_VIEWS[value](); return true; }
  if (key === "business" && /^\d+$/.test(value || "")) {
    openBusiness(Number(value));
    return true;
  }
  if (key === "abn" && /^\d+$/.test(value || "")) {
    showAbrEntity(value);
    return true;
  }
  return false;          // an unknown hash leaves the default view alone
}

window.addEventListener("hashchange", routeFromHash);

(async function boot() {
  try {
    initMap();
    const markers = await api("/api/markers");
    allMarkers = markers.markers;
    drawMarkers(allMarkers);
    // The island is the default, and also what an unrecognised hash gets.
    if (routeFromHash()) loadHeaderStats();
    else await goIsland();          // goIsland fills the counters itself
  } catch (err) {
    $("panel-body").innerHTML =
      `<div class="lens"><h3>⚠ No data yet</h3>
       <p>Run <code>python seed_osm.py</code> first, then reload.</p>
       <p class="dim">${err.message}</p></div>`;
  }
})();
