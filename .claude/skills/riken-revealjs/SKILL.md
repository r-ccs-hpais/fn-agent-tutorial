---
name: riken-revealjs
description: Create or edit reveal.js slide decks styled like RIKEN (R-CCS) presentations, including SVG figures (diagrams, flowcharts, plots) made with TikZ/PGFPlots in the same fonts and colors. Use when the user asks for slides, a deck, a presentation, or a figure/diagram/chart for the slides, or mentions reveal.js / revealjs.
---

# RIKEN-style reveal.js slides

Style follows the official RIKEN R-CCS `PPT_BLUE.pptx` template.

## Files

- `assets/riken.css` — theme overrides on top of reveal.js `white` theme (positions, fonts and colors taken from the PPTX master).
- `assets/template.html` — starting deck (title, section, content, two-column, card/equation, code, closing slides) incl. the script that assigns backgrounds.
- `assets/riken-rccs-logo.png` — RIKEN + R-CCS logo cropped from the PPTX backgrounds (the PPTX has no separate logo file).
- `assets/backgrounds/` — 1920x1080 backgrounds extracted from the PPTX (they already contain the RIKEN and R-CCS logos, top-left):

| File               | PPTX layout                         | Slide class     |
|--------------------|-------------------------------------|-----------------|
| `title.png`        | タイトル スライド (title)            | `title-slide`   |
| `section.png`      | 中表紙 (section divider)             | `section-slide` |
| `content.png`      | master (blue bottom band)           | *(none)*        |
| `content-side.png` | 白背景 copy (blue left bar)          | `side-bar`      |

## Creating a deck

1. Copy the template, theme and backgrounds into the repo root:
   ```sh
   A=.claude/skills/riken-revealjs/assets
   cp $A/template.html slides.html
   cp $A/riken.css riken.css
   cp -r $A/backgrounds backgrounds
   cp $A/riken-rccs-logo.png riken-rccs-logo.png
   ```
2. Fill in `{{TITLE}}`, `{{SUBTITLE}}`, `{{AUTHOR}}`, `{{AFFILIATION}}`, `{{EVENT}}`, `{{DATE}}`.
3. Replace the example slides with real content; one `<section>` per slide, background chosen by the class from the table above.
4. Preview: `python -m http.server 8000` and open `http://localhost:8000/slides.html`.

## Style rules

- Content slides start with an `<h2>`: black, bold, centered at the top (right of the logos).
- Title slide: `<h1>` + `<p>` + `<div class="meta">`, left-aligned. Section slide: just an `<h1>`.
- Body text is bold black; bullets are RIKEN blue (`--riken-blue: #14378f`) `●`.
- Keep the top-left ~150x80px free: the RIKEN / R-CCS logos are part of the backgrounds.
- Footer text (author · event) bottom-left.
- At most ~6 bullets per slide, short phrases, no full sentences.
- Use `class="fragment"` for step-by-step reveals, `<div class="columns">` for two columns.
- Prefer cards over bulleted columns when comparing/defining 2–4 concepts (more compact):
  `<div class="equation">` with `<div class="card">` children, each holding `<h3>` name, `<p class="lead">` bold
  one-liner, `<p class="detail">` small lines (`<br>`-separated, no bullets), `<p class="examples">e.g. …</p>`
  (pinned to the card bottom). Put `<div class="operator">+</div>` (or `=`, `→`, `vs`) between cards, or omit operators.
  Add `stacked` (`<div class="equation stacked">`) to stack cards vertically, e.g. next to a code block in `.columns`.
- File trees: `<pre class="tree"><code class="nohighlight" data-trim data-noescape>` with `├──`/`└──`; wrap key entries in `<b>` (rendered RIKEN blue).
- Side remarks under the content: `<p class="note">` (small, gray).
- Code: `<pre><code class="language-python" data-trim data-line-numbers>`.
- Speaker notes: `<aside class="notes">…</aside>`.
- To override a background on one slide, set `data-background-image` or `data-background-color` on its `<section>`; the RIKEN R-CCS logo is then overlaid automatically.

## Do not

- Do not pull in other reveal.js themes or extra CSS frameworks.
- Do not add logo `<img>` tags to slides; the template handles it.
- Do not use any other logo (e.g. `hpais_logo*`).

## Figures (TikZ → SVG)

SVG is the figure format for the slides.

### Files

- `assets/figures/riken-figure.sty` — fonts (Noto Sans / Noto Sans CJK JP), sizes, RIKEN palette, TikZ styles.
- `assets/figures/template.tex` — minimal standalone figure to copy.
- `scripts/build-svg.sh` — `xelatex` → PDF → `dvisvgm --pdf --no-fonts` (text becomes paths; the SVG needs no fonts).

Requires: `xelatex` (with `fontspec`, `xeCJK`, `tikz`), `dvisvgm`, Ghostscript or MuPDF, fonts `Noto Sans` and `Noto Sans CJK JP`.

### Creating a figure

1. Put the source in `figures/src/<name>.tex`, starting from the template:
   ```sh
   mkdir -p figures/src
   cp .claude/skills/riken-revealjs/assets/figures/template.tex figures/src/<name>.tex
   ```
2. Build (output goes to `figures/<name>.svg`):
   ```sh
   .claude/skills/riken-revealjs/scripts/build-svg.sh figures/src/<name>.tex
   ```
3. Use in a slide at natural size (so 24pt figure text ≈ slide body text):
   ```html
   <img src="figures/<name>.svg" alt="...">
   ```
4. Check the result: `chromium --headless --screenshot=/tmp/fig.png --window-size=1280,720 figures/<name>.svg` and view the PNG.

### Figure style rules

- Always `\documentclass[tikz,border=4pt]{standalone}` + `\usepackage{riken-figure}`; never set fonts or define colors in the figure itself.
- Colors (also in `riken.css` as `--riken-*`):

| Name         | Hex       | Use                                   |
|--------------|-----------|---------------------------------------|
| `rikenblue`  | `#14378F` | default lines, outlines, headings     |
| `rikennavy`  | `#003894` | dark fills, strong contrast           |
| `rikensky`   | `#84BEFA` | fills (use tints, e.g. `rikensky!25`) |
| `rikenred`   | `#D2141F` | emphasis only, sparingly              |
| `rikengreen` | `#249A80` | second series / "good" state          |
| `rikengray`  | `#555555` | captions, secondary text              |

- Text sizes: `\rikenNormal` (24pt, default), `\rikenSmall` (18pt, captions), `\rikenLarge` (30pt, headings). Nothing smaller than `\rikenSmall`.
- TikZ styles: `box`, `emph box`, `note box`, `arrow`, `emph arrow`, `caption`, `heading`, `group` (use with `fit=`).
- Keep figures ≤ 860×420pt (≈ 1150×560px on the slide, fits under the title); prefer few, large elements.
- Plots: `\usepackage{pgfplots}` after `riken-figure`, set `cycle list={{rikenblue},{rikenred},{rikengreen},{rikengray}}`.
- Commit both `figures/src/*.tex` and the generated `figures/*.svg`.
