/* TasMap field verification — mobile-first, key-gated writes. */
"use strict";

const $ = (id) => document.getElementById(id);
let tasks = [];
let current = null;
let debounceTimer = null;

function fieldKey() { return localStorage.getItem("tasmap_field_key") || ""; }

async function jsonResponse(res) {
  const raw = await res.text();
  let out;
  try { out = JSON.parse(raw); }
  catch (_) { throw new Error(`Server returned an unexpected response (${res.status})`); }
  if (!res.ok || !out.success) throw new Error(out.error || `Request failed (${res.status})`);
  return out.data;
}

async function ensureKey() {
  if (fieldKey()) return;
  try {
    // on the TasMap machine itself the key is auto-provisioned
    const res = await fetch("/api/fieldkey");
    const out = await res.json();
    if (out.success && out.data.key) {
      localStorage.setItem("tasmap_field_key", out.data.key);
      return;
    }
  } catch (_) { /* not local — fall through to the gate */ }
  $("gate").classList.add("open");
}

function saveKey() {
  const val = $("keyinput").value.trim();
  if (val.length >= 4) {
    localStorage.setItem("tasmap_field_key", val);
    $("gate").classList.remove("open");
    loadTasks();
  }
}

async function api(path) {
  try { return await jsonResponse(await fetch(path)); }
  catch (err) {
    if (err instanceof TypeError) throw new Error("Cannot reach TasMap — check the connection");
    throw err;
  }
}

async function post(path, body) {
  let res;
  try {
    res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Field-Key": fieldKey() },
      body: JSON.stringify(body),
    });
  } catch (_) {
    throw new Error("Cannot reach TasMap — check the connection");
  }
  if (res.status === 401) {
    localStorage.removeItem("tasmap_field_key");
    $("gate").classList.add("open");
    throw new Error("key rejected — re-enter it");
  }
  return jsonResponse(res);
}

function toast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.style.display = "block";
  setTimeout(() => { t.style.display = "none"; }, 1800);
}

function debounceLoad() {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(loadTasks, 350);
}

async function loadTasks() {
  const suburb = $("suburb").value;
  const q = $("q").value.trim();
  let data;
  try {
    data = await api(`/api/field_tasks?suburb=${encodeURIComponent(suburb)}&q=${encodeURIComponent(q)}`);
  } catch (err) {
    $("list").innerHTML = `<div class="empty">${err.message}</div>`;
    return;
  }
  tasks = data.tasks;
  $("progress").textContent =
    `${data.done_today} verified today · ${data.open_total.toLocaleString()} in the queue`;

  if ($("suburb").options.length <= 1) {
    data.suburbs.forEach((s) => {
      const opt = document.createElement("option");
      opt.value = opt.textContent = s;
      $("suburb").appendChild(opt);
    });
  }

  $("list").innerHTML = tasks.map((t, i) => `
    <div class="task" onclick="openTask(${i})">
      <div class="name">${t.name}<span class="badge b-${t.ladder_stage}">${t.ladder_stage}</span></div>
      <div class="meta">${t.category} · ${t.street ? t.street + ", " : ""}${t.suburb}</div>
      <div class="why">${t.reason} · priority ${t.priority}</div>
    </div>`).join("")
    || `<div class="empty">No open tasks here — pick another town or clear the search.</div>`;
}

function openTask(i) {
  current = tasks[i];
  const t = current;
  const maps = `https://www.google.com/maps/search/?api=1&query=${t.lat},${t.lon}`;
  $("sheet").innerHTML = `
    <a class="back" onclick="closeSheet()">← back to queue</a>
    <h2>${t.name}</h2>
    <div class="sub">${t.category} · ${t.street ? t.street + ", " : ""}${t.suburb} ·
      score ${t.digital_score}/100 · <a class="mapslink" href="${maps}" target="_blank">open in Maps ↗</a></div>
    <label>Website</label><input class="f" id="f-website" value="${t.website || ""}" placeholder="none listed">
    <label>Phone</label><input class="f" id="f-phone" value="${t.phone || ""}" placeholder="none listed" inputmode="tel">
    <label>Email</label><input class="f" id="f-email" value="${t.email || ""}" placeholder="none listed" inputmode="email">
    <label>Opening hours</label><input class="f" id="f-hours" value="${t.opening_hours || ""}" placeholder="e.g. Mo-Fr 09:00-17:00">
    <div class="btnrow">
      <button class="big b-confirm" onclick="submitVisit('confirmed on site', false)">✓ All correct — verify</button>
      <button class="big b-save" onclick="submitVisit('details corrected on site', true)">💾 Save changes + verify</button>
      <button class="big b-closed" onclick="submitVisit('business closed / gone', false)">✕ Closed / gone</button>
    </div>`;
  $("sheet").classList.add("open");
  window.scrollTo(0, 0);
}

function closeSheet() {
  $("sheet").classList.remove("open");
  current = null;
}

async function submitVisit(outcome, withChanges) {
  if (!current) return;
  const body = { business_id: current.id, outcome };
  if (withChanges) {
    body.changes = {
      website: $("f-website").value,
      phone: $("f-phone").value,
      email: $("f-email").value,
      opening_hours: $("f-hours").value,
    };
  }
  try {
    await post("/api/field_update", body);
    toast(outcome === "business closed / gone" ? "Marked closed" : "Verified ✓");
    closeSheet();
    loadTasks();
  } catch (err) {
    toast("Error: " + err.message);
  }
}

window.openTask = openTask;
window.closeSheet = closeSheet;
window.submitVisit = submitVisit;
window.saveKey = saveKey;
window.loadTasks = loadTasks;

/* ---------- Tas Darshan: town observations (Ground Intelligence Part 7) --- */
const OBS_KINDS = [
  ["car_scan", "Cars on main street", "number"],
  ["for_lease", "For-lease shopfronts", "number"],
  ["help_wanted", "Help-wanted signs", "number"],
  ["queue", "Longest queue (who · how many)", "text"],
  ["change", "What changed since last visit", "text"],
];

function renderObsCard() {
  const town = $("suburb").value;
  const card = $("obscard");
  if (!town) { card.style.display = "none"; return; }
  card.style.display = "block";
  $("obs-town-label").textContent = "· " + town;
  $("obs-rows").innerHTML = OBS_KINDS.map(([kind, label, type]) => `
    <div style="display:flex; gap:8px; margin:6px 0; align-items:center">
      <span style="flex:0 0 46%; font-size:12px; color:var(--ink)">${label}</span>
      <input class="f" id="obs-${kind}" style="padding:8px; font-size:14px; flex:1"
             ${type === "number" ? 'inputmode="numeric"' : ""} placeholder="—">
      <button class="big b-confirm" style="width:auto; padding:8px 12px; font-size:12px; margin:0"
              onclick="saveObs('${kind}')">✓</button>
    </div>`).join("");
  loadObsDeltas(town);
}

async function saveObs(kind) {
  const town = $("suburb").value;
  const value = $(`obs-${kind}`).value.trim();
  if (!town || !value) { toast("Pick a town and enter a value"); return; }
  try {
    const out = await post("/api/field_observe", { town, kind, value });
    $(`obs-${kind}`).value = "";
    $("obs-msg").textContent = `Saved ${kind} for ${town} ✓`;
    showDeltas(out.town_deltas);
  } catch (err) {
    toast("Error: " + err.message);
  }
}

async function loadObsDeltas(town) {
  $("obs-deltas").textContent = "";
  $("obs-msg").textContent = "";
}

function showDeltas(deltas) {
  if (!deltas || !deltas.length) { $("obs-deltas").textContent = ""; return; }
  $("obs-deltas").innerHTML = "<b>Change since last visit:</b> " + deltas.map((d) =>
    d.direction
      ? `${d.kind} ${d.previous}→${d.latest} (${d.direction})`
      : `${d.kind}: "${d.previous}" → "${d.latest}"`).join(" · ");
}

window.saveObs = saveObs;
window.renderObsCard = renderObsCard;

// re-render the card whenever the town filter changes
document.getElementById("suburb").addEventListener("change", renderObsCard);

/* ---------- walking route: verify the max businesses per walk ---------- */
async function loadWalkRoute() {
  const town = $("suburb").value;
  if (!town) { toast("Pick a town first"); return; }
  let d;
  try { d = await api(`/api/walk_route?suburb=${encodeURIComponent(town)}&limit=40`); }
  catch (err) { toast("Error: " + err.message); return; }
  if (!d.stops.length) { toast(d.note); return; }
  tasks = d.stops.map((s) => ({
    id: s.id, name: s.name, category: s.category, street: s.street,
    suburb: town, lat: s.lat, lon: s.lon, digital_score: s.score,
    ladder_stage: s.stage, reason: `stop ${s.order} · ${s.leg_m}m walk`,
    priority: s.order, website: null, phone: null, email: null,
    opening_hours: null,
  }));
  $("progress").textContent =
    `WALKING ROUTE: ${d.note} ~${d.est_minutes} min total`;
  $("list").innerHTML = tasks.map((t, i) => `
    <div class="task" onclick="openTask(${i})">
      <div class="name"><span style="color:var(--moss);font-weight:700">${i + 1}.</span> ${t.name}<span class="badge b-${t.ladder_stage}">${t.ladder_stage}</span></div>
      <div class="meta">${t.category} · ${t.street ? t.street + ", " : ""}${t.suburb}</div>
      <div class="why">${t.reason}</div>
    </div>`).join("");
}
window.loadWalkRoute = loadWalkRoute;

// add the route button beside the filters
(() => {
  const btn = document.createElement("button");
  btn.textContent = "🚶 route";
  btn.className = "big b-save";
  btn.style.cssText = "width:auto;padding:12px 14px;font-size:13px;flex:0 0 auto";
  btn.onclick = loadWalkRoute;
  document.querySelector(".filters").appendChild(btn);
})();
window.debounceLoad = debounceLoad;

(async function boot() {
  await ensureKey();
  await loadTasks();
})();
