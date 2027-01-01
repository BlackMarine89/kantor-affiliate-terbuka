"""Membaca seluruh halaman & fitur Shopee Affiliate (https://affiliate.shopee.co.id/...)
langsung dari Chrome kantor di Mac lewat launchd (id.kantoraffiliate.shopeemac), atau lewat
Shopee Open API bila SHOPEE_APP_ID & SHOPEE_APP_SECRET sudah terisi.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote, urlsplit

if __package__:
    from . import inti, peramban, shopee
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import inti
    import peramban
    import shopee

LABEL = "id.kantoraffiliate.shopeemac"
HALAMAN = {
    "penawaran_produk": "https://affiliate.shopee.co.id/offer/product_offer",
    "penawaran_toko": "https://affiliate.shopee.co.id/offer/shop_offer",
    "penawaran_brand": "https://affiliate.shopee.co.id/offer/brand_offer",
    "tautan_khusus": "https://affiliate.shopee.co.id/offer/custom_link",
    "laporan_konversi": "https://affiliate.shopee.co.id/report/conversion_report",
    "laporan_klik": "https://affiliate.shopee.co.id/report/click_report",
    "laporan_komisi": "https://affiliate.shopee.co.id/report/commission_report",
    "pembayaran": "https://affiliate.shopee.co.id/payment/billing",
    "dashboard": "https://affiliate.shopee.co.id/dashboard",
    "open_api": "https://affiliate.shopee.co.id/open_api/list",
    "pengaturan_akun": "https://affiliate.shopee.co.id/account_setting",
}


def _minta_file() -> Path:
    return inti.rumah() / "shopee-mac-minta.json"


def _hasil_file() -> Path:
    return inti.rumah() / "shopee-mac-hasil.json"


def _bangun_url(halaman: str, kata: str = "", url_khusus: str = "") -> str:
    if url_khusus:
        u = urlsplit(url_khusus.strip())
        if u.scheme == "https" and u.hostname == "affiliate.shopee.co.id":
            return url_khusus.strip()
        raise inti.Salah("URL khusus hanya boleh di domain https://affiliate.shopee.co.id/")
    dasar = HALAMAN.get(halaman)
    if not dasar:
        raise inti.Salah(f"Halaman tidak dikenali. Pilihan: {', '.join(HALAMAN)}.")
    if kata and halaman in ("penawaran_produk", "penawaran_toko", "penawaran_brand"):
        return f"{dasar}?keyword={quote(kata)}"
    return dasar


def jalankan_worker():
    """Dijalankan sekali oleh launchd: baca halaman Shopee Affiliate di Chrome kantor dan simpan hasilnya."""
    inti.siapkan()
    try:
        req = json.loads(_minta_file().read_text())
    except (OSError, ValueError):
        req = {}
    halaman = str(req.get("halaman") or "penawaran_produk").strip().lower()
    kata = " ".join(str(req.get("kata") or "").split())[:100]
    url_khusus = str(req.get("url") or "").strip()
    try:
        url = _bangun_url(halaman, kata, url_khusus)
    except Exception as e:
        url = HALAMAN["penawaran_produk"]
    hasil = {"waktu": time.time(), "halaman": halaman, "kata": kata, "url_diminta": url, "ok": False, "url": "", "galat": "", "teks": ""}
    b = None
    try:
        b = peramban.Peramban()
        time.sleep(3)
        h = b.baca(url, tunggu=18)
        u = urlsplit(h["url"])
        hasil["url"] = h["url"]
        if "captcha" in u.path or "/verify" in u.path:
            hasil["galat"] = "Shopee meminta verifikasi CAPTCHA. Selesaikan manual di BUKA-CHROME-KANTOR.command, tutup Cmd+Q, lalu /sudahlogin (atau pakai produk_pilih_shopee lewat HP Samsung)."
        elif "login" in u.path or u.hostname not in peramban.BOLEH:
            hasil["galat"] = "Sesi Shopee Affiliate di Chrome kantor belum login. Login lewat BUKA-CHROME-KANTOR.command, tutup Cmd+Q, lalu /sudahlogin."
        else:
            baris = [x.strip() for x in (h.get("teks") or "").splitlines() if x.strip()]
            hasil["ok"] = True
            hasil["teks"] = "\n".join(baris)[:7000]
    except Exception as e:
        hasil["galat"] = str(e)
    finally:
        if b:
            b.tutup()
    tmp = _hasil_file().with_suffix(".tmp")
    tmp.write_text(json.dumps(hasil, ensure_ascii=False))
    os.chmod(tmp, 0o600)
    os.replace(tmp, _hasil_file())


def lihat(a: dict) -> dict:
    """Dipanggil oleh alat Hermes shopee_mac_lihat. Mendukung semua halaman portal Shopee Affiliate."""
    halaman = str(a.get("halaman") or "penawaran_produk").strip().lower()
    kata = " ".join(str(a.get("kata") or "").split())[:100]
    url_khusus = str(a.get("url") or "").strip()
    _bangun_url(halaman, kata, url_khusus)  # validasi awal sebelum memicu launchd

    app, rahasia = shopee.kunci()
    if app and rahasia and halaman == "penawaran_produk" and not url_khusus:
        try:
            return shopee.penawaran_produk(kata=kata, limit=int(a.get("limit") or 15), halaman=int(a.get("page") or 1))
        except shopee.Tolak as e:
            raise inti.Salah(str(e)) from None
        except Exception as e:
            raise inti.Salah(f"Gagal memanggil Shopee Open API: {e}") from None

    if peramban.terbuka():
        raise inti.Salah("Chrome kantor sedang dibuka di Mac. Minta tim tutup dulu dengan Cmd+Q supaya agen bisa membaca Shopee Affiliate, atau gunakan produk_pilih_shopee lewat HP Samsung.")

    mulai = time.time()
    tmp = _minta_file().with_suffix(".tmp")
    tmp.write_text(json.dumps({"halaman": halaman, "kata": kata, "url": url_khusus, "waktu": mulai}, ensure_ascii=False))
    os.chmod(tmp, 0o600)
    os.replace(tmp, _minta_file())
    try:
        subprocess.run(["/bin/launchctl", "kickstart", f"gui/{os.getuid()}/{LABEL}"], check=True, capture_output=True, timeout=20)
    except Exception as e:
        raise inti.Salah(f"Gagal memicu layanan Chrome kantor ({LABEL}): {e}") from None
    batas = mulai + 50
    while time.time() < batas:
        time.sleep(2)
        try:
            d = json.loads(_hasil_file().read_text())
        except (OSError, ValueError):
            continue
        if d.get("waktu", 0) >= mulai:
            if not d.get("ok"):
                raise inti.Salah(d.get("galat") or "Gagal membaca halaman Shopee Affiliate di Mac.")
            return {
                "halaman": d.get("halaman"),
                "url": d.get("url"),
                "kata": d.get("kata"),
                "isi_halaman": d.get("teks"),
                "catatan": "Data dibaca langsung dari Chrome kantor di Mac (https://affiliate.shopee.co.id/).",
            }
    raise inti.Salah("Pembacaan Shopee Affiliate di Mac melewati batas waktu (50 detik). Coba lagi sebentar.")


SKEMA = {
    "type": "object",
    "properties": {
        "halaman": {
            "type": "string",
            "enum": list(HALAMAN.keys()),
            "description": "Fitur/halaman Shopee Affiliate yang ingin dibuka: penawaran_produk, penawaran_toko, penawaran_brand, tautan_khusus, laporan_konversi, laporan_klik, laporan_komisi, pembayaran, dashboard, open_api, pengaturan_akun. Default: penawaran_produk.",
        },
        "kata": {"type": "string", "description": "Opsional kata kunci pencarian (untuk penawaran_produk, penawaran_toko, atau penawaran_brand)."},
        "url": {"type": "string", "description": "Opsional URL lengkap di domain https://affiliate.shopee.co.id/ bila ingin membuka sub-halaman spesifik."},
    },
}


if __name__ == "__main__":
    jalankan_worker()
