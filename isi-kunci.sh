#!/bin/bash
# Mengisi kunci Hermes affiliate. Ketikan kunci tidak ditampilkan.
# Satu kunci : ./isi-kunci.sh gemini2   (nvidia1 nvidia2 gemini1 gemini2 openrouter telegram id shopee claude)
# Semua yang masih kosong: ./isi-kunci.sh
set -euo pipefail
umask 077
berkas="$HOME/.hermes-affiliate/.env"
[ -f "$berkas" ] || { echo "Tidak ditemukan: $berkas" >&2; exit 1; }

terisi() { grep -Eq "^$1=.+" "$berkas"; }
simpan() { # nama nilai
  local tmp; tmp="$(mktemp "$berkas.XXXXXX")"
  grep -v "^$1=" "$berkas" > "$tmp" || true
  printf '%s=%s\n' "$1" "$2" >> "$tmp"
  mv -f "$tmp" "$berkas"
}
# URL dan header dikirim lewat stdin supaya kunci tidak terlihat di daftar proses.
kode() { printf '%s\n' "$1" | curl -sS -m 30 -o /dev/null -w '%{http_code}' -K - 2>/dev/null || true; }
obrolan() { # url-dasar kunci model
  kode "url = \"$1/chat/completions\"
header = \"Authorization: Bearer $2\"
header = \"Content-Type: application/json\"
data = \"{\\\"model\\\":\\\"$3\\\",\\\"messages\\\":[{\\\"role\\\":\\\"user\\\",\\\"content\\\":\\\"halo\\\"}],\\\"max_tokens\\\":1}\""
}
# Shopee selalu menjawab 200, jadi kode kesalahannya dibaca dari isi. Tanda tangan dihitung di sini; Secret tidak dikirim.
kode_shopee() { # secret
  local app waktu isi tanda jawab
  app="$(grep '^SHOPEE_APP_ID=' "$berkas" | tail -1 | cut -d= -f2-)"
  waktu="$(date +%s)"; isi='{"query":"{conversionReport(limit:1){nodes{conversionId}}}"}'
  tanda="$(printf '%s' "$app$waktu$isi$1" | shasum -a 256 | cut -d' ' -f1)"
  jawab="$(curl -sS -m 30 -H 'Content-Type: application/json' -H "Authorization: SHA256 Credential=$app, Timestamp=$waktu, Signature=$tanda" -d "$isi" https://open-api.affiliate.shopee.co.id/graphql 2>/dev/null || true)"
  case "$jawab" in
    *'"code":10020'*) echo 401 ;;
    *'"code":10035'*|*'"code":10031'*) echo tanpa-akses ;;
    *'"errors"'*) echo lain ;;
    *'"data"'*) echo 200 ;;
    *) echo 000 ;;
  esac
}
cek() { # nama nilai
  case "$1" in
    NVIDIA_*) obrolan https://integrate.api.nvidia.com/v1 "$2" nvidia/nemotron-3.5-super-vl-120b-a12b ;;
    GEMINI_*) obrolan https://generativelanguage.googleapis.com/v1beta/openai "$2" gemini-3.5-flash-lite ;;
    OPENROUTER_*) kode "url = \"https://openrouter.ai/api/v1/key\"
header = \"Authorization: Bearer $2\"" ;;
    TELEGRAM_BOT_TOKEN|CLAUDE_BOT_TOKEN) kode "url = \"https://api.telegram.org/bot$2/getMe\"" ;;
    SHOPEE_APP_SECRET) kode_shopee "$2" ;;
    SHOPEE_APP_ID) echo nanti ;;
    *) echo 200 ;;
  esac
}

isi() { # nama judul pola petunjuk
  local nama="$1" nilai hasil jawab
  echo; echo "== $2"
  if terisi "$nama"; then
    read -rsp "   Sudah terisi. Ganti? ketik y lalu Enter, atau Enter saja untuk membiarkan: " jawab || true; echo
    [ "${jawab:-}" = y ] || { echo "   Dibiarkan."; return 0; }
  fi
  read -rsp "   Tempel lalu Enter (tidak akan terlihat): " nilai || true; echo
  nilai="$(printf '%s' "$nilai" | tr -d '[:space:]')"
  if [ -z "$nilai" ]; then echo "   Dilewati."; return 0; fi
  local baris
  while IFS= read -r baris; do
    if [ "${baris#*=}" = "$nilai" ] && [[ "$baris" != \#* ]]; then
      if [ "${baris%%=*}" = "$nama" ]; then echo "   Kunci ini memang sudah ada di tempat ini."
      else echo "   TIDAK disimpan: ini kunci yang SAMA dengan ${baris%%=*}. Salin kunci yang lain."; fi
      return 0
    fi
  done < "$berkas"
  if [[ ! "$nilai" =~ $3 ]]; then echo "   TIDAK disimpan: $4"; return 0; fi
  echo "   Mengecek..."
  hasil="$(cek "$nama" "$nilai")"
  case "$hasil" in
    200) simpan "$nama" "$nilai"; echo "   Tersimpan dan diterima." ;;
    nanti) simpan "$nama" "$nilai"; echo "   Tersimpan. Diperiksa bersama Secret." ;;
    tanpa-akses) simpan "$nama" "$nilai"; echo "   Tersimpan, tetapi ditolak Shopee: App ID keliru, atau akun belum diberi akses Open API. Periksa menu Open API." ;;
    400|401|403|404) echo "   TIDAK disimpan: ditolak layanan (kode $hasil)." ;;
    429) simpan "$nama" "$nilai"; echo "   Tersimpan, tetapi kuotanya sedang habis (kode 429)." ;;
    *) simpan "$nama" "$nilai"; echo "   Tersimpan, tetapi belum bisa dipastikan (kode $hasil)." ;;
  esac
}

pilih() {
  case "$1" in
    nvidia1) isi NVIDIA_API_KEY "Kunci NVIDIA pertama" '^nvapi-[A-Za-z0-9_-]+$' "kunci NVIDIA diawali nvapi-" ;;
    nvidia2) isi NVIDIA_API_KEY_2 "Kunci NVIDIA kedua (cadangan)" '^nvapi-[A-Za-z0-9_-]+$' "kunci NVIDIA diawali nvapi-" ;;
    gemini1|gemini) isi GEMINI_API_KEY "Kunci Gemini pertama" '^[A-Za-z0-9._-]{20,}$' "bentuknya tidak seperti kunci Gemini" ;;
    gemini2) isi GEMINI_API_KEY_2 "Kunci Gemini kedua (cadangan)" '^[A-Za-z0-9._-]{20,}$' "bentuknya tidak seperti kunci Gemini" ;;
    openrouter) isi OPENROUTER_API_KEY "Kunci OpenRouter" '^sk-or-[A-Za-z0-9_-]+$' "kunci OpenRouter diawali sk-or-" ;;
    telegram) isi TELEGRAM_BOT_TOKEN "Token bot Telegram dari BotFather" '^[0-9]+:[A-Za-z0-9_-]+$' "bentuk token tidak sesuai" ;;
    claude) isi CLAUDE_BOT_TOKEN "Token bot Claude dari BotFather (bot yang BARU, bukan bot kantor)" '^[0-9]+:[A-Za-z0-9_-]+$' "bentuk token tidak sesuai" ;;
    id) isi TELEGRAM_ALLOWED_USERS "ID angka Telegram Anda (lihat di @userinfobot)" '^[0-9]+$' "ID hanya berisi angka, bukan @nama" ;;
    shopee)
      isi SHOPEE_APP_ID "App ID Shopee Open API" '^[0-9]{5,20}$' "App ID hanya berisi angka"
      if terisi SHOPEE_APP_ID; then isi SHOPEE_APP_SECRET "Secret Shopee Open API" '^[A-Za-z0-9]{16,}$' "bentuknya tidak seperti Secret Shopee"
      else echo "   Isi App ID dulu, baru Secret."; fi ;;
    *) echo "Pilihan: nvidia1 nvidia2 gemini1 gemini2 openrouter telegram id shopee claude" >&2; exit 2 ;;
  esac
}

echo "Pakai kunci khusus affiliate, bukan kunci dari sistem lain."
if [ $# -gt 0 ]; then for p in "$@"; do pilih "$p"; done
else for p in nvidia1 nvidia2 gemini1 gemini2 openrouter telegram id; do pilih "$p"; done; fi

echo; echo "Status:"
for nama in NVIDIA_API_KEY NVIDIA_API_KEY_2 GEMINI_API_KEY GEMINI_API_KEY_2 OPENROUTER_API_KEY TELEGRAM_BOT_TOKEN TELEGRAM_ALLOWED_USERS SHOPEE_APP_ID SHOPEE_APP_SECRET CLAUDE_BOT_TOKEN; do
  if terisi "$nama"; then echo "   $nama: terisi"; else echo "   $nama: KOSONG"; fi
done
