#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
BUCKET="${1:?uso: upload_and_run.sh <bucket> <job-name>}"
JOB="${2:?uso: upload_and_run.sh <bucket> <job-name>}"

aws s3 cp "$ROOT/aws-lab/job/etl.py" "s3://$BUCKET/scripts/etl.py"
aws s3 sync "$ROOT/aws-lab/data/escala/" "s3://$BUCKET/raw/"
aws glue start-job-run --job-name "$JOB"
