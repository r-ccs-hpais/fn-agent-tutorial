#!/usr/bin/env bash
# Usage: build-svg.sh <figure.tex>... [-o <output-dir>]   (default output dir: figures/)
set -euo pipefail

skill_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
output_dir="figures"
sources=()

while (($#)); do
  case "$1" in
    -o) output_dir="$2"; shift 2 ;;
    *)  sources+=("$1"); shift ;;
  esac
done

build_one() {
  local source="$1" name build_dir
  name="$(basename "${source%.tex}")"
  build_dir="$(mktemp -d)"
  TEXINPUTS="$skill_dir/assets/figures:$(dirname "$source"):" \
    xelatex -halt-on-error -interaction=nonstopmode \
    -output-directory "$build_dir" "$source" >"$build_dir/log.txt" \
    || { tail -n 30 "$build_dir/$name.log"; return 1; }
  # --no-fonts turns glyphs into paths so the SVG renders identically without the fonts installed.
  dvisvgm --no-fonts --pdf --verbosity=1 -o "$output_dir/$name.svg" "$build_dir/$name.pdf"
  rm -rf "$build_dir"
}

mkdir -p "$output_dir"
for source in "${sources[@]}"; do
  build_one "$source"
done
