/* TasMap figures — the card and the detail dashboard for any published number.
 *
 * One component, used by the topic page and the sector dashboard, so a
 * figure reads the same wherever it appears.
 *
 * The rules it will not break, because they are what the project is for:
 *   - a value that is unknown shows as "not available", never as 0;
 *   - a line is only drawn when there are enough real readings for one
 *     (the API decides this: has_history);
 *   - a benchmark difference is only shown where subtracting means something
 *     (the API decides this: against.comparable);
 *   - nothing is coloured to say a number is good or bad.
 */
(function (global) {
  "use strict";

  const MIN_SPARK_POINTS = 3;

  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /** A value with its unit, in the form a reader expects for that unit. */
  function fmt(v, unit) {
    if (v === null || v === undefined) return null;
    const u = (unit || "").trim();
    if (u === "%") return v.toFixed(1) + "%";
    const n = Math.abs(v) >= 1000 ? Math.round(v).toLocaleString()
            : (Number.isInteger(v) ? String(v) : v.toFixed(1));
    if (!u || u === "persons") return n;
    return n + " " + u;
  }

  const signed = (v, measure) =>
    (v > 0 ? "↑ " : v < 0 ? "↓ " : "→ ") +
    Math.abs(v).toLocaleString() + (measure ? " " + measure : "");

  /* ── small SVG charts ──────────────────────────────────────────────── */
  function sparkPath(values, w, h, pad = 3) {
    const lo = Math.min(...values), hi = Math.max(...values);
    const span = hi - lo || 1;
    const stepX = values.length > 1 ? (w / (values.length - 1)) : 0;
    return values.map((v, i) => {
      const x = (i * stepX).toFixed(1);
      const y = (pad + (h - pad * 2) * (1 - (v - lo) / span)).toFixed(1);
      return (i ? "L" : "M") + x + " " + y;
    }).join(" ");
  }

  function spark(series) {
    if (!series || series.length < MIN_SPARK_POINTS) return "";
    const vals = series.map((p) => p.value ?? p.median);
    const w = 300, h = 50;
    const d = sparkPath(vals, w, h);
    const area = d + ` L${w} ${h} L0 ${h} Z`;
    return `<svg class="fig-spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"
              aria-hidden="true"><path class="area" d="${area}"/><path d="${d}"/></svg>
            <div class="fig-ends"><span>${esc(series[0].period)}</span>
              <span>${esc(series[series.length - 1].period)}</span></div>`;
  }

  /** Where this council sits between the lowest and highest council. */
  function spread(f) {
    if (f.min == null || f.max == null) return "";
    const span = (f.max - f.min) || 1;
    const at = Math.max(0, Math.min(100, ((f.median - f.min) / span) * 100));
    const bench = f.against && f.against.value != null
      ? Math.max(0, Math.min(100, ((f.against.value - f.min) / span) * 100)) : null;
    return `<div class="fig-spread">
      <div class="fig-rail">
        ${bench === null ? "" : `<i class="fig-mark" style="left:${bench.toFixed(1)}%"
            title="Tasmania ${esc(fmt(f.against.value, f.unit))}"></i>`}
        <i class="fig-dot" style="left:${at.toFixed(1)}%"></i>
      </div>
      <div class="fig-ends"><span><b>${esc(fmt(f.min, f.unit))}</b> ${esc(f.min_lga || "")}</span>
        <span>${esc(f.max_lga || "")} <b>${esc(fmt(f.max, f.unit))}</b></span></div></div>`;
  }

  /**
   * A horizontal bar chart for any labelled list of numbers.
   *
   * items: [{label, value, note, highlight}]
   * opts:  {unit, tone, ref, refLabel, limit, empty}
   *
   * Bars are scaled against the largest value present, never against a round
   * number chosen to flatter them. A row whose value is null is listed with
   * "not available" and no bar, because an absent figure is not a short one.
   */
  function bars(items, opts) {
    const o = opts || {};
    const list = (items || []).slice(0, o.limit || 12);
    if (!list.length) return `<p class="bempty">${esc(o.empty || "Nothing to show.")}</p>`;
    const known = list.filter((r) => r.value !== null && r.value !== undefined);
    if (!known.length) return `<p class="bempty">${esc(o.empty || "No figures published.")}</p>`;
    const hi = Math.max(...known.map((r) => Math.abs(r.value)), o.ref || 0) || 1;
    const tone = o.tone ? " " + o.tone : "";
    const refPct = o.ref ? Math.min(100, (o.ref / hi) * 100) : null;

    const rows = list.map((r) => {
      if (r.value === null || r.value === undefined) {
        return `<div class="brow"><span class="blab">${esc(r.label)}</span>
          <span class="btrack"></span>
          <b class="bval" style="color:var(--ink-faint)">not available</b></div>`;
      }
      const pct = (Math.abs(r.value) / hi) * 100;
      return `<div class="brow"><span class="blab" title="${esc(r.label)}">${esc(r.label)}</span>
        <span class="btrack">
          <i class="bfill${r.highlight ? " alt" : tone}" style="width:${pct.toFixed(1)}%"></i>
          ${refPct === null ? "" : `<i class="bref" style="left:${refPct.toFixed(1)}%"></i>`}
        </span>
        <b class="bval">${esc(fmt(r.value, o.unit))}${
          r.note ? ` <span class="bnote">${esc(r.note)}</span>` : ""}</b></div>`;
    }).join("");

    return `<div class="bchart">${rows}</div>${
      o.refLabel ? `<p class="bref-key">│ ${esc(o.refLabel)}</p>` : ""}`;
  }

  /* ── the card ──────────────────────────────────────────────────────── */
  /** `f` is one metric entry from /api/lga/catalogue. */
  function card(f) {
    const value = fmt(f.median, f.unit);
    const chips = [];
    // Difference against Tasmania, but only where a difference means
    // something. For a count metric the API sets comparable:false and we
    // show the state total as context instead of a gap.
    if (f.against && f.against.comparable && f.against.diff != null) {
      chips.push(`<span class="fig-chip"><b>${esc(signed(f.against.diff,
        f.against.measure))}</b> <i>vs Tasmania</i></span>`);
    } else if (f.against) {
      chips.push(`<span class="fig-chip"><i>Tasmania</i> <b>${esc(
        fmt(f.against.value, f.unit))}</b></span>`);
    }
    // Movement is stated as a fact. Whether it is welcome is not asserted:
    // regional_report.DIRECTION is empty by policy.
    if (f.trend && f.trend.points >= MIN_SPARK_POINTS) {
      chips.push(`<span class="fig-chip"><b>${esc(signed(f.trend.delta,
        f.unit === "%" ? "pts" : ""))}</b> <i>since ${esc(f.trend.from)}</i></span>`);
    }
    if (f.councils_with_data < f.councils_total) {
      chips.push(`<span class="fig-chip"><i>${f.councils_with_data} of ${
        f.councils_total} councils have a figure</i></span>`);
    }

    const face = (f.series && f.series.length >= MIN_SPARK_POINTS)
      ? spark(f.series) : spread(f);

    return `<button class="fig" data-metric="${esc(f.metric)}"
        aria-label="Open ${esc(f.label)}">
      <span class="fig-go" aria-hidden="true">→</span>
      <div class="fig-kicker">${esc((f.domain || "").toUpperCase())} · <em>${
        esc(f.subtopic || "")}</em></div>
      <h3 class="fig-title">${esc(f.label)}</h3>
      <p class="fig-what">${esc(f.counts || "")}</p>
      <div class="fig-value">${value === null
        ? '<span class="fig-unknown">not available</span>' : esc(value)}</div>
      <div class="fig-vsub">median council · ${esc(f.period || "")}</div>
      <div class="fig-evidence">
        <div class="fig-face">${face}</div>
        <div class="fig-back">
          ${chips.join("")}
          <div class="fig-src">${esc(f.source || "")}</div>
          <div class="fig-acts"><a>Full history →</a></div>
        </div>
      </div>
    </button>`;
  }

  /* ── the detail dashboard ──────────────────────────────────────────── */
  const Detail = {
    scrim: null, box: null, f: null, mode: "line", region: null, range: "all",

    build() {
      if (this.box) return;
      this.scrim = document.createElement("div");
      this.scrim.className = "fx-scrim";
      this.scrim.hidden = true;
      this.scrim.addEventListener("click", () => this.close());
      this.box = document.createElement("div");
      this.box.className = "fx";
      this.box.hidden = true;
      this.box.setAttribute("role", "dialog");
      this.box.setAttribute("aria-modal", "true");
      document.body.append(this.scrim, this.box);
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && !this.box.hidden) this.close();
      });
    },

    async open(metric, region) {
      this.build();
      this.scrim.hidden = this.box.hidden = false;
      this.box.innerHTML = '<div class="fx-empty">Loading…</div>';
      this.region = region || null;
      this.mode = "line";
      this.range = "all";
      await this.load(metric);
    },

    async load(metric) {
      try {
        const q = "/api/lga/figure?metric=" + encodeURIComponent(metric) +
          (this.region ? "&region=" + encodeURIComponent(this.region) : "");
        const j = await fetch(q).then((r) => r.json());
        if (!j.success) throw new Error(j.error || "could not load this figure");
        this.f = j.data;
        this.region = this.f.region;
        if (!this.f.has_history && this.mode === "line") this.mode = "bars";
        this.render();
      } catch (err) {
        this.box.innerHTML = `<div class="fx-empty">${esc(err.message)}</div>`;
      }
    },

    close() { if (this.box) this.scrim.hidden = this.box.hidden = true; },

    render() {
      const f = this.f;
      const regionOpts = f.regions.map((r) =>
        `<option${r === f.region ? " selected" : ""}>${esc(r)}</option>`).join("");
      this.box.innerHTML = `
        <div class="fx-head">
          <h2>${esc(f.label)}</h2>
          <div class="fx-pickers">
            <div class="fx-pick"><label for="fx-region">Region</label>
              <select id="fx-region">${regionOpts}</select></div>
            ${f.has_history ? `<div class="fx-pick"><label for="fx-range">Range</label>
              <select id="fx-range">
                <option value="all">All ${f.series.length} readings</option>
                <option value="12">Last 12</option>
                <option value="20">Last 20</option>
              </select></div>` : ""}
            <button class="fx-btn fx-close" id="fx-x" aria-label="Close">×</button>
          </div>
        </div>
        <div class="fx-body">
          <div class="fx-main">
            <div class="fx-bar">
              <h3>${esc(f.label)}${f.unit ? ` (${esc(f.unit)})` : ""}</h3>
              <div class="fx-seg" role="group" aria-label="Chart type">
                ${f.has_history ? this.segBtn("line", "Line") : ""}
                ${this.segBtn("bars", "Councils")}
                ${this.segBtn("table", "Table")}
              </div>
              <button class="fx-btn" id="fx-csv">Export CSV</button>
            </div>
            <div id="fx-view"></div>
          </div>
          ${this.rail()}
        </div>`;
      this.box.querySelector("#fx-x").addEventListener("click", () => this.close());
      this.box.querySelector("#fx-region").addEventListener("change", (e) => {
        this.region = e.target.value;
        this.load(f.metric);
      });
      const range = this.box.querySelector("#fx-range");
      if (range) {
        range.value = this.range;
        range.addEventListener("change", (e) => { this.range = e.target.value; this.draw(); });
      }
      this.box.querySelectorAll(".fx-seg button").forEach((b) =>
        b.addEventListener("click", () => { this.mode = b.dataset.mode; this.render(); }));
      this.box.querySelector("#fx-csv").addEventListener("click", () => this.exportCsv());
      this.draw();
    },

    segBtn(mode, label) {
      return `<button data-mode="${mode}" aria-pressed="${this.mode === mode}">${label}</button>`;
    },

    seriesInRange() {
      const s = this.f.series || [];
      const n = parseInt(this.range, 10);
      return Number.isFinite(n) ? s.slice(-n) : s;
    },

    draw() {
      const host = this.box.querySelector("#fx-view");
      if (!host) return;
      if (this.mode === "table") { host.innerHTML = this.tableHtml(); return; }
      if (this.mode === "line") { host.innerHTML = this.lineHtml(); return; }
      host.innerHTML = this.barsHtml();
    },

    lineHtml() {
      const s = this.seriesInRange();
      if (s.length < MIN_SPARK_POINTS) {
        return `<div class="fx-empty">This figure has ${s.length} reading${
          s.length === 1 ? "" : "s"}, so there is no trend to draw.<br>
          Use <b>Councils</b> to see how the 29 councils compare.</div>`;
      }
      const w = 820, h = 330, L = 54, B = 30;
      const vals = s.map((p) => p.value);
      const lo = Math.min(...vals), hi = Math.max(...vals), span = (hi - lo) || 1;
      const x = (i) => L + (w - L - 12) * (s.length > 1 ? i / (s.length - 1) : 0);
      const y = (v) => 12 + (h - B - 24) * (1 - (v - lo) / span);
      const d = s.map((p, i) => (i ? "L" : "M") + x(i).toFixed(1) + " " + y(p.value).toFixed(1)).join(" ");
      const ticks = [lo, lo + span / 2, hi].map((v) =>
        `<line class="grid" x1="${L}" x2="${w - 12}" y1="${y(v)}" y2="${y(v)}"/>
         <text x="${L - 8}" y="${y(v) + 4}" text-anchor="end">${esc(fmt(v, this.f.unit))}</text>`).join("");
      const every = Math.max(1, Math.ceil(s.length / 6));
      const labels = s.map((p, i) => (i % every === 0 || i === s.length - 1)
        ? `<text x="${x(i)}" y="${h - 8}" text-anchor="middle">${esc(p.period)}</text>` : "").join("");
      return `<svg class="fx-plot" viewBox="0 0 ${w} ${h}" role="img"
        aria-label="${esc(this.f.label)} for ${esc(this.f.region)}">
        ${ticks}<path class="line" d="${d}"/>${labels}</svg>`;
    },

    barsHtml() {
      const c = this.f.councils || [];
      if (!c.length) return `<div class="fx-empty">No council reports this figure.</div>`;
      const w = 820, rowH = 21, h = c.length * rowH + 18, L = 160;
      const hi = Math.max(...c.map((r) => Math.abs(r.value))) || 1;
      const bars = c.map((r, i) => {
        const len = (w - L - 86) * (Math.abs(r.value) / hi);
        const me = r.lga === this.f.region;
        return `<text x="${L - 10}" y="${i * rowH + 26}" text-anchor="end"
                  style="font-family:var(--sans)">${esc(r.lga)}</text>
          <rect class="bar${me ? " me" : ""}" x="${L}" y="${i * rowH + 15}"
                width="${len.toFixed(1)}" height="13" rx="2"/>
          <text x="${L + len + 8}" y="${i * rowH + 26}">${esc(fmt(r.value, this.f.unit))}</text>`;
      }).join("");
      return `<svg class="fx-plot" style="height:${h}px" viewBox="0 0 ${w} ${h}" role="img"
        aria-label="Every council on ${esc(this.f.label)}">${bars}</svg>${this.missingHtml()}`;
    },

    tableHtml() {
      const c = this.f.councils || [];
      const rows = c.map((r, i) =>
        `<tr class="${r.lga === this.f.region ? "me" : ""}"><td class="num">${i + 1}</td>
         <td>${esc(r.lga)}</td><td class="num">${esc(fmt(r.value, this.f.unit))}</td></tr>`).join("");
      const miss = (this.f.coverage.missing || []).map((m) =>
        `<tr><td class="num">—</td><td>${esc(m)}</td>
         <td class="num" style="color:var(--ink-faint)">not available</td></tr>`).join("");
      return `<table class="fx-tbl"><thead><tr><th class="num">#</th><th>Council</th>
        <th class="num">${esc(this.f.label)}${this.f.unit ? ` (${esc(this.f.unit)})` : ""}</th>
        </tr></thead><tbody>${rows}${miss}</tbody></table>`;
    },

    missingHtml() {
      const m = this.f.coverage.missing || [];
      if (!m.length) return "";
      return `<p class="fx-miss">No figure for ${esc(m.join(", "))} this period —
        left out of the chart rather than drawn as zero.</p>`;
    },

    rail() {
      const f = this.f;
      const v = fmt(f.value, f.unit);
      let benchRail = "";
      if (f.against && f.against.value != null) {
        benchRail = `<div class="fx-kv"><span>Tasmania</span>
          <b>${esc(fmt(f.against.value, f.unit))} (${esc(f.against.period)})</b></div>`;
        if (f.against.comparable && f.against.diff != null) {
          benchRail += `<div class="fx-kv"><span>Difference</span>
            <b>${esc(signed(f.against.diff, f.against.measure))}</b></div>`;
        } else if (f.against.note) {
          benchRail += `<p class="fx-note">${esc(f.against.note)}</p>`;
        }
      }
      // Where a publisher frames a direction as adverse, say so in THEIR
      // name. Where none is framed, say plainly that none is asserted.
      let reading = `This states what moved, not whether that is good — no
        publisher frames a direction for this figure, so TasMap asserts none.`;
      if (f.trend && f.trend.per) {
        reading = f.trend.adverse
          ? `${esc(f.trend.per)} treats a rise in this measure as adverse, so this
             movement runs the adverse way by their framing — not TasMap's.`
          : `${esc(f.trend.per)} treats a rise in this measure as adverse, so this
             movement runs the favourable way by their framing — not TasMap's.`;
      }
      const trend = f.trend
        ? `<div class="fx-sect">Trend</div>
           <div class="fx-big" style="font-size:19px${f.trend.adverse
             ? ";color:var(--amber)" : ""}">${esc(signed(f.trend.delta,
             f.trend.measure))}</div>
           <p class="fx-note">${f.trend.readings} readings from ${esc(f.trend.from)}
             to ${esc(f.trend.to)}. ${reading}</p>
           ${f.direction ? `<p class="fx-note" style="color:var(--ink-faint)">${
             esc(f.direction.basis)}</p>` : ""}`
        : `<div class="fx-sect">Trend</div>
           <p class="fx-note">Only one period is published, so there is no trend.</p>`;
      return `<div class="fx-rail">
        <div class="fx-sect">${esc(f.region)} · ${esc(f.period)}</div>
        <div class="fx-big">${v === null
          ? '<span class="fig-unknown">not available</span>' : esc(v)}</div>
        ${benchRail}
        ${trend}
        <div class="fx-sect">About this figure</div>
        <div class="fx-kv"><span>Published by</span><b>${esc(f.source || "—")}</b></div>
        <div class="fx-kv"><span>Period</span><b>${esc(f.period)}</b></div>
        <div class="fx-kv"><span>Coverage</span><b>${f.coverage.with_data} of
          ${f.coverage.of_councils} councils</b></div>
        <div class="fx-kv"><span>Evidence</span><b>${esc(f.grade || "—")}</b></div>
        <p class="fx-note"><b>What it counts.</b> ${esc(f.counts || "")}</p>
        <p class="fx-note"><b>Why it matters.</b> ${esc(f.matters || "")}</p>
        <p class="fx-note"><b>How it is measured.</b> ${esc(f.measured || "")}</p>
        ${f.caveat ? `<div class="fx-care"><b>Read with care.</b> ${esc(f.caveat)}</div>` : ""}
        ${f.source_url ? `<p class="fx-note"><a href="${esc(f.source_url)}" target="_blank"
          rel="noopener" style="color:var(--sea)">Publisher's page →</a></p>` : ""}
      </div>`;
    },

    /* Export is the point of a public-data tool: the figure must leave with
     * its provenance attached, not as a bare column of numbers. */
    exportCsv() {
      const f = this.f;
      const head = [
        `# ${f.label}${f.unit ? " (" + f.unit + ")" : ""}`,
        `# period: ${f.period}`,
        `# source: ${f.source || ""}`,
        `# source_url: ${f.source_url || ""}`,
        `# evidence grade: ${f.grade || ""}`,
        `# coverage: ${f.coverage.with_data} of ${f.coverage.of_councils} councils`,
        `# exported from TasMap`,
      ];
      const q = (s) => `"${String(s == null ? "" : s).replace(/"/g, '""')}"`;
      const lines = [...head];
      if (f.has_history) {
        lines.push("region,period,value,unit");
        f.series.forEach((p) =>
          lines.push([q(f.region), q(p.period), p.value, q(f.unit)].join(",")));
      } else {
        lines.push("council,value,unit,period");
        f.councils.forEach((r) =>
          lines.push([q(r.lga), r.value, q(f.unit), q(f.period)].join(",")));
        (f.coverage.missing || []).forEach((m) =>
          lines.push([q(m), "", q(f.unit), q(f.period)].join(",")));
      }
      const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `tasmap-${f.metric}-${f.period}`.replace(/[^\w.-]+/g, "-") + ".csv";
      a.click();
      URL.revokeObjectURL(a.href);
    },
  };

  global.TasFigure = { card, bars, fmt, spark, spread,
                       open: (m, r) => Detail.open(m, r) };
})(window);
