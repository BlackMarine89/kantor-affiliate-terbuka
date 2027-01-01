"""Jembatan HP Samsung ke kantor affiliate, lewat Wi-Fi debugging.

Batasnya disengaja: hanya membaca status, membuka link produk, dan menampilkan caption yang sudah disetujui.
Agen memakai HP lewat hp_agen.py. Layar bisa dilihat di dashboard atas izin Rekan (26 Desember 2026), hanya saat diminta; gambarnya tidak disimpan.
Sejak 27 Desember 2026 layar itu juga bisa dikendalikan orang dari dashboard (kendali), hanya dari perangkat yang terdaftar. `/hp layar mati` di Telegram menutupnya.
Cara meneruskan lewat Wi-Fi berasal dari ~/hp-samsung-wifi.command: router tidak meneruskan LAN ke HP.
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import shlex
import socket
import struct
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

if __package__:
    from . import inti
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import inti

ADB, SERIAL, WIFI, PORT = "/opt/homebrew/bin/adb", "NOMOR_SERI_HP", "en1", 51555
ALAT = f"127.0.0.1:{PORT}"
IP_BOUND_IF = 25
APLIKASI = {"shopee": "com.shopee.id", "tiktok": "com.ss.android.ugc.trill"}


def sentuh() -> Path:
    """Waktu berkas ini = kapan kantor terakhir menyentuh layar, untuk membedakannya dari sentuhan orang. Dipakai bersama semua proses."""
    return inti.rumah() / "hp-sentuh"


def _berkas_pakai() -> Path:
    return inti.rumah() / "hp-pakai.json"


def pemakaian() -> dict:
    """Status live siapa yang sedang memakai HP Samsung dan prosesnya apa."""
    if dikendalikan(20):
        try:
            mulai = (inti.rumah() / "hp-orang").stat().st_mtime
        except OSError:
            mulai = time.time()
        return {"aktif": True, "siapa": "Manusia (Dashboard)", "proses": "Kendali layar langsung lewat dashboard", "mulai": mulai}
    try:
        d = json.loads(_berkas_pakai().read_text())
        pid = int(d.get("pid") or 0)
        mulai = float(d.get("mulai") or 0)
        hidup = False
        if pid > 0:
            try:
                os.kill(pid, 0)
                hidup = True
            except OSError:
                hidup = False
        if hidup and time.time() - mulai < 900:
            return {"aktif": True, "siapa": str(d.get("siapa") or "Kantor"), "proses": str(d.get("proses") or "Menggunakan HP"), "mulai": mulai}
    except (OSError, ValueError, TypeError):
        pass
    return {"aktif": False, "siapa": "Tidak ada", "proses": "HP kosong dan siap dipakai", "mulai": None}


@contextmanager
def giliran(tunggu: float = 5, siapa: str = "", proses: str = ""):
    """Satu pemakai HP pada satu waktu, juga antarproses (bot dan dashboard). Lepas sendiri bila prosesnya mati."""
    with open(inti.rumah() / "hp-giliran", "w") as f:
        habis = time.time() + tunggu
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() >= habis:
                    raise inti.Salah("HP sedang dipakai kantor, misalnya untuk memposting. Tunggu sampai selesai.") from None
                time.sleep(0.2)
        bf = _berkas_pakai()
        try:
            tmp = bf.with_suffix(".tmp")
            tmp.write_text(json.dumps({"siapa": siapa or "Kantor", "proses": proses or "Menggunakan HP", "mulai": time.time(), "pid": os.getpid()}, ensure_ascii=False))
            tmp.replace(bf)
        except OSError:
            pass
        try:
            yield
        finally:
            try:
                bf.unlink(missing_ok=True)
            except OSError:
                pass


def dikendalikan(detik: float) -> bool:
    """Ada orang yang mengendalikan HP lewat dashboard dalam sekian detik terakhir."""
    f = inti.rumah() / "hp-orang"
    return f.exists() and time.time() - f.stat().st_mtime < detik


def adb(*a, t=12) -> str:
    try:
        r = subprocess.run([ADB, *a], capture_output=True, text=True, timeout=t)
        return (r.stdout + r.stderr).strip()
    except (subprocess.TimeoutExpired, OSError):
        return ""
    finally:
        if any(re.search(r"\binput (tap|swipe|text|keyevent)\b", x) for x in a):
            sentuh().touch()


def berkas() -> Path:
    return inti.rumah() / "hp.json"


def status() -> dict:
    """Status terakhir dari jembatan. Dianggap putus bila tidak diperbarui lebih dari 60 detik."""
    try:
        s = json.loads(berkas().read_text())
    except (OSError, ValueError):
        return {"tersambung": False, "keterangan": "jembatan HP belum berjalan"}
    if time.time() - s.get("waktu", 0) > 60:
        return s | {"tersambung": False, "keterangan": "jembatan HP berhenti"}
    return s


def tulis(**s):
    t = berkas().with_suffix(".tmp")
    t.write_text(json.dumps(s | {"waktu": time.time()}))
    t.replace(berkas())


def _shell(*perintah) -> str:
    if not status()["tersambung"]:
        raise inti.Salah("HP tidak tersambung. Nyalakan Wireless debugging di HP dan pastikan Wi-Fi sama dengan Mac.")
    # Semua bagian dikutip, karena adb menyerahkannya ke shell HP.
    hasil = adb("-s", ALAT, "shell", " ".join(shlex.quote(p) for p in perintah))
    if not hasil or re.search(r"\b(Error|Exception)\b", hasil):
        raise inti.Salah("HP tidak bisa menjalankan permintaan itu.")
    return hasil


def _catat(isi: str):
    with inti.ubah() as db:
        db.execute("INSERT INTO kejadian_hp(isi,waktu) VALUES(?,?)", (isi, inti.kini()))


def kejadian() -> list[dict]:
    with inti.buka() as db:
        return [dict(r) for r in db.execute("SELECT isi,waktu FROM kejadian_hp ORDER BY id DESC LIMIT 8")]


def buka_produk(id_: int) -> str:
    with inti.buka() as db:
        p = inti.ambil(db, "produk", id_)
    inti.periksa_url(p["url"])
    paket = APLIKASI.get(p["marketplace"])
    _shell("am", "start", "-a", "android.intent.action.VIEW", "-d", p["url"], *(["-p", paket] if paket else []))
    _catat(f"P{id_} {p['nama'][:80]} dibuka")
    return f"P{id_} dibuka di HP."


def tampilkan_caption(id_: int) -> str:
    with inti.buka() as db:
        k = inti.ambil(db, "konten", id_)
    if k["status"] != "disetujui":
        raise inti.Salah(f"Hanya konten yang sudah disetujui yang dikirim ke HP (status K{id_}: {k['status']}).")
    _shell("am", "start", "-a", "android.intent.action.SEND", "-t", "text/plain", "--es", "android.intent.extra.TEXT", k["caption"])
    _catat(f"Caption K{id_} ditampilkan")
    return f"Caption K{id_} muncul di menu bagikan HP. Pilih Salin, lalu tempel saat memposting."


# ---------- Layar: dilihat dan dikendalikan orang dari dashboard ----------

FFMPEG = "/opt/homebrew/bin/ffmpeg"
_kunci_layar, _layar = threading.Lock(), {"waktu": 0.0, "isi": b"", "catat": 0.0, "ukuran": (0, 0), "kendali": 0.0}


def layar_boleh() -> bool:
    with inti.buka() as db:
        r = db.execute("SELECT nilai FROM setelan WHERE kunci='layar'").fetchone()
    return r is None or r[0] == "nyala"


def atur_layar(nyala: bool):
    with inti.ubah() as db:
        db.execute("INSERT OR REPLACE INTO setelan VALUES('layar',?)", ("nyala" if nyala else "mati",))


def _potret() -> bytes:
    """PNG layar, atau kosong bila layar mati. Tidak membangunkan HP."""
    try:
        return subprocess.run([ADB, "-s", ALAT, "exec-out", "dumpsys power 2>/dev/null | grep mWakefulness=Awake >/dev/null && screencap -p 2>/dev/null"],
                              capture_output=True, timeout=12).stdout
    except (subprocess.TimeoutExpired, OSError):
        raise inti.Salah("HP terlalu lama menjawab. Mencoba lagi.") from None


def layar() -> bytes:
    """JPEG layar saat ini. Beberapa penonton berbagi satu potret."""
    if not layar_boleh():
        raise inti.Salah("Tampilan layar dimatikan lewat Telegram. Nyalakan lagi: /hp layar nyala")
    if not status()["tersambung"]:
        raise inti.Salah("HP tidak tersambung.")
    with _kunci_layar:
        if time.time() - _layar["waktu"] < 0.5:
            return _layar["isi"]
        png = _potret()
        if not png.startswith(b"\x89PNG"):
            raise inti.Salah("Layar HP sedang mati atau terkunci.")
        try:
            isi = subprocess.run([FFMPEG, "-v", "error", "-f", "png_pipe", "-i", "-", "-vf", "scale=540:-2", "-frames:v", "1", "-q:v", "5", "-f", "mjpeg", "-"],
                                 input=png, capture_output=True, timeout=10).stdout
        except (subprocess.TimeoutExpired, OSError):
            isi = b""
        if not isi:
            raise inti.Salah("Gambar layar tidak bisa dibuat.")
        if time.time() - _layar["catat"] > 600:
            _catat("Layar dilihat dari dashboard")
            _layar["catat"] = time.time()
        _layar.update(waktu=time.time(), isi=isi, ukuran=struct.unpack(">II", png[16:24]))
        return isi


TOMBOL = {"kembali": "KEYCODE_BACK", "beranda": "KEYCODE_HOME", "aplikasi": "KEYCODE_APP_SWITCH", "bangun": "KEYCODE_WAKEUP", "hapus": "KEYCODE_DEL", "enter": "KEYCODE_ENTER"}


def kendali(d: dict, nama: str) -> str:
    """Satu sentuhan orang dari dashboard. Letak dikirim sebagai pecahan 0-1 dari gambar yang sedang dilihat. Teks yang diketik tidak dicatat."""
    if not layar_boleh():
        raise inti.Salah("Tampilan layar dimatikan lewat Telegram. Nyalakan lagi: /hp layar nyala")
    if not status()["tersambung"]:
        raise inti.Salah("HP tidak tersambung.")
    aksi = d.get("aksi")

    def titik(*n):
        if time.time() - _layar["waktu"] > 20:
            raise inti.Salah("Gambar layar belum terbaru. Tunggu gambarnya tampil, lalu ulangi.")
        v = [d.get(x) for x in n]
        if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 1 for x in v):
            raise inti.Salah("Letak sentuhan tidak dikenali.")
        return [min(int(x * _layar["ukuran"][i % 2]), _layar["ukuran"][i % 2] - 1) for i, x in enumerate(v)]
    if aksi == "ketuk":
        p = "input tap {} {}".format(*titik("x", "y"))
    elif aksi == "geser":
        ms = d.get("ms")
        ms = max(80, min(int(ms), 3000)) if isinstance(ms, (int, float)) and ms == ms and abs(ms) < 1e6 else 300
        p = "input swipe {} {} {} {} {}".format(*titik("x", "y", "x2", "y2"), ms)
    elif aksi == "tombol" and isinstance(d.get("isi"), str) and d["isi"] in TOMBOL:
        p = "input keyevent " + TOMBOL[d["isi"]]
    elif aksi == "ketik":
        teks = d.get("isi")
        if not isinstance(teks, str) or not re.fullmatch(r"[ -~]{1,300}", teks):
            raise inti.Salah("Teks paling banyak 300 huruf biasa dalam satu baris, tanpa emoji.")
        p = "input text " + shlex.quote(teks.replace("%s", "% s").replace(" ", "%s"))
    else:
        raise inti.Salah("Aksi tidak dikenali.")
    with giliran(1, siapa=f"Manusia ({nama})", proses=f"Kendali layar ({aksi})"):
        (inti.rumah() / "hp-orang").touch()
        # Tidak lewat adb() di atas: sentuhan ini milik orang, jadi agen harus menunggu, bukan menganggapnya miliknya.
        try:
            r = subprocess.run([ADB, "-s", ALAT, "shell", p], capture_output=True, text=True, timeout=12)
        except (subprocess.TimeoutExpired, OSError):
            raise inti.Salah("HP terlalu lama menjawab. Lihat layarnya dulu sebelum mengulang.") from None
        if r.returncode:
            raise inti.Salah("HP tidak menerima sentuhan itu.")
    _layar["waktu"] = min(_layar["waktu"], time.time() - 0.5)  # gambar berikutnya diambil baru
    if time.time() - _layar["kendali"] > 600:
        _catat(f"Layar dikendalikan {nama} dari dashboard")
        _layar["kendali"] = time.time()
    return ""


# ---------- Layanan ----------

class Jembatan:
    def __init__(self):
        self.tujuan = None

    def dial(self):
        s = socket.socket()
        try:
            s.setsockopt(socket.IPPROTO_IP, IP_BOUND_IF, socket.if_nametoindex(WIFI))
            s.settimeout(6)
            s.connect(self.tujuan)
            s.settimeout(None)
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            return s
        except BaseException:
            s.close()
            raise

    @staticmethod
    def pipa(a, b):
        try:
            while d := a.recv(65536):
                b.sendall(d)
        except OSError:
            pass
        for x in (a, b):
            try:
                x.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def layani(self, srv):
        while True:
            c, _ = srv.accept()
            try:
                p = self.dial()
            except (OSError, TypeError):
                c.close()
                continue
            for x, y in ((c, p), (p, c)):
                threading.Thread(target=self.pipa, args=(x, y), daemon=True).start()

    def cari(self) -> bool:
        m = re.search(SERIAL + r"\S*\s+_adb-tls-connect\S*\s+([\d.]+):(\d+)", adb("mdns", "services"))
        if m:
            self.tujuan = (m[1], int(m[2]))
        return bool(m)

    def putaran(self):
        if adb("-s", ALAT, "get-state") != "device":
            adb("disconnect", ALAT)
            if not self.cari():
                return tulis(tersambung=False, keterangan="HP tidak ditemukan; cek Wireless debugging dan Wi-Fi")
            try:
                self.dial().close()
            except OSError as e:
                return tulis(tersambung=False, keterangan=f"HP tidak terjangkau lewat Wi-Fi Mac ({e.strerror or type(e).__name__})")
            adb("connect", ALAT)
            if adb("-s", ALAT, "get-state") != "device":
                return tulis(tersambung=False, keterangan="HP belum mengizinkan Mac ini")
        info = adb("-s", ALAT, "shell", "getprop ro.serialno; getprop ro.product.model; getprop ro.build.version.release; "
                   "dumpsys battery | grep -E '^ *(level|temperature|(AC|USB|Wireless|Dock) powered):'").split("\n")
        d = dict(re.findall(r"^\s*([\w ]+): (\S+)", "\n".join(info[3:]), re.M))
        if "level" not in d or info[0].strip() != SERIAL:
            return tulis(tersambung=False, keterangan="jawaban HP tidak sesuai")
        tulis(tersambung=True, keterangan="tersambung lewat Wi-Fi", model=info[1].strip(), baterai=int(d["level"]), android=info[2].strip(),
              mengisi="true" in d.values(), suhu=int(d.get("temperature") or 0) / 10)

    def jalan(self):
        srv = socket.socket()
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", PORT))
        srv.listen(8)
        threading.Thread(target=self.layani, args=(srv,), daemon=True).start()
        while True:
            try:
                self.putaran()
            except Exception as e:
                tulis(tersambung=False, keterangan=f"gangguan jembatan: {type(e).__name__}")
            time.sleep(20)


if __name__ == "__main__":
    inti.siapkan()
    Jembatan().jalan()
