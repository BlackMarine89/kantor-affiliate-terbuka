import json, os, shlex, sys, tempfile, time, unittest
from pathlib import Path
os.environ["KANTOR_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hp, inti

ISI = {"hook": "h", "naskah": "n", "caption": "Rak 'bagus'; reboot $(id)\nLink affiliate", "gambar": ["a"]}


class Uji(unittest.TestCase):
    def setUp(self):
        inti.siapkan()
        self.kirim = []
        hp.adb = lambda *a, **k: self.kirim.append(a) or "Starting: Intent"
        hp.tulis(tersambung=True, keterangan="ok")

    def konten(self, url):
        p = inti.catat_produk({"url": url, "nama": "Rak", "harga": 1000, "komisi_persen": 5})
        inti.ajukan_produk(p); inti.putuskan("P", p, "setuju", "1", "I")
        return p, inti.simpan_konten(p, 1, ISI, [], "m")

    def test_caption_wajib_disetujui_dan_aman_dari_shell(self):
        _, k = self.konten("https://shopee.co.id/1")
        with self.assertRaises(inti.Salah):
            hp.tampilkan_caption(k)
        self.assertEqual(self.kirim, [])
        inti.putuskan("K", k, "setuju", "1", "I")
        hp.tampilkan_caption(k)
        self.assertEqual(shlex.split(self.kirim[0][-1])[-1], ISI["caption"])

    def test_buka_di_aplikasi_yang_tepat(self):
        p, _ = self.konten("https://shopee.co.id/2?a=1&b=2")
        hp.buka_produk(p)
        b = shlex.split(self.kirim[0][-1])
        self.assertIn("com.shopee.id", b); self.assertTrue(any(x.startswith("https://shopee.co.id/2") for x in b))

    def test_putus_dan_basi_ditolak(self):
        p, _ = self.konten("https://shopee.co.id/3")
        hp.tulis(tersambung=False, keterangan="x")
        with self.assertRaises(inti.Salah): hp.buka_produk(p)
        hp.berkas().write_text(json.dumps({"tersambung": True, "waktu": time.time() - 120}))
        self.assertFalse(hp.status()["tersambung"]); self.assertEqual(self.kirim, [])

    def test_layar(self):
        asli = hp._potret
        try:
            hp._potret = lambda: b""
            with self.assertRaisesRegex(inti.Salah, "mati"): hp.layar()
            png = hp.subprocess.run([hp.FFMPEG, "-v", "error", "-f", "lavfi", "-i", "testsrc=s=1080x2316:d=1", "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
            n = []; hp._potret = lambda: n.append(1) or png
            self.assertTrue(hp.layar().startswith(b"\xff\xd8")); hp.layar(); self.assertEqual(len(n), 1)
            self.assertEqual([k["isi"] for k in hp.kejadian()].count("Layar dilihat dari dashboard"), 1)
            hp.atur_layar(False); hp._layar["waktu"] = 0
            with self.assertRaisesRegex(inti.Salah, "dimatikan"): hp.layar()
            self.assertEqual(len(n), 1); hp.atur_layar(True)
        finally: hp._potret = asli


unittest.main()
