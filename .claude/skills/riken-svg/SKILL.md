---
name: riken-svg
description: Create SVG figures (diagrams, flowcharts, plots) with TikZ/PGFPlots for the RIKEN reveal.js slides, using the same fonts and colors as the riken-revealjs theme. Use when the user asks for a figure, diagram, chart or illustration for the slides.
---

# RIKEN SVG figures (TikZ → SVG)

## Files

- `assets/riken-figure.sty` — fonts (Noto Sans / Noto Sans CJK JP), sizes, RIKEN palette, TikZ styles.
- `assets/template.tex` — minimal standalone figure to copy.
- `scripts/build-svg.sh` — `xelatex` → PDF → `dvisvgm --pdf --no-fonts` (text becomes paths; the SVG needs no fonts).

Requires: `xelatex` (with `fontspec`, `xeCJK`, `tikz`), `dvisvgm`, Ghostscript or MuPDF, fonts `Noto Sans` and `Noto Sans CJK JP`.

## Creating a figure

1. Put the source in `figures/src/<name>.tex`, starting from the template:
   ```sh
   mkdir -p figures/src
   cp .claude/skills/riken-svg/assets/template.tex figures/src/<name>.tex
   ```
2. Build (output goes to `figures/<name>.svg`):
   ```sh
   .claude/skills/riken-svg/scripts/build-svg.sh figures/src/<name>.tex
   ```
3. Use in a slide at natural size (so 24pt figure text ≈ slide body text):
   ```html
   <img src="figures/<name>.svg" alt="...">
   ```
4. Check the result: `chromium --headless --screenshot=/tmp/fig.png --window-size=1280,720 figures/<name>.svg` and view the PNG.

## Style rules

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
- Keep figures ≤ 1150×560 pt-equivalent px (fits under the slide title); prefer few, large elements.
- Plots: `\usepackage{pgfplots}` after `riken-figure`, set `cycle list={{rikenblue},{rikenred},{rikengreen},{rikengray}}`.
- Commit both `figures/src/*.tex` and the generated `figures/*.svg`.
