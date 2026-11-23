#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python src/sensory_analysis.py
python src/models.py data/voltammetry
