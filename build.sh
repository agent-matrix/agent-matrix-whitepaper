#!/usr/bin/env bash
set -euo pipefail

export MPLBACKEND=Agg
PYTHON_BIN="${PYTHON_BIN:-python3}"

# Create venv if not already in one
if [[ -z "${VIRTUAL_ENV:-}" ]]; then
  if [[ ! -d ".venv" ]]; then
    "$PYTHON_BIN" -m venv .venv
  fi
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

python -m pip install --upgrade pip >/dev/null
pip install -r requirements.txt >/dev/null

python scripts/generate_figures.py
mkdir -p paper/figures
cp -f figures/*.png paper/figures/ 2>/dev/null || true

cd paper
pdflatex -interaction=nonstopmode -halt-on-error paper.tex >/dev/null
pdflatex -interaction=nonstopmode -halt-on-error paper.tex >/dev/null
echo "Built: paper/paper.pdf"
