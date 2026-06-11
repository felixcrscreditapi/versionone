/* Performance Culture — interactions: search palette, drawer, nav state, TOC. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  /* ---- nav scroll state ---- */
  const nav = $("[data-nav]");
  const onScroll = () => nav && nav.toggleAttribute("data-scrolled", window.scrollY > 8);
  onScroll();
  addEventListener("scroll", onScroll, { passive: true });

  /* ---- mobile drawer ---- */
  const menuBtn = $("[data-menu]"), drawer = $("[data-drawer]");
  const setDrawer = (open) => {
    if (!drawer) return;
    drawer.hidden = !open;
    menuBtn.setAttribute("aria-expanded", String(open));
    document.body.style.overflow = open ? "hidden" : "";
  };
  menuBtn && menuBtn.addEventListener("click", () =>
    setDrawer(menuBtn.getAttribute("aria-expanded") !== "true"));
  drawer && $$("a", drawer).forEach(a => a.addEventListener("click", () => setDrawer(false)));

  /* ---- search palette ---- */
  const modal = $("[data-search-modal]");
  const input = $("[data-search-input]");
  const results = $("[data-search-results]");
  const empty = $("[data-search-empty]");
  let index = null, sel = -1, loading = false;

  const esc = (s) => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const mark = (text, q) => {
    if (!q) return esc(text);
    const i = text.toLowerCase().indexOf(q.toLowerCase());
    if (i < 0) return esc(text);
    return esc(text.slice(0, i)) + "<mark>" + esc(text.slice(i, i + q.length)) + "</mark>" + esc(text.slice(i + q.length));
  };

  async function ensureIndex() {
    if (index || loading) return;
    loading = true;
    try { index = await (await fetch("search-index.json")).json(); }
    catch (e) { index = []; }
    loading = false;
  }
  const openSearch = async () => {
    if (!modal) return;
    await ensureIndex();
    modal.hidden = false;
    document.body.style.overflow = "hidden";
    input.value = ""; sel = -1; render("");
    requestAnimationFrame(() => input.focus());
  };
  const closeSearch = () => {
    if (!modal) return;
    modal.hidden = true;
    document.body.style.overflow = "";
  };

  function score(item, q) {
    const t = item.title.toLowerCase(), s = (item.summary || "").toLowerCase(),
      x = (item.text || "").toLowerCase(), e = (item.eyebrow || "").toLowerCase();
    let n = 0;
    if (t.includes(q)) n += t.startsWith(q) ? 60 : 40;
    if (e.includes(q)) n += 12;
    if (s.includes(q)) n += 14;
    if (x.includes(q)) n += 6;
    // token overlap
    q.split(/\s+/).filter(Boolean).forEach(tok => {
      if (t.includes(tok)) n += 8;
      if (s.includes(tok) || x.includes(tok)) n += 2;
    });
    return n;
  }
  function render(q) {
    if (!index) return;
    q = q.trim().toLowerCase();
    let items = index.filter(i => i.cat !== "home");
    if (q) {
      items = items.map(i => ({ i, n: score(i, q) })).filter(o => o.n > 0)
        .sort((a, b) => b.n - a.n).map(o => o.i);
    }
    items = items.slice(0, 8);
    sel = items.length ? 0 : -1;
    empty.hidden = items.length > 0;
    results.innerHTML = items.map((i, k) =>
      `<li><a href="${i.slug}" class="${k === 0 ? "sel" : ""}" data-k="${k}">
        <span class="sr-ey">${esc(i.eyebrow || "")}</span>
        <span class="sr-t">${mark(i.title, q)}</span>
        <span class="sr-s">${mark((i.summary || "").slice(0, 110), q)}</span>
      </a></li>`).join("");
  }
  const move = (d) => {
    const links = $$("a", results); if (!links.length) return;
    links[sel] && links[sel].classList.remove("sel");
    sel = (sel + d + links.length) % links.length;
    links[sel].classList.add("sel");
    links[sel].scrollIntoView({ block: "nearest" });
  };

  $$("[data-search]").forEach(b => b.addEventListener("click", (e) => { e.preventDefault(); setDrawer(false); openSearch(); }));
  input && input.addEventListener("input", () => render(input.value));
  modal && modal.addEventListener("click", (e) => { if (e.target === modal) closeSearch(); });
  document.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); modal && !modal.hidden ? closeSearch() : openSearch(); return; }
    if (modal && !modal.hidden) {
      if (e.key === "Escape") closeSearch();
      else if (e.key === "ArrowDown") { e.preventDefault(); move(1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); move(-1); }
      else if (e.key === "Enter") { const a = $$("a", results)[sel]; if (a) location.href = a.href; }
    }
  });

  /* ---- TOC active section highlighting ---- */
  const toc = $("[data-toc]");
  if (toc) {
    const links = new Map($$("a", toc).map(a => [a.getAttribute("href").slice(1), a]));
    const heads = [...links.keys()].map(id => document.getElementById(id)).filter(Boolean);
    if (heads.length) {
      const io = new IntersectionObserver((entries) => {
        entries.forEach(en => {
          if (en.isIntersecting) {
            links.forEach(l => l.classList.remove("active"));
            const a = links.get(en.target.id);
            a && a.classList.add("active");
          }
        });
      }, { rootMargin: "-10% 0px -75% 0px", threshold: 0 });
      heads.forEach(h => io.observe(h));
    }
  }

  /* ---- reading progress bar (doc pages) ---- */
  const bar = $("[data-progress]");
  if (bar && document.body.classList.contains("doc")) {
    const art = $(".doc") || document.documentElement;
    const upd = () => {
      const r = art.getBoundingClientRect();
      const total = r.height - innerHeight;
      const done = Math.min(Math.max(-r.top, 0), total > 0 ? total : 1);
      bar.style.width = (total > 0 ? (done / total) * 100 : 0) + "%";
    };
    upd();
    addEventListener("scroll", upd, { passive: true });
    addEventListener("resize", upd);
  }
})();
