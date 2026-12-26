#!/usr/bin/env python3
"""Menjaga data pribadi dan kunci tidak ikut ke repo publik. Nilai yang ditemukan tidak pernah ditampilkan.

samarkan.py ganti FOLDER --samaran BERKAS     mengganti data pribadi di FOLDER dengan contoh
samarkan.py cek [--samaran BERKAS] [--env BERKAS]     memeriksa semua file yang akan disimpan git

Isi berkas samaran, satu per baris: nilai asli=pengganti. Berkas itu sendiri jangan pernah diunggah.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

# Boleh terlihat: nama kunci yang nilainya bukan rahasia masuk. Yang bersifat pribadi ditangani lewat samaran.
BUKAN_KUNCI = {"TELEGRAM_ALLOWED_USERS", "TELEGRAM_HOME_CHANNEL", "TELEGRAM_HOME_CHANNEL_THREAD_ID", "SHOPEE_APP_ID"}
POLA = [
    ("mirip kunci", re.compile(rb"nvapi-[\w-]{20}|sk-or-[\w-]{20}|sk-ant-[\w-]{20}|AIza[\w-]{30}|gh[pousr]_\w{30}|github_pat_\w{30}"
                               rb"|\b\d{8,11}:[\w-]{34}|-----BEGIN [A-Z ]*PRIVATE KEY")),
    ("ID grup Telegram", re.compile(rb"-100(?!1234567890)\d{10}\b")),
    ("folder pengguna Mac", re.compile(rb"/Users/(?!NAMA\b)\w[\w.-]*")),
    ("alamat Tailscale", re.compile(rb"\b100\.(?!64\.0\.[01]\b)(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b")),
]
ID_ORANG = re.compile(rb"[\"'](?!111111111|222222222)\d{8,11}[\"']")
BERKAS_TERLARANG = re.compile(r"(^|/)(\.env[^/]*|akun\.json|masuk\.json|samaran\.txt|[^/]+\.(db|sqlite3?|log|pdf|pem|key))$", re.I)


def baca_samaran(berkas):
    pasangan = []
    for baris in Path(berkas).read_text(encoding="utf-8").splitlines():
        if not baris.strip() or baris.startswith("#"):
            continue
        asli, tanda, ganti = baris.rpartition("=")
        if not tanda or not asli.strip():
            sys.exit("DIBATALKAN: ada baris samaran yang tidak berbentuk asli=pengganti.")
        pasangan.append((asli.strip().encode(), ganti.strip().encode()))
    if not pasangan:
        sys.exit("DIBATALKAN: berkas samaran kosong.")
    return sorted(pasangan, key=lambda p: -len(p[0]))  # yang panjang dulu, supaya tidak terpotong yang pendek


def baca_env(berkas):
    hasil = {}
    for baris in Path(berkas).read_text(encoding="utf-8").splitlines():
        nama, _, nilai = baris.partition("=")
        nilai = nilai.strip().strip("'\"")
        if not baris.startswith("#") and nama not in BUKAN_KUNCI and len(nilai) >= 12:
            hasil[nama] = nilai.encode()
    return hasil


def ganti(folder, pasangan):
    for f in Path(folder).rglob("*"):
        if f.is_file() and not f.is_symlink():
            lama = baru = f.read_bytes()
            for asli, pengganti in pasangan:
                baru = baru.replace(asli, pengganti)
            if baru != lama:
                f.write_bytes(baru)


def periksa(nama, isi, pasangan=(), kunci=None):
    """Daftar masalah di satu file, tanpa menyebut nilainya."""
    masalah = ["jenis file ini tidak boleh diunggah"] if BERKAS_TERLARANG.search(nama) else []
    masalah += [n for n, pola in POLA if pola.search(isi)]
    if nama.endswith((".yaml", ".yml")) and ID_ORANG.search(isi):
        masalah.append("ID pengguna Telegram")
    masalah += [f"nilai {n} dari .env" for n, v in (kunci or {}).items() if v in isi]
    if any(asli in isi for asli, _ in pasangan):
        masalah.append("data pribadi yang tercantum di berkas samaran")
    return masalah


def main():
    p = argparse.ArgumentParser()
    p.add_argument("apa", choices=["ganti", "cek"])
    p.add_argument("folder", nargs="?")
    p.add_argument("--samaran")
    p.add_argument("--env")
    a = p.parse_args()
    pasangan = baca_samaran(a.samaran) if a.samaran else []
    if a.apa == "ganti":
        if not (a.folder and pasangan):
            p.error("ganti memerlukan FOLDER dan --samaran")
        return ganti(a.folder, pasangan)
    kunci = baca_env(a.env) if a.env else {}
    buruk, jumlah = [], 0
    for f in subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0"):
        if f:
            jumlah += 1
            buruk += [f"  {f}: {m}" for m in periksa(f, subprocess.check_output(["git", "show", f":{f}"]), pasangan, kunci)]
    if buruk:
        sys.exit("DIBATALKAN, ada yang tidak boleh diunggah:\n" + "\n".join(buruk))
    print(f"Aman: {jumlah} file diperiksa" + (f", dicocokkan dengan {len(kunci)} kunci." if a.env else "."))


if __name__ == "__main__":
    main()
