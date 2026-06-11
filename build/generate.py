#!/usr/bin/env python3
"""Static-site generator for Performance Culture. No build tooling — pure Python.
Renders the extracted Notion content into a polished, editorial multi-page site."""
import json, os, re
import notion as N

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
YOUTUBE = "https://www.youtube.com/@worldofperformance"
AUTHORS = "Ali Jelveh &amp; Garrett Loh"

# ---- target / archer emblem (brand mark + favicon) --------------------------
EMBLEM = ('<svg class="emblem" viewBox="0 0 32 32" fill="none" aria-hidden="true">'
          '<circle cx="16" cy="16" r="14.2" stroke="currentColor" stroke-width="1.4"/>'
          '<circle cx="16" cy="16" r="9" stroke="currentColor" stroke-width="1.4"/>'
          '<circle cx="16" cy="16" r="3.4" fill="currentColor"/>'
          '<path d="M16 1.8V6 M16 26v4.2 M1.8 16H6 M26 16h4.2" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>'
          '</svg>')
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
           '<rect width="32" height="32" rx="7" fill="#1b1916"/>'
           '<circle cx="16" cy="16" r="11.5" fill="none" stroke="#fbf7f0" stroke-width="1.6"/>'
           '<circle cx="16" cy="16" r="6.7" fill="none" stroke="#fbf7f0" stroke-width="1.6"/>'
           '<circle cx="16" cy="16" r="2.7" fill="#c0481f"/></svg>')

def find_media(substr):
    for bid, m in N.MEDIA.items():
        if substr.lower() in m.get("orig", "").lower():
            return m["local"]
    return None

def reading_time(text):
    w = len(text.split())
    return max(1, round(w / 210))

# ---- TL;DR one-pager — transcribed from the source slide deck (no screenshots) --
OP_STATEMENTS = [
    'Performance Culture strives to create an environment for yourself and your team to '
    'experience real breakthrough performance. As we dive deeper into the world of '
    'performance, our vision is to ensure that all of us '
    '<b class="op-em">strive for an extraordinary level of performance.</b>',
    'As we go through these points, thoughts like <em>“Why is Ali saying this but not doing '
    'it himself?”</em> or <em>“Why is Garrett not following through on this?”</em> will come '
    'up. <b class="op-em">And you’d be right.</b>',
    'There will be times, maybe even often, when we fall short of what we’ve outlined here. '
    '<b class="op-em">Even if we fail at times, we are fully committed to these principles.</b> '
    'You are always encouraged to hold us accountable — and we are counting on it.',
    'Think of it like training for the Super Bowl. During practice there will be many moments '
    'of poor performance. But <b class="op-em">without structure, commitment, and rigor the '
    'chance of winning disappears entirely.</b>',
]
OP_DISTINCTIONS = [
    ("Qualification is the enemy of performance.", [
        "Whenever you find yourself qualifying a statement, redirecting attention, or formulating a reason, you are likely not taking ownership.",
        "While blame can be a way to defend your team’s results, in reality it takes away their opportunity for breakthrough performance.",
        "Blame separates responsibility from ownership.",
        "Ownership, on the other hand, turns context into a facility for change.",
    ]),
    ("Trying something on can engage you in unexpected ways.", [
        "See input from others as an opening, not a request for a decision.",
        "Try on new ideas like a jacket — you have no obligation to buy it.",
        "Fight the urge to react in a way that halts discussion or is conclusive.",
        "Clearly communicate when it’s time to make a decision.",
    ]),
    ("Be precise in communication.", [
        "Precision allows for real measurement — and what you measure grows.",
        "There is a difference between fact and story; interpretations often drive imprecision.",
        "Regularly consider precision. Actively ask for clarification when you experience imprecision.",
        "Effective and efficient communication is, by nature, precise.",
        "A request for more precise communication is an opportunity to reconsider what may be clear to you but unclear to others.",
    ]),
    ("“By When” is one of the most powerful linguistic tools.", [
        "By When is a commitment to others for resolution, completion, or even just a follow-up.",
        "By When is the antidote for “suffering in silence.”",
        "By When is a critical sign of “thriving in the open.”",
        "By When is a moment to highlight your intentions.",
        "By When creates a network of accountability that elevates and orchestrates performance.",
    ]),
    ("Activating others is a required demonstration of proficiency.", [
        "To reliably deliver high performance, Performance Culture has to show up across and beyond yourself.",
        "First activate those with a propensity to willingly adopt new things.",
        "Openness is step one; those with it are likely to experience a steady upward trajectory.",
        "Expect resistance — in most cases it’s a positive sign of long-term potential. A healthy dose of skepticism can breed the best advocates.",
        "Mental Models and Jargon are powerful tools in activating others.",
    ]),
]

def render_onepager():
    stmts = "".join(f'<p class="op-statement reveal">{s}</p>' for s in OP_STATEMENTS)
    rows = ""
    for i, (title, bullets) in enumerate(OP_DISTINCTIONS, 1):
        bl = "".join(f"<li>{b}</li>" for b in bullets)
        rows += (f'<li class="op-d reveal"><div class="op-d-h"><span class="op-d-n">{i:02d}</span>'
                 f'<h4>{title}</h4></div><ul class="op-d-list">{bl}</ul></li>')
    return f'''<div class="onepager">
      <div class="op-intro">{stmts}</div>
      <div class="op-dist">
        <div class="op-dist-head"><span class="eyebrow">The One-Pager</span>
          <h3 class="op-dist-title">5 Critical Distinctions<br>of Performance Culture</h3></div>
        <ol class="op-dist-list">{rows}</ol>
      </div>
    </div>'''

# ---- Library reading lists (content supplied by the team) -----------------------
LONGFORM = [
    ("Turn the Ship Around", "L. David Marquet", "You may be able to “buy” a person’s back with a paycheck, position, power, or fear — but a human being’s genius, passion, loyalty, and tenacious creativity are volunteered only."),
    ("Poor Charlie’s Almanack", "Charlie Munger", "Spend each day trying to be a little wiser than you were when you woke up. Day by day — and at the end, like most people, you will get out of life what you deserve."),
    ("Tomorrow, and Tomorrow, and Tomorrow", "Gabrielle Zevin", "It is worth noting that to be good at something is not quite the same as loving it."),
    ("Zero to One", "Peter Thiel", "Every great business is built around a secret hidden from the outside. A great company is a conspiracy to change the world."),
    ("The Wright Brothers", "David McCullough", "It wasn’t luck that made them fly; it was hard work and common sense — they put their whole heart and soul into an idea, and they had the faith."),
    ("The Hard Thing About Hard Things", "Ben Horowitz", "Take care of the people, the products, and the profits — in that order."),
    ("Why We’re Polarized", "Ezra Klein", "The world is far too vast to fit in our mirror. The fundamental thing the media does, every day, is decide what is newsworthy."),
    ("Creative Confidence", "David Kelley", "Striving for perfection can get in the way during the early stages of the creative process."),
    ("Only the Paranoid Survive", "Andy Grove", "Most companies don’t die because they are wrong; they die because they don’t commit themselves. The greatest danger is in standing still."),
    ("Measure What Matters", "John Doerr", "If we try to focus on everything, we focus on nothing."),
    ("Never Split the Difference", "Chris Voss", "Negotiation is not an act of battle; it’s a process of discovery. The goal is to uncover as much information as possible."),
    ("Unreasonable Hospitality", "Will Guidara", "Intention means every decision — from the most significant to the seemingly mundane — matters."),
]
SHORTFORM = [
    ("Jeff Bezos on Anecdotes vs. Data", "If anecdotes and data disagree, reassess the data."),
    ("The Artist Is Never Satisfied", "Mentioned in the Mastery Arc."),
    ("The Pleasure of Finding Things Out", "Innovation comes from people who take joy in their work."),
    ("What Matters", "The Measure What Matters companion."),
    ("The Sovereignty Game", "An alternative to the venture game."),
    ("Internet Communities", "High-quality insights on internet communities."),
    ("Spotting &amp; Building the Next Big Thing", "Reading the product zeitgeist."),
    ("Creating Stories People Want to Hear", "Each of us is a natural storyteller, waiting to be released."),
    ("Default Alive or Default Dead", "A common way startups die."),
    ("Studying the Most Effective Founders", "We get what we inspect, not what we expect."),
    ("Elevate Your Performance Reviews", "Hire for strength rather than lack of weakness."),
    ("25 Micro-Habits of High-Impact Managers", "Good managers practically “do” nothing."),
    ("6 Archetypes of Broken Ownership", "To the man with a hammer, the world looks like a nail."),
    ("The Art of Self-Awareness", "Being true to what you see."),
    ("Pull, Don’t Push", "Overcome barriers and drive product adoption."),
    ("Moore’s Law for Everything", "We believe in a world of abundance."),
    ("Jeff Weiner’s 5 Day Alignment", "Alignment is fundamental to function."),
    ("How America Got Mean", "Treat one another more gently and wisely."),
    ("Directly Responsible Individuals", "The one person with whom the buck stops."),
    ("Goodbye Product, Hello Movement", "Movement-defining narratives as a growth multiplier."),
]

def render_library_extra():
    longrows = ""
    for i, (title, author, why) in enumerate(LONGFORM, 1):
        longrows += (f'<li class="bk reveal"><span class="bk-n">{i:02d}</span>'
                     f'<div class="bk-main"><h4 class="bk-t">{title}</h4>'
                     f'<p class="bk-a">{author}</p><p class="bk-w">{why}</p></div></li>')
    shorts = ""
    for title, why in SHORTFORM:
        shorts += (f'<li class="sf reveal"><span class="sf-t">{title}</span>'
                   f'<span class="sf-w">{why}</span></li>')
    return f'''<section class="sect lib-sect">
      <div class="lib-head reveal"><span class="eyebrow">Long Form</span>
        <h2 class="h-h2">Books that shaped this work</h2>
        <p class="lib-sub">Twelve volumes we return to — and the line from each that stuck.</p></div>
      <ol class="bk-list">{longrows}</ol>
    </section>
    <section class="sect lib-sect">
      <div class="lib-head reveal"><span class="eyebrow">Short Form</span>
        <h2 class="h-h2">Essays &amp; talks worth your time</h2>
        <p class="lib-sub">Shorter pieces that were integral in developing and inspiring Performance Culture.</p></div>
      <ul class="sf-list">{shorts}</ul>
    </section>'''

# ---- interactive tools (client-side; mount points the JS enhances) ----------
REFLECT = {
    "archers-mindset": "Pick a decision you’ve been avoiding because you feel you lack information. What do you already know that would make a guess more educated? Take aim.",
    "why-precision-matters": "Find one place today where you said “soon,” “a lot,” or “better.” Replace it with a number or a date.",
    "levels-of-abstraction": "Take something you’re working on right now. State it at 100ft (why), 50ft (what), and 0ft (the very next task).",
    "inverse-thinking": "What would guarantee this project fails? List three ways it could go wrong — then design to avoid them.",
    "hanlons-razor": "Recall a recent moment you assumed bad intent. What’s a reasonable explanation that requires the least intent?",
    "three-types-of-feedback": "Before your next piece of feedback, label it out loud: one person’s opinion, a strong suggestion, or a mandate?",
    "utilizing-re-creation": "In your next conversation, restate what you heard in your own words before you respond. Notice what changes.",
    "pain-tolerance-framework": "Name one thing that’s bothering you. Is it a show-stopper, or quality of life? Say it out loud — then run it through the self-check above.",
    "five-day-alignment": "Where are you currently misaligned with someone? Put a “by when” on resolving it — within five days, together.",
    "three-levers-of-product": "Your deadline just moved up a week. Which lever do you pull — scope, time, or resources — and what stays fixed?",
    "burndown-list": "Take your most tangled task. Write the outcome, how it’s “demonstrated by,” and a “by when” — then build it out in the tool above.",
    "okrs": "Write one Objective and the single Key Result that would unambiguously prove you reached it.",
}

def render_reflect(slug):
    q = REFLECT.get(slug)
    if not q:
        return ""
    return f'''<aside class="reflect reveal" data-reflect="{slug}">
      <div class="reflect-head"><span class="reflect-k">Take aim</span>
        <span class="reflect-sub">Turn reading into practice</span></div>
      <p class="reflect-q">{q}</p>
      <textarea class="reflect-note" data-reflect-note rows="2" placeholder="Note to self…" aria-label="Your reflection"></textarea>
      <div class="reflect-foot">
        <button type="button" class="reflect-done" data-reflect-done>Mark as practiced</button>
        <span class="reflect-saved" data-reflect-saved hidden>Saved</span></div>
    </aside>'''

def render_burndown():
    return '''<section class="tool reveal" data-burndown>
      <div class="tool-head"><span class="tool-k">Interactive</span>
        <h2 class="tool-title">Build your own burndown list</h2>
        <p class="tool-sub">Turn a tangle of tasks into one owned outcome. Everything stays in your browser — nothing is sent anywhere.</p></div>
      <div class="tool-body" data-burndown-body><p class="tool-noscript">Enable JavaScript to use the interactive builder.</p></div>
    </section>'''

def render_pain():
    return '''<section class="tool reveal" data-pain>
      <div class="tool-head"><span class="tool-k">Interactive</span>
        <h2 class="tool-title">Frame your pain in three parts</h2>
        <p class="tool-sub">Vocalizing it is half the relief. Walk it through — show stoppers, quality of life, time horizon — and leave with a clean version you can share.</p></div>
      <div class="tool-body" data-pain-body><p class="tool-noscript">Enable JavaScript to use the self-check.</p></div>
    </section>'''

# ---------------------------------------------------------------- chrome ------
def nav(active=""):
    def link(href, label, key):
        cur = ' aria-current="page"' if key == active else ""
        return f'<a href="{href}"{cur}>{label}</a>'
    return f'''<header class="nav" data-nav>
  <div class="wrap nav-in">
    <a class="brand" href="index.html" aria-label="Performance Culture — home">
      {EMBLEM}<span class="brand-txt">Performance&nbsp;Culture</span>
    </a>
    <nav class="nav-links" aria-label="Primary">
      {link("performance-culture.html","The Work","essay")}
      {link("mental-models.html","Mental Models","models")}
      {link("additional-reading.html","Library","library")}
    </nav>
    <div class="nav-actions">
      <button class="search-btn" data-search aria-label="Search">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg>
        <span>Search</span><kbd>⌘K</kbd>
      </button>
      <button class="menu-btn" data-menu aria-label="Open menu" aria-expanded="false"><span></span><span></span></button>
    </div>
  </div>
</header>
<div class="drawer" data-drawer hidden>
  <a href="performance-culture.html">The Work</a>
  <a href="mental-models.html">Mental Models</a>
  <a href="additional-reading.html">Library</a>
  <button class="drawer-search" data-search>Search the field guide ⌘K</button>
</div>'''

def footer():
    model_links = "".join(f'<li><a href="{m["slug"]}.html">{m["title"]}</a></li>' for m in N.MODELS[:8])
    return f'''<footer class="foot">
  <div class="wrap foot-in">
    <div class="foot-brand">
      <a class="brand" href="index.html">{EMBLEM}<span class="brand-txt">Performance&nbsp;Culture</span></a>
      <p class="foot-tag">A body of work that transports readers into the World&nbsp;of&nbsp;Performance. Built in the open.</p>
      <a class="yt" href="{YOUTUBE}" target="_blank" rel="noopener">▶ The World of Performance — on YouTube</a>
    </div>
    <nav class="foot-col" aria-label="Explore">
      <h4>Explore</h4>
      <ul>
        <li><a href="performance-culture.html">Performance Culture</a></li>
        <li><a href="mental-models.html">Mental Models</a></li>
        <li><a href="additional-reading.html">Additional Reading</a></li>
      </ul>
    </nav>
    <nav class="foot-col" aria-label="The models">
      <h4>The Field Guide</h4>
      <ul>{model_links}</ul>
    </nav>
    <div class="foot-col">
      <h4>Contact</h4>
      <ul>
        <li><a href="mailto:ali.jelveh@crscreditapi.com">ali.jelveh@crscreditapi.com</a></li>
        <li><a href="mailto:garrett.loh@crscreditapi.com">garrett.loh@crscreditapi.com</a></li>
      </ul>
    </div>
  </div>
  <div class="wrap foot-base">
    <span>© {2024}–2025 · Performance Culture by {AUTHORS}</span>
    <span>Re-watch encouraged. Read like your favorite film.</span>
  </div>
</footer>'''

def base(title, desc, body, cls, active="", extra_head=""):
    full_title = title if title == "Performance Culture" else f"{title} · Performance Culture"
    fonts = ["fraunces-latin-wght-normal", "hanken-grotesk-latin-wght-normal", "fraunces-latin-wght-italic"]
    preload = "".join(
        f'<link rel="preload" href="assets/fonts/{f}.woff2" as="font" type="font/woff2" crossorigin>'
        for f in fonts[:2])
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#fbf7f0">
<meta property="og:type" content="website">
<meta property="og:title" content="{full_title}">
<meta property="og:description" content="{desc}">
<meta property="og:site_name" content="Performance Culture">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
{preload}
<link rel="stylesheet" href="assets/css/app.css">
{extra_head}
</head>
<body class="{cls}">
<div class="progress" data-progress aria-hidden="true"></div>
<a class="skip" href="#main">Skip to content</a>
{nav(active)}
<main id="main">
{body}
</main>
{footer()}
<div class="search" data-search-modal hidden role="dialog" aria-modal="true" aria-label="Search">
  <div class="search-panel">
    <div class="search-top">
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg>
      <input type="search" placeholder="Search the field guide…" data-search-input aria-label="Search" autocomplete="off">
      <kbd>Esc</kbd>
    </div>
    <ul class="search-results" data-search-results></ul>
    <div class="search-empty" data-search-empty hidden>No entries found.</div>
  </div>
</div>
<script src="assets/js/app.js" defer></script>
<script src="assets/js/widgets.js" defer></script>
</body>
</html>'''

# ---------------------------------------------------------------- home --------
def build_home():
    N.reset_anchors()
    intent = [
        "Performance Culture is a thorough document that we have spent a lot of time refining into something one could theoretically digest in a single sitting; however we don’t require nor encourage that!",
        "The best way to take this all in is to read it at your own pace and consider maybe 1 or 2 things really impact how you perceive or think about something. Take those things, begin to build them into your life, activate others in the same thinking and then revisit the document to repeat the cycle.",
        "It is our intention that you continue to revisit this work over time and shift from a consumer of the information to a contributor to its body of knowledge.",
    ]
    audio = find_media("Unveiling")
    pillars = [N.BY_SLUG["performance-culture"], N.BY_SLUG["mental-models"], N.BY_SLUG["additional-reading"]]
    pillar_html = ""
    for i, p in enumerate(pillars):
        pillar_html += f'''<a class="pillar reveal" href="{p['slug']}.html" style="--d:{i*0.07:.2f}s">
        <span class="pillar-num">{p['num']}</span>
        <span class="pillar-main">
          <span class="pillar-ey">{p['eyebrow']}</span>
          <span class="pillar-ti">{p['title']}</span>
          <span class="pillar-su">{p['summary']}</span>
        </span>
        <span class="pillar-go" aria-hidden="true">→</span>
      </a>'''
    cards = ""
    for i, m in enumerate(N.MODELS):
        cards += f'''<a class="mm-card reveal" href="{m['slug']}.html" style="--d:{i*0.03:.2f}s">
        <span class="mm-n">{m['num']}</span>
        <span class="mm-t">{m['title']}</span>
        <span class="mm-s">{m['summary']}</span>
        <span class="mm-foot"><span class="mm-tag">{m['eyebrow']}</span><span class="mm-go">Read →</span></span>
      </a>'''
    audio_block = ""
    if audio:
        audio_block = f'''<figure class="audio audio--feature">
        <figcaption class="audio-cap"><span class="audio-k">Listen</span> Unveiling Performance Culture</figcaption>
        <audio controls preload="none" src="{audio}"></audio>
      </figure>'''

    body = f'''<section class="hero">
  <div class="hero-grid" aria-hidden="true"></div>
  <div class="wrap hero-in">
    <div class="hero-lead reveal">
      <p class="eyebrow">The World of Performance</p>
      <h1 class="hero-title">Performance<span class="hero-amp">Culture</span></h1>
      <p class="hero-sub">A body of work that transports you into a new world of performance — actionable access to creating an environment, for yourself and the people around you, to experience <em>breakthrough performance</em>.</p>
      <div class="hero-cta">
        <a class="btn btn--solid" href="performance-culture.html">Begin reading <span aria-hidden="true">→</span></a>
        <a class="btn btn--ghost" href="mental-models.html">Explore the mental models</a>
      </div>
    </div>
    <aside class="hero-colophon reveal" style="--d:.18s">
      <p class="hero-quote">“Read this like you might watch your favorite movie. Each re-watch offers new insight.”</p>
      <p class="hero-byline"><span>A body of work by</span><br>Ali Jelveh &amp; Garrett Loh</p>
    </aside>
  </div>
</section>

<section class="intent">
  <div class="wrap intent-in">
    <div class="intent-head reveal">
      <p class="eyebrow">Our Intention</p>
      <h2 class="intent-h">From consumer<br>to contributor.</h2>
      <p class="intent-mark" aria-hidden="true">❝</p>
      {audio_block}
    </div>
    <div class="intent-body reveal" style="--d:.12s">
      <p class="lead">{intent[0]}</p>
      <p>{intent[1]}</p>
      <p>{intent[2]} In other words — <em>read this like you might watch your favorite movie. Rewatching is encouraged, and each rewatch is an opportunity to gather new insight and value.</em></p>
    </div>
  </div>
</section>

<section class="contents">
  <div class="wrap">
    <div class="sec-rule reveal"><span class="eyebrow">Table of Contents</span><span class="sec-line"></span></div>
    <div class="pillars">
      {pillar_html}
    </div>
  </div>
</section>

<section class="mm">
  <div class="wrap">
    <div class="sec-rule reveal"><span class="eyebrow">The Field Guide · 12 Mental Models</span><span class="sec-line"></span></div>
    <div class="mm-grid">
      {cards}
    </div>
  </div>
</section>

<section class="closer">
  <div class="wrap closer-in reveal">
    <p class="eyebrow">Building in the open</p>
    <h2 class="closer-h">Every call we ever had — recorded, and posted for free.</h2>
    <p class="closer-s">From day one we committed to working fully in the open. The entire body of work lives online so you can revisit it, contribute to it, and make it your own.</p>
    <a class="btn btn--solid" href="{YOUTUBE}" target="_blank" rel="noopener">Watch The World of Performance <span aria-hidden="true">↗</span></a>
  </div>
</section>'''
    return base("Performance Culture",
                "A body of work that transports readers into the World of Performance — actionable access to creating an environment for breakthrough performance. Mental models, frameworks, and a culture of mastery.",
                body, "home", active="")

# --------------------------------------------------------------- doc page -----
def toc_html(toc):
    if len(toc) < 2:
        return ""
    items = "".join(f'<li class="lvl-{lvl}"><a href="#{a}">{N.esc(txt)}</a></li>' for lvl, txt, a in toc)
    return f'''<aside class="toc" aria-label="On this page"><div class="toc-inner">
      <p class="toc-h">On this page</p>
      <ul class="toc-list" data-toc>{items}</ul>
    </div></aside>'''

def prevnext(page):
    idx = N.REGISTRY.index(page)
    prev = N.REGISTRY[idx - 1] if idx > 0 else None
    nxt = N.REGISTRY[idx + 1] if idx < len(N.REGISTRY) - 1 else None
    def cell(p, kind):
        if not p:
            return '<span></span>'
        arrow = "←" if kind == "prev" else "→"
        return (f'<a class="pn pn--{kind}" href="{p["slug"]}.html">'
                f'<span class="pn-k">{arrow} {"Previous" if kind=="prev" else "Next"}</span>'
                f'<span class="pn-t">{p["title"]}</span></a>')
    return f'<nav class="prevnext" aria-label="Pagination">{cell(prev,"prev")}{cell(nxt,"next")}</nav>'

def crumbs(page):
    if page["cat"] == "model":
        mid = '<a href="mental-models.html">Mental Models</a><span>/</span>'
    elif page["cat"] == "essay":
        mid = ""
    elif page["cat"] == "hub":
        mid = ""
    else:
        mid = ""
    return f'<nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Home</a><span>/</span>{mid}<span aria-current="page">{page["title"]}</span></nav>'

def build_doc(page):
    N.reset_anchors()
    toc = []
    flow = N.render_flow(N.page_blocks(page["id"]), page["slug"], toc=toc, top=True)
    # essay: replace the one-pager screenshot gallery with the transcribed content
    if page["slug"] == "performance-culture":
        flow = re.sub(r'<div class="gallery"[^>]*>.*?</div>', lambda m: render_onepager(),
                      flow, count=1, flags=re.S)
        # Critics Corner: keep only the heading + the contact callout (drop empty Critic 1–7)
        flow = re.sub(
            r'(<section class="sect"><h2[^>]*>(?:(?!</section>).)*?Critics Corner</h2>\s*'
            r'<aside class="note[^"]*">.*?</aside>).*?(</section>)',
            r'\1\2', flow, count=1, flags=re.S)
    # library: append the full Long Form / Short Form reading lists
    if page["cat"] == "library":
        flow = flow + render_library_extra()
    # interactive tools + reflection prompts (toward the "deliver value / not a blog" vision)
    if page["slug"] == "burndown-list":
        flow = flow + render_burndown()
    if page["slug"] == "pain-tolerance-framework":
        flow = flow + render_pain()
    if page["cat"] == "model":
        flow = flow + render_reflect(page["slug"])
    txt = N.to_text(flow)
    rt = reading_time(txt)
    has_toc = len(toc) >= 2
    grid_cls = "doc-grid" if has_toc else "doc-grid doc-grid--solo"
    body = f'''<article class="doc">
  <header class="doc-head wrap">
    {crumbs(page)}
    <p class="eyebrow">{page['eyebrow']} · <span class="doc-num">{page['num']}</span></p>
    <h1 class="doc-title">{page['title']}</h1>
    <p class="doc-sum">{page['summary']}</p>
    <p class="doc-meta">{page.get('read') or f'{rt} min read'}</p>
  </header>
  <div class="{grid_cls} wrap">
    {toc_html(toc)}
    <div class="doc-body prose">
      {flow}
    </div>
  </div>
  <div class="wrap">{prevnext(page)}</div>
</article>'''
    active = {"essay": "essay", "library": "library"}.get(page["cat"], "")
    return base(page["title"], page["summary"], body, f"doc page-{page['cat']}", active=active), txt

# --------------------------------------------------------------- hub ----------
def build_hub():
    page = N.BY_SLUG["mental-models"]
    N.reset_anchors()
    # The hub content sits inside a Notion 2-col layout; render the primer straight from
    # the "What is a Mental Model?" block's children (skip the raw link list + Resources).
    wmm = next((bid for bid, v in N.R.items()
                if v.get("type") in ("header", "sub_header")
                and "What is a Mental Model" in N.plain(N.title_arr(v))), None)
    primer = N.render_flow(N._children(N.R[wmm]), page["slug"]) if wmm else ""
    # lift the first callout out as the aside pull-quote
    lead_quote = ""
    m_call = re.search(r'<aside class="note[^"]*">.*?</aside>', primer, flags=re.S)
    if m_call:
        lead_quote = m_call.group(0)
        primer = primer.replace(lead_quote, "", 1)
    txt = N.to_text(primer)

    cards = ""
    for i, m in enumerate(N.MODELS):
        cards += f'''<a class="mm-card reveal" href="{m['slug']}.html" style="--d:{i*0.035:.2f}s">
        <span class="mm-n">{m['num']}</span>
        <span class="mm-t">{m['title']}</span>
        <span class="mm-s">{m['summary']}</span>
        <span class="mm-foot"><span class="mm-tag">{m['eyebrow']}</span><span class="mm-go">Read →</span></span>
      </a>'''

    body = f'''<article class="doc">
  <header class="doc-head wrap">
    {crumbs(page)}
    <p class="eyebrow">{page['eyebrow']} · <span class="doc-num">{page['num']}</span></p>
    <h1 class="doc-title">Mental Models</h1>
    <p class="doc-sum">{page['summary']}</p>
  </header>
  <div class="wrap hub-hint">
    <span class="hub-hint-l">Twelve models &amp; frameworks</span>
    <span class="hub-hint-r">Tap any card to read it in full <span aria-hidden="true">→</span></span>
  </div>
  <div class="wrap">
    <div class="mm-grid mm-grid--hub">{cards}</div>
  </div>
  <section class="hub-feature">
    <div class="wrap hub-feature-in">
      <aside class="hub-feature-aside reveal">
        <span class="eyebrow">Primer</span>
        <h2 class="hub-feature-h">What is a<br>mental&nbsp;model?</h2>
        {lead_quote}
      </aside>
      <div class="hub-feature-body prose reveal" style="--d:.12s">{primer}</div>
    </div>
  </section>
  <div class="wrap">{prevnext(page)}</div>
</article>'''
    return base(page["title"], page["summary"], body, "doc page-hub", active="models"), txt

# --------------------------------------------------------------- build --------
def main():
    os.makedirs(SITE, exist_ok=True)
    search = []

    def write(slug, html_str):
        open(os.path.join(SITE, f"{slug}.html"), "w").write(html_str)

    # home
    write("index", build_home())
    # search entries for home pillars + models handled below

    # docs + hub
    for page in N.REGISTRY:
        if page["cat"] == "hub":
            html_str, txt = build_hub()
        else:
            html_str, txt = build_doc(page)
        write(page["slug"], html_str)
        search.append(dict(title=page["title"], slug=f"{page['slug']}.html",
                           eyebrow=page["eyebrow"], cat=page["cat"],
                           summary=re.sub("<[^>]+>", "", page["summary"]),
                           text=txt[:1400]))
    # home in search
    search.insert(0, dict(title="Home", slug="index.html", eyebrow="Start here",
                          cat="home", summary="Performance Culture — begin here.",
                          text="Performance Culture our intention from consumer to contributor mental models field guide"))

    json.dump(search, open(os.path.join(SITE, "search-index.json"), "w"))
    open(os.path.join(SITE, "favicon.svg"), "w").write(FAVICON)

    pages = [f for f in os.listdir(SITE) if f.endswith(".html")]
    print(f"Generated {len(pages)} pages + search-index.json + favicon.svg")
    for f in sorted(pages):
        kb = os.path.getsize(os.path.join(SITE, f)) / 1024
        print(f"   {kb:6.1f} KB  {f}")

if __name__ == "__main__":
    main()
