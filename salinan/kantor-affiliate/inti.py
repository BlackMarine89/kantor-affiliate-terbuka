"""Inti kantor affiliate: basis data, skor, aturan pemeriksa, dan antrean. Tanpa AI dan tanpa jaringan."""
from __future__ import annotations

import csv
import difflib
import io
import json
import os
import re
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlsplit

SKEMA = """
CREATE TABLE IF NOT EXISTS produk(
  id INTEGER PRIMARY KEY, marketplace TEXT NOT NULL CHECK(marketplace IN('shopee','tiktok','tokopedia')),
  nama TEXT NOT NULL, url TEXT NOT NULL, url_kunci TEXT NOT NULL UNIQUE,
  harga INTEGER, komisi_persen REAL, terjual INTEGER, rating REAL, mudah_video INTEGER,
  fakta TEXT NOT NULL DEFAULT '', sumber TEXT NOT NULL DEFAULT '', catatan_internal TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'baru' CHECK(status IN('baru','menunggu','disetujui','ditolak')), dibuat TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS konten(
  id INTEGER PRIMARY KEY, produk_id INTEGER NOT NULL REFERENCES produk(id), versi INTEGER NOT NULL,
  hook TEXT NOT NULL, naskah TEXT NOT NULL, caption TEXT NOT NULL, gambar TEXT NOT NULL,
  catatan_internal TEXT NOT NULL DEFAULT '', model TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL CHECK(status IN('ditahan','menunggu','disetujui','ditolak','direvisi','tayang')),
  url_post TEXT, dibuat TEXT NOT NULL, UNIQUE(produk_id, versi));
CREATE TABLE IF NOT EXISTS keputusan(
  kunci TEXT PRIMARY KEY, putusan TEXT NOT NULL, oleh_id TEXT NOT NULL, oleh_nama TEXT NOT NULL,
  alasan TEXT NOT NULL DEFAULT '', waktu TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pekerjaan(
  id INTEGER PRIMARY KEY, kunci TEXT NOT NULL UNIQUE, jenis TEXT NOT NULL, data TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'antri' CHECK(status IN('antri','jalan','selesai','perlu_dicek')),
  coba INTEGER NOT NULL DEFAULT 0, mulai_setelah REAL NOT NULL DEFAULT 0, galat TEXT NOT NULL DEFAULT '', diubah REAL NOT NULL);
CREATE TABLE IF NOT EXISTS komisi(
  id INTEGER PRIMARY KEY, pesanan TEXT NOT NULL, marketplace TEXT NOT NULL,
  konten_id INTEGER REFERENCES konten(id), produk_id INTEGER REFERENCES produk(id),
  tanggal TEXT NOT NULL, nilai INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'belum diketahui',
  UNIQUE(marketplace, pesanan));
CREATE TABLE IF NOT EXISTS usulan(
  id INTEGER PRIMARY KEY, nama TEXT NOT NULL, kata_kunci TEXT NOT NULL, alasan TEXT NOT NULL, ide_video TEXT NOT NULL, dibuat TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kejadian_hp(id INTEGER PRIMARY KEY, isi TEXT NOT NULL, waktu TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS setelan(kunci TEXT PRIMARY KEY, nilai TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ide(produk_id INTEGER NOT NULL REFERENCES produk(id), versi INTEGER NOT NULL, pola TEXT NOT NULL, link TEXT NOT NULL, oleh_id TEXT NOT NULL, oleh_nama TEXT NOT NULL, waktu TEXT NOT NULL, PRIMARY KEY(produk_id, versi));
CREATE TABLE IF NOT EXISTS klip(
  id INTEGER PRIMARY KEY, konten_id INTEGER REFERENCES konten(id), arahan TEXT NOT NULL DEFAULT '', judul TEXT NOT NULL DEFAULT '',
  adegan TEXT NOT NULL DEFAULT '', prompt TEXT NOT NULL DEFAULT '', maju TEXT NOT NULL DEFAULT '', galat TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL CHECK(status IN('menulis','antri','jalan','selesai','gagal','batal')), lama REAL, oleh_nama TEXT NOT NULL, waktu REAL NOT NULL);
CREATE TABLE IF NOT EXISTS harian(
  id INTEGER PRIMARY KEY, jenis TEXT NOT NULL, topik TEXT NOT NULL DEFAULT '', judul TEXT NOT NULL DEFAULT '',
  bagian INTEGER, versi INTEGER NOT NULL DEFAULT 1, produk_id INTEGER REFERENCES produk(id), adegan TEXT NOT NULL DEFAULT '[]', caption TEXT NOT NULL DEFAULT '', ringkasan TEXT NOT NULL DEFAULT '',
  fakta TEXT NOT NULL DEFAULT '[]', dari INTEGER, catatan_revisi TEXT NOT NULL DEFAULT '', keterangan TEXT NOT NULL DEFAULT '', catatan_internal TEXT NOT NULL DEFAULT '', model TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL CHECK(status IN('menulis','video','ditahan','menunggu','disetujui','ditolak','direvisi','tayang')), lama REAL, url_post TEXT, dibuat TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ide_konten(id INTEGER PRIMARY KEY, jenis TEXT NOT NULL, judul TEXT NOT NULL, isi TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'baru', dibuat TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS perubahan(id INTEGER PRIMARY KEY, kunci TEXT NOT NULL, lama TEXT, baru TEXT, oleh_id TEXT NOT NULL, oleh_nama TEXT NOT NULL, waktu TEXT NOT NULL, batal INTEGER NOT NULL DEFAULT 0);
"""

NAMA_PASAR = {"shopee": "Shopee", "tiktok": "TikTok Shop", "tokopedia": "Tokopedia"}
DOMAIN = {"shopee": ("shopee.co.id", "shp.ee"), "tiktok": ("tiktok.com",),
          "tokopedia": ("tokopedia.com", "tokopedia.link")}


class Salah(Exception):
    """Permintaan tidak bisa dijalankan; pesannya aman ditampilkan ke pengguna."""


def rumah() -> Path:
    p = Path(os.environ.get("KANTOR_DATA") or Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes-affiliate") / "kantor")
    p.mkdir(parents=True, exist_ok=True, mode=0o700)
    return p


@contextmanager
def buka():
    db = sqlite3.connect(rumah() / "kantor.db", timeout=20, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        yield db
    finally:
        db.close()


@contextmanager
def ubah():
    """Transaksi tulis: semua tersimpan, atau tidak sama sekali."""
    with buka() as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            yield db
        except BaseException:
            db.execute("ROLLBACK")
            raise
        db.execute("COMMIT")


def siapkan():
    with buka() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SKEMA)
        for tabel, nama, jenis in (("klip", "mesin", "TEXT NOT NULL DEFAULT ''"), ("klip", "ulang", "INTEGER NOT NULL DEFAULT 0"), ("klip", "cek", "TEXT NOT NULL DEFAULT ''"),
                                   ("produk", "link_aff", "TEXT NOT NULL DEFAULT ''")):
            if nama not in {r[1] for r in db.execute(f"PRAGMA table_info({tabel})")}:
                try:
                    db.execute(f"ALTER TABLE {tabel} ADD COLUMN {nama} {jenis}")
                except sqlite3.OperationalError as e:  # layanan lain menambahkannya lebih dulu
                    if "duplicate column" not in str(e):
                        raise
    _lepas_daftar_jenis()


def _lepas_daftar_jenis():
    """Basis data lama hanya menerima lima jenis konten harian. Tabelnya disalin sekali, isinya tetap."""
    with ubah() as db:
        lama = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='harian'").fetchone()[0]
        if "CHECK(jenis IN(" not in lama:
            return
        baru = re.sub(r"\s*CHECK\(jenis IN\([^)]*\)\)", "", lama, count=1)
        db.execute(re.sub(r"^CREATE TABLE\s+\"?harian\"?", "CREATE TABLE harian_baru", baru, count=1))
        db.execute("INSERT INTO harian_baru SELECT * FROM harian")
        if db.execute("SELECT COUNT(*) FROM harian").fetchone()[0] != db.execute("SELECT COUNT(*) FROM harian_baru").fetchone()[0]:
            raise RuntimeError("salinan konten harian tidak lengkap")
        db.execute("DROP TABLE harian")
        db.execute("ALTER TABLE harian_baru RENAME TO harian")


def kini() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def rp(n) -> str:
    return "belum ada data" if n is None else "Rp" + f"{int(n):,}".replace(",", ".")


# ---------- Produk ----------

def periksa_url(url: str) -> tuple[str, str]:
    """-> (marketplace, kunci unik). Hanya menerima alamat resmi marketplace."""
    b = urlsplit((url or "").strip())
    host = (b.hostname or "").lower()
    if b.scheme != "https":
        raise Salah("Link produk harus diawali https://")
    for pasar, daftar in DOMAIN.items():
        if any(host == d or host.endswith("." + d) for d in daftar):
            return pasar, host.removeprefix("www.").removeprefix("m.") + b.path.rstrip("/")
    raise Salah("Link harus dari Shopee, TikTok, atau Tokopedia.")


def _angka(d, nama, bawah, atas, jenis):
    v = d.get(nama)
    if v is None or v == "":
        return None
    try:
        v = jenis(v)
    except (TypeError, ValueError):
        raise Salah(f"{nama} harus angka.") from None
    if not bawah <= v <= atas:
        raise Salah(f"{nama} harus antara {bawah} dan {atas}.")
    return v


def catat_produk(d: dict) -> int:
    """Menambah produk, atau melengkapi yang sudah ada bila link-nya sama dan belum diputuskan."""
    pasar, kunci = periksa_url(d.get("url", ""))
    if not (d.get("nama") or "").strip():
        raise Salah("Nama produk wajib diisi.")
    isi = {"nama": d["nama"].strip()[:200], "harga": _angka(d, "harga", 1, 10**9, int),
           "komisi_persen": _angka(d, "komisi_persen", 0, 100, float), "terjual": _angka(d, "terjual", 0, 10**9, int),
           "rating": _angka(d, "rating", 0, 5, float), "mudah_video": _angka(d, "mudah_video", 1, 5, int),
           "fakta": (d.get("fakta") or "").strip()[:4000], "sumber": (d.get("sumber") or "").strip()[:500],
           "catatan_internal": (d.get("catatan_internal") or "").strip()[:2000]}
    with ubah() as db:
        lama = db.execute("SELECT * FROM produk WHERE url_kunci=?", (kunci,)).fetchone()
        if lama is None:
            isi |= {"marketplace": pasar, "url": d["url"].strip(), "url_kunci": kunci, "dibuat": kini()}
            return db.execute(f"INSERT INTO produk({','.join(isi)}) VALUES({','.join('?' * len(isi))})",
                              tuple(isi.values())).lastrowid
        if lama["status"] != "baru":
            raise Salah(f"Produk ini sudah tercatat sebagai P{lama['id']} dengan status {lama['status']}.")
        isi = {k: v for k, v in isi.items() if v not in (None, "")}
        db.execute(f"UPDATE produk SET {','.join(k + '=?' for k in isi)} WHERE id=?", (*isi.values(), lama["id"]))
        return lama["id"]


BOBOT = {"komisi": 35, "terjual": 25, "rating": 20, "video": 20}


def skor(p) -> dict:
    """Skor 0-100 dari data yang ada. Data kosong tidak ditebak: bobotnya dikeluarkan dan disebutkan."""
    per_jual = None if p["harga"] is None or p["komisi_persen"] is None else int(p["harga"] * p["komisi_persen"] / 100)
    bagian = {
        "komisi": None if per_jual is None else min(per_jual / 25000, 1),
        "terjual": None if p["terjual"] is None else min(p["terjual"] / 5000, 1),
        "rating": None if p["rating"] is None else max(0, min((p["rating"] - 4) / 0.9, 1)),
        "video": None if p["mudah_video"] is None else (p["mudah_video"] - 1) / 4}
    ada = {k: v for k, v in bagian.items() if v is not None}
    total = sum(BOBOT[k] for k in ada)
    nilai = round(100 * sum(BOBOT[k] * v for k, v in ada.items()) / total) if total else None
    alasan = []
    if per_jual is not None:
        alasan.append(f"komisi sekitar {rp(per_jual)} per penjualan")
    if p["terjual"] is not None:
        alasan.append(f"terjual {p['terjual']:,}".replace(",", "."))
    if p["rating"] is not None:
        alasan.append(f"rating {p['rating']:g}")
    if p["mudah_video"] is not None:
        alasan.append(f"kemudahan video {p['mudah_video']}/5")
    return {"nilai": nilai, "kelengkapan": total, "alasan": alasan, "kosong": [k for k in BOBOT if k not in ada],
            "per_jual": per_jual}


def ambil(db, tabel: str, id_: int):
    if tabel not in ("produk", "konten", "klip"):
        raise ValueError(tabel)
    r = db.execute(f"SELECT * FROM {tabel} WHERE id=?", (id_,)).fetchone()
    if r is None:
        raise Salah(f"{ {'produk': 'P', 'konten': 'K', 'klip': 'V'}[tabel]}{id_} tidak ditemukan.")
    return r


def ajukan_produk(id_: int):
    with ubah() as db:
        p = ambil(db, "produk", id_)
        if p["status"] != "baru":
            raise Salah(f"P{id_} sudah berstatus {p['status']}.")
        db.execute("UPDATE produk SET status='menunggu' WHERE id=?", (id_,))
        antre(db, f"kartu:P{id_}", "kartu_produk", {"produk": id_})


def foto_produk(id_: int, n: int = 1) -> Path:
    p = rumah() / "produk"
    p.mkdir(exist_ok=True, mode=0o700)
    return p / (f"P{int(id_)}.jpg" if n == 1 else f"P{int(id_)}-{int(n)}.jpg")


def setujui_otomatis(id_: int, link: str):
    """Produk pilihan Agen Riset langsung bisa dipakai (izin Pemilik, 27 Desember 2026). Videonya tetap menunggu /setuju sebelum tayang."""
    with ubah() as db:
        if db.execute("UPDATE produk SET status='disetujui',link_aff=? WHERE id=? AND status='baru'", (link, id_)).rowcount:
            db.execute("INSERT OR REPLACE INTO keputusan VALUES(?,?,?,?,?,?)", (f"P{id_}", "setuju", "otomatis", "Agen Riset", "dipilih otomatis", kini()))


# ---------- Antrean ----------

def antre(db, kunci: str, jenis: str, data: dict):
    """Kunci yang sama hanya masuk sekali, jadi satu persetujuan tidak bisa diproses dua kali."""
    db.execute("INSERT OR IGNORE INTO pekerjaan(kunci,jenis,data,diubah) VALUES(?,?,?,?)",
               (kunci, jenis, json.dumps(data), time.time()))


def ambil_pekerjaan():
    with ubah() as db:
        r = db.execute("SELECT * FROM pekerjaan WHERE status='antri' AND mulai_setelah<=? ORDER BY id LIMIT 1",
                       (time.time(),)).fetchone()
        if r:
            db.execute("UPDATE pekerjaan SET status='jalan',coba=coba+1,diubah=? WHERE id=?", (time.time(), r["id"]))
        return r


def tutup_pekerjaan(id_: int, status: str, galat: str = "", tunda: float = 0):
    with ubah() as db:
        db.execute("UPDATE pekerjaan SET status=?,galat=?,mulai_setelah=?,diubah=? WHERE id=?",
                   (status, galat[:500], time.time() + tunda, time.time(), id_))


def pulihkan_macet(batas: float = 1200):
    """Pekerjaan yang terputus. Pembuatan konten aman diulang; pengiriman pesan tidak, jadi hanya ditandai."""
    with ubah() as db:
        lama = time.time() - batas
        db.execute("UPDATE pekerjaan SET status='antri' WHERE status='jalan' AND jenis IN('konten','usul','pilih_produk','mingguan','klip','cek_klip','harian_tulis','harian_video','ide_konten') AND coba<3 AND diubah<?", (lama,))
        db.execute("UPDATE pekerjaan SET status='perlu_dicek',galat='terputus saat berjalan' WHERE status='jalan' AND diubah<?", (lama,))


# ---------- Keputusan manusia ----------

def baca_kode(teks: str) -> tuple[str, int, str]:
    m = re.match(r"\s*([PpKkCc])\s*(\d{1,9})\b\s*(.*)", teks or "", re.S)
    if not m:
        raise Salah("Tulis kodenya, contoh: P3 untuk produk, K5 untuk konten, atau C2 untuk konten harian.")
    return m[1].upper(), int(m[2]), m[3].strip()


def putuskan(kode: str, id_: int, putusan: str, oleh_id: str, oleh_nama: str, alasan: str = "") -> str:
    """putusan: setuju | tolak | revisi. Hanya dipanggil dari perintah manusia, tidak pernah dari alat AI."""
    tabel = {"P": "produk", "K": "konten"}[kode]
    if not oleh_id:
        raise Salah("Pengirim tidak dikenali.")
    if putusan == "revisi" and (kode != "K" or not alasan):
        raise Salah("Revisi hanya untuk konten dan perlu catatan, contoh: /revisi K5 hook lebih singkat")
    with ubah() as db:
        r = ambil(db, tabel, id_)
        # Produk pilihan otomatis bisa dibatalkan manusia kapan saja.
        boleh = ("menunggu", "ditahan") if putusan in ("tolak", "revisi") and kode == "K" else ("menunggu", "disetujui") if kode == "P" and putusan == "tolak" else ("menunggu",)
        if r["status"] not in boleh:
            raise Salah(f"{kode}{id_} tidak sedang menunggu keputusan (status: {r['status']}).")
        baru = {"setuju": "disetujui", "tolak": "ditolak", "revisi": "direvisi"}[putusan]
        db.execute("INSERT OR REPLACE INTO keputusan VALUES(?,?,?,?,?,?)", (f"{kode}{id_}", putusan, str(oleh_id), oleh_nama, alasan, kini()))
        db.execute(f"UPDATE {tabel} SET status=? WHERE id=?", (baru, id_))
        if kode == "P" and putusan == "setuju":
            antre(db, f"konten:P{id_}:1", "konten", {"produk": id_, "versi": 1, "catatan": ""})
            return f"P{id_} disetujui oleh {oleh_nama}. Agen Konten mulai menulis."
        if putusan == "revisi":
            v = db.execute("SELECT MAX(versi) FROM konten WHERE produk_id=?", (r["produk_id"],)).fetchone()[0] + 1
            # Versi perbaikan tetap berpegang pada ide yang sama.
            db.execute("INSERT OR IGNORE INTO ide SELECT produk_id,?,pola,link,oleh_id,oleh_nama,waktu FROM ide WHERE produk_id=? AND versi=?", (v, r["produk_id"], r["versi"]))
            antre(db, f"konten:P{r['produk_id']}:{v}", "konten", {"produk": r["produk_id"], "versi": v, "catatan": alasan, "dari": id_})
            return f"K{id_} dikembalikan. Agen Konten menulis versi {v}."
        if kode == "K" and putusan == "setuju":
            antre(db, f"paket:K{id_}", "paket", {"konten": id_})
            return f"K{id_} disetujui oleh {oleh_nama}. Silakan posting, lalu kirim: /tayang K{id_} <link posting>"
        return f"{kode}{id_} ditolak oleh {oleh_nama}."


def tandai_tayang(id_: int, url: str) -> str:
    b = urlsplit(url.strip())
    if b.scheme != "https" or not b.hostname or re.search(r"\s", url.strip()):
        raise Salah(f"Sertakan link postingnya, contoh: /tayang K{id_} https://...")
    with ubah() as db:
        k = ambil(db, "konten", id_)
        if k["status"] != "disetujui":
            raise Salah(f"K{id_} belum bisa ditandai tayang (status: {k['status']}).")
        db.execute("UPDATE konten SET status='tayang',url_post=? WHERE id=?", (url.strip(), id_))
    return f"K{id_} dicatat tayang."


# ---------- Konten dan pemeriksa ----------

def simpan_konten(produk_id: int, versi: int, isi: dict, masalah: list[str], model: str) -> int:
    with ubah() as db:
        lama = db.execute("SELECT id FROM konten WHERE produk_id=? AND versi=?", (produk_id, versi)).fetchone()
        if lama:
            return lama["id"]
        id_ = db.execute(
            "INSERT INTO konten(produk_id,versi,hook,naskah,caption,gambar,catatan_internal,model,status,dibuat) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (produk_id, versi, isi["hook"], isi["naskah"], isi["caption"], json.dumps(isi["gambar"], ensure_ascii=False),
             "\n".join(masalah), model, "ditahan" if masalah else "menunggu", kini())).lastrowid
        antre(db, f"kartu:K{id_}", "kartu_konten", {"konten": id_})
        return id_


KLAIM = [
    (r"\b(terbaik|nomor (satu|1)|no\.? ?1|paling (bagus|murah|ampuh|laris))\b", "klaim paling unggul"),
    (r"\b(dijamin|pasti (berhasil|puas|sembuh|awet)|garansi (seumur|100))|100 ?%", "jaminan mutlak"),
    (r"\b(menyembuhkan|mengobati|menurunkan berat|memutihkan|anti ?kanker)\b", "klaim kesehatan"),
    (r"\b(aku|saya|gue|gw|kami) (sudah|udah|telah)?\s*(pakai|pake|coba|beli|nyobain)\b|\b(setelah|habis) (aku|saya|gue)\b", "pengakuan sudah memakai produk"),
    (r"\b(kata|testimoni|review) (pembeli|pelanggan|customer)\b", "testimoni tanpa bukti"),
    (r"\b(stok (terbatas|tinggal)|tinggal \d+|hari ini (saja|doang)|segera habis)\b", "kelangkaan tanpa data"),
]
INTERNAL = re.compile(r"\[(?!link)[^\]\n]*\]|\b(todo|tbd|belum (di)?verifikasi|perlu dicek|catatan internal)\b", re.I)
AFFILIATE = re.compile(r"\b(link|tautan|konten)\b[^.\n]{0,40}\b(affiliate|afiliasi)\b|#(affiliate|afiliasi)\b", re.I)


def _bilangan(teks: str) -> set[str]:
    """Angka yang berarti (dua digit ke atas atau desimal), dinormalkan: 'Rp45.000' dan '45 ribu' sama."""
    hasil = set()
    for m in re.finditer(r"(\d+(?:[.,]\d+)*)\s*(ribu|rb|k|juta|jt)?\b", teks.lower()):
        a, satuan = m[1], m[2]
        a = re.sub(r"[.,](?=\d{3}(?:\D|$))", "", a).replace(",", ".")
        try:
            n = float(a)
        except ValueError:
            continue
        n *= {"ribu": 1e3, "rb": 1e3, "k": 1e3, "juta": 1e6, "jt": 1e6}.get(satuan or "", 1)
        if n >= 10 or n != int(n):
            hasil.add(f"{n:g}")
    return hasil


def cek_aturan(p, isi: dict, pernah: list[str]) -> list[str]:
    """Pemeriksa berbasis aturan. Mengembalikan daftar masalah; kosong berarti lolos."""
    publik = "\n".join((isi["hook"], isi["naskah"], isi["caption"]))
    masalah = []
    if not AFFILIATE.search(isi["caption"]):
        masalah.append("Caption belum menyebut bahwa link-nya affiliate.")
    fakta = f"{p['nama']}\n{p['fakta']}".lower()
    for pola, nama in KLAIM:
        m = re.search(pola, publik, re.I)
        if m:
            masalah.append(f"Ada {nama}: \"{m[0].strip()}\".")
    if m := INTERNAL.search(publik):
        masalah.append(f"Catatan internal ikut di teks publik: \"{m[0]}\".")
    tahu = _bilangan(fakta) | {f"{float(v):g}" for v in (p["harga"], p["terjual"], p["rating"]) if v is not None}
    tanpa_waktu = re.sub(r"\b\d+\s*(?:-|–|sampai)?\s*\d*\s*(?:detik|dtk|s)\b|\b\d{1,2}:\d{2}\b", " ", publik, flags=re.I)
    if asing := sorted(_bilangan(tanpa_waktu) - tahu):
        masalah.append("Angka tanpa sumber di data produk: " + ", ".join(asing) + ".")
    if any(difflib.SequenceMatcher(None, isi["caption"].lower(), c.lower()).ratio() > 0.85 for c in pernah):
        masalah.append("Caption terlalu mirip dengan konten sebelumnya.")
    return masalah


def konten_produk(produk_id: int) -> list[dict]:
    with buka() as db:
        return [dict(r) for r in db.execute("SELECT hook,caption FROM konten WHERE produk_id=? ORDER BY id DESC LIMIT 10", (produk_id,))]


def caption_produk_lain(produk_id: int) -> list[str]:
    with buka() as db:
        return [r[0] for r in db.execute(
            "SELECT caption FROM konten WHERE produk_id<>? AND status IN('menunggu','disetujui','tayang') ORDER BY id DESC LIMIT 50", (produk_id,))]


# ---------- Komisi dan laporan ----------

def catat_komisi(kode_id: int, nilai: int, pesanan: str, status: str = "belum diketahui", tanggal: str = "") -> bool:
    """True bila baru; False bila nomor pesanan yang sama sudah ada (nilainya diperbarui)."""
    if not pesanan:
        raise Salah("Nomor pesanan wajib supaya komisi tidak tercatat dua kali.")
    with ubah() as db:
        k = ambil(db, "konten", kode_id)
        pasar = ambil(db, "produk", k["produk_id"])["marketplace"]
        return _simpan_komisi(db, pasar, pesanan, nilai, tanggal or kini()[:10], status, kode_id, k["produk_id"])


def _simpan_komisi(db, pasar, pesanan, nilai, tanggal, status, konten_id, produk_id) -> bool:
    if not 0 <= nilai <= 10**9:
        raise Salah("Nilai komisi tidak masuk akal.")
    ada = db.execute("SELECT id FROM komisi WHERE marketplace=? AND pesanan=?", (pasar, pesanan)).fetchone()
    if ada:
        db.execute("UPDATE komisi SET nilai=?,status=?,konten_id=COALESCE(?,konten_id),produk_id=COALESCE(?,produk_id) WHERE id=?",
                   (nilai, status, konten_id, produk_id, ada["id"]))
        return False
    db.execute("INSERT INTO komisi(pesanan,marketplace,konten_id,produk_id,tanggal,nilai,status) VALUES(?,?,?,?,?,?,?)",
               (pesanan, pasar, konten_id, produk_id, tanggal, nilai, status))
    return True


KOLOM = {"pesanan": ("order id", "order_id", "id pesanan", "no. pesanan", "nomor pesanan", "pesanan"),
         "nilai": ("commission", "komisi", "total komisi", "estimasi komisi", "komisi bersih"),
         "tanggal": ("tanggal", "date", "order time", "waktu pesanan"),
         "status": ("status", "order status", "status pesanan"), "konten": ("konten", "sub id", "sub_id", "sub_id1")}


def baca_rupiah(t: str) -> int:
    """'Rp12.500', '12.500,00', '12500.50' -> rupiah bulat. Bentuk yang meragukan ditolak."""
    s = re.sub(r"(?i)rp|idr|\s", "", t or "")
    if re.fullmatch(r"\d+", s):
        return int(s)
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d{1,2})?", s):
        return round(float(s.replace(".", "").replace(",", ".")))
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d{1,2})?", s):
        return round(float(s.replace(",", "")))
    if re.fullmatch(r"\d+[.,]\d{1,2}", s):
        return round(float(s.replace(",", ".")))
    raise Salah(f"Nilai komisi \"{t}\" tidak bisa dibaca.")


def impor_komisi(pasar: str, teks: str) -> dict:
    """Impor CSV. Satu baris salah membatalkan semuanya, supaya laporan tidak setengah masuk."""
    if pasar not in NAMA_PASAR:
        raise Salah("Pilih marketplace dulu.")
    teks = teks.lstrip("\ufeff")
    kepala = teks.split("\n", 1)[0]
    baca = csv.DictReader(io.StringIO(teks), delimiter=max(",;\t", key=kepala.count))
    nama = {(h or "").strip().lower(): h for h in (baca.fieldnames or [])}
    peta = {k: next((nama[c] for c in calon if c in nama), None) for k, calon in KOLOM.items()}
    if not peta["pesanan"] or not peta["nilai"]:
        raise Salah("Kolom nomor pesanan atau komisi tidak dikenali. Kolom di file: " + ", ".join(nama))
    baru = lama = tanpa = 0
    with ubah() as db:
        for no, b in enumerate(baca, 2):
            def isi(k):
                return (b.get(peta[k]) or "").strip() if peta[k] else ""
            if not any((v or "").strip() for v in b.values() if isinstance(v, str)):
                continue
            if not isi("pesanan"):
                raise Salah(f"Baris {no}: nomor pesanan kosong. Tidak ada yang disimpan.")
            try:
                nilai = baca_rupiah(isi("nilai"))
            except Salah as e:
                raise Salah(f"Baris {no}: {e} Tidak ada yang disimpan.") from None
            m = re.fullmatch(r"[Kk](\d{1,9})", isi("konten"))
            k = db.execute("SELECT id,produk_id FROM konten WHERE id=?", (int(m[1]),)).fetchone() if m else None
            tanpa += k is None
            if _simpan_komisi(db, pasar, isi("pesanan"), nilai, isi("tanggal") or kini()[:10], isi("status") or "belum diketahui",
                              k and k["id"], k and k["produk_id"]):
                baru += 1
            else:
                lama += 1
    return {"baru": baru, "diperbarui": lama, "tanpa_konten": tanpa}


def papan() -> dict:
    with buka() as db:
        q = lambda s: [dict(r) for r in db.execute(s)]
        return {"produk": [r | {"skor": skor(r)} for r in q("SELECT * FROM produk ORDER BY id DESC LIMIT 100")],
                "konten": q("SELECT k.*,p.nama,p.marketplace,p.url FROM konten k JOIN produk p ON p.id=k.produk_id ORDER BY k.id DESC LIMIT 100"),
                "pekerjaan": q("SELECT * FROM pekerjaan WHERE status<>'selesai' ORDER BY id DESC LIMIT 50"),
                "keputusan": q("SELECT * FROM keputusan ORDER BY waktu DESC LIMIT 30")}


def kinerja() -> dict:
    with buka() as db:
        q = lambda s: [dict(r) for r in db.execute(s)]
        return {"total": q("SELECT marketplace,status,COUNT(*) pesanan,SUM(nilai) komisi FROM komisi GROUP BY 1,2"),
                "per_konten": q("SELECT 'K'||k.id kode,p.nama,p.marketplace,k.hook,k.url_post,COUNT(m.id) pesanan,COALESCE(SUM(m.nilai),0) komisi "
                                "FROM konten k JOIN produk p ON p.id=k.produk_id LEFT JOIN komisi m ON m.konten_id=k.id WHERE k.status='tayang' GROUP BY k.id ORDER BY komisi DESC LIMIT 50"),
                "tanpa_konten": q("SELECT COUNT(*) pesanan,COALESCE(SUM(nilai),0) komisi FROM komisi WHERE konten_id IS NULL")[0]}


# ---------- Jadwal harian ----------

# nama: (jam, judul, keterangan). Bila Mac mati pada jamnya, masih dikejar sampai TENGGANG jam kemudian.
JADWAL = {"harian": (6, "Konten harian", "Satu video, jenisnya berganti tiap hari: drama, FYI, tebakan, produk, dan lainnya, ke topik Persetujuan"),
          "lapor": (7, "Laporan pagi", "Ringkasan papan ke topik Laporan"),
          "mingguan": (7, "Riset dan rencana mingguan", "Tiap Senin: riset pasar dan rencana 7 hari, ringkasannya ke topik Laporan"),
          "riset": (8, "Ide produk", "Agen Riset mengirim 5 ide produk ke topik Riset Produk"),
          "konten": (9, "Konten baru", "Agen Konten menulis sudut baru untuk maksimal 2 produk yang disetujui"),
          "ingat1": (12, "Pengingat siang", "Hanya bila ada yang menunggu keputusan atau siap diposting"),
          "ingat2": (17, "Pengingat sore", "Hanya bila ada yang menunggu keputusan atau siap diposting"),
          "rekap": (20, "Rekap malam", "Hasil kerja hari ini ke topik Laporan")}
TENGGANG, PER_HARI, JEDA_HARI, BATAS_TUNGGU = 3, 2, 3, 6
HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")


class Tugas(NamedTuple):
    jam: int
    judul: str
    ket: str
    nyala: bool
    hari: int | None  # None berarti setiap hari


def setelan() -> dict[str, str]:
    """Hanya yang pernah diubah. Yang tidak ada berarti memakai bawaan."""
    with buka() as db:
        return dict(db.execute("SELECT kunci,nilai FROM setelan").fetchall())


def tulis_setelan(db, kunci: str, nilai: str | None, oleh_id: str, oleh_nama: str, batal: int = 0) -> str | None:
    """Menyimpan dan mencatat pengubahnya. None menghapus, jadi kembali ke bawaan. Mengembalikan nilai lama."""
    r = db.execute("SELECT nilai FROM setelan WHERE kunci=?", (kunci,)).fetchone()
    lama = r[0] if r else None
    if lama != nilai:
        if nilai is None:
            db.execute("DELETE FROM setelan WHERE kunci=?", (kunci,))
        else:
            db.execute("INSERT OR REPLACE INTO setelan VALUES(?,?)", (kunci, nilai))
        db.execute("INSERT INTO perubahan(kunci,lama,baru,oleh_id,oleh_nama,waktu,batal) VALUES(?,?,?,?,?,?,?)", (kunci, lama, nilai, oleh_id, oleh_nama, kini(), batal))
    return lama


def jadwal_kini() -> dict[str, Tugas]:
    """JADWAL dengan perubahan dari /atur, urut jam."""
    s = setelan()
    keluar = {}
    for nama, (jam, judul, ket) in JADWAL.items():
        hari = int(s.get("hari", 0)) if nama == "mingguan" else None
        ket = ket.replace("Tiap Senin", f"Tiap {HARI[hari]}") if hari is not None else ket.replace("maksimal 2", f"maksimal {s.get('jumlah', PER_HARI)}")
        keluar[nama] = Tugas(int(s.get(f"jam:{nama}", jam)), judul, ket, s.get(f"tugas:{nama}") != "mati", hari)
    return dict(sorted(keluar.items(), key=lambda x: x[1].jam))


def jadwal_nyala() -> bool:
    return setelan().get("jadwal", "nyala") == "nyala"


def atur_jadwal(nyala: bool, oleh_id: str = "", oleh_nama: str = ""):
    with ubah() as db:
        tulis_setelan(db, "jadwal", "nyala" if nyala else "mati", oleh_id, oleh_nama)


def jadwalkan(t: datetime):
    """Memasukkan tugas yang sudah waktunya. Satu nama hanya sekali per tanggal."""
    if not jadwal_nyala():
        return
    kini_ = jadwal_kini()
    with ubah() as db:
        for nama, j in kini_.items():
            if j.nyala and j.hari in (None, t.weekday()) and j.jam <= t.hour < j.jam + TENGGANG:
                antre(db, f"jadwal:{nama}:{t:%F}", {"riset": "usul", "mingguan": "mingguan"}.get(nama, "jadwal"), {"nama": nama})


def jadwal_hari_ini(t: datetime) -> list[tuple[int, str, str, str]]:
    with buka() as db:
        ada = {r[0].split(":")[1]: r[1] for r in db.execute("SELECT kunci,status FROM pekerjaan WHERE kunci LIKE ?", (f"jadwal:%:{t:%F}",))}
    semua, keluar = jadwal_nyala(), []
    for nama, j in jadwal_kini().items():
        s = {"selesai": "selesai", "jalan": "sedang berjalan", "antri": "antre", "perlu_dicek": "gagal"}.get(ada.get(nama, ""))
        keluar.append((j.jam, j.judul, j.ket, s or ("dimatikan" if not (semua and j.nyala) else f"tiap {HARI[j.hari]}" if j.hari not in (None, t.weekday()) else
                                                    "belum waktunya" if t.hour < j.jam else "segera" if t.hour < j.jam + TENGGANG else "terlewat")))
    return keluar


def pilih_konten_baru(db) -> tuple[list[int], str]:
    """Produk disetujui yang layak dapat konten baru. -> (daftar id, alasan bila kosong)"""
    r = db.execute("SELECT nilai FROM setelan WHERE kunci='jumlah'").fetchone()
    maks = int(r[0]) if r else PER_HARI
    n = db.execute("SELECT COUNT(*) FROM konten WHERE status IN('menunggu','ditahan','disetujui')").fetchone()[0]
    if n >= BATAS_TUNGGU:
        return [], f"{n} konten belum diputuskan atau belum diposting, jadi tidak ditambah dulu"
    calon = []
    for p in db.execute("SELECT * FROM produk WHERE status='disetujui'").fetchall():
        k = db.execute("SELECT status,dibuat FROM konten WHERE produk_id=? ORDER BY versi DESC", (p["id"],)).fetchall()
        sibuk = db.execute("SELECT 1 FROM pekerjaan WHERE jenis='konten' AND status<>'selesai' AND kunci LIKE ?", (f"konten:P{p['id']}:%",)).fetchone()
        # Konten terakhir ditolak berarti manusia tidak mau; jangan menulis lagi tanpa diminta.
        if sibuk or not k or k[0]["status"] == "ditolak" or any(x["status"] in ("menunggu", "ditahan", "disetujui") for x in k):
            continue
        umur = (datetime.now().astimezone() - datetime.fromisoformat(k[0]["dibuat"])).total_seconds() / 86400
        if umur >= JEDA_HARI:
            jual = db.execute("SELECT COALESCE(SUM(nilai),0) FROM komisi WHERE produk_id=?", (p["id"],)).fetchone()[0]
            calon.append((-jual, -(skor(p)["nilai"] or 0), -umur, p["id"]))
    return [c[-1] for c in sorted(calon)[:maks]], "tidak ada produk disetujui yang siap diberi konten baru"


def antre_konten_baru() -> tuple[list[int], str]:
    with ubah() as db:
        pilih, alasan = pilih_konten_baru(db)
        for id_ in pilih:
            v = db.execute("SELECT MAX(versi) FROM konten WHERE produk_id=?", (id_,)).fetchone()[0] + 1
            antre(db, f"konten:P{id_}:{v}", "konten", {"produk": id_, "versi": v, "catatan": "", "sudut_baru": True})
    return pilih, alasan


def catat_ide(raw: str, oleh_id: str, oleh_nama: str) -> str:
    """/ide P1 link penjelasan. Link hanya disimpan sebagai rujukan untuk manusia; isinya tidak diambil."""
    contoh = "Contoh: /ide P1 https://tiktok.com/... dibuka dengan barang jatuh, lalu rak dipasang"
    if not oleh_id:
        raise Salah("Pengirim tidak dikenali.")
    if not (raw or "").strip():
        raise Salah("Kirim kode produk, link, dan penjelasan singkat videonya.\n" + contoh)
    kode, id_, sisa = baca_kode(raw)
    if kode != "P":
        raise Salah("Ide dipasangkan ke produk, jadi pakai kode P. " + contoh)
    link = re.search(r"https?://\S+", sisa)
    pola = " ".join(re.sub(r"https?://\S+", " ", sisa).split())
    if len(pola) < 15:
        raise Salah("Tambahkan penjelasan singkat, karena bot tidak menonton videonya: bagaimana dibuka, apa urutan adegannya.\n" + contoh)
    if len(pola) > 600:
        raise Salah("Penjelasannya terlalu panjang. Ringkas menjadi paling banyak 600 karakter.")
    with ubah() as db:
        p = ambil(db, "produk", id_)
        if p["status"] != "disetujui":
            raise Salah(f"P{id_} belum disetujui (status: {p['status']}), jadi belum bisa dibuatkan konten.")
        if db.execute("SELECT 1 FROM pekerjaan WHERE jenis='konten' AND status<>'selesai' AND kunci LIKE ?", (f"konten:P{id_}:%",)).fetchone():
            raise Salah(f"Konten lain untuk P{id_} masih ditulis atau gagal. Tunggu selesai, atau kirim /ulang bila gagal, lalu kirim idenya lagi.")
        v = (db.execute("SELECT MAX(versi) FROM konten WHERE produk_id=?", (id_,)).fetchone()[0] or 0) + 1
        db.execute("INSERT OR REPLACE INTO ide VALUES(?,?,?,?,?,?,?)", (id_, v, pola, link[0][:500] if link else "", oleh_id, oleh_nama, kini()))
        antre(db, f"konten:P{id_}:{v}", "konten", {"produk": id_, "versi": v, "catatan": ""})
    return f"💡 Ide dari {oleh_nama} dicatat. Agen Konten menulis versi sendiri untuk P{id_} {p['nama'][:80]}. Hasilnya masuk ke topik Persetujuan, biasanya 2-4 menit."


def ide_untuk(produk_id: int, versi: int) -> dict | None:
    with buka() as db:
        r = db.execute("SELECT * FROM ide WHERE produk_id=? AND versi=?", (produk_id, versi)).fetchone()
    return dict(r) if r else None


def pengingat() -> str:
    """Kosong bila tidak ada yang perlu dikerjakan manusia."""
    with buka() as db:
        q = lambda s: db.execute(s).fetchall()
        p = q("SELECT id,nama FROM produk WHERE status='menunggu'")
        k = q("SELECT id,hook,status FROM konten WHERE status IN('menunggu','ditahan')")
        siap = q("SELECT id,hook FROM konten WHERE status='disetujui'")
        c, siap_c = q("SELECT id,judul,status FROM harian WHERE status IN('menunggu','ditahan')"), q("SELECT id,judul FROM harian WHERE status='disetujui'")
    baris = [f"P{r['id']} {r['nama'][:80]}: /setuju P{r['id']} atau /tolak P{r['id']} alasan" for r in p] + \
            [f"K{r['id']} {r['hook'][:80]}: " + (f"/setuju K{r['id']} atau /revisi K{r['id']} catatan" if r["status"] == "menunggu" else f"ditahan pemeriksa, /revisi K{r['id']} catatan") for r in k] + \
            [f"C{r['id']} {r['judul'][:80]}: " + (f"/setuju C{r['id']} atau /revisi C{r['id']} catatan" if r["status"] == "menunggu" else f"ditahan pemeriksa, /revisi C{r['id']} catatan") for r in c]
    kirim = [f"K{r['id']} {r['hook'][:80]}: setelah posting kirim /tayang K{r['id']} link" for r in siap] + [f"C{r['id']} {r['judul'][:80]}: setelah posting kirim /tayang C{r['id']} link" for r in siap_c]
    isi = (["Menunggu keputusan:"] + [f"- {b}" for b in baris[:10]] if baris else []) + \
          (["Siap diposting:"] + [f"- {x}" for x in kirim[:10]] if kirim else [])
    return "\n".join(["⏰ Pengingat", "", *isi]) if isi else ""


def rekap(t: datetime) -> str:
    h = f"{t:%F}%"
    with buka() as db:
        n = lambda s: db.execute(s, (h,)).fetchone()[0]
        put = [f"{r[0]} {r[1]} oleh {r[2]}" for r in db.execute("SELECT kunci,putusan,oleh_nama FROM keputusan WHERE waktu LIKE ? ORDER BY waktu", (h,))]
        baris = [f"Produk dicatat: {n('SELECT COUNT(*) FROM produk WHERE dibuat LIKE ?')}", f"Konten ditulis: {n('SELECT COUNT(*) FROM konten WHERE dibuat LIKE ?')}", f"Konten harian dibuat: {n('SELECT COUNT(*) FROM harian WHERE dibuat LIKE ?')}",
                 f"Keputusan: {', '.join(put[:15]) or 'tidak ada'}", f"Komisi bertanggal hari ini: {rp(n('SELECT COALESCE(SUM(nilai),0) FROM komisi WHERE tanggal LIKE ?'))}"]
    return f"🌙 Rekap {t:%d/%m/%Y}\n\n" + "\n".join(baris) + "\n\nPosisi papan\n" + ringkasan()


JEDA_PRODUK = 14  # hari; selama itu produk yang sama atau sejenis tidak dibuatkan video lagi (permintaan Rekan, 2 Januari 2027)
_UMUM = set("dan untuk dengan isi pcs pack paket bonus gratis free murah premium original ori wanita perempuan cewek pria anak dewasa ukuran size besar kecil warna motif".split())


def sejenis(a: str, b: str) -> bool:
    """Dua nama barang yang sama jenisnya, misalnya dua rak bumbu dari toko berbeda."""
    k = lambda s: set([w for w in re.findall(r"[a-z]{3,}", s.lower()) if w not in _UMUM][:5])
    return a.strip().lower() == b.strip().lower() or len(k(a) & k(b)) >= 2


def produk_segar(db) -> list[int]:
    """Produk disetujui yang belum dipakai video dalam JEDA_PRODUK hari, termasuk yang sejenis. Yang paling baru di depan."""
    sejak = (datetime.now() - timedelta(days=JEDA_PRODUK)).strftime("%Y-%m-%d")
    dipakai = [r[0] for r in db.execute("SELECT DISTINCT p.nama FROM harian h JOIN produk p ON p.id=h.produk_id WHERE h.status NOT IN('ditolak','direvisi') AND h.dibuat>=?", (sejak,))]
    return [r["id"] for r in db.execute("SELECT id,nama FROM produk WHERE status='disetujui' ORDER BY id DESC") if not any(sejenis(r["nama"], n) for n in dipakai)]


def cek_segar(id_: int):
    """Untuk permintaan dari agen. Manusia tetap bisa memaksa lewat /harian."""
    with buka() as db:
        ambil(db, "produk", id_)
        segar = produk_segar(db)
    if id_ not in segar:
        raise Salah(f"P{id_} atau barang sejenis sudah dipakai video dalam {JEDA_PRODUK} hari terakhir, jadi jangan dipakai dulu. "
                    + (f"Produk yang belum dipakai: {', '.join(f'P{i}' for i in segar[:8])}." if segar else "Semua produk sudah terpakai: cari yang baru dengan produk_pilih_shopee, atau buat konten tanpa produk.")
                    + f" Bila Pemilik atau Rekan memang meminta produk ini, mintalah mereka mengirim /harian drama P{id_}.")


def bahan_riset(t: datetime) -> dict:
    with buka() as db:
        q = lambda s: [dict(r) for r in db.execute(s)]
        return {"tanggal": f"{t:%F}", "fokus": setelan().get("fokus", ""),
                "produk_disetujui": [r["nama"] for r in q("SELECT nama FROM produk WHERE status='disetujui' ORDER BY id DESC LIMIT 20")],
                "produk_ditolak": q("SELECT p.nama,k.alasan FROM produk p JOIN keputusan k ON k.kunci='P'||p.id WHERE p.status='ditolak' ORDER BY p.id DESC LIMIT 20"),
                "menghasilkan_komisi": q("SELECT p.nama,SUM(m.nilai) komisi FROM komisi m JOIN produk p ON p.id=m.produk_id GROUP BY p.id ORDER BY 2 DESC LIMIT 5"),
                "ide_yang_sudah_pernah": [r["nama"] for r in q("SELECT nama FROM usulan ORDER BY id DESC LIMIT 70")]}


def simpan_usulan(kunci: str, daftar: list[dict], teks: str):
    """Ide dan pesannya masuk bersamaan, jadi pengulangan tidak mengirim dua kali."""
    with ubah() as db:
        for u in daftar:
            db.execute("INSERT INTO usulan(nama,kata_kunci,alasan,ide_video,dibuat) VALUES(?,?,?,?,?)", (u["nama"], u["kata_kunci"], u["alasan"], u["ide_video"], kini()))
        antre(db, f"pesan:{kunci}", "lapor", {"topik": "riset", "teks": teks})


def usulan_terbaru() -> list[dict]:
    with buka() as db:
        return [dict(r) for r in db.execute("SELECT * FROM usulan ORDER BY id DESC LIMIT 10")]


def ringkasan() -> str:
    with buka() as db:
        n = lambda s, *a: db.execute(s, a).fetchone()[0]
        tunggu = [f"P{r[0]}" for r in db.execute("SELECT id FROM produk WHERE status='menunggu'")] + \
                 [f"K{r[0]}" for r in db.execute("SELECT id FROM konten WHERE status='menunggu'")]
        tahan = [f"K{r[0]}" for r in db.execute("SELECT id FROM konten WHERE status='ditahan'")]
        siap = [f"K{r[0]}" for r in db.execute("SELECT id FROM konten WHERE status='disetujui'")]
        for daftar, s in ((tunggu, "menunggu"), (tahan, "ditahan"), (siap, "disetujui")):
            daftar += [f"C{r[0]}" for r in db.execute("SELECT id FROM harian WHERE status=?", (s,))]
        macet = n("SELECT COUNT(*) FROM pekerjaan WHERE status='perlu_dicek'")
        baris = [f"Menunggu keputusan: {', '.join(tunggu) or 'tidak ada'}",
                 f"Ditahan pemeriksa: {', '.join(tahan) or 'tidak ada'}",
                 f"Siap diposting: {', '.join(siap) or 'tidak ada'}",
                 f"Sudah tayang: {n('SELECT COUNT(*) FROM konten WHERE status=?', 'tayang') + n('SELECT COUNT(*) FROM harian WHERE status=?', 'tayang')} konten",
                 f"Komisi tercatat: {rp(n('SELECT COALESCE(SUM(nilai),0) FROM komisi'))} dari {n('SELECT COUNT(*) FROM komisi')} pesanan"]
        if r := db.execute("SELECT nilai FROM setelan WHERE kunci='performa_shopee'").fetchone():
            baris.append(r[0])
        if macet:
            baris.append(f"Perlu dicek: {macet} pekerjaan bermasalah")
        return "\n".join(baris)
