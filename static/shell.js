/* TasMap shell — shared header and command palette.
 *
 * A page opts in by linking shell.css and this file and setting
 * <body data-page="councils">. The header is rendered here rather than
 * copied into each page so the navigation can never drift between them,
 * which is exactly what had happened: four pages, four different headers.
 *
 * The map (index.html) keeps its own purpose-built toolbar and sets
 * data-shell="palette-only" to take the palette without the header.
 */
(function () {
  "use strict";

  const PAGES = [
    { key: "home",     label: "Home",          href: "/home.html" },
    { key: "map",      label: "Map",           href: "/" },
    { key: "topics",   label: "Data by topic", href: "/metrics.html" },
    { key: "councils", label: "Councils",      href: "/regions.html" },
    { key: "compare",  label: "Compare",       href: "/compare.html" },
    { key: "method",   label: "Methodology",   href: "/methodology.html" },
  ];

  // Views that live inside the map. Opening one from another page needs the
  // map to read the hash on arrival -- app.js does that.
  const MAP_VIEWS = [
    ["Map — the whole island",  "#view=map"],
    ["Startup radar",           "#view=startups"],
    ["Sectors",                 "#view=sectors"],
    ["Council data product",    "#view=council"],
    ["Visitor economy network", "#view=ecosystem"],
    ["Supply pipeline",         "#view=pipeline"],
    ["State pulse",             "#view=pulse"],
    ["Oracle predictions",      "#view=oracle"],
    ["Prediction accuracy",     "#view=accuracy"],
  ];

  const MAX_PER_GROUP = 6;
  const SEARCH_DEBOUNCE_MS = 160;

  const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  };

  /* ── header ────────────────────────────────────────────────────────── */
  function renderHeader(current) {
    const nav = el("nav", "shell-nav");
    const logo = el("a", "shell-logo");
    logo.href = "/home.html";
    logo.innerHTML = 'TAS<span>MAP</span>';
    nav.appendChild(logo);

    const links = el("div", "shell-links");
    for (const p of PAGES) {
      const a = el("a", null, p.label);
      a.href = p.href;
      // aria-current is both the screen-reader signal and the CSS hook, so
      // the underline and the announced state cannot disagree.
      if (p.key === current) a.setAttribute("aria-current", "page");
      links.appendChild(a);
    }
    nav.appendChild(links);

    // A page can add its own calls to action without re-declaring the whole
    // header: <template id="shell-actions"> … </template>. Home uses this for
    // "Explore the data" / "Open the map".
    const right = el("div", "shell-right");
    const actions = document.getElementById("shell-actions");
    if (actions && "content" in actions) {
      right.appendChild(actions.content.cloneNode(true));
    }
    right.appendChild(paletteButton());
    nav.appendChild(right);
    document.body.insertBefore(nav, document.body.firstChild);
  }

  function paletteButton() {
    const mac = /Mac|iPhone|iPad/.test(navigator.platform || "");
    const b = el("button", "shell-k");
    b.type = "button";
    b.setAttribute("aria-label", "Open the command palette");
    b.innerHTML = `<span aria-hidden="true">⌕</span><span>Search anything</span>` +
                  `<kbd>${mac ? "⌘" : "Ctrl"} K</kbd>`;
    b.addEventListener("click", () => Palette.open());
    return b;
  }

  /* ── command palette ───────────────────────────────────────────────── */
  const Palette = {
    scrim: null, input: null, list: null,
    items: [], cursor: 0, timer: null, catalogue: null,

    build() {
      if (this.scrim) return;
      const scrim = el("div", "pal-scrim");
      scrim.hidden = true;
      scrim.setAttribute("role", "dialog");
      scrim.setAttribute("aria-modal", "true");
      scrim.setAttribute("aria-label", "Command palette");

      const pal = el("div", "pal");
      const input = el("input", "pal-input");
      input.type = "text";
      input.placeholder = "Jump to a page, council, metric or business…";
      input.setAttribute("aria-label", "Search TasMap");
      const list = el("div", "pal-list");
      list.setAttribute("role", "listbox");

      const foot = el("div", "pal-foot");
      foot.innerHTML = "<span><b>↑↓</b> move</span><span><b>↵</b> open</span>" +
                       "<span><b>esc</b> close</span>";

      pal.append(input, list, foot);
      scrim.appendChild(pal);
      document.body.appendChild(scrim);

      scrim.addEventListener("mousedown", (e) => {
        if (e.target === scrim) this.close();
      });
      input.addEventListener("input", () => this.queue());
      input.addEventListener("keydown", (e) => this.onKey(e));

      this.scrim = scrim; this.input = input; this.list = list;
    },

    open() {
      this.build();
      this.scrim.hidden = false;
      this.input.value = "";
      this.input.focus();
      this.render(this.staticMatches(""));
      this.loadCatalogue();
    },

    close() {
      if (this.scrim) this.scrim.hidden = true;
    },

    isOpen() { return this.scrim && !this.scrim.hidden; },

    /* Councils and metrics come from the live API, so the palette lists
     * exactly what the database holds rather than a copy that goes stale. */
    async loadCatalogue() {
      if (this.catalogue) return;
      this.catalogue = { councils: [], metrics: [] };
      try {
        const [roster, cat] = await Promise.all([
          fetch("/api/lga").then((r) => r.json()),
          fetch("/api/lga/catalogue").then((r) => r.json()),
        ]);
        if (roster.success) this.catalogue.councils = roster.data.lgas || [];
        if (cat.success) {
          for (const [key, topic] of Object.entries(cat.data.topics || {})) {
            for (const m of topic.metrics || []) {
              this.catalogue.metrics.push(
                { label: m.label, metric: m.metric, topic: key });
            }
          }
        }
      } catch (err) {
        // A palette that cannot reach the API still navigates between pages;
        // losing the extras is not worth breaking it over.
        this.catalogue.error = String(err);
      }
      if (this.isOpen()) this.queue(0);
    },

    queue(delay = SEARCH_DEBOUNCE_MS) {
      clearTimeout(this.timer);
      this.timer = setTimeout(() => this.search(), delay);
    },

    staticMatches(q) {
      const hit = (s) => s.toLowerCase().includes(q);
      const groups = [];
      const pages = PAGES.filter((p) => hit(p.label))
        .map((p) => ({ icon: "◆", label: p.label, hint: "page", href: p.href }));
      if (pages.length) groups.push({ name: "Pages", items: pages });

      const views = MAP_VIEWS.filter(([label]) => hit(label))
        .map(([label, hash]) => ({ icon: "▦", label, hint: "map view",
                                   href: "/" + hash }));
      if (views.length) groups.push({ name: "Map views", items: views });

      const cat = this.catalogue || { councils: [], metrics: [] };
      const councils = cat.councils.filter(hit).slice(0, MAX_PER_GROUP)
        .map((c) => ({ icon: "◉", label: c, hint: "council",
                       href: "/regions.html?council=" + encodeURIComponent(c) }));
      if (councils.length) groups.push({ name: "Councils", items: councils });

      const metrics = cat.metrics.filter((m) => hit(m.label)).slice(0, MAX_PER_GROUP)
        .map((m) => ({ icon: "▤", label: m.label, hint: m.topic,
                       href: `/metrics.html?topic=${m.topic}#${m.metric}` }));
      if (metrics.length) groups.push({ name: "Metrics", items: metrics });
      return groups;
    },

    async search() {
      const q = this.input.value.trim().toLowerCase();
      const groups = this.staticMatches(q);
      this.render(groups);
      if (q.length < 2) return;
      // Businesses are far too many to hold client-side, so they are asked
      // for only once there is something to ask with.
      try {
        const r = await fetch("/api/search?q=" + encodeURIComponent(q));
        const j = await r.json();
        if (!j.success) return;
        if (this.input.value.trim().toLowerCase() !== q) return;  // stale
        const extra = [];
        const mapped = (j.data.mapped || []).slice(0, MAX_PER_GROUP).map((b) => ({
          icon: "·", label: b.name, hint: b.suburb || b.region || "mapped",
          href: "/#business=" + b.id,
        }));
        if (mapped.length) extra.push({ name: "On the map", items: mapped });
        // Registered-but-unmapped businesses are the point of the project, so
        // the palette surfaces them beside the mapped ones rather than hiding
        // them behind a separate search.
        const reg = (j.data.registered || []).slice(0, MAX_PER_GROUP).map((b) => ({
          icon: "◌", label: b.name, hint: b.postcode || "registered only",
          href: "/#abn=" + b.abn,
        }));
        if (reg.length) extra.push({ name: "Registered, not yet mapped", items: reg });
        if (extra.length) this.render(groups.concat(extra));
      } catch (err) { /* page navigation still works without business hits */ }
    },

    render(groups) {
      this.list.innerHTML = "";
      this.items = [];
      for (const g of groups) {
        this.list.appendChild(el("div", "pal-group", g.name));
        for (const it of g.items) {
          const b = el("button", "pal-item");
          b.type = "button";
          b.setAttribute("role", "option");
          b.append(el("span", "pal-ico", it.icon),
                   el("span", "pal-label", it.label),
                   el("span", "pal-hint", it.hint));
          b.addEventListener("click", () => this.go(it));
          this.list.appendChild(b);
          this.items.push({ node: b, item: it });
        }
      }
      if (!this.items.length) {
        this.list.appendChild(el("div", "pal-empty", "Nothing matches that."));
      }
      this.cursor = 0;
      this.mark();
    },

    mark() {
      this.items.forEach((x, i) => {
        const on = i === this.cursor;
        x.node.setAttribute("aria-selected", on ? "true" : "false");
        if (on) x.node.scrollIntoView({ block: "nearest" });
      });
    },

    onKey(e) {
      if (e.key === "Escape") { this.close(); return; }
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (!this.items.length) return;
        const step = e.key === "ArrowDown" ? 1 : -1;
        this.cursor = (this.cursor + step + this.items.length) % this.items.length;
        this.mark();
        return;
      }
      if (e.key === "Enter" && this.items[this.cursor]) {
        e.preventDefault();
        this.go(this.items[this.cursor].item);
      }
    },

    go(item) {
      this.close();
      const here = location.pathname.replace(/index\.html$/, "");
      const [path, hash] = item.href.split("#");
      const target = path.replace(/index\.html$/, "");
      // Same page with only a different hash: assigning location.href would
      // not reload, and nothing would react. Fire hashchange explicitly.
      if (hash && (target === here || target === "/" && here === "/")) {
        if (location.hash === "#" + hash) {
          window.dispatchEvent(new HashChangeEvent("hashchange"));
        } else {
          location.hash = hash;
        }
        return;
      }
      location.href = item.href;
    },
  };

  /* ── wiring ────────────────────────────────────────────────────────── */
  function shortcut(e) {
    const k = e.key.toLowerCase();
    if ((e.metaKey || e.ctrlKey) && k === "k") {
      e.preventDefault();
      Palette.isOpen() ? Palette.close() : Palette.open();
      return;
    }
    // "/" is the other half of the convention, but only when the person is
    // not already typing into something.
    if (e.key === "/" && !Palette.isOpen()) {
      const t = e.target;
      const typing = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" ||
                           t.isContentEditable);
      if (typing) return;
      e.preventDefault();
      Palette.open();
    }
  }

  function start() {
    const mode = document.body.dataset.shell;
    if (mode !== "palette-only") renderHeader(document.body.dataset.page);
    document.addEventListener("keydown", shortcut);
    window.TasMapPalette = Palette;      // so the map's own toolbar can open it
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
