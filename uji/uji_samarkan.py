import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import samarkan as s

# Contoh dirangkai saat berjalan supaya file ini sendiri tidak dianggap memuat data asli.
GRUP, RUMAH, TAILSCALE = "-100" + "9876543210", "/Users/" + "budi", "100." + "99.1.2"


class Uji(unittest.TestCase):
    def test_menemukan_tanpa_menampilkan(self):
        for isi in ("nvapi-" + "a" * 24, "1234567890:" + "b" * 35, GRUP, RUMAH + "/x", TAILSCALE):
            hasil = s.periksa("a.py", isi.encode()); self.assertTrue(hasil, isi[:6]); self.assertNotIn(isi, str(hasil))
        self.assertTrue(s.periksa("config.yaml", b'allow_from: ["' + b"987654321" + b'"]'))
        self.assertIn("X_KEY", str(s.periksa("a.py", b"x rahasia-sekali-1", kunci={"X_KEY": b"rahasia-sekali-1"})))
        for f in (".env", "a/.env.lama", "samaran.txt", "x.db", "Panduan.pdf"): self.assertTrue(s.periksa(f, b""), f)

    def test_contoh_boleh(self):
        isi = b"['111111111', '222222222'] -1001234567890:36 /Users/NAMA/.x 100.64.0.1 100.64.0.0/10"
        self.assertEqual(s.periksa("config.yaml", isi), [])

    def test_ganti(self):
        with tempfile.TemporaryDirectory() as t:
            f, m = Path(t) / "f.txt", Path(t) / "m"; m.write_text("# catatan\nBudi=Rekan\nPak Budi=Pemilik\n")
            pasangan = s.baca_samaran(m); f.write_text("Pak Budi dan Budi"); self.assertTrue(s.periksa("f.txt", f.read_bytes(), pasangan))
            m.unlink(); s.ganti(t, pasangan); self.assertEqual(f.read_text(), "Pemilik dan Rekan")
        with self.assertRaises(SystemExit), tempfile.TemporaryDirectory() as t:
            (Path(t) / "m").write_text("tanpa tanda"); s.baca_samaran(Path(t) / "m")


if __name__ == "__main__":
    unittest.main()
