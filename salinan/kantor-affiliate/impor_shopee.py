"""Impor massal produk & link Shopee Affiliate dari fitur resmi Shopee (Tautan Massal / Batch Link / CSV)
ke bank produk kantor.db tanpa scraping dan tanpa CAPTCHA.
"""
from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from . import inti
else:
    import inti

URL_RE = re.compile(r"https?://(?:s\.shopee\.co\.id|shopee\.co\.id|shope\.ee)/[^\s,\"'<>]+", re.I)
FOLDER_IMPOR = [
    Path.home() / "kantor-affiliate-terbuka",
    Path.home() / "Desktop",
    Path.home() / "Downloads",
]


def _angka(v) -> float | None:
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    s = re.sub(r"(?i)rp\.?\s*", "", s).replace("%", "").strip()
    m = re.match(r"^([\d.,]+)\s*(rb|k|jt|m)?$", s, re.I)
    if not m:
        return None
    raw, suf = m.group(1), (m.group(2) or "").lower()
    if "," in raw and "." in raw:
        raw = raw.replace(".", "").replace(",", ".")
    elif raw.count(".") > 1 or re.fullmatch(r"\d{1,3}(\.\d{3})+", raw):
        raw = raw.replace(".", "")
    elif "," in raw and len(raw.split(",")[-1]) <= 2:
        raw = raw.replace(",", ".")
    else:
        raw = raw.replace(",", "")
    try:
        n = float(raw)
    except ValueError:
        return None
    if suf in ("rb", "k"):
        n *= 1000
    elif suf in ("jt", "m"):
        n *= 1_000_000
    return n


def _parse_csv(teks: str) -> list[dict]:
    """Parse CSV export Shopee Affiliate."""
    items = []
    reader = csv.DictReader(io.StringIO(teks.lstrip("\ufeff")))
    if not reader.fieldnames:
        return []
    cols = {c.strip().lower(): c for c in reader.fieldnames if c}

    def ambil(row, *kandidat):
        for k in kandidat:
            for cl, orig in cols.items():
                if k in cl:
                    val = (row.get(orig) or "").strip()
                    if val:
                        return val
        return ""

    for row in reader:
        url = ambil(row, "offer link", "affiliate link", "short link", "tautan", "product link", "link", "url")
        m = URL_RE.search(url)
        if not m:
            # cek semua kolom kalau header tidak standar
            for v in row.values():
                if v and (mm := URL_RE.search(str(v))):
                    m = mm
                    break
        if not m:
            continue
        url = m.group(0).rstrip(".,;)")
        nama = ambil(row, "product name", "nama produk", "item name", "nama", "title", "judul") or f"Produk Shopee ({urlsplit(url).path.strip('/')[-16:] or 'baru'})"
        harga = _angka(ambil(row, "price", "harga"))
        komisi = _angka(ambil(row, "commission rate", "komisi %", "persen", "komisi"))
        terjual = _angka(ambil(row, "sales", "sold", "terjual"))
        rating = _angka(ambil(row, "rating"))
        items.append({
            "url": url,
            "nama": nama[:180],
            "harga": int(harga) if harga is not None and harga >= 100 else None,
            "komisi_persen": round(komisi * 100, 2) if komisi is not None and 0 < komisi <= 1 else (round(komisi, 2) if komisi is not None and komisi <= 100 else None),
            "terjual": int(terjual) if terjual is not None else None,
            "rating": round(rating, 2) if rating is not None and 0 < rating <= 5 else None,
        })
    return items


def _parse_teks(teks: str) -> list[dict]:
    """Parse tempelan teks Tautan Massal / daftar link Shopee."""
    items = []
    baris = [b.strip() for b in teks.splitlines() if b.strip()]
    prev_nama = ""
    for b in baris:
        urls = URL_RE.findall(b)
        if not urls:
            # simpan sebagai kandidat nama produk untuk link di baris berikutnya
            if len(b) >= 3 and not b.startswith("#"):
                prev_nama = re.sub(r"^\d+[\.\)\-]\s*", "", b).strip()
            continue
        for u in urls:
            u = u.rstrip(".,;)")
            sisa = URL_RE.sub("", b).strip(" -|:\t")
            sisa = re.sub(r"^\d+[\.\)\-]\s*", "", sisa).strip()
            nama = sisa or prev_nama or f"Produk Shopee ({urlsplit(u).path.strip('/')[-16:] or 'baru'})"
            items.append({"url": u, "nama": nama[:180]})
        prev_nama = ""
    return items


def parse(teks: str) -> list[dict]:
    t = teks.strip()
    if not t:
        return []
    first = t.splitlines()[0]
    if "," in first and any(k in first.lower() for k in ("link", "url", "tautan", "product", "nama", "offer", "komisi")):
        hasil = _parse_csv(t)
        if hasil:
            return hasil
    return _parse_teks(t)


def cari_berkas_terbaru() -> Path | None:
    kandidat = []
    for folder in FOLDER_IMPOR:
        if not folder.exists():
            continue
        for ext in ("*.csv", "*.txt"):
            for f in folder.glob(ext):
                n = f.name.lower()
                if any(k in n for k in ("shopee", "affiliate", "offer", "impor", "link", "produk")):
                    kandidat.append(f)
    if not kandidat:
        return None
    kandidat.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return kandidat[0]


def simpan_batch(items: list[dict], sumber: str = "impor Shopee Affiliate") -> dict:
    if not items:
        raise inti.Salah("Tidak ada link Shopee (https://s.shopee.co.id/... atau https://shopee.co.id/...) yang ditemukan.")
    with inti.buka() as db:
        sudah = {r[0].strip() for r in db.execute("SELECT url FROM produk WHERE url IS NOT NULL")}
    baru, duplikat, gagal = [], 0, []
    for it in items[:200]:
        url = it["url"].strip()
        if url in sudah:
            duplikat += 1
            continue
        try:
            data = {
                "url": url,
                "nama": it.get("nama") or "Produk Shopee",
                "sumber": sumber,
            }
            for k in ("harga", "komisi_persen", "terjual", "rating"):
                if it.get(k) is not None:
                    data[k] = it[k]
            pid = inti.catat_produk(data)
            sudah.add(url)
            baru.append({"kode": f"P{pid}", "nama": data["nama"], "url": url})
        except Exception as e:
            gagal.append({"url": url, "galat": str(e)})
    return {"ditambahkan": len(baru), "duplikat": duplikat, "gagal": len(gagal), "produk_baru": baru[:30], "daftar_gagal": gagal[:10]}


def impor(a: dict) -> dict:
    teks = str(a.get("teks") or "").strip()
    berkas = str(a.get("berkas") or "").strip()
    sumber = "impor Shopee Affiliate"
    if not teks:
        p = Path(berkas).expanduser() if berkas else cari_berkas_terbaru()
        if not p or not p.exists():
            raise inti.Salah("Tidak ada teks link maupun file CSV/TXT Shopee di ~/kantor-affiliate-terbuka, ~/Desktop, atau ~/Downloads. Tempel daftar link atau simpan file CSV (mis. impor-shopee.csv) dulu.")
        teks = p.read_text(encoding="utf-8-sig", errors="replace")
        sumber = f"impor file {p.name}"
    items = parse(teks)
    res = simpan_batch(items, sumber=sumber)
    res["sumber"] = sumber
    return res


def perintah(raw: str, id_: str = "", nama: str = "") -> str:
    res = impor({"teks": (raw or "").strip()})
    baris = [
        f"📥 **Impor Produk Shopee selesai** ({res['sumber']})",
        f"• Ditambahkan ke bank produk: **{res['ditambahkan']}**",
        f"• Dilewati (sudah ada): **{res['duplikat']}**",
    ]
    if res["gagal"]:
        baris.append(f"• Gagal: **{res['gagal']}**")
    if res["produk_baru"]:
        contoh = "\n".join(f"  - {x['kode']}: {x['nama'][:70]}" for x in res["produk_baru"][:10])
        baris.append("\nContoh masuk:\n" + contoh)
        if res["ditambahkan"] > 10:
            baris.append(f"  ...dan {res['ditambahkan'] - 10} produk lainnya.")
    return "\n".join(baris)


SKEMA = {
    "type": "object",
    "properties": {
        "teks": {"type": "string", "description": "Tempelan daftar link Shopee Affiliate (Tautan Massal) atau isi CSV. Kosongkan untuk otomatis membaca file CSV/TXT Shopee terbaru di ~/kantor-affiliate-terbuka, ~/Desktop, atau ~/Downloads."},
        "berkas": {"type": "string", "description": "Opsional path lengkap file CSV/TXT yang ingin diimpor."},
    },
}
