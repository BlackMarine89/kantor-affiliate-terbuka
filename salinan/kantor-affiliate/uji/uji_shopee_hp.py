import os, sys, tempfile, unittest
from contextlib import contextmanager
from pathlib import Path
os.environ["KANTOR_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inti, posting, shopee_hp as s


def b(teks, x, y, t=40): return {"teks": teks, "id": "", "kelas": "", "kotak": [x - 40, y - t // 2, x + 40, y + t // 2], "sakelar": False, "nyala": False}

# Disalin dari layar asli, 27 Desember 2026
LAYAR = [b("sikat celah jendela", 455, 154), b("Terlaris", 681, 292), b("Komisi XTRA", 554, 436),
         b("Kemoceng Sikat Pembersih Debu Kipas Angin Jendela Tirai Gordern Ac Serbaguna", 277, 1113), b("Rp", 65, 1257), b("12.500", 153, 1248), b("10RB+ terjual", 279, 1305), b("Komisi s.d. 15%", 226, 1368),
         b("0ANGOLA Sikat Kloset Duduk/Jongkok 2IN1 D83", 799, 1113), b("Sampel Gratis", 875, 1187), b("Rp", 587, 1257), b("65.900", 675, 1248), b("224 terjual", 801, 1305), b("Komisi s.d. 7,5%", 748, 1368),
         b("0ANGOLA Sikat Dorong Lantai D46 Alat Sikat", 277, 2024), b("Rp", 65, 2164), b("42.900", 153, 2156)]
UTAMA = [b("Performa Saya tanggal 26-12-2026", 523, 290), b("0", 194, 387), b("Klik", 194, 445), b("3", 540, 387), b("Pesanan", 540, 445), b("Rp1.250", 885, 387), b("Komisi Kotor", 885, 445)]
AFF = "https://shopee.co.id/opaanlp/1109570888/25736458962?utm_medium=affiliates&utm_source=an_1"


class Uji(unittest.TestCase):
    def setUp(self):
        inti.siapkan(); posting.siapkan()
        with inti.ubah() as db:
            for t in ("keputusan", "harian", "produk", "pekerjaan", "setelan", "usulan"): db.execute(f"DELETE FROM {t}")
            db.execute("INSERT INTO setelan VALUES('affiliate_shopee','an_1')")
            db.execute("INSERT INTO usulan(nama,kata_kunci,alasan,ide_video,dibuat) VALUES('Sikat Jendela','sikat celah jendela','a','v','x')")
        self.arah, self.pesan = AFF, []
        for i in range(1, 9): inti.foto_produk(1, i).unlink(missing_ok=True)
        asli = {n: getattr(s, n) for n in ("_arah", "buka_affiliate", "cari", "hasil_cari", "kembali_ke_utama", "ambil_link", "ambil_foto")}; pakai = posting.pakai_hp
        self.addCleanup(lambda: ([setattr(s, n, f) for n, f in asli.items()], setattr(posting, "pakai_hp", pakai)))
        s._arah = lambda l: self.arah
        s.buka_affiliate = s.kembali_ke_utama = lambda: None; s.cari = lambda k: None; s.hasil_cari = lambda n=3: s.kartu(LAYAR)
        s.ambil_link = lambda n: ("https://s.shopee.co.id/contohLink1", n + " dilengkapi pegangan panjang")

        s.ambil_foto = lambda n: self.foto; self.foto = [b"\xff\xd8satu", b"\xff\xd8dua"]

        @contextmanager
        def bebas(): yield
        posting.pakai_hp = bebas; layar = posting.layar; self.layar = LAYAR; posting.layar = lambda: self.layar; self.addCleanup(lambda: setattr(posting, "layar", layar))

    def jalan(self, nomor=1, kata=""):
        def tanya(aturan, bahan, *a, **k): self.bahan = bahan; return {"nomor": nomor, "mudah_video": 9, "alasan": "mudah diperlihatkan"}, "m"
        s.pilih({"kata": kata}, tanya, lambda t, x: self.pesan.append((t, x)))

    def produk(self):
        with inti.buka() as db: return [dict(r) for r in db.execute("SELECT * FROM produk")]

    def test_kartu(self):
        k = s.kartu(LAYAR); self.assertEqual(len(k), 2)  # kartu ketiga terpotong, jadi tidak dipakai
        self.assertEqual((k[0]["harga"], k[0]["terjual"], k[0]["komisi_persen"], k[0]["bagikan"]), (12500, 10000, 15.0, [474, 1368]))
        self.assertEqual((k[1]["nama"], k[1]["harga"], k[1]["terjual"], k[1]["komisi_persen"], k[1]["bagikan"][0]), ("ANGOLA Sikat Kloset Duduk/Jongkok 2IN1 D83", 65900, 224, 7.5, 996))
        self.assertEqual([s._angka(x) for x in ("1,5RB+", "10RB+ terjual", "3.399", "x")], [1500, 10000, 3399, None])

    def test_foto_produk(self):
        g = lambda *q: {"teks": "", "id": "", "kelas": "android.widget.ImageView", "kotak": list(q), "sakelar": False, "nyala": False}
        l = LAYAR + [g(22, 530, 531, 1050), g(544, 530, 1053, 1050), g(22, 1441, 531, 1961), g(430, 1330, 510, 1400)]
        k = s.kartu(l)
        self.assertEqual([s.letak_foto(x, l) for x in k], [[22, 530, 531, 1050], [544, 530, 1053, 1050]])
        self.assertIsNone(s.letak_foto(k[0], LAYAR + [g(22, 800, 531, 1050)]))  # terpotong
        self.jalan(); f = [inti.foto_produk(self.produk()[0]["id"], n) for n in (1, 2)]; self.assertEqual([x.read_bytes() for x in f], self.foto); [x.unlink() for x in f]
        t = lambda s, x, y: g(x, y, x + 80, y + 40) | {"teks": s, "kelas": "android.widget.TextView"}
        self.assertEqual(s.letak_album([g(-300, 76, 312, 789), g(346, 76, 1059, 789), t("2/14", 200, 720), t("3/14", 950, 720)]), {3: [346, 76, 1059, 789]})
        self.assertEqual(s.letak_album([g(34, 219, 745, 931), t("1/11", 622, 853)]), {1: [34, 219, 745, 931]})  # teks promosi pendek membuat albumnya lebih rendah

    def test_produk_harus_sama_persis(self):
        n = "Rak Bumbu Dapur Size MEDIUM || Rak Skincare || Rak Kosmetik ||"
        self.assertTrue(s.sama(n, "Rak Bumbu Dapur Size MEDIUM || Rak Skincare || Rak Kosmetik")); self.assertFalse(s.sama(n, "Rak Bumbu Dapur Size Medium Full Kayu Pinus || Rak Bumbu"))
        self.assertFalse(s.sama("Rak Bumbu", n)); self.assertTrue(s.sama(n + " Rak Dapur Serbaguna Minimalis", n))

    def test_tanpa_foto_tetap_jalan(self):
        self.foto = []; self.jalan(); p = self.produk()[0]; self.assertEqual(p["status"], "disetujui"); self.assertFalse(inti.foto_produk(p["id"]).exists())

    def test_performa(self):
        self.assertEqual(s.performa(UTAMA), "Shopee Affiliate 26-12-2026: 0 klik, 3 pesanan, komisi kotor Rp1.250"); self.assertIsNone(s.performa(LAYAR))

    def test_dipilih_dan_langsung_bisa_dipakai(self):
        self.jalan(); p = self.produk()[0]
        self.assertEqual((p["status"], p["url"], p["link_aff"], p["mudah_video"]), ("disetujui", "https://shopee.co.id/product/1109570888/25736458962", "https://s.shopee.co.id/contohLink1", 5))
        self.assertIn("P1", self.pesan[0][1]); self.assertEqual(s.link_produk(p["id"])[0], p["link_aff"])
        with inti.buka() as db: self.assertEqual(db.execute("SELECT COUNT(*) FROM pekerjaan").fetchone()[0], 0)
        self.jalan(); self.assertNotIn("Kemoceng", str(self.bahan["produk"]))  # yang sudah tercatat tidak ditawarkan lagi
        self.assertIn("tidak dipakai lagi", self.pesan[-1][1]); self.assertEqual(len(self.produk()), 1)
        self.assertIn("ditolak", inti.putuskan("P", p["id"], "tolak", "1", "Rekan", "x")); self.assertEqual(self.produk()[0]["status"], "ditolak")

    def test_link_orang_lain_tidak_dipakai(self):
        for a in (AFF.replace("an_1", "an_2"), AFF.replace("shopee.co.id/", "jahat.id/"), "", "https://shopee.co.id/?utm_source=an_1"):
            self.arah = a; self.jalan()
        self.assertEqual(self.produk(), []); self.assertTrue(all("tidak dipakai" in x[1] for x in self.pesan))
        with self.assertRaises(s.Gagal): s.periksa_link("https://shopee.co.id/product/1/2")

    def test_tidak_ada_yang_layak(self):
        for n in (0, 99): self.jalan(n)
        s.hasil_cari = lambda n=3: []; self.jalan(kata="rak bumbu")
        self.assertEqual(self.produk(), []); self.assertEqual(len(self.pesan), 3)

    def test_ambil_link_menolak_produk_tertukar(self):
        self.assertTrue(s.mirip("Kemoceng Sikat Pembersih", "Jual Kemoceng Sikat Pembersih Debu | Shopee")); self.assertFalse(s.mirip("Kemoceng Sikat Pembersih", "Rak bumbu dapur")); self.assertFalse(s.mirip("", "x"))

    def test_teks_promosi_dibersihkan(self):
        self.assertEqual(s.bersih("Tudung saji, tutup transparan.\n👇 klik di sini https://s.shopee.co.id/1g?exp=1"), "Tudung saji, tutup transparan.")

    def test_sejenis(self):
        t = ["POL | Tudung Saji Makanan 3 4 5 Susun", "Tudung Saji Makanan Susun Transparan", "Rak Bumbu Dapur Medium Size 2 Susun", "Rak Bumbu Dapur Size MEDIUM || Rak Skincare", "Kapas Wajah Wanita", "Tisu Basah Wanita Isi 50", "An-Najah Sajadah Travel Gulung", "Tas Serut Plastik Travel Pouch"]
        self.assertEqual([(i, j) for i in range(8) for j in range(i) if inti.sejenis(t[i], t[j])], [(1, 0), (3, 2)])

    def test_barang_sejenis_tidak_ditawarkan(self):
        with inti.ubah() as db:
            db.execute("INSERT INTO produk(marketplace,nama,url,url_kunci,dibuat) VALUES('shopee','Kemoceng Sikat Debu Merek Lain','u','u','x')"); db.execute("INSERT INTO setelan VALUES('fokus','perempuan')")
        self.jalan(0); self.assertNotIn("Kemoceng", str(self.bahan["produk"])); self.assertEqual(self.bahan["fokus"], "perempuan"); self.assertIn("Kemoceng", str(self.bahan["produk_yang_sudah_ada"]))
        s.pilih({"kata": "kemoceng", "bebas": True}, lambda a, b, *x, **k: (setattr(self, "bahan", b), ({"nomor": 0, "mudah_video": 1, "alasan": ""}, "m"))[1], lambda *x: None); self.assertIn("Kemoceng", str(self.bahan["produk"])); self.assertNotIn("fokus", self.bahan)

    def test_satu_pekerjaan_per_ide(self):
        s.antrekan_ide([{"kata_kunci": f"kata {i}"} for i in range(5)])
        with inti.buka() as db: self.assertEqual(db.execute("SELECT COUNT(*) FROM pekerjaan WHERE jenis='pilih_produk'").fetchone()[0], 3)

    def test_kata_rinci_dicoba_lebih_umum(self):
        kata = []; s.cari = kata.append
        self.jalan(kata="sikat celah jendela kecil"); self.assertEqual(kata[:2], ["sikat celah jendela kecil", "sikat celah"])

    def test_keterangan_diutamakan(self):
        s.ambil_link = lambda n: ("https://s.shopee.co.id/contohLink1", "" if n.startswith("Kemoceng") else "Sikat dua sisi dengan pegangan")
        self.jalan(); p = self.produk()[0]; self.assertIn("ANGOLA", p["nama"]); self.assertEqual(p["fakta"], "Sikat dua sisi dengan pegangan")
        with inti.ubah() as db: db.execute("DELETE FROM produk")
        s.ambil_link = lambda n: ("https://s.shopee.co.id/contohLink1", ""); self.jalan(); p = self.produk()[0]; self.assertEqual(p["fakta"], p["nama"]); self.assertIn("Kemoceng", p["nama"])

    def test_link_gagal_mencoba_produk_lain(self):
        def link(n):
            if n.startswith("Kemoceng"): raise s.Gagal("tidak tersalin")
            return "https://s.shopee.co.id/contohLink1", "Sikat"
        s.ambil_link = link; self.jalan(); self.assertIn("ANGOLA", self.produk()[0]["nama"])

    def test_salin_info(self):
        n = "Pantyliner Softex Daun Sirih + Vitamin E Longer & Wider 30 pads x 3 Packs"
        t = lambda x: [b(f"Cek {x} dengan harga Rp39.700. Dapatkan di Shopee sekarang! https://s.shopee.co.id/contohLink2", 400, 154)]
        self.assertEqual(s.baca_info(n, t(n)), "https://s.shopee.co.id/contohLink2"); self.assertIsNone(s.baca_info(n, LAYAR))
        with self.assertRaises(s.Gagal): s.baca_info(n, t(n.replace(" x 3 Packs", " - Pantyliner")))
        lain = b("Hanqi Pantyliner Teratai Salju Herbal Perawatan Kewanitaan", 799, 1568); teks = b("Kapas Wajah Tipis terbuat dari bahan yang lembut dan nyaman", 500, 1620)
        self.assertEqual((s.teks_promo([lain], [lain]), s.teks_promo([lain, teks], [lain])), ("", teks["teks"]))

    def test_antrean_tidak_dobel(self):
        self.assertIn("mencari", s.antrekan("rak")); self.assertIn("masih", s.antrekan())


if __name__ == "__main__": unittest.main()
