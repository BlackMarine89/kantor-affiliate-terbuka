import os, sys, tempfile, threading, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inti

BAIK = {"hook": "Dapur sempit? Lihat rak ini.", "naskah": "0-3 detik: tunjukkan dapur.\n3-15 detik: pasang rak.",
        "caption": "Rak bumbu 3 tingkat. Link affiliate di bio.", "gambar": ["rak"]}

class Uji(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); os.environ["KANTOR_DATA"] = self.t.name; inti.siapkan()
    def tearDown(self): self.t.cleanup()
    def produk(self, url="https://shopee.co.id/rak-i.1.2", **k):
        return inti.catat_produk({"url": url, "nama": "Rak bumbu", "harga": 45000, "komisi_persen": 10, "fakta": "Tinggi 40 cm"} | k)
    def konten(self):
        p = self.produk(); inti.ajukan_produk(p); inti.putuskan("P", p, "setuju", "1", "Pemilik")
        return p, inti.simpan_konten(p, 1, BAIK, [], "m")
    def p(self, id_):
        with inti.buka() as db: return inti.ambil(db, "produk", id_)

    def test_url(self):
        for u in ("http://shopee.co.id/a", "https://shopee.co.id.jahat.com/a", "https://contoh.com/a", "", "https://jahatshopee.co.id/x"):
            with self.assertRaises(inti.Salah): inti.periksa_url(u)
        self.assertEqual(inti.periksa_url("https://vt.tiktok.com/abc/")[0], "tiktok")
        self.assertEqual(inti.periksa_url("https://www.tokopedia.com/t/p?src=x")[1], "tokopedia.com/t/p")
    def test_link_sama_satu_produk(self):
        a = self.produk(); b = self.produk(url="https://shopee.co.id/rak-i.1.2?sp=1", rating=4.9)
        self.assertEqual(a, b); self.assertEqual(self.p(a)["rating"], 4.9); self.assertEqual(self.p(a)["harga"], 45000)
    def test_skor_tidak_menebak(self):
        s = inti.skor(self.p(self.produk())); self.assertEqual(s["per_jual"], 4500); self.assertEqual(s["kosong"], ["terjual", "rating", "video"]); self.assertEqual(s["kelengkapan"], 35)
        s = inti.skor(self.p(self.produk(url="https://shopee.co.id/b", harga=None, komisi_persen=None))); self.assertIsNone(s["nilai"])
    def test_setuju_ganda_satu_pekerjaan(self):
        p = self.produk(); inti.ajukan_produk(p); hasil = []
        def f():
            try: inti.putuskan("P", p, "setuju", "1", "x"); hasil.append(1)
            except inti.Salah: hasil.append(0)
        ts = [threading.Thread(target=f) for _ in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(sum(hasil), 1)
        with inti.buka() as db: self.assertEqual(db.execute("SELECT COUNT(*) FROM pekerjaan WHERE jenis='konten'").fetchone()[0], 1)
    def test_pekerjaan_diambil_sekali(self):
        with inti.ubah() as db: inti.antre(db, "a", "konten", {}); inti.antre(db, "a", "konten", {})
        self.assertIsNotNone(inti.ambil_pekerjaan()); self.assertIsNone(inti.ambil_pekerjaan())
    def test_belum_diajukan_tak_bisa_disetujui(self):
        with self.assertRaises(inti.Salah): inti.putuskan("P", self.produk(), "setuju", "1", "x")
    def test_ditahan_tak_bisa_disetujui(self):
        p = self.produk(); k = inti.simpan_konten(p, 1, BAIK, ["masalah"], "m")
        with self.assertRaises(inti.Salah): inti.putuskan("K", k, "setuju", "1", "x")
        self.assertIn("versi 2", inti.putuskan("K", k, "revisi", "1", "x", "perbaiki"))
    def test_alur_sampai_tayang(self):
        p, k = self.konten()
        with self.assertRaises(inti.Salah): inti.tandai_tayang(k, "https://tiktok.com/x")
        inti.putuskan("K", k, "setuju", "1", "x"); inti.tandai_tayang(k, "https://tiktok.com/x")
        self.assertTrue(inti.catat_komisi(k, 4500, "A1")); self.assertFalse(inti.catat_komisi(k, 4000, "A1"))
        self.assertEqual(inti.kinerja()["per_konten"][0]["komisi"], 4000)
    def test_aturan(self):
        p = self.p(self.produk()); self.assertEqual(inti.cek_aturan(p, BAIK, []), [])
        def c(**k): return " ".join(inti.cek_aturan(p, BAIK | k, []))
        self.assertIn("affiliate", c(caption="Rak bagus")); self.assertIn("paling unggul", c(hook="Rak terbaik!"))
        self.assertIn("jaminan", c(hook="Awet 100%")); self.assertIn("memakai", c(naskah="aku sudah pakai ini"))
        self.assertIn("internal", c(caption=BAIK["caption"] + " [cek harga]")); self.assertIn("99", c(hook="Cuma 99 ribu"))
        self.assertEqual(c(hook="Cuma Rp45.000, tinggi 40 cm"), ""); self.assertEqual(c(hook="Cuma 45rb"), "")
        self.assertIn("mirip", " ".join(inti.cek_aturan(p, BAIK, [BAIK["caption"]])))
    def test_impor(self):
        _, k = self.konten()
        csv = f"Order ID,Komisi,Sub ID\nA1,\"Rp4.500\",K{k}\nA2,\"1.250,00\",\n"
        self.assertEqual(inti.impor_komisi("shopee", csv), {"baru": 2, "diperbarui": 0, "tanpa_konten": 1})
        self.assertEqual(inti.impor_komisi("shopee", csv)["baru"], 0)
        with self.assertRaises(inti.Salah): inti.impor_komisi("shopee", "Order ID,Komisi\nB1,500\nB2,abc\n")
        with inti.buka() as db: self.assertEqual(db.execute("SELECT COUNT(*),SUM(nilai) FROM komisi").fetchone()[:], (2, 5750))
        with self.assertRaises(inti.Salah): inti.impor_komisi("shopee", "a,b\n1,2\n")
    def test_macet(self):
        with inti.ubah() as db: inti.antre(db, "k", "konten", {}); inti.antre(db, "m", "kartu_produk", {})
        inti.ambil_pekerjaan(); inti.ambil_pekerjaan(); inti.pulihkan_macet(-1)
        with inti.buka() as db: self.assertEqual(dict(db.execute("SELECT kunci,status FROM pekerjaan").fetchall()), {"k": "antri", "m": "perlu_dicek"})
if __name__ == "__main__": unittest.main()
