#!/bin/sh
set -eu
cd "$(dirname "$0")"
export SOURCE_DATE_EPOCH=1797186600
export FORCE_SOURCE_DATE=1
mkdir -p build
for pass in 1 2 3; do
  pdflatex -shell-restricted -halt-on-error -file-line-error -interaction=nonstopmode -output-directory=build manuscript.tex >build/build.txt || { tail -40 build/build.txt; exit 1; }
done
if grep -E 'LaTeX Warning|Package .* Warning|Overfull|Underfull|undefined references|missing character|Missing character' build/manuscript.log; then
  echo 'Review the log above before distributing the draft.' >&2
  exit 1
fi
cp build/manuscript.pdf four-agent-efx.pdf
