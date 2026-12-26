"""Chat dashboard ke Hermes, lewat API lokal gateway (127.0.0.1:8642).

Dashboard tidak memakai kata sandi, jadi pengirim di sini tidak dikenali: alat Hermes dibatasi di config (platform_toolsets.api_server),
dan perintah garis miring seperti /setuju ditolak supaya keputusan tetap hanya lewat Telegram.
"""
from __future__ import annotations

import json
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

if __package__:
    from . import inti
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import inti

URL = "http://127.0.0.1:8642/v1/chat/completions"
MAKS_PESAN, INGATAN, BATAS = 2000, 20, 240
SKEMA = "CREATE TABLE IF NOT EXISTS obrolan(id INTEGER PRIMARY KEY, peran TEXT NOT NULL CHECK(peran IN('orang','hermes')), isi TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN('selesai','menunggu','gagal')), waktu REAL NOT NULL)"
ARAHAN = ("Percakapan ini lewat dashboard kantor, bukan Telegram. Pengirimnya anggota tim, tetapi identitasnya tidak dipastikan. "
          "Kamu tidak bisa menyetujui, menolak, mengirim pesan Telegram, atau memposting dari sini; arahkan keputusan ke topik Persetujuan di Telegram. "
          "Jawab singkat dengan teks biasa, tanpa tabel.")


def siapkan():
    with inti.buka() as db:
        db.execute(SKEMA)


def kunci() -> str:
    try:
        for b in (Path.home() / ".hermes-affiliate" / ".env").read_text().splitlines():
            if b.startswith("API_SERVER_KEY="):
                return b.split("=", 1)[1].strip()
    except OSError:
        pass
    return ""


def tanya(pesan: list[dict]) -> str:
    req = urllib.request.Request(URL, json.dumps({"model": "hermes-agent", "messages": pesan}).encode(),
                                 {"Content-Type": "application/json", "Authorization": f"Bearer {kunci()}"})
    with urllib.request.urlopen(req, timeout=BATAS) as r:
        isi = json.loads(r.read())["choices"][0]["message"]["content"]
    if not (isi or "").strip():
        raise ValueError("jawaban kosong")
    return isi.strip()


def daftar() -> list[dict]:
    with inti.buka() as db:
        # Dashboard yang dimulai ulang meninggalkan jawaban yang tidak akan pernah datang.
        db.execute("UPDATE obrolan SET status='gagal',isi='Jawaban terputus. Kirim lagi.' WHERE status='menunggu' AND waktu<?", (time.time() - BATAS - 30,))
        return [dict(r) for r in db.execute("SELECT * FROM (SELECT * FROM obrolan ORDER BY id DESC LIMIT 60) ORDER BY id")]


def _jawab(id_: int, pesan: list[dict]):
    try:
        isi, status = tanya(pesan), "selesai"
    except urllib.error.HTTPError as e:
        isi, status = f"Hermes menolak permintaan ({e.code}). Coba lagi sebentar.", "gagal"
    except (OSError, ValueError, KeyError, IndexError, TypeError) as e:
        isi, status = ("Hermes tidak menjawab dalam 4 menit. Coba lagi." if isinstance(e, TimeoutError) else "Hermes tidak bisa dihubungi. Cek bot di tab Sistem."), "gagal"
    with inti.ubah() as db:
        db.execute("UPDATE obrolan SET isi=?,status=?,waktu=? WHERE id=?", (isi[:20000], status, time.time(), id_))


def kirim(teks: str):
    teks = teks.strip()
    if not teks:
        raise inti.Salah("Pesan masih kosong.")
    if len(teks) > MAKS_PESAN:
        raise inti.Salah(f"Pesan terlalu panjang. Maksimal {MAKS_PESAN} karakter.")
    if teks.startswith("/"):
        raise inti.Salah("Perintah seperti /setuju hanya berlaku di grup Telegram, supaya jelas siapa yang memutuskan.")
    daftar()
    with inti.ubah() as db:
        if db.execute("SELECT 1 FROM obrolan WHERE status='menunggu'").fetchone():
            raise inti.Salah("Hermes masih menjawab pesan sebelumnya.")
        lalu = db.execute("SELECT peran,isi FROM obrolan WHERE status='selesai' ORDER BY id DESC LIMIT ?", (INGATAN,)).fetchall()[::-1]
        db.execute("INSERT INTO obrolan(peran,isi,status,waktu) VALUES('orang',?,'selesai',?)", (teks, time.time()))
        id_ = db.execute("INSERT INTO obrolan(peran,isi,status,waktu) VALUES('hermes','','menunggu',?)", (time.time(),)).lastrowid
    pesan = [{"role": "system", "content": ARAHAN}] + [{"role": "user" if r["peran"] == "orang" else "assistant", "content": r["isi"]} for r in lalu] + [{"role": "user", "content": teks}]
    threading.Thread(target=_jawab, args=(id_, pesan), daemon=True).start()


def bersihkan():
    with inti.ubah() as db:
        if db.execute("SELECT 1 FROM obrolan WHERE status='menunggu'").fetchone():
            raise inti.Salah("Tunggu Hermes selesai menjawab dulu.")
        db.execute("DELETE FROM obrolan")
