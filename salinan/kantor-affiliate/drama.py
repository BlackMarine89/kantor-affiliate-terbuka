"""Video drama: naskahnya data, digambar drama.js, diberi musik dan bunyi yang dibuat sendiri.

Potongannya mengikuti kata yang diucapkan, dan tiap kata muncul di layar saat diucapkan. Musik dihitung di proses terpisah supaya kantor tidak ikut melambat.
"""
from __future__ import annotations

import array
import base64
import io
import json
import math
import random
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

if __package__:
    from . import animasi, video
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import animasi
    import video

NASKAH_GAMBAR = Path(__file__).with_name("drama.js")
PENUTUR, CEPAT = "Fenrir", 1.03
KELUARGA = ("gue", "bapak", "ibu", "adik", "kucing")
TOKOH = (*KELUARGA, "raka", "dimas", "bu_sari", "oyen", "sinta", "yoga", "pak_bos", "bu_rini", "pak_rt", "mbak_yuni", "nenek", "udin", "bima", "tari", "bu_guru")
KUCING = ("kucing", "oyen")
EKSPRESI = ("biasa", "senang", "kaget", "marah", "sedih", "takut", "kesal", "licik", "tidur")
SIKAP = ("diam", "tunjuk", "angkat_tangan", "pegang_kepala", "pinggang", "menangis", "memohon", "makan", "berpikir", "memegang", "sembunyi", "tidur", "lari", "joget")
LATAR = ("dapur", "ruang_tamu", "kamar", "kamar_mandi", "teras", "warung", "jalan", "kantor", "lorong", "kelas", "taman", "pintu7", "ruang_baca")
LETAK = ("meja", "besar", "tangan", "lantai")
PAPAN = ("banding", "urut", "daftar")  # gambar penjelas tanpa tokoh, hanya untuk konten informasi
KAMERA = ("lebar", "dekat", "sangat_dekat", "gempar")
EFEK = ("tidak", "sinar", "kaget")
BENDA = (*(b for b in animasi.BENDA if b != "kaca_pembesar"), "ayam_goreng", "paha_ayam", "foto_produk")


def halaman() -> bytes:
    h = animasi.HALAMAN.read_text(encoding="utf-8")
    return (h[:h.index("// ---- tokoh ----")] + NASKAH_GAMBAR.read_text(encoding="utf-8")).encode()


# ---------- Suara ----------

KATA_SEKALI = 150  # suara yang terlalu panjang dalam satu permintaan mudah melompat, jadi dibuat per bagian


def bagian_suara(narasi: list[str]) -> list[list[str]]:
    """Membagi narasi di batas adegan menjadi bagian yang panjangnya hampir sama."""
    n = [len(x.split()) for x in narasi]
    jumlah = max(1, math.ceil(sum(n) / KATA_SEKALI))
    keluar, kum = [[] for _ in range(jumlah)], 0
    for x, k in zip(narasi, n):
        keluar[min(jumlah - 1, int((kum + k / 2) / sum(n) * jumlah))].append(x)
        kum += k
    return [b for b in keluar if b]


def _suara_bagian(narasi: list[str], kerja: Path, kunci: list[str], penutur: str) -> bytes:
    """Satu bagian suara yang sudah didengarkan ulang dan cocok dengan naskahnya."""
    for sisa in (3, 2, 1, 0):
        try:
            wav = animasi.ucapkan(narasi, kunci, penutur)
            (kerja / "bagian.wav").write_bytes(wav)
            animasi.periksa_awal(kerja / "bagian.wav", narasi, kunci)
            animasi.dengarkan(kerja / "bagian.wav", narasi, kunci)
            return wav
        except RuntimeError:
            if not sisa:
                raise


def sambung(wav: list[bytes]) -> bytes:
    if len(wav) == 1:
        return wav[0]
    isi, bentuk = [], set()
    for b in wav:
        with wave.open(io.BytesIO(b)) as w:
            bentuk.add((w.getnchannels(), w.getsampwidth(), w.getframerate()))
            isi.append(w.readframes(w.getnframes()))
    if len(bentuk) != 1:
        raise RuntimeError("bentuk suara tiap bagian berbeda")
    c, s, r = bentuk.pop()
    keluar = io.BytesIO()
    with wave.open(keluar, "wb") as w:
        w.setparams((c, s, r, 0, "NONE", ""))
        w.writeframes((b"\0" * (c * s * int(r * 0.3))).join(isi))
    return keluar.getvalue()


def _potong(wav: Path, lama: float) -> list[tuple[float, float]]:
    """Jeda pendek ikut dihitung, karena tiap kalimat bisa menjadi adegan sendiri."""
    r = subprocess.run([video.ffmpeg(), "-hide_banner", "-nostats", "-i", str(wav), "-af", "silencedetect=noise=-34dB:d=0.07", "-f", "null", "-"], capture_output=True, text=True, timeout=60).stderr
    a, b = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r)], [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    b += [lama] * (len(a) - len(b))
    keluar, t = [], 0.0
    for x, y in zip(a, b):
        if x - t > 0.04:
            keluar.append((t, max(x, 0)))
        t = y
    if lama - t > 0.04:
        keluar.append((t, lama))
    return keluar


def pasangkan(potongan: list[tuple[float, float]], kalimat: list[tuple[int, str]]) -> list[tuple[int, int, int, int]]:
    """Mencocokkan potongan suara dengan kalimat. -> [(kalimat awal, akhir, potongan awal, akhir)]"""
    n, m, INF = len(kalimat), len(potongan), float("inf")
    if not n or not m:
        raise RuntimeError("suara kosong")
    laju = sum(b - a for a, b in potongan) / sum(len(k) for _, k in kalimat)
    D, F = [[INF] * (m + 1) for _ in range(n + 1)], {}
    D[0][0] = 0.0
    for i in range(n):
        for j in range(m):
            if D[i][j] == INF:
                continue
            for a in range(1, min(3, n - i) + 1):
                harap = sum(len(k) for _, k in kalimat[i:i + a]) * laju
                for b in range(1, min(14, m - j) + 1):
                    ada = sum(y - x for x, y in potongan[j:j + b])
                    jeda = potongan[j + b][0] - potongan[j + b - 1][1] if j + b < m else 1
                    c = D[i][j] + math.log(ada / harap) ** 2 * 2.5 + 0.5 * (a - 1) + (3 if kalimat[i][0] != kalimat[i + a - 1][0] else 0) - 0.9 * min(jeda, 0.6)
                    if c < D[i + a][j + b]:
                        D[i + a][j + b], F[i + a, j + b] = c, (i, j)
    if D[n][m] == INF:
        raise RuntimeError("suara tidak bisa dicocokkan dengan naskah")
    keluar, q = [], (n, m)
    while q != (0, 0):
        s = F[q]
        keluar.insert(0, (s[0], q[0], s[1], q[1]))
        q = s
    for i, i2, j, j2 in keluar:
        if not 0.4 < sum(y - x for x, y in potongan[j:j2]) / (sum(len(k) for _, k in kalimat[i:i2]) * laju) < 2.4:
            raise RuntimeError("panjang suara tidak sesuai naskah")
    return keluar


def susun(wav: bytes, adegan: list[dict], kerja: Path) -> tuple[list[dict], float]:
    """Memendekkan jeda dan menghitung waktu tiap kata. Menulis kerja/suara.wav."""
    with wave.open(io.BytesIO(wav)) as w:
        if (w.getnchannels(), w.getsampwidth()) != (1, 2):
            raise RuntimeError("bentuk suara tidak dikenal")
        R, isi = w.getframerate(), w.readframes(w.getnframes())
    lama = len(isi) / 2 / R
    kalimat = [(i, k) for i, a in enumerate(adegan) for k in re.split(r"(?<=[.!?…])\s+", a["narasi"].strip())]
    P = _potong(kerja / "asli.wav", lama)
    jeda_asli = {P[i][1]: max(0.0, P[i + 1][0] - P[i][1] - 0.13) for i in range(len(P) - 1)}
    hening = lambda d: b"\0\0" * int(d * R)
    keluar, t, kata = [hening(0.1)], 0.1, [[] for _ in adegan]
    pasangan = pasangkan(P, kalimat)
    for i, i2, j, j2 in pasangan:
        waktu = []
        for x, y in P[j:j2]:
            z = isi[int(max(0, x - 0.05) * R) * 2:int(min(lama, y + 0.08) * R) * 2]
            keluar.append(z)
            waktu.append((t + 0.05, t + len(z) / 2 / R - 0.08))
            d = min(0.14, jeda_asli.get(y, 0.14))
            keluar.append(hening(d))
            t += len(z) / 2 / R + d
        d = 0.12 if i2 < len(kalimat) and kalimat[i2][0] == kalimat[i2 - 1][0] else 0.2
        keluar.append(hening(d))
        t += d
        K = [(n, k) for n, s in kalimat[i:i2] for k in s.split()]
        total, ucap, p = sum(len(k) + 1.5 for _, k in K), sum(b - a for a, b in waktu), 0.0
        for n, k in K:
            sisa, saat = p / total * ucap, waktu[-1][1]
            for a, b in waktu:
                if sisa <= b - a + 1e-6:
                    saat = a + sisa
                    break
                sisa -= b - a
            kata[n].append([round(saat / CEPAT, 3), k, bool(re.search(r"[.!?…]$", k))])
            p += len(k) + 1.5
    keluar.append(hening(0.6))
    akhir = round((t + 0.6) / CEPAT + 0.35, 3)
    mulai = [round(max(0.0, k[0][0] - 0.12), 3) if n else 0.0 for n, k in enumerate(kata)]
    hasil = [a | {"i": n, "mulai": mulai[n], "dur": round((mulai[n + 1] if n + 1 < len(adegan) else akhir) - mulai[n], 3), "kata": kata[n]} for n, a in enumerate(adegan)]
    if min(a["dur"] for a in hasil) < 0.5:
        raise RuntimeError("ada adegan yang terlalu pendek")
    with wave.open(str(kerja / "suara.wav"), "wb") as w:
        w.setparams((1, 2, R, 0, "NONE", ""))
        w.writeframes(b"".join(keluar))
    return hasil, akhir


# ---------- Musik dan bunyi, dihitung dari rumus ----------

def musik(adegan: list[dict], akhir: float, bibit: int, keluar: Path):
    R, acak = 24000, random.Random(bibit)
    B, n_total = [0.0] * int(akhir * R + R), int(akhir * R + R)
    geser_nada, ketuk = acak.choice((-3, -2, 0, 2, 3)), 60 / acak.choice((106, 112, 116, 122))
    m = lambda n: 440 * 2 ** ((n + geser_nada - 69) / 12)

    def nada(t, f, l, a, h=(1, .4, .15), dc=6.0, geser=0.0):
        i0 = int(t * R)
        for i in range(min(int(l * R), n_total - i0)):
            x = i / R
            e, w = min(1, x * 200) * math.exp(-dc * x) * min(1, (l - x) * 40), 2 * math.pi * f * (1 + geser * x) * x
            B[i0 + i] += a * e * sum(q * math.sin(w * (j + 1)) for j, q in enumerate(h))

    def derau(t, l, a, dc=20.0, hal=.5):
        i0, y = int(t * R), 0.0
        for i in range(min(int(l * R), n_total - i0)):
            y += hal * (acak.uniform(-1, 1) - y)
            B[i0 + i] += a * y * math.exp(-dc * i / R)
    santai = [*(((45, 57, 60, 64), (45, 57, 60, 64), (50, 57, 62, 65), (40, 56, 59, 64)), ((48, 60, 64, 67), (45, 57, 60, 64), (41, 57, 60, 65), (43, 59, 62, 67)), ((50, 57, 62, 65), (43, 58, 62, 67), (48, 60, 64, 67), (45, 57, 61, 64)))]
    acak.shuffle(santai)  # tiap setengah menit iramanya berganti, supaya video panjang tidak membosankan
    cerah = ((48, 60, 64, 67), (43, 59, 62, 67), (45, 60, 64, 69), (41, 60, 65, 69))
    kejut = [a["mulai"] for a in adegan if a["efek"] == "kaget"]
    t, i = 0.0, 0
    while t < akhir - 1.2:
        a = next(x for x in reversed(adegan) if x["mulai"] <= t + 0.01)
        ch = (cerah if a["efek"] == "sinar" or a["i"] >= len(adegan) - 2 else santai[int(t // 28) % len(santai)])[(i // 4) % 4]
        if any(-0.7 < t - k < 1.3 for k in kejut):  # diam sebelum dan sesudah kejutan
            pass
        elif a["waktu"] == "malam":
            if i % 2 == 0:
                nada(t, m(ch[0]), .5, .10, dc=7)
            nada(t + ketuk / 2, m(ch[1 + i % 3] + 12), .12, .035, dc=22)
        else:
            nada(t, m(ch[0] if i % 2 == 0 else ch[0] + 7), .4, .12, dc=8)
            for n in ch[1:]:
                nada(t + ketuk / 2, m(n), .16, .045, dc=18)
            derau(t + ketuk / 2, .05, .035, 60, .9)
            if i % 4 in (0, 3):
                nada(t + (ketuk * .75 if i % 4 == 3 else 0), m(ch[1 + (i * 5) % 3] + 12), .2, .05, dc=14)
        t += ketuk
        i += 1
    for a in adegan:
        t = a["mulai"] + .1
        sikap = {q["sikap"] for q in a["tokoh"]}
        if a["efek"] == "kaget":  # jeng jeng
            for q, ns in ((0, (45, 51, 57, 60)), (.22, (44, 50, 56, 59))):
                for n in ns:
                    nada(a["mulai"] + q, m(n), 1.0 if q else .2, .15, (1, .7, .5, .35), 2.2 if q else 6)
        elif a["efek"] == "sinar":
            for q in range(3):
                nada(t + q * .1, m(76 + q * 4), .5, .09, dc=6)
        elif a["kamera"] == "gempar":
            nada(t, 110, .25, .3, (1, .3), 14, -1.5)
            derau(t, .08, .2, 40)
        elif a["tulisan"] or a["ucapan"]:
            nada(t, 520, .09, .16, (1,), 25, 6)
        if "makan" in sikap:
            for q in range(3):
                derau(t + .35 + q * .2, .05, .2, 50, .35)
        if "tidur" in sikap:
            nada(t + .2, 85, .7, .10, (1, .6, .4, .3), 2, .5)
        if "lari" in sikap:
            for q in range(6):
                nada(t + q * .12, 260 + q * 40, .07, .08, (1, .3), 24)
        if "sembunyi" in sikap:
            for q in range(3):
                nada(t + .2 + q * .22, m(52 + q % 2), .16, .09, dc=14)
    for q, n in enumerate((72, 76, 79, 84)):
        nada(akhir - 1.25 + q * .11, m(n), .6, .10, dc=5)
    puncak = max(1.0, max(map(abs, B)) / .9)
    with wave.open(str(keluar), "wb") as w:
        w.setparams((1, 2, R, 0, "NONE", ""))
        w.writeframes(array.array("h", [int(max(-1, min(1, x / puncak)) * 32000) for x in B]).tobytes())


# ---------- Video ----------

def rekam(data: dict, kerja: Path, keluar: Path):
    baru, jumlah = keluar.with_suffix(".baru.mp4"), [0]
    saring = f"[1]atempo={CEPAT},aresample=48000,loudnorm=I=-15:TP=-1.5,aresample=48000,apad[s];[2]aresample=48000,volume=0.36[m];[s][m]amix=inputs=2:normalize=0,alimiter=limit=.9[a]"
    f = subprocess.Popen(["/usr/bin/nice", "-n", "5", video.ffmpeg(), "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", "30", "-i", "-", "-i", str(kerja / "suara.wav"), "-i", str(kerja / "musik.wav"),
                          "-filter_complex", saring, "-map", "0:v", "-map", "[a]", "-t", str(data["akhir"]), "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-maxrate", "2400k", "-bufsize", "4800k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(baru)],
                         stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def terima(nama, b):
        f.stdin.write(b)
        jumlah[0] += 1
    try:
        animasi.gambar(data, terima, 180 + data["akhir"] * 8, halaman())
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


def sampul(adegan: list[dict], judul: str, seri: str = "", bagian: int | None = None, foto: list[bytes] = ()) -> bytes:
    """Gambar sampul (JPEG 1080x1920) dari adegan pembuka: tokoh, judul besar, dan "#PART n" untuk cerita bersambung."""
    a = next((x for x in adegan if x.get("tokoh")), adegan[0])
    hasil = []
    animasi.gambar({"adegan": [], "sampul": {"adegan": a, "judul": judul, "seri": seri.upper(), "part": f"#PART {bagian}" if bagian else ""},
                    "foto": ["data:image/jpeg;base64," + base64.b64encode(f).decode() for f in foto]}, lambda nama, b: hasil.append(b), 60, halaman())
    return hasil[0]


def buat(adegan: list[dict], kaki: str, keluar: Path, kunci: list[str], foto: list[bytes] = (), bibit: int = 1, penutur: str = PENUTUR, kepala: str = "") -> float:
    """-> lama video dalam detik"""
    narasi = [a["narasi"] for a in adegan]
    with tempfile.TemporaryDirectory(prefix="kantor-drama-") as t:
        kerja = Path(t)
        potongan = [_suara_bagian(b, kerja, kunci, penutur) for b in bagian_suara(narasi)]
        for sisa in (2, 1, 0):
            try:
                wav = sambung(potongan)
                (kerja / "asli.wav").write_bytes(wav)
                isi, akhir = susun(wav, adegan, kerja)
                break
            except RuntimeError:  # jedanya tidak bisa dicocokkan dengan adegan, jadi suaranya dibuat ulang
                if not sisa:
                    raise
                potongan = [_suara_bagian(b, kerja, kunci, penutur) for b in bagian_suara(narasi)]
        (kerja / "musik.json").write_text(json.dumps({"adegan": isi, "akhir": akhir, "bibit": bibit}), encoding="utf-8")
        r = subprocess.run(["/usr/bin/nice", "-n", "5", sys.executable, "-B", str(Path(__file__).resolve()), "musik", str(kerja / "musik.json"), str(kerja / "musik.wav")], capture_output=True, text=True, timeout=240)
        if r.returncode:
            raise RuntimeError(f"musik gagal: {r.stderr.strip()[-200:]}")
        rekam({"adegan": isi, "akhir": akhir, "kaki": kaki, "kepala": kepala, "foto": ["data:image/jpeg;base64," + base64.b64encode(f).decode() for f in foto]}, kerja, keluar)
    return akhir


if __name__ == "__main__" and sys.argv[1:2] == ["musik"]:
    d = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    musik(d["adegan"], d["akhir"], d["bibit"], Path(sys.argv[3]))
