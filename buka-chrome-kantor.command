#!/bin/zsh
# Membuka Chrome khusus kantor affiliate. Terpisah dari Chrome pribadi: login, riwayat, dan cookie sendiri.
# Klik dua kali untuk membuka. Tambahkan "login" untuk membuka halaman-halaman login.
PROFIL="$HOME/.hermes-affiliate/chrome-kantor"
HALAMAN=()
[[ "$1" == login ]] && HALAMAN=(https://www.tiktok.com/login https://affiliate.shopee.co.id/ https://www.instagram.com/accounts/login/)
open -na "Google Chrome" --args --user-data-dir="$PROFIL" --no-first-run --no-default-browser-check "${HALAMAN[@]}"
