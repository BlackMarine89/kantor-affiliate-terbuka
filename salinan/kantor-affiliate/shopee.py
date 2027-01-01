"""Membaca pesanan dan komisi dari Shopee Affiliate Open API. Hanya membaca; tidak membuat link dan tidak mengubah apa pun di Shopee.

Tanda tangan permintaan mengikuti https://open-api.affiliate.shopee.co.id/explorer: SHA256(AppId + waktu + isi + Secret).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
import urllib.request
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

try:
    from . import inti
except ImportError:
    import inti

log = logging.getLogger(__name__)
ALAMAT = "https://open-api.affiliate.shopee.co.id/graphql"
HARI, LIMIT, MAKS_HALAMAN = 85, 500, 100  # Shopee menolak rentang lebih dari sekitar 90 hari
TIAP, COBA_LAGI, LIHAT = 6 * 3600, 3600, 30
STATUS = {"PENDING": "menunggu", "COMPLETED": "selesai", "CANCELLED": "dibatalkan", "UNPAID": "belum dibayar"}
TOLAK = {10020: "App ID atau Secret ditolak Shopee. Isi ulang di Mac kantor: ./isi-kunci.sh shopee", 10030: "Shopee membatasi jumlah permintaan",
         10031: "akses Open API ditolak Shopee. Periksa App ID, lalu status akses di menu Open API", 10032: "akun affiliate tidak dikenali Shopee", 10033: "akun affiliate dibekukan Shopee",
         10034: "akun affiliate diblokir Shopee", 10035: "App ID keliru, atau akun ini belum diberi akses Open API. Periksa menu Open API di Shopee Affiliate"}
KOLOM = "nodes{purchaseTime conversionId utmContent orders{orderId orderStatus items{itemTotalCommission fraudStatus}}} pageInfo{hasNextPage scrollId}"
_lihat = 0.0


class Tolak(Exception):
    """Ditolak Shopee dengan sebab yang dikenal; bukan kesalahan kode."""


def kunci() -> tuple[str, str]:
    d = {}
    try:
        for b in (Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes-affiliate") / ".env").read_text().splitlines():
            n, _, v = b.partition("=")
            d[n.strip()] = v.strip().strip("'\"")
    except OSError:
        pass
    return d.get("SHOPEE_APP_ID", ""), d.get("SHOPEE_APP_SECRET", "")


def tanda(app: str, waktu: int, isi: str, rahasia: str) -> str:
    return hashlib.sha256(f"{app}{waktu}{isi}{rahasia}".encode()).hexdigest()


def _kirim(isi: str, kepala: dict) -> dict:
    r = urllib.request.Request(ALAMAT, isi.encode(), {"Content-Type": "application/json", **kepala})
    with urllib.request.urlopen(r, timeout=30) as j:
        return json.loads(j.read())


def minta(app: str, rahasia: str, query: str) -> dict:
    isi, waktu = json.dumps({"query": query}), int(time.time())
    d = _kirim(isi, {"Authorization": f"SHA256 Credential={app}, Timestamp={waktu}, Signature={tanda(app, waktu, isi, rahasia)}"})
    if d.get("errors"):
        g = d["errors"][0]
        kode = (g.get("extensions") or {}).get("code")
        if kode in TOLAK:
            raise Tolak(TOLAK[kode])
        raise RuntimeError(f"Shopee menjawab {kode}: {str(g.get('message'))[:200]}")
    return d["data"]


def rupiah(t) -> int:
    try:
        n = Decimal(str(t or 0))
    except InvalidOperation:
        raise RuntimeError("nilai komisi dari Shopee tidak bisa dibaca") from None
    if not n.is_finite() or n < 0:
        raise RuntimeError("nilai komisi dari Shopee tidak masuk akal")
    return int(n.to_integral_value())


def ambil(app: str, rahasia: str, kini: int) -> list[dict]:
    """Semua halaman dibaca dulu, supaya data tidak masuk setengah."""
    node, lanjut = [], ""
    for _ in range(MAKS_HALAMAN):
        syarat = f"purchaseTimeStart:{kini - HARI * 86400},purchaseTimeEnd:{kini},limit:{LIMIT}" + (f",scrollId:{json.dumps(lanjut)}" if lanjut else "")
        h = minta(app, rahasia, f"{{conversionReport({syarat}){{{KOLOM}}}}}")["conversionReport"]
        node += h["nodes"] or []
        p = h.get("pageInfo") or {}
        if not p.get("hasNextPage"):
            return node
        if not p.get("scrollId") or p["scrollId"] == lanjut:
            raise RuntimeError("halaman lanjutan laporan Shopee tidak lengkap")
        lanjut = p["scrollId"]
    raise RuntimeError("laporan Shopee terlalu panjang")


def simpan(node: list[dict]) -> dict:
    """Satu pesanan bisa berisi beberapa barang dan muncul di beberapa baris, jadi dijumlahkan dulu."""
    pesanan: dict[str, dict] = {}
    for n in node:
        sub = next((int(m[1]) for b in re.split(r"[-,\s]+", n.get("utmContent") or "") if (m := re.fullmatch(r"[Kk](\d{1,9})", b))), None)
        for o in n["orders"]:
            if not o.get("orderId"):
                raise RuntimeError("nomor pesanan dari Shopee kosong")
            p = pesanan.setdefault(str(o["orderId"]), {"nilai": 0, "sub": None, "tanggal": f"{datetime.fromtimestamp(n['purchaseTime']):%Y-%m-%d}"})
            s = str(o.get("orderStatus") or "").upper()
            p["status"], p["sub"] = STATUS.get(s, s.lower() or "belum diketahui"), p["sub"] or sub
            if s not in ("CANCELLED", "UNPAID"):
                p["nilai"] += sum(rupiah(i.get("itemTotalCommission")) for i in o["items"] if str(i.get("fraudStatus") or "").upper() != "FRAUD")
    baru = lama = tanpa = 0
    with inti.ubah() as db:
        for no, p in pesanan.items():
            # Pesanan batal atau belum dibayar tidak ditambahkan; bila sudah tercatat, nilainya menjadi nol.
            if p["status"] in ("dibatalkan", "belum dibayar") and not db.execute("SELECT 1 FROM komisi WHERE marketplace='shopee' AND pesanan=?", (no,)).fetchone():
                continue
            k = db.execute("SELECT id,produk_id FROM konten WHERE id=?", (p["sub"],)).fetchone() if p["sub"] else None
            tanpa += k is None
            if inti._simpan_komisi(db, "shopee", no, p["nilai"], p["tanggal"], p["status"], k and k["id"], k and k["produk_id"]):
                baru += 1
            else:
                lama += 1
    return {"baru": baru, "diperbarui": lama, "tanpa_konten": tanpa}


def _berkas() -> Path:
    return inti.rumah() / "shopee.json"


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


def keadaan() -> tuple[str, str]:
    """(warna, keterangan) untuk dashboard."""
    if not all(kunci()):
        return "awas", "belum diisi. Di Mac kantor jalankan ./isi-kunci.sh shopee"
    d = baca()
    if d.get("galat"):
        return "gagal", d["galat"]
    if not d.get("berhasil"):
        return "awas", "kunci terisi, menunggu pengambilan pertama"
    h = d["hasil"]
    return "ok", f"terakhir diambil {time.strftime('%d/%m %H.%M', time.localtime(d['berhasil']))}, {h['baru']} pesanan baru, {h['diperbarui']} diperbarui"


def putaran(kirim):
    """Dipanggil pekerja kantor tiap beberapa detik. Mengambil tiap 6 jam, atau segera setelah kunci diisi atau diganti."""
    global _lihat
    if time.time() - _lihat < LIHAT:
        return
    _lihat = time.time()
    app, rahasia = kunci()
    if not (app and rahasia):
        return
    sidik, d = hashlib.sha256(f"kantor:{app}:{rahasia}".encode()).hexdigest()[:16], baca()
    if d.get("sidik") != sidik:
        d = {"sidik": sidik}
    elif time.time() - d.get("coba", 0) < (COBA_LAGI if d.get("galat") else TIAP):
        return
    pertama, dikabari = not d.get("berhasil"), d.get("dikabari", "")
    d["coba"] = time.time()
    try:
        d |= {"hasil": simpan(ambil(app, rahasia, int(time.time()))), "berhasil": time.time(), "galat": "", "gagal": 0}
    except Tolak as e:
        d |= {"galat": str(e), "gagal": 3}
    except Exception as e:
        log.error("pembacaan Shopee gagal: %s", type(e).__name__, exc_info=True)
        d |= {"galat": f"pembacaan gagal ({type(e).__name__}), dicoba lagi tiap jam", "gagal": d.get("gagal", 0) + 1}
    # Gangguan sesaat tidak dikabarkan; baru setelah 3 kali berturut-turut.
    kabar = d["galat"] if d["gagal"] >= 3 else dikabari if d["galat"] else ""
    d["dikabari"] = kabar
    _tulis(d)  # ditulis dulu supaya gangguan Telegram tidak membuat pesan berulang
    if kabar and kabar != dikabari:
        kirim("laporan", f"⚠️ Data Shopee belum bisa diambil: {d['galat']}")
    elif not d["galat"] and (pertama or dikabari):
        h = d["hasil"]
        kirim("laporan", f"✅ Shopee Affiliate tersambung lewat Open API.\n\n{HARI} hari terakhir: {h['baru'] + h['diperbarui']} pesanan. Diperbarui otomatis tiap 6 jam.\n\n"
              "Supaya komisi terhubung ke kontennya, isi Sub ID dengan kode konten, misalnya K5, saat membuat link affiliate.")


KOLOM_PRODUK = "nodes{itemId productName commissionRate commission priceMin priceMax sales ratingStar shopName productLink offerLink imageUrl} pageInfo{hasNextPage page limit}"


def penawaran_produk(kata: str = "", limit: int = 15, halaman: int = 1) -> dict:
    """Membaca daftar produk & komisi dari Shopee Affiliate Open API (productOfferV2) tanpa browser dan tanpa CAPTCHA."""
    app, rahasia = kunci()
    if not (app and rahasia):
        raise Tolak("Kunci Open API Shopee belum diisi. Jalankan di Mac kantor: /Users/NAMA/kantor-affiliate-terbuka/isi-kunci.sh shopee")
    limit = max(1, min(int(limit or 15), 30))
    halaman = max(1, int(halaman or 1))
    kata = " ".join(str(kata or "").split())[:100]
    syarat = [f"listType:1", f"sortType:2", f"page:{halaman}", f"limit:{limit}"]
    if kata:
        syarat.append(f"keyword:{json.dumps(kata)}")
    data = minta(app, rahasia, f"{{productOfferV2({','.join(syarat)}){{{KOLOM_PRODUK}}}}}")["productOfferV2"]
    produk = []
    for n in data.get("nodes") or []:
        produk.append({
            "item_id": n.get("itemId"),
            "nama": n.get("productName"),
            "harga_min": n.get("priceMin"),
            "harga_max": n.get("priceMax"),
            "komisi_persen": round(float(n.get("commissionRate") or 0) * 100, 2) if float(n.get("commissionRate") or 0) <= 1 else n.get("commissionRate"),
            "komisi_rp": n.get("commission"),
            "terjual": n.get("sales"),
            "rating": n.get("ratingStar"),
            "toko": n.get("shopName"),
            "link_affiliate": n.get("offerLink") or n.get("productLink"),
            "link_produk": n.get("productLink"),
        })
    return {
        "sumber": "Shopee Affiliate Open API (productOfferV2)",
        "kata": kata,
        "halaman": halaman,
        "jumlah": len(produk),
        "ada_halaman_berikutnya": bool((data.get("pageInfo") or {}).get("hasNextPage")),
        "produk": produk,
    }
