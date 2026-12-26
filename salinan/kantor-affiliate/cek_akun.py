"""Sekali jalan oleh launchd: lihat akun mana yang masih login di Chrome kantor. Hanya membaca."""
import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inti  # noqa: E402
import peramban  # noqa: E402

HALAMAN = {"TikTok": "https://www.tiktok.com/tiktokstudio/content", "Shopee Affiliate": "https://affiliate.shopee.co.id/report/conversion_report",
           "Instagram": "https://www.instagram.com/accounts/edit/"}


def main():
    inti.siapkan()
    hasil, b = {"waktu": time.time(), "akun": {}}, None
    try:
        b = peramban.Peramban()
        time.sleep(3)
        for nama, url in HALAMAN.items():
            try:
                h = b.baca(url, tunggu=15)
                u = urlsplit(h["url"])
                if "captcha" in u.path or "/verify" in u.path:  # hanya manusia yang boleh menyelesaikannya
                    hasil["akun"][nama] = {"masuk": None, "galat": "diminta verifikasi captcha", "alamat": f"{u.hostname}{u.path}"}
                    continue
                masuk = u.hostname in peramban.BOLEH and "login" not in u.path and len(h["teks"]) > 50
                hasil["akun"][nama] = {"masuk": masuk, "alamat": f"{u.hostname}{u.path}"}
            except peramban.Gagal as e:
                hasil["akun"][nama] = {"masuk": None, "galat": str(e)}
    except peramban.Gagal as e:
        hasil["galat"] = str(e)
    finally:
        if b:
            b.tutup()
    f = inti.rumah() / "akun.json"
    f.write_text(json.dumps(hasil, ensure_ascii=False))
    os.chmod(f, 0o600)


main()
