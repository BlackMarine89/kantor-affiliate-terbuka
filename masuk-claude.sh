#!/bin/bash
# Login Claude khusus untuk memperbaiki eror kantor (sampai 31 Desember 2026). Cukup sekali.
# Terpisah dari login Claude lain di Mac ini.
set -euo pipefail
umask 077
export CLAUDE_CONFIG_DIR="$HOME/.hermes-affiliate/claude" DISABLE_AUTOUPDATER=1
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN CLAUDE_CODE_OAUTH_TOKEN
mkdir -p "$CLAUDE_CONFIG_DIR"
program="$(ls -t "$HOME/.local/bin/claude" /opt/homebrew/bin/claude "$HOME"/.claude/remote/ccd-cli/[0-9]* 2>/dev/null | head -1 || true)"
[ -n "$program" ] || { echo "Claude Code tidak ditemukan di Mac ini." >&2; exit 1; }
"$program" auth login --claudeai
echo
echo "Login selesai. Kirim /perbaikan cek di grup Telegram untuk menguji sambungannya."
