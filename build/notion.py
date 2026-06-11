#!/usr/bin/env python3
"""Content model + Notion-block -> HTML renderer for the Performance Culture site.
Pure-Python, no build step. Loads the extracted record store + media manifest.

Notion stores section content in two ways: as following siblings of a heading, OR
(for toggle-headings) as the heading block's own children. We render both."""
import json, os, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = json.load(open(os.path.join(ROOT, "build", "source", "notion_store.json")))
R = STORE["RECORDS"]
_man_path = os.path.join(ROOT, "site", "assets", "media", "manifest.json")
MEDIA = json.load(open(_man_path)) if os.path.exists(_man_path) else {}

# ---------------------------------------------------------------- registry ----
REGISTRY = [
    dict(id="dc8506b3-49b5-43e7-9b98-16e5cbe0dece", slug="performance-culture",
         title="Performance Culture", cat="essay", eyebrow="The Work", num="I",
         read="~60 min · best in short sittings",
         summary="A body of work that transports you into the World of Performance — actionable access to creating an environment for breakthrough performance."),
    dict(id="d5b1f8b0-911c-45e0-a977-5a6711142e82", slug="mental-models",
         title="Mental Models", cat="hub", eyebrow="Field Guide", num="II",
         summary="Frameworks and cognitive tools that help us understand and interpret the world — and make better decisions."),
    dict(id="fe86c9cb-9715-468d-a308-e32a3e982568", slug="archers-mindset",
         title="Archer’s Mindset", cat="model", eyebrow="Mental Model", num="01",
         summary="Acknowledge the universe of unknowns, then take aim. Probabilistic thinking for making better educated guesses."),
    dict(id="f8e04318-886e-4eec-8ab8-9dc615c18c5c", slug="why-precision-matters",
         title="Why Precision Matters", cat="model", eyebrow="Mental Model", num="02",
         summary="Generalizing serves us, but imprecision skews expectations and makes comparison dangerous. Exactness as a discipline."),
    dict(id="d76ec7c1-9745-44ea-af40-85a0301ee365", slug="levels-of-abstraction",
         title="Levels of Abstraction", cat="model", eyebrow="Mental Model", num="03",
         summary="A model for framing detail — 100ft, 50ft, 0ft — so you invite engagement without talking past one another."),
    dict(id="08c9abeb-7c77-45fc-80d4-a11affd19567", slug="inverse-thinking",
         title="Inverse Thinking", cat="model", eyebrow="Mental Model", num="04",
         summary="Spend less time being brilliant and more avoiding obvious stupidity. Solve hard problems by working them backward."),
    dict(id="e0ab3c25-a76c-45c9-9f22-d6231b7b46e4", slug="hanlons-razor",
         title="Hanlon’s Razor", cat="model", eyebrow="Mental Model", num="05",
         summary="Never attribute to malice what is more easily explained by mistake. Fill the narrative void before the worst story does."),
    dict(id="043532f1-8ee7-464c-9673-51570fa629b3", slug="three-types-of-feedback",
         title="3 Types of Feedback", cat="model", eyebrow="Mental Model", num="06",
         summary="One Person’s Opinion, Strong Suggestion, Mandate — signal your level of conviction so feedback lands as intended."),
    dict(id="882b2f69-bf5b-4294-94ba-199b291c156e", slug="utilizing-re-creation",
         title="Utilizing Re-creation", cat="model", eyebrow="Mental Model", num="07",
         summary="Restate what you heard to confirm understanding. Often we don’t need solutions — we need clarity."),
    dict(id="229a6b6d-ff20-4fa2-8d05-c49e44570049", slug="pain-tolerance-framework",
         title="Pain Tolerance Framework", cat="model", eyebrow="Framework", num="08",
         summary="Quantify your challenges — show stoppers, quality of life, time horizon — so others can understand and help reduce them."),
    dict(id="fc6cf2aa-b89a-424d-a4a7-8859bb4e07ac", slug="five-day-alignment",
         title="5 Day Alignment", cat="model", eyebrow="Framework", num="09",
         summary="Misalignment is natural; staying misaligned isn’t. Resolve within five days or escalate cleanly, together."),
    dict(id="7740d628-a58b-4f51-9f94-3cec7d99dd0e", slug="three-levers-of-product",
         title="3 Levers of Product", cat="model", eyebrow="Framework", num="10",
         summary="Scope, time, and resources — a lens of constraints for engaging others objectively, precisely, and fairly."),
    dict(id="87691713-1503-47e1-b524-5467c9ee7e1b", slug="burndown-list",
         title="Burndown List", cat="model", eyebrow="Framework", num="11",
         summary="Shift from tasks to outcomes. A living document that proves total command of a piece of work, from outcome to by-when."),
    dict(id="e4591131-d8af-4bc7-be3e-f5e39f6d42e0", slug="okrs",
         title="OKRs", cat="model", eyebrow="Framework", num="12",
         summary="Objectives and Key Results as a tool for a performance-driven culture — principles drawn from Measure What Matters."),
    dict(id="6ccfa32f-3fce-48fd-88bc-f90021990e07", slug="additional-reading",
         title="Additional Reading", cat="library", eyebrow="Library", num="III",
         summary="We built in the open and recorded everything. Long-form, short-form, and the literature that inspired this work."),
]
BY_ID = {p["id"]: p for p in REGISTRY}
BY_SLUG = {p["slug"]: p for p in REGISTRY}
MODELS = [p for p in REGISTRY if p["cat"] == "model"]
HOME_ID = "de4a501d-5269-4599-af49-0f84021f1408"

def resolve_href(href):
    """External/mailto links pass through. Notion-internal links (/<32-hex-id>?...)
    are resolved to the local page slug, or dropped if they point off-site."""
    if not href:
        return None
    if re.match(r"^(https?:|mailto:|tel:|#)", href):
        return href
    m = re.match(r"^/([0-9a-fA-F-]+)", href)
    if not m:
        return href if href.endswith(".html") else None
    hx = m.group(1).replace("-", "").lower()
    if len(hx) != 32:
        return None
    uuid = f"{hx[0:8]}-{hx[8:12]}-{hx[12:16]}-{hx[16:20]}-{hx[20:32]}"
    tgt = BY_ID.get(uuid)
    return (tgt["slug"] + ".html") if tgt else None

# ------------------------------------------------------------- rich text ------
def esc(s):
    return html.escape(s, quote=True)

def rich(arr):
    if not arr:
        return ""
    out = []
    for seg in arr:
        if not seg:
            continue
        text = seg[0] if isinstance(seg[0], str) else ""
        anns = seg[1] if len(seg) > 1 and seg[1] else []
        href = color = mention = None
        bold = ital = strike = under = code = False
        for a in anns:
            c = a[0]
            if c == "b": bold = True
            elif c == "i": ital = True
            elif c == "s": strike = True
            elif c == "_": under = True
            elif c == "c": code = True
            elif c == "a": href = a[1]
            elif c == "h": color = a[1]
            elif c == "m": mention = a[1]
        if mention is not None:
            tgt = BY_ID.get(mention)
            if tgt:
                label = text.strip() or tgt["title"]
                out.append(f'<a class="xref" href="{tgt["slug"]}.html">{esc(label)}</a>')
                continue
            if text.strip() in ("‣", "/"):
                continue  # drop placeholder glyphs, but keep whitespace/text
        inner = esc(text)
        if not inner.strip() and not href:
            out.append(inner)
            continue
        if code: inner = f"<code>{inner}</code>"
        if bold: inner = f"<strong>{inner}</strong>"
        if ital: inner = f"<em>{inner}</em>"
        if strike: inner = f"<del>{inner}</del>"
        if under: inner = f'<span class="u">{inner}</span>'
        if href:
            resolved = resolve_href(href)
            if resolved is not None:
                ext = resolved.startswith("http")
                rel = ' target="_blank" rel="noopener noreferrer"' if ext else ""
                inner = f'<a href="{esc(resolved)}"{rel}>{inner}</a>'
            # else: unresolved Notion-internal link -> render plain text (no broken <a>)
        if color and color != "default":
            if color.endswith("_background"):
                inner = f'<mark class="hl hl-{color[:-11]}">{inner}</mark>'
            else:
                inner = f'<span class="ink-{color}">{inner}</span>'
        out.append(inner)
    return "".join(out)

def title_arr(v):
    return (v.get("properties", {}) or {}).get("title")

def plain(arr):
    return "".join(seg[0] for seg in (arr or []) if seg and isinstance(seg[0], str))

# strip leading emoji/pictographs from headings (a big "copied from Notion" tell)
_LEAD_EMOJI = re.compile(
    "^[\\s‍️←-⇿⌀-➿⬀-⯿\U0001f000-\U0001faff]+")
def strip_lead_emoji(s):
    return _LEAD_EMOJI.sub("", s)  # leading only — keep trailing space so headings don't fuse words
def strip_emoji_arr(arr):
    if not arr:
        return arr
    out, done = [], False
    for seg in arr:
        if not done and seg and isinstance(seg[0], str):
            rest = list(seg[1:]) if len(seg) > 1 else []
            out.append([strip_lead_emoji(seg[0])] + rest)
            done = True
        else:
            out.append(seg)
    return out

# ------------------------------------------------------------- helpers --------
_slug_seen = {}
def anchor(text, scope):
    base = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"
    key = (scope, base)
    _slug_seen[key] = _slug_seen.get(key, 0) + 1
    return base if _slug_seen[key] == 1 else f"{base}-{_slug_seen[key]}"

def media_src(v):
    fmt = v.get("format", {}) or {}
    s = fmt.get("display_source") or ""
    if not s:
        p = (v.get("properties", {}) or {}).get("source")
        if p: s = plain(p)
    return s

RANK = {"header": 1, "sub_header": 2, "sub_sub_header": 3}
HTAG = {"header": "h2", "sub_header": "h3", "sub_sub_header": "h4"}

def _children(v):
    return v.get("content", []) or []

def is_empty_block(bid):
    v = R.get(bid)
    if not v: return True
    t = v.get("type")
    if t in ("image", "video", "audio", "file", "bookmark", "embed", "divider", "code", "equation"):
        return False
    txt = plain(title_arr(v)).strip()
    if txt and txt not in ("‣", "TBD", "LINK TBD", "/", "-"):
        return False
    for c in _children(v):
        if not is_empty_block(c):
            return False
    return True

# ------------------------------------------------------ block dispatch --------
def render_li(bid, t, scope):
    v = R[bid]
    if is_empty_block(bid): return ""
    body = rich(title_arr(v))
    kids = render_flow(_children(v), scope)
    box = ""
    if t == "to_do":
        checked = plain((v.get("properties", {}) or {}).get("checked")) == "Yes"
        box = f'<span class="chk{" on" if checked else ""}" aria-hidden="true"></span>'
    return f"<li>{box}{body}{kids}</li>"

def render_block(bid, scope):
    v = R.get(bid)
    if not v: return ""
    t = v.get("type")
    body = rich(title_arr(v))
    kids_ids = _children(v)
    fmt = v.get("format", {}) or {}

    if t == "text":
        kids = render_flow(kids_ids, scope)
        if not body.strip() and not kids: return ""
        return f"<p>{body}</p>{kids}"
    if t in HTAG:  # fallback (headings normally handled by render_flow)
        ta = strip_emoji_arr(title_arr(v))
        a = anchor(plain(ta), scope)
        return f'<{HTAG[t]} id="{a}">{rich(ta)}</{HTAG[t]}>{render_flow(kids_ids, scope)}'
    if t == "quote":
        return f'<blockquote class="pull">{body}{render_flow(kids_ids, scope)}</blockquote>'
    if t == "callout":
        color = fmt.get("block_color", "") or ""
        tint = f" tint-{color[:-11]}" if color.endswith("_background") else ""
        inner = (f"<p>{body}</p>" if body.strip() else "") + render_flow(kids_ids, scope)
        return f'<aside class="note{tint}"><div class="note-body">{inner}</div></aside>'
    if t == "toggle":
        kids = render_flow(kids_ids, scope)
        if not kids.strip(): return ""
        label = rich(strip_emoji_arr(title_arr(v)))
        return (f'<details class="fold" open><summary><span class="fold-t">{label}</span>'
                f'<span class="fold-i" aria-hidden="true"></span></summary>'
                f'<div class="fold-body">{kids}</div></details>')
    if t == "divider":
        return '<hr class="rule">'
    if t == "code":
        lang = plain((v.get("properties", {}) or {}).get("language")) or ""
        return f'<pre class="code" data-lang="{esc(lang.lower())}"><code>{esc(plain(title_arr(v)))}</code></pre>'
    if t == "image":
        return render_image(bid)
    if t == "audio":
        m = MEDIA.get(bid)
        if not m: return ""
        name = plain(title_arr(v)) or m.get("orig", "Audio")
        name = re.sub(r"\.mp3$", "", name, flags=re.I).replace("_", " ").strip()
        return (f'<figure class="audio"><figcaption class="audio-cap">'
                f'<span class="audio-k">Listen</span> {esc(name)}</figcaption>'
                f'<audio controls preload="none" src="{m["local"]}"></audio></figure>')
    if t == "file":
        m = MEDIA.get(bid)
        if not m: return ""
        name = plain(title_arr(v)) or m.get("orig", "Download")
        mb = m.get("bytes", 0) / 1_048_576
        return (f'<a class="filecard" href="{m["local"]}" download>'
                f'<span class="filecard-i" aria-hidden="true">PDF</span>'
                f'<span class="filecard-t"><strong>{esc(name)}</strong>'
                f'<span class="filecard-m">{mb:.1f} MB · Download</span></span></a>')
    if t in ("video", "embed"):
        src = media_src(v)
        if "youtube" in src or "youtu.be" in src:
            return (f'<figure class="video"><div class="embed"><iframe src="{esc(src)}" title="Video" loading="lazy" '
                    f'allowfullscreen referrerpolicy="strict-origin-when-cross-origin" '
                    f'allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture"></iframe></div>'
                    f'<figcaption class="video-cap"><span class="media-k">Watch</span>'
                    f'<span>The World of Performance</span></figcaption></figure>')
        if src:
            return f'<div class="embed"><iframe src="{esc(src)}" title="Embed" loading="lazy" allowfullscreen></iframe></div>'
        return ""
    if t == "bookmark":
        link = plain((v.get("properties", {}) or {}).get("link"))
        if not link: return ""
        dom = re.sub(r"^https?://(www\.)?", "", link).split("/")[0]
        cap = plain(title_arr(v)) or dom
        return (f'<a class="linkcard" href="{esc(link)}" target="_blank" rel="noopener noreferrer">'
                f'<span class="linkcard-t">{esc(cap)}</span>'
                f'<span class="linkcard-d">{esc(dom)} ↗</span></a>')
    if t == "column_list":
        cols = [c for c in kids_ids if R.get(c, {}).get("type") == "column"]
        rendered = []
        for c in cols:
            inner = render_flow(_children(R[c]), scope)
            if inner.strip():
                rendered.append(f'<div class="col">{inner}</div>')
        if not rendered: return ""
        return f'<div class="cols" style="--cols:{len(rendered)}">{"".join(rendered)}</div>'
    if t == "column":
        return render_flow(kids_ids, scope)
    if t in ("page", "collection_view_page"):
        tgt = BY_ID.get(bid)
        if tgt:
            return (f'<a class="pageref" href="{tgt["slug"]}.html"><span>{esc(tgt["title"])}</span>'
                    f'<span aria-hidden="true">→</span></a>')
        return ""
    if body.strip():
        return f"<p>{body}</p>"
    return ""

def render_image(bid):
    v = R.get(bid, {})
    m = MEDIA.get(bid)
    if not m: return ""
    cap = rich((v.get("properties", {}) or {}).get("caption"))
    altp = plain((v.get("properties", {}) or {}).get("caption")) or "Illustration"
    w, h = m.get("w") or 0, m.get("h") or 0
    dim = f' width="{w}" height="{h}"' if w else ""
    portrait = " img--portrait" if (h and w and h > w * 1.15) else ""
    figcap = f"<figcaption>{cap}</figcaption>" if cap.strip() else ""
    return (f'<figure class="img{portrait}"><img src="{m["local"]}"{dim} loading="lazy" decoding="async" '
            f'alt="{esc(altp)}">{figcap}</figure>')

# ----------------------------------------------------- unified flow -----------
def render_flow(ids, scope, toc=None, top=False):
    """Render a list of block ids. Heading blocks pull their section content from
    BOTH their own children and following siblings (until the next heading of
    same-or-higher rank). Groups consecutive lists and image runs."""
    out = []
    seq = [b for b in ids if not is_empty_block(b)]
    i, n = 0, len(seq)
    while i < n:
        bid = seq[i]
        v = R.get(bid, {})
        t = v.get("type")

        if t in RANK:
            rank = RANK[t]
            j = i + 1
            sib = []
            while j < n:
                tj = R.get(seq[j], {}).get("type")
                if tj in RANK and RANK[tj] <= rank:
                    break
                sib.append(seq[j]); j += 1
            inner = render_flow(_children(v) + sib, scope, toc=toc, top=False)
            if not inner.strip():
                i = j; continue
            ta = strip_emoji_arr(title_arr(v))
            txt = plain(ta)
            a = anchor(txt, scope)
            tag = HTAG[t]
            head = rich(ta)
            heading = (f'<{tag} id="{a}" class="h-{tag}">'
                       f'<a class="anchor" href="#{a}" aria-label="Permalink">¶</a>{head}</{tag}>')
            if top and rank == 1:
                if toc is not None: toc.append((1, txt, a))
                out.append(f'<section class="sect">{heading}{inner}</section>')
            else:
                if top and rank == 2 and toc is not None:
                    toc.append((2, txt, a))
                out.append(f'<div class="subsect">{heading}{inner}</div>')
            i = j
            continue

        if t in ("bulleted_list", "numbered_list", "to_do"):
            tag = "ol" if t == "numbered_list" else "ul"
            cls = ' class="todo"' if t == "to_do" else ""
            lis = []
            while i < n and R.get(seq[i], {}).get("type") == t:
                lis.append(render_li(seq[i], t, scope)); i += 1
            lis = [x for x in lis if x]
            if lis:
                out.append(f"<{tag}{cls}>{''.join(lis)}</{tag}>")
            continue

        if t == "image":
            run = []
            while i < n and R.get(seq[i], {}).get("type") == "image":
                run.append(seq[i]); i += 1
            figs = [render_image(b) for b in run]
            figs = [f for f in figs if f]
            if len(figs) >= 2:
                out.append(f'<div class="gallery" data-count="{len(figs)}">{"".join(figs)}</div>')
            elif figs:
                out.append(figs[0])
            continue

        out.append(render_block(bid, scope))
        i += 1
    return "".join(x for x in out if x)

def page_blocks(page_id):
    return _children(R.get(page_id, {}))

def reset_anchors():
    _slug_seen.clear()

_TAG = re.compile(r"<[^>]+>")
def to_text(htmls):
    s = _TAG.sub(" ", htmls)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()
