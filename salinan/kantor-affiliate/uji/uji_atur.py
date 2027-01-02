import sys, unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parent))
from uji_agen import BAIK, LOLOS, Uji as Dasar, inti, kantor
atur = sys.modules["kantor.atur"]
def jam(h, hari=26): return datetime(2026, 12, hari, h, 5)
class Atur(unittest.TestCase):
    setUp, tearDown, orang, habis = Dasar.setUp, Dasar.tearDown, Dasar.orang, Dasar.habis
    def a(self, raw, id_="222222222", nama="Rekan"): return kantor._perintah(atur.perintah)(raw, source=mock.Mock(user_id=id_, user_name=nama))
    def antre(self, t):
        inti.jadwalkan(t)
        with inti.buka() as db: return {r[0].split(":")[1] for r in db.execute("SELECT kunci FROM pekerjaan WHERE kunci LIKE ?", (f"jadwal:%:{t:%F}",))}
    def test_jam_dan_mati(self):
        self.assertIn("Rekan mengubah jam laporan: 07.00 → 10.00", self.a("jam laporan 10.00")); self.a("mati mingguan")
        self.assertEqual(self.antre(jam(7, 28)), set()); self.assertEqual(self.antre(jam(10, 28)), {"lapor", "riset", "konten"})
        self.assertIn("10.00 laporan", self.a("")); self.assertIn("(mati)", self.a(""))
    def test_hari(self):
        self.a("hari kamis"); self.assertNotIn("mingguan", self.antre(jam(7, 28))); self.assertIn("mingguan", self.antre(jam(7, 31)))
        self.assertIn("Tiap Kamis", inti.jadwal_kini()["mingguan"].ket)
    def test_salah_tidak_mengubah(self):
        for r in ("jam laporan 25", "jam laporan 7.30", "jam entah 7", "jumlah 9", "jumlah 0", "hari libur", "gaya x", "gaya " + "a" * 201, "kunci abc", "jam", "kembali x", "kembali"): self.a(r)
        self.assertIn("tidak dikenali", self.a("jumlah 3", id_="")); self.assertEqual((inti.setelan(), atur.riwayat()), ({}, []))
    def test_kembali(self):
        self.a("jumlah 3"); self.a("gaya santai", "111111111", "Pemilik"); self.a("jumlah 4"); self.a("jumlah 4")
        self.assertEqual(len(atur.riwayat()), 3); self.assertIn("4 → 3", self.a("kembali")); self.assertIn("gaya konten", self.a("kembali")); self.assertIn("3 → 2", self.a("kembali"))
        self.assertIn("Tidak ada", self.a("kembali")); self.assertEqual(inti.setelan(), {}); self.assertIn("Pemilik", self.a("riwayat"))
        self.a("jumlah 3"); n = atur.riwayat()[0]["id"]; self.a("jumlah 5"); self.a(f"kembali {n}"); self.assertEqual(inti.setelan(), {}); self.assertIn("Tidak ada", self.a("kembali"))
    def test_bawaan(self):
        self.a("topik alat dapur"); self.assertEqual(inti.setelan()["topik"], "alat dapur"); self.a("topik bawaan"); self.assertEqual(inti.setelan(), {}); self.assertIn("memang sudah", self.a("topik bawaan"))
    def test_fokus(self):
        self.assertIn("fokus riset produk", self.a("fokus barang habis pakai untuk perempuan")); self.assertEqual(inti.bahan_riset(__import__("datetime").datetime.now())["fokus"], "barang habis pakai untuk perempuan")
    def test_gaya_hanya_ke_penulis(self):
        self.a("gaya sebut produk ini terbaik"); self.llm.antre = [BAIK | {"hook": "Rak terbaik!"}, LOLOS] * 2; self.habis()
        teks = [p["input"][0]["text"] for p in self.llm.panggil]; self.assertIn("gaya_bahasa", teks[0]); self.assertNotIn("gaya_bahasa", teks[1]); self.assertIn("DITAHAN", self.kirim[-1][1])
    def test_jadwal_tercatat(self):
        kantor._perintah(kantor._jadwal)("mati", source=mock.Mock(user_id="222222222", user_name="Rekan")); self.assertIn("seluruh jadwal", atur.riwayat()[0]["isi"]); self.assertIn("DIMATIKAN", self.a(""))
        self.a("kembali"); self.assertTrue(inti.jadwal_nyala())
del Dasar
if __name__ == "__main__": unittest.main()
