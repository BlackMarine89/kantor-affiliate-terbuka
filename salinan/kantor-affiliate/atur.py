"""Setelan kantor yang boleh diubah manusia lewat /atur. Tidak ada alat AI yang memanggil modul ini."""
from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

if __package__:
    from . import inti
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import inti

TUGAS = {"harian": "harian", "laporan": "lapor", "mingguan": "mingguan", "ide": "riset", "konten": "konten", "siang": "ingat1", "sore": "ingat2", "rekap": "rekap"}
NAMA = {v: k for k, v in TUGAS.items()}
CARA = """Cara mengubah:
/atur jam laporan 8
/atur mati sore
/atur nyala sore
/atur hari kamis (untuk mingguan)
/atur jumlah 3 (konten baru per hari, 1-5)
/atur gaya santai dan sedikit lucu
/atur topik alat dapur dan kebersihan
/atur fokus barang habis pakai untuk perempuan (produk yang dicari tiap hari)
/atur riwayat
/atur kembali

Tulis "bawaan" sebagai isinya untuk memakai setelan awal, contoh: /atur gaya bawaan"""


def _sebut(kunci: str, nilai: str | None) -> str:
    """Nilai untuk dibaca manusia. None berarti bawaan."""
    a, _, b = kunci.partition(":")
    if a == "jam":
        return f"{int(nilai if nilai is not None else inti.JADWAL[b][0]):02d}.00"
    if a == "hari":
        return inti.HARI[int(nilai if nilai is not None else 0)]
    if a in ("tugas", "jadwal", "perbaikan"):
        return nilai or "nyala"
    if a == "jumlah":
        return nilai or str(inti.PER_HARI)
    return f'"{nilai}"' if nilai else "bawaan"


def _judul(kunci: str) -> str:
    a, _, b = kunci.partition(":")
    return {"jam": f"jam {NAMA.get(b, b)}", "tugas": f"tugas {NAMA.get(b, b)}", "hari": "hari mingguan", "jumlah": "jumlah konten baru per hari",
            "gaya": "gaya konten", "topik": "topik riset mingguan", "fokus": "fokus riset produk", "jadwal": "seluruh jadwal", "perbaikan": "laporan eror ke Claude"}[a]


def ringkasan() -> str:
    s = inti.setelan()
    baris = [f"{j.jam:02d}.00 {NAMA[n]}: {j.judul}" + (f", tiap {inti.HARI[j.hari]}" if j.hari is not None else "") + ("" if j.nyala else " (mati)") for n, j in inti.jadwal_kini().items()]
    return "\n".join([f"⚙️ Setelan kantor\n\nJadwal{'' if inti.jadwal_nyala() else ' (SEMUA DIMATIKAN, nyalakan: /jadwal nyala)'}", *baris, "",
                      f"Konten baru per hari: maksimal {_sebut('jumlah', s.get('jumlah'))}", f"Gaya konten: {_sebut('gaya', s.get('gaya'))}", f"Topik riset mingguan: {_sebut('topik', s.get('topik'))}", f"Fokus riset produk: {_sebut('fokus', s.get('fokus'))}", "", CARA])


def riwayat(n: int = 10) -> list[dict]:
    with inti.buka() as db:
        return [{"id": r["id"], "waktu": r["waktu"], "oleh": r["oleh_nama"], "isi": f"{_judul(r['kunci'])}: {_sebut(r['kunci'], r['lama'])} → {_sebut(r['kunci'], r['baru'])}"}
                for r in db.execute("SELECT * FROM perubahan ORDER BY id DESC LIMIT ?", (n,))]


def _dampak(kunci: str) -> str:
    """Kapan perubahan jadwal mulai terasa."""
    a, _, b = kunci.partition(":")
    if a not in ("jam", "tugas", "hari"):
        return "Berlaku mulai pekerjaan berikutnya."
    b = b or "mingguan"
    status = next(x[3] for x in inti.jadwal_hari_ini(datetime.now()) if x[1] == inti.JADWAL[b][1])
    return {"belum waktunya": "Berlaku hari ini.", "segera": "Jamnya baru lewat, jadi dijalankan sebentar lagi.", "terlewat": "Jam hari ini sudah lewat, jadi berlaku mulai jadwal berikutnya.",
            "selesai": "Hari ini sudah dijalankan, jadi berlaku mulai jadwal berikutnya.", "dimatikan": "Tugas ini tidak akan berjalan selama dimatikan."}.get(status, "Berlaku mulai jadwal berikutnya.")


def _jam(t: str) -> str:
    m = re.fullmatch(r"(\d{1,2})(?:[.:](\d{2}))?", t)
    if not m or int(m[1]) > 23:
        raise inti.Salah("Jam ditulis 0 sampai 23. Contoh: /atur jam laporan 8")
    if m[2] and m[2] != "00":
        raise inti.Salah("Jadwal hanya bisa pada jam bulat, misalnya 8 atau 8.00.")
    return str(int(m[1]))


def _tugas(t: str) -> str:
    if t not in TUGAS:
        raise inti.Salah("Nama tugas: " + ", ".join(TUGAS) + ".")
    return TUGAS[t]


def _baca(raw: str) -> tuple[str, str | None]:
    kata = raw.split()
    p, isi = kata[0].lower(), " ".join(kata[1:])
    awal = isi.lower() == "bawaan"
    if p == "jam" and len(kata) == 3:
        return f"jam:{_tugas(kata[1].lower())}", None if kata[2].lower() == "bawaan" else _jam(kata[2])
    if p in ("nyala", "mati") and len(kata) == 2:
        return f"tugas:{_tugas(kata[1].lower())}", p
    if p == "hari" and len(kata) == 2:
        h = [x.lower() for x in inti.HARI]
        if not awal and isi.lower() not in h:
            raise inti.Salah("Nama hari: " + ", ".join(h) + ".")
        return "hari", None if awal else str(h.index(isi.lower()))
    if p == "jumlah" and len(kata) == 2:
        if not awal and not re.fullmatch(r"[1-5]", isi):
            raise inti.Salah("Jumlah konten baru per hari 1 sampai 5. Untuk menghentikannya: /atur mati konten")
        return "jumlah", None if awal else isi
    if p in ("gaya", "topik", "fokus") and isi:
        if not awal and not 3 <= len(isi) <= 200:
            raise inti.Salah("Tulis 3 sampai 200 karakter.")
        return p, None if awal else isi
    raise inti.Salah("Perintahnya belum dikenali.\n\n" + CARA)


def _kembali(nomor: str, oleh_id: str, oleh: str) -> str:
    if nomor and not nomor.isdigit():
        raise inti.Salah("Contoh: /atur kembali, atau /atur kembali 12 dengan nomor dari /atur riwayat")
    with inti.ubah() as db:
        r = db.execute("SELECT * FROM perubahan WHERE batal=0 AND id=?" if nomor else "SELECT * FROM perubahan WHERE batal=0 AND ?='' ORDER BY id DESC LIMIT 1", (nomor,)).fetchone()
        if not r:
            raise inti.Salah("Tidak ada perubahan yang bisa dikembalikan. Lihat /atur riwayat")
        kini = inti.tulis_setelan(db, r["kunci"], r["lama"], oleh_id, oleh, batal=1)
        # Perubahan sesudahnya pada setelan yang sama ikut batal, supaya tidak dikembalikan dua kali.
        db.execute("UPDATE perubahan SET batal=1 WHERE kunci=? AND id>=?", (r["kunci"], r["id"]))
    return f"↩️ {oleh} mengembalikan {_judul(r['kunci'])}: {_sebut(r['kunci'], kini)} → {_sebut(r['kunci'], r['lama'])}\n{_dampak(r['kunci'])}"


def perintah(raw: str, oleh_id: str = "", oleh: str = "", *_) -> str:
    raw = " ".join((raw or "").split())
    if not raw:
        return ringkasan()
    if raw.lower() == "riwayat":
        d = riwayat()
        return "🧾 Perubahan setelan\n\n" + "\n".join(f"{x['id']}. {x['waktu'][8:10]}/{x['waktu'][5:7]} {x['waktu'][11:16].replace(':', '.')} {x['oleh']}, {x['isi']}" for x in d) + "\n\nKembalikan satu perubahan: /atur kembali nomor" if d else "Belum ada perubahan setelan."
    if not oleh_id:
        raise inti.Salah("Pengirim tidak dikenali, jadi setelan tidak diubah.")
    if raw.lower().split()[0] == "kembali":
        return _kembali(raw[7:].strip(), oleh_id, oleh)
    kunci, nilai = _baca(raw)
    with inti.ubah() as db:
        lama = inti.tulis_setelan(db, kunci, nilai, oleh_id, oleh)
    if _sebut(kunci, lama) == _sebut(kunci, nilai):
        return f"{_judul(kunci).capitalize()} memang sudah {_sebut(kunci, nilai)}."
    return f"✅ {oleh} mengubah {_judul(kunci)}: {_sebut(kunci, lama)} → {_sebut(kunci, nilai)}\n{_dampak(kunci)}\nBatalkan: /atur kembali"
