import json, subprocess, sys, tempfile, unittest, os
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import baca_video as b
import inti, video

ISI = {"ringkasan": "Isi.", "poin": [{"waktu": "00:01", "isi": "satu"}, {"waktu": "09:00", "isi": "palsu"}], "terlihat": [{"waktu": "00:02", "isi": "gelas"}], "terdengar": [], "tidak_jelas": []}
KUNCI = {"GEMINI_API_KEY": "RAHASIA-g", "NVIDIA_API_KEY": "RAHASIA-n"}.get
def gemini(isi=ISI, modal="VIDEO"):
    return {"usageMetadata": {"promptTokensDetails": [{"modality": modal, "tokenCount": 900}]}, "candidates": [{"content": {"parts": [{"text": json.dumps(isi)}]}}]}, {}
def nvidia(token=5000):
    return {"usage": {"prompt_tokens": token}, "choices": [{"message": {"content": "```json\n" + json.dumps(ISI) + "\n```"}}]}, {}

class BacaVideo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory(); r = Path(cls.t.name); (r / "cache/videos").mkdir(parents=True); cls.r = r
        cls.f = r / "cache/videos/a.mp4"
        subprocess.run([video.ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "testsrc=s=64x64:r=5:d=3", "-pix_fmt", "yuv420p", str(cls.f)], check=True)
    @classmethod
    def tearDownClass(cls): cls.t.cleanup()
    def setUp(self):
        for p in (mock.patch.dict(os.environ, {"HERMES_HOME": self.t.name}), mock.patch.object(b, "JEDA", (0, 0))): p.start(); self.addCleanup(p.stop)
        self.minta = []
    def http(self, *jawab):
        antre = list(jawab)
        def f(url, isi=None, *a, **k):
            self.minta.append((url, isi)); j = antre.pop(0)
            if isinstance(j, Exception): raise j
            return j
        p = mock.patch.object(b, "_http", f); p.start(); self.addCleanup(p.stop)
    def yt(self, url="https://youtu.be/jNQXAC9IVRw"):
        with mock.patch.object(b, "data_youtube", lambda v: {"judul": "Judul", "durasi": 19.0}): return b.baca(url, KUNCI)

    def test_youtube_dikirim_sebagai_video(self):
        self.http(gemini()); h = self.yt(); bagian = self.minta[0][1]["contents"][0]["parts"]
        self.assertEqual(bagian[0]["file_data"]["file_uri"], "https://www.youtube.com/watch?v=jNQXAC9IVRw"); self.assertNotIn("youtube", bagian[1]["text"].lower()); self.assertNotIn("Judul", json.dumps(self.minta[0][1]))
        for x in ("1. VIDEO", "2. RINGKASAN", "3. POIN", "4. YANG TERLIHAT", "5. YANG TERDENGAR", "6. TIDAK JELAS", "00:01 satu", b.MODEL_GEMINI): self.assertIn(x, h)
        self.assertNotIn("palsu", h); self.assertIn("1 butir dibuang", h)
    def test_tanpa_token_video_ditolak(self):
        self.http(gemini(modal="TEXT")); self.assertTrue(self.yt().startswith("VIDEO TIDAK TERBACA"))
    def test_kuota_habis_tiga_kali_lalu_nvidia(self):
        self.http(*[b.Penuh("HTTP 429")] * 3, nvidia())
        with mock.patch.object(b, "_unggah", lambda f, k: {"uri": "u", "mimeType": "video/mp4", "name": "files/x"}), mock.patch.object(b, "_hapus"): h = b.baca(str(self.f), KUNCI)
        self.assertEqual(len(self.minta), 4); self.assertIn("integrate.api.nvidia.com", self.minta[3][0]); self.assertIn("dipindah ke NVIDIA", h); self.assertIn("bahasa Inggris", h); self.assertIn(b.MODEL_NVIDIA, h)
    def test_nvidia_tanpa_memproses_video_ditolak(self):
        self.http(nvidia(300)); self.assertTrue(b.baca(str(self.f), KUNCI, "nvidia").startswith("VIDEO TIDAK TERBACA"))
    def test_ditolak_tidak_pindah_jalur(self):
        self.http(b.Gagal("ditolak")); self.assertIn("ditolak", self.yt()); self.assertEqual(len(self.minta), 1)
    def test_unggah_menunggu_active_dan_dihapus(self):
        self.http(({}, {"X-Goog-Upload-URL": "https://u"}), ({"file": {"name": "files/x", "uri": "u", "mimeType": "video/mp4", "state": "PROCESSING"}}, {}), ({"state": "ACTIVE"}, {}), gemini(), ({}, {}))
        with mock.patch.object(b.time, "sleep"): self.assertIn("2. RINGKASAN", b.baca(str(self.f), KUNCI))
        self.assertIn("generateContent", self.minta[3][0]); self.assertTrue(self.minta[4][0].endswith("files/x"))
    def test_file_lain_di_mac_ditolak(self):
        self.http(); (self.r / ".env").write_text("X=1"); (self.r / "cache/videos/t.mp4").symlink_to(self.r / ".env")
        for f in (self.r / ".env", self.r / "cache/videos/../../.env", self.r / "cache/videos/t.mp4", "/etc/hosts"): self.assertIn("di luar folder", b.baca(str(f), KUNCI))
    def test_file_rusak_dan_link_asing(self):
        self.http(); (self.r / "cache/videos/r.mp4").write_bytes(b"bukan video")
        for s in (str(self.r / "cache/videos/r.mp4"), str(self.r / "cache/videos/tidakada.mp4"), "https://contoh.com/v.mp4", "https://tiktok.com.jahat.com/v", "http://127.0.0.1/v", "https://youtube.com/@kanal", "", "https://a@tiktok.com/v"):
            self.assertTrue(b.baca(s, KUNCI).startswith("VIDEO TIDAK TERBACA"), s)
    def test_unduhan_dihapus_dan_tanpa_cookie(self):
        self.http(b.Gagal("berhenti")); lihat = []
        def lari(p, **k): lihat.append((p, k["cwd"])); (Path(k["cwd"]) / "video.mp4").write_bytes(self.f.read_bytes()); return subprocess.CompletedProcess(p, 0, "Judul\n", "")
        asli = subprocess.run
        with mock.patch.object(b.shutil, "which", lambda n: "/x/yt-dlp"), mock.patch.object(b.subprocess, "run", lambda p, **k: lari(p, **k) if p[0] == "/x/yt-dlp" else asli(p, **k)): b.baca("https://www.tiktok.com/@a/video/1", KUNCI)
        self.assertFalse(Path(lihat[0][1]).exists()); self.assertNotIn("cookies", " ".join(lihat[0][0])); self.assertEqual(lihat[0][0][-2], "--")
    def test_rahasia_perlu_izin(self):
        for s in ("rahasia_belum_diizinkan", None):
            with self.assertRaises(inti.Salah): b.alat({"sumber": str(self.f), "sifat": s}, KUNCI)
    def test_laporan_ditempel_utuh_sekali(self):
        for jawab, akhir in (("SELESAI.", ""), ("Pola: buka dengan gajah.", "\n\nPola: buka dengan gajah.")):
            self.http(gemini())
            with mock.patch.object(b, "data_youtube", lambda v: {"judul": "J", "durasi": 19.0}): h = b.alat({"sumber": "https://youtu.be/jNQXAC9IVRw", "sifat": "biasa"}, KUNCI, "s1")
            self.assertIsNone(b.tempel(jawab, "s2")); self.assertEqual(b.tempel(jawab, "s1"), h["laporan"] + akhir); self.assertIsNone(b.tempel(jawab, "s1"))
    def test_gagal_tidak_ditambahi_tebakan(self):
        h = b.alat({"sumber": "https://contoh.com/v", "sifat": "biasa"}, KUNCI, "s"); self.assertEqual(b.tempel("Mungkin isinya resep.", "s"), h["laporan"])
    def test_kunci_tidak_bocor(self):
        self.http(ValueError("RAHASIA-g")); self.assertNotIn("RAHASIA", self.yt())

if __name__ == "__main__": unittest.main()
