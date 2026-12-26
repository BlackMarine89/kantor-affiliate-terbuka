"""/sudahlogin: anggota tim melapor sudah login di Chrome kantor. Kantor menunggu Chrome ditutup, memeriksa akunnya, lalu melapor.

Chrome tidak pernah ditutup paksa. Pemeriksaan dijalankan launchd (lihat peramban.py) dan hanya membaca.
"""
from __future__ import annotations

import json
import os
import subprocess
import time

from . import inti, peramban

TUNGGU, BATAS_PERIKSA = 24 * 3600, 240
LANGKAH = "Tutup Chrome kantor dengan Cmd+Q (bukan hanya tombol merah)."
_lihat = 0.0


def _berkas():
    return inti.rumah() / "masuk.json"


def baca() -> dict:
    try:
        return json.loads(_berkas().read_text())
    except (OSError, ValueError):
        return {}


def _tulis(d: dict):
    t = _berkas().with_suffix(".tmp")
    t.write_text(json.dumps(d, ensure_ascii=False))
    os.chmod(t, 0o600)
    os.replace(t, _berkas())


def perintah(raw, id_, nama):
    if (raw or "").strip():
        raise inti.Salah("Kirim /sudahlogin saja, tanpa tambahan. Jangan pernah menulis kata sandi atau kode OTP di grup.")
    if not id_:
        raise inti.Salah("Pengirim tidak dikenali.")
    if baca().get("status") == "memeriksa":
        return "Akun sedang diperiksa. Hasilnya muncul di topik Laporan sebentar lagi."
    _tulis({"status": "menunggu", "oleh": nama, "oleh_id": id_, "waktu": time.time()})
    if peramban.terbuka():
        return f"Terima kasih, {nama}. Satu langkah lagi: {LANGKAH} Begitu tertutup, akun diperiksa otomatis dan hasilnya muncul di topik Laporan."
    return f"Terima kasih, {nama}. Akun diperiksa sekarang, sekitar 1 menit. Hasilnya muncul di topik Laporan. Jangan buka Chrome kantor dulu."


def _periksa():
    subprocess.run(["/bin/launchctl", "kickstart", f"gui/{os.getuid()}/id.kantoraffiliate.akun"], check=True, capture_output=True, timeout=20)


def laporan(d: dict, cek: dict) -> str:
    akun = cek.get("akun", {})
    baris = [f"{'✅' if a.get('masuk') else '❌' if a.get('masuk') is False else '❔'} {n}: {'sudah login' if a.get('masuk') else 'belum login' if a.get('masuk') is False else 'belum bisa dipastikan' + (', ' + a['galat'] if a.get('galat') else '')}" for n, a in akun.items()]
    if not akun:
        akhir = f"Akun belum bisa diperiksa: {cek.get('galat', 'tidak ada jawaban')}.\nKirim /sudahlogin untuk mencoba lagi."
    elif all(a.get("masuk") for a in akun.values()):
        akhir = "Semua akun siap. Claude akan melanjutkan pembaca performa dan komisi. Kantor hanya membaca, tidak memposting."
    elif not any(a.get("masuk") is False for a in akun.values()):
        akhir = "Yang ❔ tidak perlu login ulang dulu. Situsnya menahan pemeriksaan otomatis, dan Claude akan mengabari langkah berikutnya."
    else:
        akhir = "Untuk yang belum: buka \"buka-chrome-kantor.command\" di Mac kantor, login, tutup dengan Cmd+Q, lalu kirim /sudahlogin lagi."
    return "\n".join([f"🔐 Hasil pemeriksaan login ({d.get('oleh', '')})", "", *baris, *([""] if baris else []), akhir])


def putaran(kirim):
    """Dipanggil pekerja kantor tiap beberapa detik."""
    global _lihat
    if time.time() - _lihat < 9:
        return
    _lihat = time.time()
    d = baca()
    if d.get("status") == "menunggu":
        if time.time() - d["waktu"] > TUNGGU:
            _tulis(d | {"status": "batal"})
            kirim("laporan", f"Laporan login dari {d['oleh']} dibatalkan karena Chrome kantor belum ditutup selama 24 jam. Kirim /sudahlogin lagi setelah menutupnya.")
        elif not peramban.terbuka():
            d |= {"status": "memeriksa", "mulai": time.time()}
            _tulis(d)
            _periksa()
    elif d.get("status") == "memeriksa":
        try:
            cek = json.loads((inti.rumah() / "akun.json").read_text())
        except (OSError, ValueError):
            cek = {}
        if cek.get("waktu", 0) < d["mulai"]:
            if time.time() - d["mulai"] < BATAS_PERIKSA:
                return
            cek = {"galat": "pemeriksaan tidak selesai"}
        elif peramban.terbuka() and time.time() - d["mulai"] < BATAS_PERIKSA:
            return  # akun.json ditulis setelah Chrome tertutup; tunggu benar-benar selesai
        # Ditandai dulu supaya gangguan Telegram tidak membuat laporan berulang.
        _tulis(d | {"status": "selesai", "selesai": time.time(), "akun": {n: a.get("masuk") for n, a in cek.get("akun", {}).items()}, "galat": cek.get("galat", "")})
        kirim("laporan", laporan(d, cek))
