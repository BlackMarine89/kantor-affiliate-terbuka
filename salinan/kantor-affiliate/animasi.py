"""Video animasi bernarasi untuk konten harian: suara Gemini, gambar dari animasi.html, disatukan ffmpeg.

Suaranya selalu didengarkan ulang oleh model lain dan dicocokkan dengan naskah, supaya arahan gaya atau kalimat yang terlewat tidak ikut terpasang.
"""
from __future__ import annotations

import base64
import difflib
import http.server
import io
import json
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

if __package__:
    from . import video
else:
    import video

HALAMAN = Path(__file__).with_name("animasi.html")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SUARA, PENDENGAR, PENUTUR = "gemini-3.8-flash-tts", "gemini-3.5-flash-lite", "Kore"
CEPAT, JEDA_DALAM, JEDA_ADEGAN = 1.1, 0.3, 0.5
BATAS_RENDER = 420
BENDA = tuple(re.findall(r"^([a-z_]+):t=>", HALAMAN.read_text(encoding="utf-8").split("const B={")[1].split("\n};")[0], re.M))
LATAR = tuple(re.findall(r"^([a-z0-9_]+):t=>", HALAMAN.read_text(encoding="utf-8").split("const L={")[1].split("\n};")[0], re.M))


def _gemini(model: str, isi: dict, kunci: list[str], batas: int = 150) -> dict:
    galat = "tidak ada kunci Gemini"
    for k in kunci:
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", json.dumps(isi).encode(),
                                     {"x-goog-api-key": k, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=batas) as r:
                bagian = json.load(r)["candidates"][0]["content"]["parts"]
                return {"text": " ".join(b["text"] for b in bagian if b.get("text") and not b.get("thought"))} | next(({"inlineData": b["inlineData"]} for b in bagian if b.get("inlineData")), {})
        except urllib.error.HTTPError as e:
            galat = f"Gemini menolak ({e.code})"
        except (OSError, ValueError, KeyError, IndexError, TypeError) as e:
            galat = f"Gemini tidak menjawab ({type(e).__name__})"
    raise RuntimeError(galat)


def ucapkan(narasi: list[str], kunci: list[str], penutur: str = PENUTUR) -> bytes:
    """-> berkas WAV mono 16 bit"""
    teks = "\n\n".join(narasi)  # hanya naskah: arahan gaya apa pun di sini ikut dibacakan di awal video
    d = _gemini(SUARA, {"contents": [{"parts": [{"text": teks}]}], "generationConfig": {"responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": penutur}}}}}, kunci)["inlineData"]
    b = base64.b64decode(d["data"])
    if b[:4] == b"RIFF":
        return b
    m, keluar = re.search(r"rate=(\d+)", d.get("mimeType", "")), io.BytesIO()
    with wave.open(keluar, "wb") as w:
        w.setparams((1, 2, int(m[1]) if m else 24000, 0, "NONE", ""))
        w.writeframes(b)
    return keluar.getvalue()


def cocok(naskah: str, terdengar: str) -> float:
    kata = lambda t: re.findall(r"\w+", t.lower())
    return difflib.SequenceMatcher(None, kata(naskah), kata(terdengar), autojunk=False).ratio()


def tambahan(naskah: str, terdengar: str) -> bool:
    """Ada tiga kata atau lebih berturut-turut yang tidak ada di naskah, misalnya arahan gaya yang ikut dibacakan."""
    a, b = (re.findall(r"\w+", t.lower()) for t in (naskah, terdengar))
    return any((j2 - j1) - (i2 - i1) >= 3 for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op in ("insert", "replace"))


def periksa_awal(wav: Path, narasi: list[str], kunci: list[str]):
    """Empat detik pertama didengarkan sendiri. Bila diberi suara utuh, pendengarnya bisa diam-diam melewatkan ucapan asing di awal."""
    mp3 = wav.with_name("awal.mp3")
    subprocess.run([video.ffmpeg(), "-v", "error", "-y", "-i", str(wav), "-t", "4", "-b:a", "64k", str(mp3)], check=True, timeout=60)
    isi = {"contents": [{"parts": [{"inlineData": {"mimeType": "audio/mp3", "data": base64.b64encode(mp3.read_bytes()).decode()}},
                                   {"text": "Write down every spoken word in this audio, in the language it is spoken. Some of it may be English. Do not skip or translate anything. Output only the words."}]}], "generationConfig": {"temperature": 0}}
    kata = lambda t: re.findall(r"\w+", t.lower())
    dengar, naskah = kata(_gemini(PENDENGAR, isi, kunci)["text"]), kata(" ".join(narasi))
    if len(dengar) < 3 or difflib.SequenceMatcher(None, " ".join(dengar[:5]), " ".join(naskah[:min(5, len(dengar))]), autojunk=False).ratio() < 0.75:
        raise RuntimeError("awal suara tidak sama dengan awal naskah")


def dengarkan(wav: Path, narasi: list[str], kunci: list[str]):
    mp3 = wav.with_suffix(".mp3")
    subprocess.run([video.ffmpeg(), "-v", "error", "-y", "-i", str(wav), "-b:a", "48k", str(mp3)], check=True, timeout=60)
    isi = {"contents": [{"parts": [{"text": "Transkripsikan persis semua ucapan dari awal sampai akhir, dalam bahasa apa pun yang terdengar. Jawab transkripnya saja."},
                                   {"inlineData": {"mimeType": "audio/mp3", "data": base64.b64encode(mp3.read_bytes()).decode()}}]}], "generationConfig": {"temperature": 0}}
    n = 0.0
    for _ in range(2):  # pendengarnya kadang menjawab kosong
        t = _gemini(PENDENGAR, isi, kunci)["text"]
        if tambahan(" ".join(narasi), t):
            raise RuntimeError("ada ucapan di luar naskah")
        n = max(n, cocok(" ".join(narasi), t))
        if n >= 0.8:
            return
    raise RuntimeError(f"suara tidak cocok dengan naskah ({n:.0%})")


def ucapan(wav: Path, lama: float) -> list[tuple[float, float]]:
    """Potongan yang ada suaranya, dipisah oleh hening."""
    r = subprocess.run([video.ffmpeg(), "-hide_banner", "-nostats", "-i", str(wav), "-af", "silencedetect=noise=-38dB:d=0.2", "-f", "null", "-"], capture_output=True, text=True, timeout=60).stderr
    mulai, akhir = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r)], [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    akhir += [lama] * (len(mulai) - len(akhir))
    keluar, t = [], 0.0
    for a, b in zip(mulai, akhir):
        if a - t > 0.08:
            keluar.append((t, max(a, 0)))
        t = b
    if lama - t > 0.08:
        keluar.append((t, lama))
    return keluar


def bagi(potongan: list[tuple[float, float]], bobot: list[int]) -> list[list[tuple[float, float]]]:
    """Membagi potongan suara ke adegan: panjangnya sebanding dengan kalimat, dan batasnya di jeda yang panjang."""
    n, m = len(bobot), len(potongan)
    if m < n:
        raise RuntimeError("jeda antaradegan tidak ditemukan")
    lama, kum = sum(b - a for a, b in potongan), [0.0]
    for a, b in potongan:
        kum.append(kum[-1] + b - a)
    harap = [w / sum(bobot) * lama for w in bobot]
    INF = float("inf")
    biaya, asal = [[INF] * (m + 1) for _ in range(n + 1)], [[0] * (m + 1) for _ in range(n + 1)]
    biaya[0][0] = 0.0
    for i in range(1, n + 1):
        for j in range(i, m + 1):
            jeda = potongan[j][0] - potongan[j - 1][1] if j < m else 0
            for k in range(i - 1, j):
                if biaya[i - 1][k] < INF:
                    x = biaya[i - 1][k] + ((kum[j] - kum[k]) / harap[i - 1] - 1) ** 2 * 2 - 0.5 * min(jeda, 1.5)
                    if x < biaya[i][j]:
                        biaya[i][j], asal[i][j] = x, k
    keluar, j = [], m
    for i in range(n, 0, -1):
        k = asal[i][j]
        if not 0.5 < (kum[j] - kum[k]) / harap[i - 1] < 2:
            raise RuntimeError("panjang suara tidak sesuai naskah")
        keluar.insert(0, potongan[k:j])
        j = k
    return keluar


def baris_teks(narasi: str, lebar: int = 24) -> list[list[str]]:
    """Teks layar: paling banyak dua baris, dan berganti di akhir kalimat."""
    def bungkus(kata):
        baris = []
        for k in kata:
            if baris and len(baris[-1]) + 1 + len(k) <= lebar:
                baris[-1] += " " + k
            else:
                baris.append(k)
        if len(baris) == 2:  # dua baris dibuat seimbang
            i = min((i for i in range(1, len(kata)) if max(len(" ".join(kata[:i])), len(" ".join(kata[i:]))) <= lebar), key=lambda i: abs(len(" ".join(kata[:i])) - len(" ".join(kata[i:]))), default=0)
            return [" ".join(kata[:i]), " ".join(kata[i:])] if i else baris
        return baris
    keluar = []
    for kalimat in re.split(r"(?<=[.!?…])\s+", narasi.strip()):
        kata = kalimat.split()
        n = -(-len(bungkus(kata)) // 2)
        while True:  # dibagi rata, supaya tidak ada satu kata yang tertinggal sendirian
            isi, total, jalan = [[] for _ in range(n)], len(kalimat), 0
            for k in kata:
                isi[min(n - 1, int((jalan + len(k) / 2) / total * n))].append(k)
                jalan += len(k) + 1
            baris = [bungkus(x) for x in isi if x]
            if all(len(x) <= 2 for x in baris) or n >= len(kata):
                break
            n += 1
        keluar += baris
    return keluar


def susun(wav: bytes, adegan: list[dict], kerja: Path) -> tuple[list[dict], list[dict], float]:
    """Memendekkan jeda, lalu menghitung kapan tiap adegan dan teks muncul. Menulis kerja/suara.wav."""
    with wave.open(io.BytesIO(wav)) as w:
        if (w.getnchannels(), w.getsampwidth()) != (1, 2):
            raise RuntimeError("bentuk suara tidak dikenal")
        laju, isi = w.getframerate(), w.readframes(w.getnframes())
    lama = len(isi) / 2 / laju
    bagian = bagi(ucapan(kerja / "asli.wav", lama), [len(a["narasi"]) for a in adegan])
    ambil = lambda a, b: isi[int(max(a, 0) * laju) * 2:int(min(b, lama) * laju) * 2]
    hening = lambda d: b"\0\0" * int(d * laju)
    keluar, t, hasil, teks = [hening(0.15)], 0.15, [], []
    for i, (a, potong) in enumerate(zip(adegan, bagian)):
        awal, waktu = t, []
        for j, (x, y) in enumerate(potong):
            suara = ambil(x - 0.05, y + 0.08)
            keluar.append(suara)
            waktu.append((t + 0.05, t + len(suara) / 2 / laju - 0.08))
            t += len(suara) / 2 / laju
            jeda = JEDA_DALAM if j < len(potong) - 1 else JEDA_ADEGAN
            keluar.append(hening(jeda))
            t += jeda
        ucap = sum(q - p for p, q in waktu)

        def saat(bagian_teks: float) -> float:
            sisa = bagian_teks * ucap
            for p, q in waktu:
                if sisa <= q - p:
                    return p + sisa
                sisa -= q - p
            return waktu[-1][1]
        baris, n = baris_teks(a["narasi"]), 0
        total = sum(len(" ".join(b)) for b in baris)
        for b in baris:
            teks.append({"mulai": round(saat(n / total) / CEPAT, 3), "baris": b})
            n += len(" ".join(b))
        hasil.append(a | {"i": i, "mulai": round(max(0, awal - 0.12) / CEPAT, 3) if i else 0, "dur": round((t - awal) / CEPAT, 3)})
    with wave.open(str(kerja / "suara.wav"), "wb") as w:
        w.setparams((1, 2, laju, 0, "NONE", ""))
        w.writeframes(b"".join(keluar))
    return hasil, teks, round(t / CEPAT + 0.7, 3)


def gambar(data: dict, terima, batas: float = BATAS_RENDER, halaman: bytes = b""):
    """Membuka animasi.html, atau halaman lain yang diberikan, di Chrome tanpa jendela dengan profil sementara. terima(nama, jpeg) dipanggil berurutan."""
    selesai, galat = threading.Event(), []

    class P(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            b = {"/": lambda: halaman or HALAMAN.read_bytes(), "/data": lambda: json.dumps(data).encode()}.get(self.path, lambda: b"")()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_POST(self):
            b = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            try:
                if self.path == "/galat":
                    raise RuntimeError(b.decode("utf-8", "replace")[:300])
                if self.path == "/habis":
                    selesai.set()
                elif not galat:
                    terima(self.path[1:], b)
            except Exception as e:
                galat.append(e)
                selesai.set()
            self.send_response(204)
            self.end_headers()
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), P)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    profil = tempfile.mkdtemp(prefix="kantor-animasi-")
    c = subprocess.Popen([CHROME, "--headless=new", "--use-mock-keychain", "--no-first-run", "--disable-extensions", "--user-data-dir=" + profil, f"http://127.0.0.1:{s.server_port}/"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        akhir = time.time() + batas
        while not selesai.wait(1):
            if c.poll() is not None:
                raise RuntimeError("Chrome berhenti saat menggambar")
            if time.time() > akhir:
                raise RuntimeError("menggambar video terlalu lama")
        if galat:
            raise RuntimeError(f"gambar gagal: {galat[0]}")
    finally:
        c.terminate()
        try:
            c.wait(15)
        except subprocess.TimeoutExpired:
            c.kill()
            c.wait()
        s.shutdown()
        s.server_close()
        shutil.rmtree(profil, ignore_errors=True)


def rekam(data: dict, suara: Path, keluar: Path):
    baru, jumlah = keluar.with_suffix(".baru.mp4"), [0]
    f = subprocess.Popen(["/usr/bin/nice", "-n", "5", video.ffmpeg(), "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", "30", "-i", "-", "-i", str(suara),
                          "-af", f"atempo={CEPAT},loudnorm=I=-15:TP=-1.5,apad", "-t", str(data["akhir"]), "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                          "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(baru)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def terima(nama, b):
        f.stdin.write(b)
        jumlah[0] += 1
    try:
        gambar(data, terima)
        f.stdin.close()
        pesan = f.stderr.read().decode("utf-8", "replace")
        if f.wait(120):
            raise RuntimeError(f"ffmpeg gagal: {pesan[:200]}")
        if jumlah[0] < data["akhir"] * 30 - 2:
            raise RuntimeError("gambar video tidak lengkap")
        baru.replace(keluar)
    finally:
        if f.poll() is None:
            f.kill()
            f.wait()
        baru.unlink(missing_ok=True)


def buat(adegan: list[dict], kaki: str, keluar: Path, kunci: list[str], foto: list[bytes] = ()) -> float:
    """-> lama video dalam detik. Suara yang salah dibaca dibuat ulang paling banyak tiga kali."""
    narasi = [a["narasi"] for a in adegan]
    with tempfile.TemporaryDirectory(prefix="kantor-suara-") as t:
        kerja = Path(t)
        for sisa in (3, 2, 1, 0):
            try:
                wav = ucapkan(narasi, kunci)
                (kerja / "asli.wav").write_bytes(wav)
                periksa_awal(kerja / "asli.wav", narasi, kunci)
                dengarkan(kerja / "asli.wav", narasi, kunci)
                isi, teks, akhir = susun(wav, adegan, kerja)
                break
            except RuntimeError:
                if not sisa:
                    raise
        rekam({"adegan": isi, "teks": teks, "akhir": akhir, "kaki": kaki, "foto": ["data:image/jpeg;base64," + base64.b64encode(f).decode() for f in foto]}, kerja / "suara.wav", keluar)
    return akhir
