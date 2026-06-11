/* Performance Culture — interactive tools. Pure client-side, localStorage-backed. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => (s || "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const uid = () => Math.random().toString(36).slice(2, 8);
  const store = {
    get(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
  };
  const copy = (text, btn, label) => {
    const done = () => { if (btn) { const o = btn.textContent; btn.textContent = "Copied ✓"; setTimeout(() => btn.textContent = label || o, 1500); } };
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, done); else done();
  };

  /* ---------------------------------------------------- reflection prompts -- */
  $$("[data-reflect]").forEach((el) => {
    const key = "pc-reflect-" + el.getAttribute("data-reflect");
    const note = $("[data-reflect-note]", el), done = $("[data-reflect-done]", el), saved = $("[data-reflect-saved]", el);
    const data = store.get(key, { note: "", done: false });
    note.value = data.note || "";
    const setDone = (v) => { el.classList.toggle("is-done", v); done.textContent = v ? "Practiced ✓" : "Mark as practiced"; };
    setDone(!!data.done);
    let t;
    note.addEventListener("input", () => {
      data.note = note.value; store.set(key, data);
      saved.hidden = false; clearTimeout(t); t = setTimeout(() => saved.hidden = true, 1400);
    });
    done.addEventListener("click", () => { data.done = !data.done; store.set(key, data); setDone(data.done); });
  });

  /* ------------------------------------------------------- burndown builder - */
  const bd = $("[data-burndown-body]");
  if (bd) buildBurndown(bd);
  function buildBurndown(root) {
    const KEY = "pc-burndown";
    let s = store.get(KEY, { outcome: "", demo: [""], byWhen: "", tasks: [] });
    const save = () => store.set(KEY, s);
    const GROUPS = ["High", "Medium", "Low"];

    function render() {
      const total = s.tasks.length, doneN = s.tasks.filter(t => t.done).length;
      const pct = total ? Math.round((doneN / total) * 100) : 0;
      root.innerHTML = `
        <div class="bd-fields">
          <label class="bd-field"><span class="bd-label">Outcome</span>
            <textarea data-o rows="2" placeholder="The intended outcome, in one sentence…">${esc(s.outcome)}</textarea></label>
          <div class="bd-field"><span class="bd-label">Demonstrated by</span>
            <div data-demo>${s.demo.map((d, i) => `<div class="bd-demo-row"><input data-d="${i}" value="${esc(d)}" placeholder="A clear sign it is truly done…"><button type="button" class="bd-x" data-drm="${i}" aria-label="Remove">×</button></div>`).join("")}</div>
            <button type="button" class="bd-add" data-dadd>+ Add criterion</button></div>
          <label class="bd-field bd-when"><span class="bd-label">By when</span>
            <input type="date" data-w value="${esc(s.byWhen)}"></label>
        </div>
        <div class="bd-burn">
          <div class="bd-burn-top"><span class="bd-burn-label">Burndown</span>
            <span class="bd-burn-num">${doneN}/${total} complete · ${total - doneN} remaining</span></div>
          <div class="bd-bar"><div class="bd-bar-fill" style="width:${pct}%"></div></div>
        </div>
        <div class="bd-ledger">
          ${GROUPS.map(g => `
            <div class="bd-col">
              <div class="bd-col-h">${g}</div>
              <ul class="bd-tasks">
                ${s.tasks.filter(t => t.pri === g).map(t => `
                  <li class="bd-task ${t.done ? "done" : ""}">
                    <button type="button" class="bd-check ${t.done ? "on" : ""}" data-tg="${t.id}" aria-label="Toggle complete"></button>
                    <span>${esc(t.text)}</span>
                    <button type="button" class="bd-x" data-trm="${t.id}" aria-label="Remove">×</button></li>`).join("")}
              </ul>
              <form class="bd-addtask" data-addg="${g}"><input placeholder="Add a ${g.toLowerCase()} item…" aria-label="Add ${g} task"><button type="submit" aria-label="Add">+</button></form>
            </div>`).join("")}
        </div>
        <div class="bd-actions"><button type="button" class="bd-btn" data-copy>Copy as text</button>
          <button type="button" class="bd-btn bd-btn--ghost" data-reset>Reset</button>
          <span class="bd-saved" data-bsaved hidden>Saved on this device</span></div>`;
      bind();
    }
    const flash = () => { const e = $("[data-bsaved]", root); if (e) { e.hidden = false; clearTimeout(flash._t); flash._t = setTimeout(() => e.hidden = true, 1200); } };
    function bind() {
      $("[data-o]", root).addEventListener("input", e => { s.outcome = e.target.value; save(); flash(); });
      $$("[data-d]", root).forEach(i => i.addEventListener("input", e => { s.demo[+e.target.dataset.d] = e.target.value; save(); flash(); }));
      $$("[data-drm]", root).forEach(b => b.addEventListener("click", () => { s.demo.splice(+b.dataset.drm, 1); if (!s.demo.length) s.demo = [""]; save(); render(); }));
      $("[data-dadd]", root).addEventListener("click", () => { s.demo.push(""); save(); render(); });
      $("[data-w]", root).addEventListener("input", e => { s.byWhen = e.target.value; save(); flash(); });
      $$("[data-tg]", root).forEach(b => b.addEventListener("click", () => { const t = s.tasks.find(x => x.id === b.dataset.tg); if (t) { t.done = !t.done; save(); render(); } }));
      $$("[data-trm]", root).forEach(b => b.addEventListener("click", () => { s.tasks = s.tasks.filter(x => x.id !== b.dataset.trm); save(); render(); }));
      $$("[data-addg]", root).forEach(f => f.addEventListener("submit", e => {
        e.preventDefault(); const inp = f.querySelector("input"); const v = inp.value.trim();
        if (v) { s.tasks.push({ id: uid(), text: v, pri: f.dataset.addg, done: false }); save(); render(); $(`[data-addg="${f.dataset.addg}"] input`, root).focus(); }
      }));
      $("[data-copy]", root).addEventListener("click", e => copy(asText(), e.target, "Copy as text"));
      $("[data-reset]", root).addEventListener("click", () => { if (confirm("Clear this burndown list?")) { s = { outcome: "", demo: [""], byWhen: "", tasks: [] }; save(); render(); } });
    }
    function asText() {
      const L = ["OUTCOME", "  " + (s.outcome || "—"), "", "DEMONSTRATED BY"];
      const demo = s.demo.filter(Boolean); (demo.length ? demo : ["—"]).forEach(d => L.push("  • " + d));
      L.push("", "BY WHEN", "  " + (s.byWhen || "—"), "");
      GROUPS.forEach(g => { const ts = s.tasks.filter(t => t.pri === g); if (ts.length) { L.push(g.toUpperCase()); ts.forEach(t => L.push("  [" + (t.done ? "x" : " ") + "] " + t.text)); L.push(""); } });
      return L.join("\n").trim();
    }
    render();
  }

  /* ---------------------------------------------------- pain self-check ----- */
  const pn = $("[data-pain-body]");
  if (pn) buildPain(pn);
  function buildPain(root) {
    const KEY = "pc-pain";
    const STEPS = [
      { k: "show", label: "Show stoppers", hint: "What is completely preventing progress — something you genuinely cannot work around? (Often the honest answer is: none.)" },
      { k: "qol", label: "Quality of life", hint: "What is dragging on your quality of life? Note how it affects you, and why a change would make a real difference." },
      { k: "time", label: "Time horizon", hint: "Peg it to a goal: at what point — what customer volume, what date — does this quietly become a show-stopper?" },
    ];
    let s = store.get(KEY, { show: "", qol: "", time: "" });
    let i = 0;
    const save = () => store.set(KEY, s);

    function step() {
      const st = STEPS[i];
      root.innerHTML = `
        <ol class="pain-steps">${STEPS.map((x, k) => `<li class="pain-dot ${k < i ? "past" : ""} ${k === i ? "on" : ""}">${x.label}</li>`).join("")}</ol>
        <div class="pain-card">
          <h3 class="pain-h">${st.label}</h3>
          <p class="pain-hint">${st.hint}</p>
          <textarea data-pt rows="4" placeholder="Write freely…">${esc(s[st.k])}</textarea>
          <div class="pain-nav">
            ${i > 0 ? '<button type="button" class="bd-btn bd-btn--ghost" data-back>← Back</button>' : "<span></span>"}
            <button type="button" class="bd-btn" data-next>${i === STEPS.length - 1 ? "See summary →" : "Next →"}</button></div>
        </div>`;
      $("[data-pt]", root).addEventListener("input", e => { s[st.k] = e.target.value; save(); });
      const b = $("[data-back]", root); if (b) b.addEventListener("click", () => { i--; step(); });
      $("[data-next]", root).addEventListener("click", () => { i++; i < STEPS.length ? step() : summary(); });
    }
    function summary() {
      const row = (label, v) => `<div class="pain-srow"><span class="pain-srow-k">${label}</span><p>${v ? esc(v) : "<em>— nothing noted</em>"}</p></div>`;
      root.innerHTML = `
        <div class="pain-summary">
          <h3 class="pain-h">Your pain, in perspective</h3>
          <p class="pain-lead">Framed properly, the same problem feels lighter — and others can actually help.</p>
          ${row("Show stoppers", s.show)}${row("Quality of life", s.qol)}${row("Time horizon", s.time)}
          <div class="pain-nav"><button type="button" class="bd-btn bd-btn--ghost" data-edit>← Edit</button>
            <button type="button" class="bd-btn" data-copy>Copy summary</button></div>
        </div>`;
      $("[data-edit]", root).addEventListener("click", () => { i = 0; step(); });
      $("[data-copy]", root).addEventListener("click", e => copy(
        `PAIN TOLERANCE\n\nShow stoppers\n  ${s.show || "—"}\n\nQuality of life\n  ${s.qol || "—"}\n\nTime horizon\n  ${s.time || "—"}`,
        e.target, "Copy summary"));
    }
    step();
  }
})();
