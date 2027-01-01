"""Memposting konten harian yang sudah /setuju lewat HP, otomatis (keputusan Pemilik, 27 Desember 2026).

Tombol terakhir hanya ditekan bila akun, caption, dan label AI di layar terbukti benar. Statusnya ditulis sebelum tombol ditekan,
dan yang sudah ditekan tidak pernah diulang sendiri, supaya tidak ada posting dobel.
Label AI selalu dinyalakan di semua aplikasi, dan konten juga dikirim ke Threads dan YouTube Shorts (permintaan Rekan, 31 Desember 2026).
Iklan berbayar (Boost) selalu dimatikan. Bila HP sedang dipakai orang, pekerjaannya menunggu.
"""
from __future__ import annotations

import html
import json
import re
import shlex
import subprocess
import tempfile
import time
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from importlib import import_module
from pathlib import Path

if __package__:
    from . import harian, hp, hp_agen, inti
else:
    import harian
    import hp
    import hp_agen
    import inti

NAMA = {"instagram": "Instagram", "tiktok": "TikTok", "threads": "Threads", "youtube": "YouTube", "facebook": "Facebook"}
AKUN = ("instagram", "tiktok", "threads", "youtube")
LINK = {"instagram": "https://www.instagram.com/{}/", "tiktok": "https://www.tiktok.com/@{}", "threads": "https://www.threads.com/@{}", "youtube": "https://www.youtube.com/@{}/shorts", "facebook": ""}
PINTU = {"instagram": "com.instagram.android/com.instagram.share.handleractivity.ReelShareHandlerActivity",
         "tiktok": "com.ss.android.ugc.trill/com.ss.android.ugc.aweme.share.SystemShareActivity",
         "threads": "com.instagram.barcelona/.handleractivity.BarcelonaShareHandlerActivity",
         "youtube": "com.google.android.youtube/com.google.android.apps.youtube.app.application.Shell_UploadActivity",
         "facebook": "com.facebook.katana/com.facebook.inspiration.fbshorts.shareintent.InpirationFbShortsShareAlias"}
FOLDER = "/sdcard/Movies/Kantor"
SKEMA = ("CREATE TABLE IF NOT EXISTS posting(harian_id INTEGER NOT NULL, app TEXT NOT NULL, status TEXT NOT NULL, "
         "keterangan TEXT NOT NULL DEFAULT '', waktu TEXT NOT NULL, PRIMARY KEY(harian_id,app))")


def _toko():
    """shopee_hp memakai modul ini juga, jadi dimuat belakangan."""
    return import_module(f"{__package__}.shopee_hp" if __package__ else "shopee_hp")


class Gagal(Exception):
    pass


class Sibuk(Exception):
    """HP sedang dipakai orang; pekerjaannya ditunda, bukan gagal."""


CATATAN: list[str] = []  # hal kecil dari posting yang sedang berjalan, ikut dilaporkan


# ---------- Setelan dan antrean ----------

def siapkan():
    with inti.ubah() as db:
        db.execute(SKEMA)


def setelan(db=None) -> dict:
    def baca(d):
        r = d.execute("SELECT nilai FROM setelan WHERE kunci='posting'").fetchone()
        return json.loads(r[0]) if r else {"nyala": False, "akun": {}}
    if db is not None:
        return baca(db)
    with inti.buka() as d:
        return baca(d)


def atur(nyala: bool | None = None, akun: dict | None = None, facebook: dict | None = None):
    s = setelan()
    if nyala is not None:
        s["nyala"] = nyala
    if akun is not None:
        s["akun"] = {a: n for a, n in akun.items() if a in AKUN}
    if facebook is not None:  # {"nama": nama profil Facebook, "nyala": bool}; ikut lewat Reels Instagram
        s["facebook"] = {**s.get("facebook", {}), **facebook}
    with inti.ubah() as db:
        db.execute("INSERT OR REPLACE INTO setelan VALUES('posting',?)", (json.dumps(s),))


def tujuan(s: dict, h: dict) -> list[str]:
    """Konten berproduk diposting ke semua sosial media aktif (Instagram & TikTok dengan link produk di caption, Facebook dengan tombol link komisi). Non-produk ke semua akun; Facebook ikut lewat Instagram."""
    fb = s.get("facebook", {})
    if harian.jualan(h):
        return list(s["akun"]) + (["facebook"] if fb.get("nyala") and fb.get("nama") else [])
    return list(s["akun"])


def antrekan(db, h: dict) -> list[str]:
    """Dipanggil dalam transaksi /setuju. Mengembalikan aplikasi yang akan diposting."""
    s = setelan(db)
    if not s["nyala"]:
        return []
    for a in tujuan(s, h):
        db.execute("INSERT OR IGNORE INTO posting VALUES(?,?,'antri','',?)", (h["id"], a, inti.kini()))
        inti.antre(db, f"posting:C{h['id']}:{a}", "posting", {"harian": h["id"], "app": a})
    return tujuan(s, h)


def minta(id_: int) -> str:
    """/hp posting C1: untuk konten yang disetujui sebelum fitur ini ada, atau yang gagal sebelum tombolnya ditekan."""
    with inti.ubah() as db:
        h, s = harian.ambil(id_, db), setelan(db)
        lama, baru = {r["app"]: r["status"] for r in db.execute("SELECT app,status FROM posting WHERE harian_id=?", (id_,))}, []
        # Yang sudah tayang di satu aplikasi masih boleh diulang untuk aplikasi yang gagal.
        susul = [a for a in ("threads", "youtube") if a in tujuan(s, h) and a not in lama] if h["status"] == "tayang" and lama else []
        if h["status"] != "disetujui" and not (h["status"] == "tayang" and ("gagal" in lama.values() or susul)):
            raise inti.Salah(f"C{id_} tidak sedang menunggu diposting (status: {harian.STATUS[h['status']]}).")
        if not s["nyala"]:
            raise inti.Salah("Posting otomatis sedang mati. Nyalakan: /hp posting nyala")
        if not tujuan(s, h):
            raise inti.Salah("Konten produk diposting ke Facebook, dan itu sedang mati. Nyalakan: /hp posting facebook nyala")
        for a in tujuan(s, h):
            if lama.get(a) == "gagal" or a in susul or (a not in lama and h["status"] == "disetujui"):
                db.execute("INSERT OR REPLACE INTO posting VALUES(?,?,'antri','',?)", (id_, a, inti.kini()))
                inti.antre(db, f"posting:C{id_}:{a}:{time.time():.0f}", "posting", {"harian": id_, "app": a})
                baru.append(NAMA[a])
        if not baru:
            raise inti.Salah(f"C{id_} sudah diposting, sedang dikerjakan, atau tombolnya sudah ditekan. Cek dulu di aplikasinya supaya tidak dobel.")
    return f"C{id_} masuk antrean posting: {' dan '.join(baru)}. Jangan pakai HP dulu, sekitar 2 menit per aplikasi."


def ganti_akun(app: str, nama: str) -> str:
    """/hp posting akun tiktok nama: dipakai saat nama pengguna di aplikasi berubah. "mati" berarti aplikasi itu tidak dipakai."""
    if app not in AKUN or not re.fullmatch(r"@?[\w.-]{2,40}", nama):
        raise inti.Salah(f"Contoh: /hp posting akun tiktok namaakun. Pilihan aplikasi: {', '.join(AKUN)}")
    akun = dict(setelan()["akun"])
    if nama == "mati":
        akun.pop(app, None)
    else:
        akun[app] = nama.lstrip("@")
    atur(akun=akun)
    return f"{NAMA[app]} tidak dipakai untuk posting otomatis." if nama == "mati" else f"Posting {NAMA[app]} memakai akun @{akun[app]}. HP tetap mencocokkan nama ini sebelum memposting."


def tandai(id_: int, app: str, status: str, ket: str = ""):
    with inti.ubah() as db:
        db.execute("UPDATE posting SET status=?,keterangan=?,waktu=? WHERE harian_id=? AND app=?", (status, ket[:300], inti.kini(), id_, app))


# ---------- Layar ----------

DIAM = 90  # detik tanpa sentuhan orang sebelum HP dipakai otomatis


def dipakai_orang() -> bool:
    """Sentuhan terakhir di layar belum lama, dan bukan dari program ini."""
    m = re.search(r"\blastUserActivityTime=\d+ \((\d+) ms ago\)", _sh("dumpsys power | grep ' lastUserActivityTime='"))
    lalu = int(m[1]) / 1000 if m else 1e9
    f = hp.sentuh()
    return hp.dikendalikan(DIAM) or lalu < DIAM and time.time() - lalu > (f.stat().st_mtime if f.exists() else 0) + 3


@contextmanager
def _giliran(siapa: str = "Pekerja HP (Posting / Riset)", proses: str = "Menjalankan tugas otomatis di HP"):
    g = hp.giliran(siapa=siapa, proses=proses)
    try:
        g.__enter__()
    except inti.Salah:
        raise Sibuk("HP sedang dipakai orang") from None
    try:
        yield
    finally:
        g.__exit__(None, None, None)


@contextmanager
def pakai_hp():
    """Satu pemakai pada satu waktu, dan tidak pernah merebut HP dari orang."""
    with hp_agen._kunci:
        if not hp.status()["tersambung"]:
            raise Gagal("HP tidak tersambung")
        with _giliran():
            if dipakai_orang():
                raise Sibuk("HP sedang dipakai orang")
            if "isKeyguardShowing=true" in _sh("input keyevent KEYCODE_WAKEUP; dumpsys window | grep -o 'isKeyguardShowing=[a-z]*'"):
                raise Gagal("layar HP terkunci")
            try:
                yield
            finally:
                _sh("input keyevent KEYCODE_HOME")


def _sh(p: str, t=25) -> str:
    return hp.adb("-s", hp.ALAT, "shell", p, t=t)


def _tidur(n):
    time.sleep(n)


def layar() -> list[dict]:
    for _ in range(3):
        x = _sh("uiautomator dump /sdcard/kantor-ui.xml >/dev/null 2>&1; cat /sdcard/kantor-ui.xml; rm -f /sdcard/kantor-ui.xml")
        try:
            akar = ET.fromstring(x[x.index("<hierarchy"):x.index("</hierarchy>") + 12])
            break
        except (ValueError, ET.ParseError):
            _tidur(1)
    else:
        return []
    hasil = []
    for n in akar.iter("node"):
        k = [int(a) for a in re.findall(r"-?\d+", n.get("bounds") or "")]
        if len(k) == 4 and k[2] > k[0] and k[3] > k[1]:
            hasil.append({"teks": (n.get("text") or n.get("content-desc") or "").strip(), "id": n.get("resource-id", "").split("/")[-1], "kelas": n.get("class", ""), "kotak": k,
                          "sakelar": n.get("checkable") == "true", "nyala": n.get("checked") == "true"})
    return hasil


def cari(l: list[dict], *nama) -> dict | None:
    """Menurut id atau tulisan persis, sesuai urutan `nama`."""
    return next((b for n in nama for b in l if b["id"] == n or b["teks"] == n), None)


def tunggu(*nama, detik=25) -> dict:
    batas = time.time() + detik
    while True:
        if b := cari(layar(), *nama):
            return b
        if time.time() > batas:
            raise Gagal(f"\"{nama[0]}\" tidak muncul di layar")
        _tidur(1)


def baca_gambar() -> list[dict]:
    """Tulisan di layar dari tangkapan layar, untuk halaman YouTube yang tidak terbaca lewat uiautomator. Dibaca oleh macOS, tanpa internet."""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "l.png"
        with f.open("wb") as k:
            subprocess.run([hp.ADB, "-s", hp.ALAT, "exec-out", "screencap", "-p"], stdout=k, stderr=subprocess.DEVNULL, timeout=30)
        r = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", str(Path(__file__).with_name("baca_layar.js")), str(f)], capture_output=True, text=True, timeout=90)
        lebar, tinggi = (int.from_bytes(f.read_bytes()[a:a + 4], "big") for a in (16, 20))
    if r.returncode:
        raise Gagal("layar tidak bisa dibaca")
    return [{"teks": t.strip(), "kotak": [int(x * lebar), int(y * tinggi), int((x + w) * lebar), int((y + h) * tinggi)]} for t, x, y, w, h in json.loads(r.stdout)]


def ada_tulisan(pola: str, l: list[dict]) -> dict | None:
    return next((b for b in l if re.search(pola, b["teks"], re.I)), None)


def tunggu_tulisan(pola: str, kali=6) -> dict:
    for _ in range(kali):
        if b := ada_tulisan(pola, baca_gambar()):
            return b
        _tidur(1.5)
    raise Gagal(f"tulisan \"{pola}\" tidak muncul di layar")


def ketuk(b: dict, jeda=2.0):
    k = b["kotak"]
    _sh(f"input tap {(k[0] + k[2]) // 2} {(k[1] + k[3]) // 2}")
    _tidur(jeda)


def papan_ketik() -> bool:
    return "mInputShown=true" in _sh("dumpsys input_method | grep -o 'mInputShown=[a-z]*'")


def tutup_papan_ketik():
    if papan_ketik():
        _sh("input keyevent KEYCODE_BACK")
        _tidur(1.5)


def caption_hp(teks: str) -> str:
    """Caption yang bisa diketik lewat adb: huruf biasa dalam satu baris."""
    for a, b in (("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"), ("–", "-"), ("—", "-"), ("…", "...")):
        teks = teks.replace(a, b)
    return " ".join(unicodedata.normalize("NFKD", teks).encode("ascii", "ignore").decode().split())


def _rapat(s: str) -> str:
    return " ".join(s.replace("\u200b", "").replace("\ufffc", "").split())


def isi_caption(kotak, teks: str):
    """`kotak()` mengembalikan kotak caption di layar. Menunggu sampai isinya persis sama."""
    for _ in range(2):
        for _ in range(4):  # halaman yang baru terbuka masih bergeser, jadi pastikan papan ketiknya muncul
            if b := kotak():
                ketuk(b, 2)
                if papan_ketik():
                    break
            else:
                _sh("input swipe 540 900 540 1800 300")
            _tidur(1)
        else:
            raise Gagal("kotak caption tidak bisa diisi")
        for kata in re.findall(r".{1,60}(?:\s|$)|\S+", teks):  # per potong, supaya papan ketik tidak tertinggal
            _sh("input text " + shlex.quote(kata.replace(" ", "%s")))
            _tidur(0.6)
        if teks.split()[-1].startswith("#"):
            _sh("input text %s")
        for _ in range(8):
            b = kotak()
            if b and _rapat(b["teks"]) == _rapat(teks):
                tutup_papan_ketik()
                return
            _tidur(1)
        _sh("input keyevent KEYCODE_MOVE_END; input keyevent " + " ".join(["67"] * (len(teks) + 20)), t=60)
        _tidur(1)
    raise Gagal("caption di layar tidak sama dengan caption yang disetujui")


def nyalakan_label(l: list[dict], tulisan: str) -> dict | None:
    """Sakelar yang sebaris dengan tulisan label AI."""
    t = next((b for b in l if re.fullmatch(tulisan, b["teks"], re.I)), None)
    if not t:
        return None
    y = (t["kotak"][1] + t["kotak"][3]) // 2
    return min((b for b in l if b["sakelar"] and b["kotak"][1] <= y + 60 and b["kotak"][3] >= y - 60), key=lambda b: b["kotak"][2] - b["kotak"][0], default=None)


# ---------- Berkas ----------

def kirim_berkas(id_: int) -> str:
    """Salinan video dengan gambar sampul (judul dan PART) sebagai gambar pertama, karena aplikasi memakainya sebagai sampul."""
    asal = harian.berkas(id_)
    if not asal.is_file():
        raise Gagal("berkas videonya tidak ada")
    with tempfile.TemporaryDirectory() as d:
        sampul, jadi = Path(d) / "s.png", Path(d) / f"C{id_}.mp4"
        try:
            gambar = harian.sampul(id_)
        except Exception as e:  # sampul gagal tidak menghentikan posting
            gambar = None
            CATATAN.append(f"Sampul khusus tidak jadi ({type(e).__name__}), jadi sampulnya gambar dari video.")
        if gambar:
            sampul.write_bytes(gambar)
        for p in ([] if gambar else ["-ss", "1.8", "-i", str(asal), "-frames:v", "1", str(sampul)],
                  ["-i", str(asal), "-i", str(sampul), "-filter_complex", "[1:v]scale=1080:1920[s];[0:v][s]overlay=enable='lt(t,0.12)'", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(jadi)]):
            if p and subprocess.run([hp.FFMPEG, "-v", "error", "-y", *p], capture_output=True, timeout=180).returncode:
                raise Gagal("salinan video tidak bisa dibuat")
        _sh(f"mkdir -p {FOLDER}")
        hp.adb("-s", hp.ALAT, "push", str(jadi), f"{FOLDER}/C{id_}.mp4", t=120)
    _sh(f"content call --uri content://media --method scan_file --arg {FOLDER}/C{id_}.mp4")
    _tidur(1)
    m = re.findall(r"_id=(\d+)", _sh(f"content query --uri content://media/external/video/media --projection _id --where \"_display_name='C{id_}.mp4'\""))
    if not m:
        raise Gagal("video belum terbaca oleh HP")
    return f"content://media/external/video/media/{m[-1]}"


def buka(app: str, jeda: int):
    """Mulai dari keadaan bersih: dua aplikasi ditutup dulu supaya sisa draf tidak menutupi layar."""
    paket = hp_agen.APLIKASI[app]
    _sh("input keyevent KEYCODE_HOME; " + "; ".join(f"am force-stop {hp_agen.APLIKASI[a]}" for a in NAMA))
    _tidur(1)
    for _ in range(3):
        _sh(hp_agen.perintah_buka(paket))
        _tidur(jeda)
        if hp_agen._paket() == paket:
            return
    raise Gagal(f"{NAMA[app]} tidak mau terbuka")


def buka_pengunggah(app: str, uri: str):
    # Instagram yang baru dinyalakan mengabaikan kiriman ini, jadi hanya TikTok yang ditutup dulu.
    _sh("input keyevent KEYCODE_HOME" if app in ("instagram", "facebook") else f"input keyevent KEYCODE_HOME; am force-stop {hp_agen.APLIKASI[app]}")
    _tidur(1)
    data = f"-d {uri} " if app in ("threads", "youtube") else ""  # tanpa ini, izin membaca videonya tidak ikut
    _sh(f"am start -a android.intent.action.SEND {data}-t video/mp4 --eu android.intent.extra.STREAM {uri} --grant-read-uri-permission -n {PINTU[app]}")
    _tidur(8 if data else 5)


# ---------- Instagram ----------

def profil_ig(akun: str) -> int:
    """Memastikan akunnya benar dan mengembalikan jumlah posting."""
    buka("instagram", 4)
    _sh("input tap 972 2110")  # lewat titik, karena layar yang memutar video tidak bisa dibaca
    _tidur(3)
    for _ in range(6):
        l = layar()
        n, j = cari(l, "action_bar_title"), cari(l, "profile_header_familiar_post_count_value")
        if n and j:
            if n["teks"] != akun:
                raise Gagal(f"Instagram sedang memakai akun lain, bukan @{akun}")
            return int(re.sub(r"\D", "", j["teks"]) or 0)
        _tidur(1.5)
    raise Gagal("profil Instagram tidak terbaca")


LABEL_AI = r"(add |tambahkan )?(ai label|label ai)"


def pilihan(l: list[dict]) -> dict[str, dict]:
    """Sakelar yang tampil, menurut namanya. Nama diambil dari tulisan di dalam atau sebaris dengannya."""
    hasil = {}
    for b in l:
        if b["sakelar"]:
            a, c = b["kotak"][1], b["kotak"][3]
            dalam = [x["teks"] for x in l if x["teks"] and x["kotak"][0] >= b["kotak"][0] - 5 and a - 5 <= (x["kotak"][1] + x["kotak"][3]) // 2 <= c + 5]
            baris = [x["teks"] for x in l if x["teks"] and a - 20 <= (x["kotak"][1] + x["kotak"][3]) // 2 <= c]
            hasil[(dalam or baris or [f"tanpa nama {a}"])[0]] = b
    return hasil


def sakelar_ig(fb_ikut: bool = True) -> list[dict]:
    """Label AI menyala, Facebook sesuai setelan (kecuali fb_ikut=False karena FB diposting terpisah dengan link komisi), sisanya mati. Halaman bergeser setelah diketuk, jadi layar dibaca ulang tiap langkah."""
    fb = setelan().get("facebook", {})
    pola_fb = re.escape(fb["nama"]) + r", Facebook\b.*" if fb_ikut and fb.get("nyala") and fb.get("nama") else None
    _sh("input swipe 540 1700 540 1000 500")
    _tidur(1.5)
    geser = benar = 0
    for _ in range(18):
        l = layar()
        if x := cari(l, "igds_alert_dialog_primary_button"):  # pilih yang hanya berlaku untuk reel ini, bukan semua reel
            if not re.search(r"(only this reel|don.t (share|add) this reel|hanya reel ini|jangan (bagikan|tambahkan) reel ini)", x["teks"], re.I):
                raise Gagal(f"ada pertanyaan yang tidak dikenal: {x['teks'][:60]}")
            ketuk(x)
            continue
        # Bagian yang tertutup tombol Share tetap terbaca; mengetuknya berarti menekan Share. Jadi hanya yang benar-benar terlihat.
        bawah = cari(l, "share_button")
        if not bawah:
            _tidur(1.5)
            continue
        p = pilihan([b for b in l if b["kotak"][1] > 200 and b["kotak"][3] < bawah["kotak"][1] - 10])
        ai = next((n for n in p if re.fullmatch(LABEL_AI, n, re.I)), None)
        f = next((n for n in p if pola_fb and re.fullmatch(pola_fb, n)), None)
        berbagi = any(re.fullmatch(r"(your story|cerita anda)", n, re.I) for n in p)  # baris terakhir, jadi seluruh daftar terlihat
        if not ai or not berbagi:
            geser += 1
            if geser > 5:
                raise Gagal("label AI Instagram tidak ditemukan" if not ai else "pilihan berbagi Instagram tidak ditemukan")
            _sh("input swipe 540 1000 540 1300 400" if not ai else "input swipe 540 1600 540 1250 500")
            _tidur(1.5)
            continue
        salah = next((n for n in p if p[n]["nyala"] != (n in (ai, f))), None)
        if salah:
            benar = 0
            ketuk(p[salah], 2.5)
            continue
        benar += 1
        if benar == 2:  # dua kali baca berturut-turut
            if pola_fb and not f:
                CATATAN.append("Facebook belum ikut dibagikan, karena pilihannya tidak ditemukan.")
            return l
        _tidur(1)
    raise Gagal("pilihan berbagi atau label AI Instagram tidak mau sesuai")


def siap_ig(caption: str, fb_ikut: bool = True) -> dict:
    """Sampai tombol terakhir siap ditekan."""
    for _ in range(12):
        l = layar()
        if b := cari(l, "permission_deny_button", "permission_deny_and_dont_ask_again_button"):  # kamera dan mikrofon tidak diperlukan
            ketuk(b)
        elif b := cari(l, "clips_right_action_button"):
            ketuk(b, 4)
        elif b := cari(l, "clips_download_privacy_nux_button"):
            ketuk(b)
        elif cari(l, "caption_input_text_view"):
            break
        else:
            _tidur(1.5)
    else:
        raise Gagal("halaman caption Instagram tidak terbuka")
    isi_caption(lambda: cari(layar(), "caption_input_text_view"), caption)
    l = sakelar_ig(fb_ikut)
    b = cari(l, "share_button")
    if not b:
        raise Gagal("tombol bagikan Instagram tidak ada")
    return b


def tekan_ig(b: dict):
    ketuk(b, 4)
    for _ in range(4):  # pemberitahuan sekali tampil; pilih yang tidak membagikan audio ke Meta AI
        l = layar()
        if x := cari(l, "clips_original_audio_nux_sheet_turn_off_and_share_button"):
            ketuk(x, 4)
        elif cari(l, "caption_input_text_view"):
            _tidur(2)
        else:
            return
    raise Gagal("masih di halaman caption setelah tombol ditekan")


# ---------- TikTok ----------

def nilai_tt(l: list[dict]) -> int:
    """Naik bila ada video baru: petaknya bertambah, atau (bila layar sudah penuh) petak pertama berganti ke yang tontonannya lebih sedikit."""
    t = next((b["teks"] for b in l if b["id"] == "tv_play_count"), "0")
    m = re.match(r"([\d.,]+)\s*([KMB]?)", t.upper())
    tonton = 0 if not m else int(float(m[1].replace(",", ".")) * {"K": 1e3, "M": 1e6, "B": 1e9}[m[2]]) if m[2] else int(re.sub(r"\D", "", m[1]))
    return sum(b["id"] == "cover" for b in l) * 10**12 - tonton


def profil_tt(akun: str) -> int:
    buka("tiktok", 7)
    _sh("input tap 972 2110")
    _tidur(4)
    for i in range(4):
        l = layar()
        nama = next((n for b in l if re.fullmatch(r"@[\w.]+", n := _rapat(b["teks"]))), None)  # TikTok menempelkan gambar kode QR di belakang namanya
        if nama == f"@{akun}":
            return nilai_tt(l)
        if nama:
            raise Gagal(f"TikTok di HP memakai akun {nama}, sedangkan kantor mencatat @{akun}. Bila akunnya memang itu: /hp posting akun tiktok {nama[1:]}")
        _sh("input keyevent KEYCODE_BACK")  # menutup pemberitahuan
        _tidur(2)
        if i:
            _sh("input tap 972 2110")
            _tidur(3)
    raise Gagal("profil TikTok tidak terbaca")


def siap_tt(caption: str) -> dict:
    ketuk(tunggu("Video"), 5)
    ketuk(tunggu("Next", "Berikutnya", "Selanjutnya"), 4)
    tunggu("Post", "Posting")

    def kotak():
        return next((b for b in layar() if b["kelas"].endswith("EditText")), None)
    isi_caption(kotak, caption)
    if not any(b["teks"] in ("Everyone can view this post", "Semua orang dapat melihat postingan ini") for b in layar()):
        raise Gagal("posting TikTok tidak disetel untuk semua orang")
    more = [b for b in layar() if b["teks"] in ("More", "Lainnya")]
    if not more:
        raise Gagal("menu label AI TikTok tidak ada")
    ketuk(more[0], 2.5)
    pola = r"(ai-generated content|konten (buatan|yang dihasilkan) ai)"
    s = nyalakan_label(layar(), pola)
    if s and not s["nyala"]:
        ketuk(s)
        if b := cari(layar(), "Turn on", "Aktifkan", "Nyalakan"):
            ketuk(b)
    s = nyalakan_label(layar(), pola)
    if not s or not s["nyala"]:
        raise Gagal("label AI TikTok tidak bisa dinyalakan")
    _sh("input keyevent KEYCODE_BACK")
    _tidur(2)
    l = layar()
    k, b = next((x for x in l if x["kelas"].endswith("EditText")), None), cari(l, "Post", "Posting")
    if not k or _rapat(k["teks"]) != _rapat(caption) or not b:
        raise Gagal("halaman posting TikTok berubah")
    return b


def tekan_tt(b: dict):
    ketuk(b, 5)
    for _ in range(3):
        l = layar()
        if x := cari(l, "Post now", "Posting sekarang"):
            ketuk(x, 5)
        elif any(x["kelas"].endswith("EditText") for x in l):
            _tidur(3)
        else:
            return
    raise Gagal("masih di halaman posting setelah tombol ditekan")


# ---------- Facebook ----------

def _teks(l: list[dict], pola: str) -> dict | None:
    return next((b for b in l if re.fullmatch(pola, b["teks"], re.I | re.S)), None)


def terlihat_fb(akun: str, caption: str) -> bool:
    """Reel terbaru di profil memuat caption ini. Sekaligus memastikan akunnya benar."""
    buka("facebook", 7)
    for _ in range(6):  # letak menunya berubah-ubah, jadi dicari menurut nama
        if b := _teks(layar(), r"(Profile|Profil), tab \d.*"):
            ketuk(b, 5)
            break
        _tidur(1.5)
    else:
        raise Gagal("menu profil Facebook tidak ditemukan")
    for _ in range(3):
        l = layar()
        if cari(l, akun) and (r := cari(l, "Reels", "Reel")):
            break
        _tidur(2)
    else:
        raise Gagal(f"profil Facebook {akun} tidak terbaca")
    ketuk(r, 5)
    l = layar()
    petak = cari(l, "Create reel", "Buat reel")
    if not petak:
        raise Gagal("daftar Reels Facebook tidak terbaca")
    y = (petak["kotak"][1] + petak["kotak"][3]) // 2
    _sh(f"input tap 540 {min(y, 2050)}")  # petak pertama di sebelah "Create reel" adalah yang terbaru
    _tidur(5)
    awal = _rapat(caption)[:50]
    for _ in range(3):
        if any(awal in _rapat(b["teks"]) for b in layar()):
            return True
        _sh("input tap 540 700")  # menjeda video supaya layar bisa dibaca
        _tidur(2)
    return False


def pasang_link(link: str, nama: str):
    """Kolom resmi Facebook untuk link komisi. Pratinjaunya harus produk yang sama."""
    s = _toko()
    ketuk(tunggu("Add affiliate link"), 4)
    ketuk(tunggu("Create custom link"), 3)

    def kolom(nama_kolom):  # tulisan kecil dan kotaknya bernama sama; kotaknya yang terbesar
        cocok = [b for b in layar() if b["teks"].rstrip(", ") == nama_kolom]
        if not cocok:
            raise Gagal(f"kolom {nama_kolom} di formulir link Facebook tidak ada")
        return max(cocok, key=lambda b: (b["kotak"][2] - b["kotak"][0]) * (b["kotak"][3] - b["kotak"][1]))
    pendek = " ".join([k for k in caption_hp(nama).split("|")[-1].split() if not re.search(r"\d", k)][:5])[:40].strip() or "Lihat produk"  # tanpa nama toko dan angka
    ketuk(kolom("URL"), 1.5)
    _sh("input text " + shlex.quote(link))
    _tidur(5)  # pratinjau muncul dan menggeser kolom di bawahnya
    ketuk(kolom("Link name (optional)"), 1.5)
    _sh("input text " + shlex.quote(pendek.replace(" ", "%s")))
    _tidur(2)
    l = layar()
    if not cari(l, link) or not cari(l, pendek):
        raise Gagal("isian link affiliate Facebook tidak sama")
    if not any(s.mirip(nama, b["teks"]) for b in l if b["teks"] != pendek):
        raise Gagal("pratinjau link Facebook bukan produk yang disetujui")
    ketuk(tunggu("Save"), 4)
    tunggu("Product added")
    ketuk(tunggu("Save"), 4)
    tunggu("Share now")


def siap_fb(caption: str, akun: str, link: str, nama: str) -> dict:
    for _ in range(8):
        if "InspirationCameraActivity" in _sh("dumpsys window | grep mCurrentFocus=W"):
            break
        _tidur(2)
    else:
        raise Gagal("pengunggah Reels Facebook tidak terbuka")
    _tidur(3)
    _sh("input tap 988 2005")  # Next; layar ini memutar video, jadi tidak bisa dibaca
    _tidur(4)
    tunggu("New reel")
    l = layar()
    if not cari(l, akun):
        raise Gagal(f"Facebook sedang memakai akun lain, bukan {akun}")
    if not _teks(l, r"Who can see this reel\?, Public"):
        raise Gagal("posting Facebook tidak disetel untuk semua orang")
    isi_caption(lambda: next((b for b in layar() if b["kelas"].endswith(("EditText", "AutoCompleteTextView"))), None), caption)
    for _ in range(4):
        if (b := cari(layar(), "Add affiliate link")) and b["kotak"][3] < 1850:
            break
        _sh("input swipe 700 1650 700 700 600")  # jauh dari tombol Share now
        _tidur(2)
    else:
        raise Gagal("pilihan link affiliate Facebook tidak ditemukan")
    pasang_link(link, nama)
    geser = 0
    for _ in range(12):
        l = layar()
        bagikan = cari(l, "Share now")
        ai, iklan = _teks(l, r"Add AI label, .+"), _teks(l, r"Boost reel, (on|off)")
        if not (bagikan and ai and iklan and ai["kotak"][3] < bagikan["kotak"][1] - 20):
            geser += 1
            if geser > 5:
                raise Gagal("label AI Facebook tidak ditemukan")
            _sh("input swipe 700 1500 700 1000 500")
            _tidur(2)
            continue
        if iklan["nyala"]:
            ketuk(iklan, 3)
        elif not ai["nyala"]:
            ketuk(ai, 3)
        elif not _teks(l, r"Sharing to Instagram, Off") and _teks(l, r"Sharing to Instagram, .+"):
            raise Gagal("Facebook ingin ikut membagikan ke Instagram")
        elif not any(b["teks"].startswith("Add affiliate link, ") for b in l):
            raise Gagal("link affiliate tidak terpasang")
        else:
            return bagikan
    raise Gagal("label AI atau pilihan posting Facebook tidak mau sesuai")


def tekan_fb(b: dict):
    ketuk(b, 6)
    for _ in range(4):
        if "UnifiedShareSheetActivity" not in _sh("dumpsys window | grep mCurrentFocus=W"):
            return
        _tidur(3)
    raise Gagal("masih di halaman posting setelah tombol ditekan")


# ---------- Threads ----------

def terlihat_th(akun: str, caption: str) -> bool:
    """Posting dengan caption ini ada di bagian atas profil. Sekaligus memastikan akunnya benar."""
    buka("threads", 6)
    for _ in range(5):
        if b := cari(layar(), "Profile", "Profil"):
            ketuk(b, 5)
            break
        _tidur(1.5)
    else:
        raise Gagal("menu profil Threads tidak ditemukan")
    awal = _rapat(caption)[:40]
    for i in range(3):
        l = layar()
        if not i and not (cari(l, akun) and _teks(l, r"(Edit profile|Edit profil)")):
            raise Gagal(f"Threads tidak sedang memakai akun @{akun}")
        if any(_rapat(b["teks"]).startswith(awal) for b in l):
            return True
        _sh("input swipe 540 1700 540 900 500")
        _tidur(2)
    return False


def siap_th(caption: str, akun: str) -> dict:
    tunggu("New thread", "Utas baru")
    if not cari(layar(), akun):
        raise Gagal(f"Threads tidak sedang memakai akun @{akun}")

    def kotak():
        return next((b for b in layar() if b["kelas"].endswith("EditText") or b["teks"] == "What\u2019s new?" and b["kelas"].endswith("View")), None)
    isi_caption(kotak, caption)
    if b := cari(layar(), "Dismiss typeahead"):  # saran tagar menutupi tombol Post
        ketuk(b)
    for _ in range(3):
        ketuk(tunggu("More options", "Opsi lainnya"), 3)
        l = layar()
        if _teks(l, r"(remove ai label|hapus label ai)"):
            _sh("input keyevent KEYCODE_BACK")
            _tidur(2)
            break
        if not (b := _teks(l, LABEL_AI)):
            raise Gagal("label AI Threads tidak ditemukan")
        ketuk(b, 3)
    else:
        raise Gagal("label AI Threads tidak mau menyala")
    l = layar()
    b = cari(l, "Post", "Posting")
    if not b or not any(_rapat(caption) in _rapat(x["teks"]) for x in l):
        raise Gagal("halaman posting Threads berubah")
    return b


def tekan_th(b: dict):
    ketuk(b, 6)
    for _ in range(4):
        if not cari(layar(), "New thread", "Utas baru"):
            return
        _tidur(3)
    raise Gagal("masih di halaman posting setelah tombol ditekan")


# ---------- YouTube Shorts ----------

def judul_yt(h: dict) -> str:
    """Judul Shorts paling banyak 100 huruf. Cerita bersambung diawali PART supaya sambungannya mudah dicari."""
    judul = caption_hp(h["judul"])
    if h["jenis"] == "cerita" and h.get("bagian"):
        judul = f"PART {h['bagian']} | {harian.SERI}: {judul}"
    judul = judul[:95].rstrip()
    for t in re.findall(r"#\w+", caption_hp(h["caption"])):
        if len(judul) + len(t) + 1 <= 98:
            judul += " " + t
    return judul


def terlihat_yt(akun: str, judul: str) -> bool:
    """Dari halaman channel yang terbuka untuk umum, jadi yang terbaca memang sudah tayang."""
    try:
        r = urllib.request.Request(LINK["youtube"].format(akun), headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/140 Safari/537.36", "Accept-Language": "id"})
        with urllib.request.urlopen(r, timeout=25) as b:
            isi = b.read(4_000_000).decode("utf-8", "replace")
    except OSError:
        raise Gagal("channel YouTube tidak terbaca") from None
    if '"externalId"' not in isi:
        raise Gagal("channel YouTube tidak terbaca")
    daftar = [_rapat(caption_hp(html.unescape(json.loads(f'"{t}"')))) for t in re.findall(r'"accessibilityText":"((?:[^"\\]|\\.)*)"', isi)]
    return any(t.startswith(_rapat(judul.split(" #")[0])) for t in daftar)


def siap_yt(judul: str, akun: str) -> dict:
    ketuk(tunggu("shorts_post_bottom_button"), 6)
    tunggu("upload_bottom_button")
    if not ada_tulisan(re.escape(akun), baca_gambar()):
        raise Gagal(f"YouTube tidak sedang memakai channel @{akun}")
    ketuk(tunggu("Edit thumbnail"), 5)  # tanpa ini YouTube memilih gambar acak; pilihan awalnya gambar pertama, yaitu sampul
    ketuk(tunggu("edit_thumbnail_done"), 4)
    tunggu("upload_bottom_button")
    isi_caption(lambda: next((b for b in layar() if b["kelas"].endswith("EditText")), None), judul)
    ketuk(tunggu_tulisan(r"^\W*select audience"), 4)
    ketuk(tunggu_tulisan(r"no, it.s not made for kids"), 4)
    if not cari(layar(), "upload_bottom_button"):
        _sh("input keyevent KEYCODE_BACK")
        _tidur(2)
    l = baca_gambar()
    if not ada_tulisan(r"no, it.s not made for kids", l):
        raise Gagal("pilihan penonton YouTube tidak tersimpan")
    if not ada_tulisan(r"^\W*public$", l):
        raise Gagal("posting YouTube tidak disetel untuk umum")
    ketuk(tunggu("Show more", "Tampilkan lebih banyak"), 4)
    _sh("input swipe 540 1700 540 700 500")
    _tidur(2)
    ketuk(tunggu_tulisan(r"a[il1] use, tags"), 4)
    ketuk(tunggu_tulisan(r"a[il1] use$"), 4)
    ketuk(tunggu_tulisan(r"^\W*\w?\W*[yv]es$"), 3)
    _sh("input keyevent KEYCODE_BACK")
    _tidur(2)
    l = baca_gambar()
    if not ada_tulisan(r"a[il1] use$", l) or not ada_tulisan(r"^yes$", l):
        raise Gagal("label AI YouTube tidak mau menyala")
    _sh("input keyevent KEYCODE_BACK")
    _tidur(2)
    return tunggu("upload_bottom_button")


def tekan_yt(b: dict):
    ketuk(b, 6)
    for _ in range(4):
        if not cari(layar(), "upload_bottom_button"):
            return
        _tidur(3)
    raise Gagal("masih di halaman posting setelah tombol ditekan")


# ---------- Pekerjaan ----------

ALUR = {"instagram": (profil_ig, siap_ig, tekan_ig), "tiktok": (profil_tt, siap_tt, tekan_tt), "facebook": (terlihat_fb, siap_fb, tekan_fb),
        "threads": (terlihat_th, siap_th, tekan_th), "youtube": (terlihat_yt, siap_yt, tekan_yt)}


def coba(id_: int, app: str, akun: str, kering: bool = False) -> str:
    """Satu posting. `kering` berhenti tepat sebelum tombol terakhir."""
    profil, siap, tekan = ALUR[app]
    h = harian.ambil(id_)
    if h["status"] not in ("disetujui", "tayang"):
        raise Gagal("kontennya tidak lagi berstatus disetujui")
    caption = caption_hp(h["caption"])
    if app == "facebook":
        with inti.buka() as db:
            if inti.ambil(db, "produk", h["produk_id"])["status"] != "disetujui":
                raise Gagal("produknya sudah ditolak")
        tambahan = (akun, *_toko().link_produk(h["produk_id"]))
        if profil(akun, caption) and not kering:
            raise Gagal("video dengan caption ini sudah ada di profil")
        tampil = lambda: profil(akun, caption)
    else:
        if h.get("produk_id"):
            with inti.buka() as db:
                p = db.execute("SELECT link_aff FROM produk WHERE id=?", (h["produk_id"],)).fetchone()
                if p and p["link_aff"] and p["link_aff"] not in caption:
                    caption = f"{caption} Link produk: {p['link_aff']}"
        if app in ("threads", "youtube"):
            caption = judul_yt(h) if app == "youtube" else caption if len(caption) <= 480 else caption[:480].rsplit(" ", 1)[0]
            if profil(akun, caption) and not kering:
                raise Gagal("video dengan caption ini sudah ada di profil")
            return _jalankan(id_, app, siap, tekan, caption, (akun,), lambda: profil(akun, caption), kering)
        fb_terpisah = app == "instagram" and harian.jualan(h) and bool(setelan().get("facebook", {}).get("nyala"))
        tambahan = (False,) if fb_terpisah else ()
        sebelum = profil(akun)
        tampil = lambda: profil(akun) > sebelum
    return _jalankan(id_, app, siap, tekan, caption, tambahan, tampil, kering)


def _jalankan(id_: int, app: str, siap, tekan, caption: str, tambahan: tuple, tampil, kering: bool) -> str:
    buka_pengunggah(app, kirim_berkas(id_))
    b = siap(caption, *tambahan)
    if kering:
        return "siap"
    tandai(id_, app, "ditekan")  # sejak baris ini tidak ada pengulangan otomatis
    tekan(b)
    lama = app == "threads"  # memeriksa profil menutup aplikasinya, dan itu memotong unggahan Threads yang belum selesai
    _tidur(90 if lama else 25)  # menunggu unggahan
    for _ in range(12 if app == "youtube" else 4):  # YouTube memproses videonya dulu
        try:
            if tampil():
                return "tayang"
        except Gagal:
            pass
        _tidur(60 if lama else 20)
    return "ditekan"


def kerjakan(d: dict, kirim):
    id_, app = d["harian"], d["app"]
    s = setelan()
    akun = s["akun"].get(app) if app != "facebook" else s.get("facebook", {}).get("nyala") and s["facebook"].get("nama")
    with inti.buka() as db:
        r = db.execute("SELECT status FROM posting WHERE harian_id=? AND app=?", (id_, app)).fetchone()
    if not r or r[0] != "antri":
        return
    if not s["nyala"] or not akun:
        return tandai(id_, app, "gagal", "posting otomatis dimatikan")
    if hp.status()["tersambung"] and dipakai_orang():
        raise Sibuk("HP sedang dipakai orang")
    tandai(id_, app, "jalan")
    hasil, galat = "", ""
    for _ in range(2):
        (inti.rumah() / "denyut").touch()
        CATATAN.clear()
        try:
            with pakai_hp():
                hasil = coba(id_, app, akun)
            break
        except Exception as e:
            galat = str(e) if isinstance(e, (Gagal, Sibuk, inti.Salah)) else type(e).__name__
            with inti.buka() as db:
                if db.execute("SELECT status FROM posting WHERE harian_id=? AND app=?", (id_, app)).fetchone()[0] == "ditekan":
                    hasil = "ditekan"
                    break
    if hasil == "tayang":
        tandai(id_, app, "tayang")
        with inti.ubah() as db:
            db.execute("UPDATE harian SET status='tayang',url_post=COALESCE(NULLIF(url_post,''),?) WHERE id=?", (LINK[app].format(akun), id_))
        fb = s.get("facebook", {})
        hp._catat(f"C{id_} diposting ke {NAMA[app]}")
        h_info = harian.ambil(id_)
        fb_ikut_ig = app == "instagram" and fb.get("nyala") and not harian.jualan(h_info) and not CATATAN
        ket_link = " dengan link komisi" if app == "facebook" else (" dengan link produk" if h_info.get("produk_id") else "")
        teks = f"✅ C{id_} sudah tayang di {NAMA[app]} {'' if app == 'facebook' else '@'}{akun}{ket_link}, dengan label AI" + (f" dan dibagikan ke Facebook {fb['nama']}" if fb_ikut_ig else "") + f".\n{LINK[app].format(akun)}" + "".join(f"\n⚠️ {c}" for c in CATATAN)
    elif hasil == "ditekan":
        tandai(id_, app, "ditekan", galat or "posting belum terlihat di profil")
        teks = f"⚠️ C{id_}: tombol posting {NAMA[app]} sudah ditekan, tetapi videonya belum terlihat di profil @{akun}. Tolong cek di HP. Saya tidak mengulang supaya tidak dobel."
    else:
        tandai(id_, app, "gagal", galat)
        with inti.ubah() as db:  # videonya tetap tersedia untuk diposting sendiri
            inti.antre(db, f"paket:C{id_}", "harian_paket", {"harian": id_})
        teks = f"⚠️ C{id_} belum diposting ke {NAMA[app]}: {galat}. Tombol posting belum ditekan.\nCoba lagi: /hp posting C{id_}"
    kirim("sosmed", teks)


def perintah(p: list[str]) -> str | None:
    if p[:1] != ["posting"]:
        return None
    if p[1:] in (["mati"], ["nyala"]):
        atur(p[1] == "nyala")
        return "Konten yang di-/setuju langsung diposting HP: produk ke Facebook dengan link komisi, lainnya ke semua akun." if p[1] == "nyala" else "Posting otomatis dimatikan. Yang sudah masuk antrean juga batal. Nyalakan lagi: /hp posting nyala"
    if p[1:2] == ["facebook"] and p[2:] in (["mati"], ["nyala"]):
        if not setelan().get("facebook", {}).get("nama"):
            raise inti.Salah("Nama profil Facebook belum disetel. Minta Claude memasangnya.")
        atur(facebook={"nyala": p[2] == "nyala"})
        return "Posting berikutnya ikut ke Facebook, termasuk konten produk." if p[2] == "nyala" else "Posting berikutnya tidak dibagikan ke Facebook."
    if p[1:2] == ["akun"] and len(p) == 4:
        return ganti_akun(p[2], p[3])
    if len(p) == 2 and (m := re.fullmatch(r"c(\d{1,9})", p[1])):
        return minta(int(m[1]))
    raise inti.Salah("Pilihan: /hp posting C1, /hp posting mati, /hp posting nyala, /hp posting facebook mati, /hp posting facebook nyala, /hp posting akun tiktok NAMA")
