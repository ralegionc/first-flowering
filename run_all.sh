#!/usr/bin/env bash
# Full reproduction, ~15 min on a laptop.
set -e
python -m pytest tests/ -q
python src/simulate.py
python src/make_standin.py
python src/diagnostics.py
python src/real_data.py --csv data/SYNTHETIC_standin_records.csv --label standin
python src/figures.py
echo "done -- see results/ and figures/"
