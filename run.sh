#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="${ROOT}${PYTHONPATH:+:${PYTHONPATH}}"

if (($# < 1)); then
  echo "Uso: ./run.sh <estagio> --input <caminho> [--output <arquivo>] [--port <porta>]" >&2
  exit 2
fi

stage="$1"
shift
case "$stage" in
  wordcount|stream|nosql|rdd|sql|ml|nlp|dw|viz|pipeline|api) ;;
  *) echo "Estágio desconhecido: $stage" >&2; exit 2 ;;
esac

input=""
output=""
port=8000
while (($#)); do
  case "$1" in
    --input)
      (($# >= 2)) || { echo "Falta valor para --input" >&2; exit 2; }
      input="$2"
      shift 2
      ;;
    --output)
      (($# >= 2)) || { echo "Falta valor para --output" >&2; exit 2; }
      output="$2"
      shift 2
      ;;
    --port)
      (($# >= 2)) || { echo "Falta valor para --port" >&2; exit 2; }
      port="$2"
      shift 2
      ;;
    *) echo "Argumento desconhecido: $1" >&2; exit 2 ;;
  esac
done

if [[ -z "$input" || ! -e "$input" ]]; then
  echo "Entrada ausente ou inexistente: ${input:-<não informada>}" >&2
  exit 2
fi
if [[ "$stage" == "api" ]]; then
  if [[ -n "$output" ]]; then
    echo "O estágio api não aceita --output" >&2
    exit 2
  fi
  exec python -m src.cli "$stage" --input "$input" --port "$port"
fi
if [[ -z "$output" ]]; then
  echo "O estágio $stage exige --output" >&2
  exit 2
fi

exec python -m src.cli "$stage" --input "$input" --output "$output"
