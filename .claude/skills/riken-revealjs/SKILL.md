---
name: riken-revealjs
description: Create or edit reveal.js slide decks styled like RIKEN (R-CCS / HPAIS) presentations. Use when the user asks for slides, a deck, or a presentation in this project, or mentions reveal.js / revealjs.
---

# RIKEN-style reveal.js slides

## Files

- `assets/riken.css` — theme overrides on top of reveal.js `white` theme (RIKEN blue, title bar, footer, logo).
- `assets/template.html` — starting deck (title slide, content slide, two-column slide, code slide, closing slide).

## Creating a deck

1. Copy the template and theme next to the logo in the repo root:
   ```sh
   cp .claude/skills/riken-revealjs/assets/template.html slides.html
   cp .claude/skills/riken-revealjs/assets/riken.css riken.css
   ```
2. Fill in `{{TITLE}}`, `{{SUBTITLE}}`, `{{AUTHOR}}`, `{{AFFILIATION}}`, `{{EVENT}}`, `{{DATE}}`.
3. Replace the example slides with real content; keep one `<section>` per slide.
4. Preview: `python -m http.server 8000` and open `http://localhost:8000/slides.html`.

## Style rules

- White background, RIKEN blue (`--riken-blue`) for headings and the top bar; accent cyan (`--riken-accent`) matches the HPAIS logo.
- Every content slide starts with an `<h2>` (rendered as the blue title bar).
- Logo `hpais_logo_small.png` sits bottom-right on every slide; footer text (author · event) bottom-left.
- At most ~6 bullets per slide, short phrases, no full sentences.
- Use `class="fragment"` for step-by-step reveals, `<div class="columns">` for two columns.
- Code: `<pre><code class="language-python" data-trim data-line-numbers>`.
- Speaker notes: `<aside class="notes">…</aside>`.

## Do not

- Do not pull in other reveal.js themes or extra CSS frameworks.
- Do not use the 2048px `hpais_logo.jpg` in slides (too large); use `hpais_logo_small.png`.
