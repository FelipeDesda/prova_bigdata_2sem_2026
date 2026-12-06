#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
INPUT="${1:-$ROOT/data/amostra}"
OUTPUT="${2:-$ROOT/aws-lab/out-local}"
spark-submit "$ROOT/aws-lab/job/etl.py" --local-input "$INPUT" --local-output "$OUTPUT"
