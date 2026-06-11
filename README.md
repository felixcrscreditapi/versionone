# Performance Culture — website

A modern, fast, **static** website (no build tooling, no Node) that reproduces the
*Performance Culture* knowledge base — content & structure sourced from the public
[Notion board](https://performanceculture.notion.site/). Premium editorial design,
light/warm‑paper theme, Fraunces + Hanken Grotesk, with client‑side search.

The deployable website is the **`site/`** folder. Everything else is tooling.

```
.
├── site/                     ← the website (deploy THIS folder)
│   ├── index.html            ← bespoke editorial home
│   ├── performance-culture.html
│   ├── mental-models.html    ← hub: 12‑model catalog + “What is a Mental Model?”
│   ├── <model>.html …        ← 12 mental‑model / framework pages
│   ├── additional-reading.html
│   ├── search-index.json     ← generated search index
│   ├── favicon.svg
│   └── assets/{css,js,fonts,media}
├── build/                    ← the generator (Python only)
│   ├── notion.py             ← content model + Notion‑block → HTML renderer
│   ├── generate.py           ← templates + page assembly → writes site/*.html
│   ├── download_media.py     ← fetched media from Notion (already run)
│   ├── optimize_media.py     ← image optimization via macOS `sips` (already run)
│   ├── serve.py              ← tiny static server for local preview
│   └── source/notion_store.json   ← the extracted Notion content (source of truth)
└── README.md
```

## Preview locally

No dependencies needed — just Python 3:

```bash
python3 build/serve.py        # serves ./site at http://127.0.0.1:4533
```

Then open <http://127.0.0.1:4533>.

## Regenerate the HTML

After editing `build/notion.py` / `build/generate.py` (or the content in
`build/source/notion_store.json`):

```bash
python3 build/generate.py     # rewrites all site/*.html + search-index.json
```

## Deploy

`site/` is fully static and uses relative links, so it works on any host:
Netlify, Vercel, Cloudflare Pages, GitHub Pages, S3, etc. Just publish the
contents of `site/`.

## Design notes

- **Type:** Fraunces (display serif) + Hanken Grotesk (text), self‑hosted as
  variable `woff2` in `assets/fonts` (preloaded, `font-display:swap`).
- **Palette:** warm ivory paper `#fbf8f2`, ink `#1c1a16`, sienna accent `#c0481f`.
- **Performance:** core page weight (HTML+CSS+JS+fonts) ≈ **0.4 MB**; images are
  resized/compressed; audio is `preload="none"`; the 12 MB one‑pager PDF only
  downloads on click; YouTube is embedded lazily.
- **Search:** ⌘K / Ctrl‑K, vanilla JS over `search-index.json`.
- **Background:** a subtle, slowly drifting “infinite grid” detail (`.gridfx`, CSS-only).
  The site opens directly — no intro gate. Entrance motion is **pure CSS** (`.reveal` →
  `@keyframes reveal-rise`), never JS-gated, so content can never get stuck hidden.
- **Interactive tools** (`assets/js/widgets.js`, all localStorage‑backed, nothing leaves the
  browser): a **Burndown List builder** (Burndown page), a **Pain Tolerance self‑check**
  (Pain page), and **“Take aim” reflection prompts** on every mental‑model page. Prompts live
  in `REFLECT` in `build/generate.py`.

## Content fidelity & known gaps (from the source Notion)

The Notion board is itself partly a work in progress. This site faithfully
reproduces what exists and **gracefully omits empty placeholders**
(`TBD`, empty toggles, unresolved `‣` page links). Worth knowing:

- **Essay → “Distinctions of Performance”:** a couple of distinction cards in the
  source share identical *Principle*/*Jargon* bodies (template duplicates that
  weren’t filled in yet). They are reproduced as‑is — no content was invented.
- **Critics Corner:** critic questions are present; the authors’ responses are
  blank in the source.

The **TL;DR one‑pager** was transcribed from the source slide deck and rebuilt as
real text (`OP_STATEMENTS` / `OP_DISTINCTIONS` in `build/generate.py`) instead of
embedding screenshots. The **Library** Long Form / Short Form reading lists live in
`LONGFORM` / `SHORTFORM` in the same file — edit there to add or change entries.

These are easy to fill in later by editing the source and regenerating.
