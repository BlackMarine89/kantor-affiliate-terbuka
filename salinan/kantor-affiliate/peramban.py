"""Pegangan ke Chrome khusus kantor lewat pipa internal (bukan port), jadi program lain tidak bisa menumpang.

Hanya membuka alamat yang terdaftar dan membaca teks halaman. Tidak ada fungsi klik, ketik, atau kirim.
"""
from __future__ import annotations

import fcntl
import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PROFIL = Path(os.environ.get("KANTOR_PROFIL") or Path.home() / ".hermes-affiliate" / "chrome-kantor")
BOLEH = {"www.tiktok.com", "affiliate.shopee.co.id", "www.instagram.com"}


class Gagal(Exception):
    pass


def terbuka() -> bool:
    return subprocess.run(["/usr/bin/pgrep", "-f", f"MacOS/Google Chrome --user-data-dir={PROFIL}( |$)"], capture_output=True).returncode == 0


class Peramban:
    def __init__(self):
        # Chrome yang dijalankan dari proses lain tidak bisa membuka kunci cookie di Keychain, lalu MENGHAPUS semua login.
        # Terbukti aman hanya bila induknya launchd (layanan Mac). Jangan longgarkan tanpa menguji dengan profil contoh.
        if os.getppid() != 1:
            raise Gagal("Chrome kantor hanya boleh dibuka oleh layanan Mac (launchctl kickstart), supaya login tidak terhapus")
        if terbuka():
            raise Gagal("Chrome kantor sedang dibuka. Tutup dulu dengan Cmd+Q, lalu ulangi")
        def tinggi(fd):
            baru = fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, 20)
            os.close(fd)
            return baru
        r1, w1 = map(tinggi, os.pipe())
        r2, w2 = map(tinggi, os.pipe())
        self.proses = subprocess.Popen(
            ["/bin/sh", "-c", f'exec "$@" 3<&{r1} 4>&{w2} {r1}<&- {w2}>&-', "sh", CHROME, f"--user-data-dir={PROFIL}",
             "--remote-debugging-pipe", "--no-first-run", "--no-default-browser-check"],
            pass_fds=(r1, w2), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(r1)
        os.close(w2)
        self._tulis, self._nomor, self._kunci = os.fdopen(w1, "wb", 0), 0, threading.Lock()
        self._jawab = {}
        threading.Thread(target=self._baca, args=(os.fdopen(r2, "rb", 0),), daemon=True).start()

    def _baca(self, f):
        sisa = b""
        while d := f.read(65536):
            *pesan, sisa = (sisa + d).split(b"\0")
            for p in pesan:
                j = json.loads(p)
                if j.get("id") in self._jawab:
                    self._jawab[j["id"]].put(j)
        for q in list(self._jawab.values()):
            q.put({"error": {"message": "Chrome tertutup"}})

    def _minta(self, metode, sesi=None, t=20, **isi):
        with self._kunci:
            self._nomor += 1
            n, q = self._nomor, queue.Queue()
            self._jawab[n] = q
            try:
                self._tulis.write(json.dumps({"id": n, "method": metode, "params": isi} | ({"sessionId": sesi} if sesi else {})).encode() + b"\0")
            except OSError:
                raise Gagal("Chrome kantor tertutup") from None
        try:
            j = q.get(timeout=t)
        except queue.Empty:
            raise Gagal("Chrome kantor tidak menjawab") from None
        finally:
            self._jawab.pop(n, None)
        if "error" in j:
            raise Gagal(j["error"].get("message", "galat Chrome")[:150])
        return j["result"]

    def baca(self, url: str, siap: str = "", tunggu: float = 20) -> dict:
        """Buka satu halaman di tab latar, tunggu teks `siap` (regex JS) muncul, kembalikan alamat akhir dan teksnya."""
        if urlsplit(url).scheme != "https" or urlsplit(url).hostname not in BOLEH:
            raise Gagal("alamat di luar daftar")
        tab = self._minta("Target.createTarget", url=url, background=True)["targetId"]
        try:
            sesi = self._minta("Target.attachToTarget", targetId=tab, flatten=True)["sessionId"]
            batas, isi, lalu, tetap = time.time() + tunggu, {}, None, 0
            while time.time() < batas:
                time.sleep(1.5)
                h = self._minta("Runtime.evaluate", sesi, returnByValue=True, expression=(
                    "({url:location.href,teks:(document.body?.innerText||'').slice(0,60000),"
                    f"siap:{json.dumps(siap)}?new RegExp({json.dumps(siap)},'i').test(document.body?.innerText||''):true}})"))
                isi = h["result"].get("value") or {}
                tetap = tetap + 1 if isi.get("teks") == lalu and lalu else 0
                lalu = isi.get("teks")
                if isi.get("siap") and tetap >= 2:
                    break
            if urlsplit(isi.get("url", "")).hostname not in BOLEH:
                return {"url": isi.get("url", ""), "teks": ""}  # misalnya dilempar ke halaman login; isinya tidak dibaca
            return isi
        finally:
            try:
                self._minta("Target.closeTarget", targetId=tab, t=5)
            except Gagal:
                pass

    def tutup(self):
        try:
            self._minta("Browser.close", t=8)
        except Gagal:
            pass
        try:
            self.proses.wait(15)
        except subprocess.TimeoutExpired:
            self.proses.terminate()
