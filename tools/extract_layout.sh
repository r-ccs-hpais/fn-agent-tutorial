#!/bin/sh
# Usage: tools/extract_layout.sh slides.html > layout.json
# Renders every slide (all fragments shown) and prints the measured blocks as JSON.
set -eu
deck=$1
probe="$(dirname "$deck")/.layout-probe.html"
trap 'rm -f "$probe"' EXIT

sed -e 's|Reveal.initialize({|Reveal.initialize({ transition: "none", fragmentInURL: false,|' \
    -e 's|</body>|<script src="tools/extract_layout.js"></script></body>|' "$deck" > "$probe"

chromium --headless --disable-gpu --window-size=1280,720 --virtual-time-budget=15000 \
         --dump-dom "file://$(realpath "$probe")" 2>/dev/null |
  python -c 'import sys, html, re; print(html.unescape(re.search(r"<pre id=\"layout\">(.*?)</pre>", sys.stdin.read(), re.S).group(1)))'
