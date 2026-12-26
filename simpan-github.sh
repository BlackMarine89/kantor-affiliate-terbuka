#!/bin/bash
# Menyalin kode kantor ke folder salinan/, menyamarkan data pribadi, memastikan tidak ada kunci yang ikut, lalu menyimpannya ke GitHub.
# REPO INI PUBLIK: semua yang diunggah bisa dibaca siapa saja.
# ./simpan-github.sh "catatan perubahan"     Tanpa mengunggah: ./simpan-github.sh --cek
# Setelah masukan orang lain dipasang ke kantor: ./simpan-github.sh --sudah-dipasang "catatan"
set -euo pipefail
cd "$(dirname "$0")"
rumah="$HOME/.hermes-affiliate"
samaran="$rumah/samaran.txt"
tanda="$(git rev-parse --git-dir)/kantor-tersimpan"
cek=""; dipasang=""
case "${1:-}" in
  --cek) cek=1; shift ;;
  --sudah-dipasang) dipasang=1; shift ;;
esac

[ "$(git branch --show-current)" = main ] || { echo "DIBATALKAN: pindah dulu ke cabang main." >&2; exit 1; }
[ -f "$samaran" ] || { echo "DIBATALKAN: $samaran belum ada. Isinya data pribadi yang harus disamarkan, lihat samarkan.py." >&2; exit 1; }
[ -f "$rumah/.env" ] || { echo "DIBATALKAN: $rumah/.env tidak ditemukan, jadi kunci tidak bisa dicocokkan." >&2; exit 1; }

# Masukan orang lain yang sudah digabung di GitHub jangan sampai tertimpa kode lama dari Mac ini.
git fetch -q origin main
if ! git merge-base --is-ancestor origin/main HEAD; then
  echo "DIBATALKAN: ada perubahan baru di GitHub. Jalankan dulu: git pull" >&2; exit 1
fi
if [ -z "$dipasang" ] && [ -f "$tanda" ] && ! git diff --quiet "$(cat "$tanda")" HEAD -- salinan; then
  echo "DIBATALKAN: perubahan ini sudah digabung di GitHub, tetapi belum tentu terpasang di kantor:" >&2
  git diff --stat "$(cat "$tanda")" HEAD -- salinan >&2
  echo "Periksa dan pasang dulu ke $rumah, lalu jalankan dengan --sudah-dipasang." >&2; exit 1
fi

mkdir -p salinan/layanan
rsync -a --delete --exclude __pycache__ --exclude '.*' --exclude '*.db' --exclude '*.log' "$rumah/plugins/kantor-affiliate/" salinan/kantor-affiliate/
cp "$rumah/config.yaml" "$rumah/SOUL.md" salinan/
cp "$HOME"/Library/LaunchAgents/id.kantoraffiliate.{akun,claude,dasbor,hp,perbaikan,video}.plist salinan/layanan/
/usr/bin/python3 samarkan.py ganti salinan --samaran "$samaran"
git add -A
/usr/bin/python3 samarkan.py cek --samaran "$samaran" --env "$rumah/.env"
if [ -n "$cek" ]; then git status --short; exit 0; fi
if git diff --cached --quiet; then echo "Tidak ada perubahan baru."; else git commit -qm "${1:-Pembaruan $(date '+%d/%m/%Y %H.%M')}"; fi
git push -u origin main
git rev-parse HEAD > "$tanda"
echo "Tersimpan di GitHub."
