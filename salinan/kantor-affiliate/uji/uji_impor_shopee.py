import os, sys, tempfile, unittest
from pathlib import Path

os.environ["KANTOR_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import impor_shopee as imp, inti


class UjiImpor(unittest.TestCase):
    def setUp(self):
        inti.siapkan()

    def test_parse_dan_simpan_teks_dan_duplikat(self):
        teks = """
        1. Rak Bumbu Dapur 3 Susun
        https://s.shopee.co.id/abc123XYZ
        2. Botol Minyak Kaca Anti Tetes - https://s.shopee.co.id/def456UVW
        https://s.shopee.co.id/abc123XYZ
        """
        r1 = imp.impor({"teks": teks})
        self.assertEqual(r1["ditambahkan"], 2)
        self.assertEqual(r1["duplikat"], 1)
        r2 = imp.impor({"teks": teks})
        self.assertEqual(r2["ditambahkan"], 0)
        self.assertEqual(r2["duplikat"], 3)

    def test_parse_csv(self):
        csv_txt = (
            "Product Name,Price,Commission Rate,Sales,Rating,Offer Link\n"
            "Dispenser Sabun Otomatis,Rp 75.000,8%,1.2rb,4.9,https://s.shopee.co.id/csv001AAA\n"
        )
        r = imp.impor({"teks": csv_txt})
        self.assertEqual(r["ditambahkan"], 1)
        with inti.buka() as db:
            row = db.execute("SELECT nama, harga, komisi_persen, terjual, rating FROM produk WHERE url=?", ("https://s.shopee.co.id/csv001AAA",)).fetchone()
        self.assertEqual((row["nama"], row["harga"], row["komisi_persen"], row["terjual"], row["rating"]), ("Dispenser Sabun Otomatis", 75000, 8.0, 1200, 4.9))


if __name__ == "__main__":
    unittest.main()
