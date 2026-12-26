import os, sys, tempfile, time, unittest
from pathlib import Path
os.environ["KANTOR_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inti, obrolan, dasbor
class Uji(unittest.TestCase):
    def setUp(self):
        inti.siapkan(); obrolan.siapkan(); self.minta = []
        with inti.ubah() as db: db.execute("DELETE FROM obrolan")
    def tunggu(self):
        for _ in range(100):
            if not any(p["status"] == "menunggu" for p in obrolan.daftar()): return
            time.sleep(.02)
    def test_ingat_dan_aman(self):
        obrolan.tanya = lambda p: self.minta.append(p) or "<img src=x onerror=alert(1)> **ya**"
        obrolan.kirim("satu"); self.tunggu(); obrolan.kirim("dua"); self.tunggu()
        self.assertEqual([m["content"] for m in self.minta[1][1:]], ["satu", "<img src=x onerror=alert(1)> **ya**", "dua"])
        self.assertNotIn("<img", dasbor.isi_chat()); self.assertIn("<b>ya</b>", dasbor.isi_chat())
    def test_perintah_dan_panjang_ditolak(self):
        for t in ("/setuju P1", " /tolak K1", "", "x" * 2001):
            with self.assertRaises(inti.Salah): obrolan.kirim(t)
        self.assertEqual(obrolan.daftar(), [])
    def test_satu_per_satu_dan_gagal(self):
        def mati(p): time.sleep(.3); raise ConnectionRefusedError
        obrolan.tanya = mati; obrolan.kirim("a")
        with self.assertRaises(inti.Salah): obrolan.kirim("b")
        with self.assertRaises(inti.Salah): obrolan.bersihkan()
        self.tunggu(); self.assertEqual(obrolan.daftar()[-1]["status"], "gagal"); obrolan.bersihkan(); self.assertEqual(obrolan.daftar(), [])
if __name__ == "__main__": unittest.main()
