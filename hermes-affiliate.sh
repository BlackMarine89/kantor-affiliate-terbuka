#!/bin/bash
# Menjalankan Hermes khusus affiliate, contoh: ./hermes-affiliate.sh chat
# Variabel dari shell dibuang supaya kunci milik sistem lain tidak ikut terbaca.
set -euo pipefail
rumah="$HOME/.hermes-affiliate"
program="${HERMES_BIN:-$HOME/.local/bin/hermes}"

if ! grep -Eq '^(NVIDIA|OPENROUTER)_API_KEY=[^[:space:]]+' "$rumah/.env" 2>/dev/null; then
  echo "Kunci NVIDIA atau OpenRouter belum diisi. Jalankan isi-kunci.sh" >&2
  exit 1
fi
if [ ! -x "$program" ]; then
  echo "Hermes belum terpasang di: $program" >&2
  exit 1
fi
exec env -i HOME="$HOME" USER="${USER:-}" PATH="$PATH" TERM="${TERM:-dumb}" \
  LANG="${LANG:-en_US.UTF-8}" TMPDIR="${TMPDIR:-/tmp}" HERMES_HOME="$rumah" \
  "$program" "$@"
