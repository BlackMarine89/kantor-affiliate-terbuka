import os, sys, unittest
from unittest import mock
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from uji_agen import BAIK, LOLOS, Uji as Dasar, inti, kantor
IDE = {"ide": [{"nama": f"Barang {i}", "kata_kunci": "rak lipat", "alasan": "Dapur sempit.", "ide_video": "Meja penuh."} for i in range(5)]}
def jam(h, hari=26): return datetime(2026, 12, hari, h, 5)
class Jadwal(unittest.TestCase):
    setUp, tearDown, orang, habis = Dasar.setUp, Dasar.tearDown, Dasar.orang, Dasar.habis
    def tua(self, hari=5):
        with inti.ubah() as db: db.execute("UPDATE konten SET dibuat=?", ((datetime.now().astimezone() - timedelta(days=hari)).isoformat(),))
    def tayang(self):
        self.llm.antre = [BAIK, LOLOS]; self.habis(); self.orang("setuju", "K1"); self.orang("tayang", "K1 https://tiktok.com/a"); self.kirim.clear()
    def test_sekali_sehari_dan_kejar(self):
        self.tayang(); inti.jadwalkan(jam(6)); self.habis(); self.assertEqual(self.kirim, [])
        inti.jadwalkan(jam(7)); inti.jadwalkan(jam(7)); self.habis(); self.assertEqual([t for t, _ in self.kirim], ["laporan"])
        inti.jadwalkan(jam(7, 27)); self.habis(); self.assertEqual(len(self.kirim), 2)
        inti.jadwalkan(jam(23, 28)); self.habis(); self.assertEqual(len(self.kirim), 2)
    def test_terlewat_jauh(self):
        self.tayang(); inti.jadwalkan(jam(15)); self.habis(); self.assertEqual(self.kirim, [])
        self.assertEqual({j[1]: j[3] for j in inti.jadwal_hari_ini(jam(15))}["Laporan pagi"], "terlewat")
    def test_mati(self):
        self.tayang(); kantor._jadwal("mati"); inti.jadwalkan(jam(7)); self.habis(); self.assertEqual(self.kirim, [])
        kantor._jadwal("nyala"); inti.jadwalkan(jam(7)); self.habis(); self.assertEqual(len(self.kirim), 1)
    def test_ide(self):
        self.tayang(); self.llm.antre = [RuntimeError("kuota"), IDE]; kantor._jadwal("riset"); self.habis(); self.assertEqual(self.kirim, [])
        with inti.ubah() as db: db.execute("UPDATE pekerjaan SET mulai_setelah=0")
        self.habis(); self.assertEqual([t for t, _ in self.kirim], ["riset", "riset"]); self.assertIn("HP tidak tersambung", " ".join(x for _, x in self.kirim)); self.assertEqual(len(inti.usulan_terbaru()), 5)
        self.llm.antre = [IDE]; kantor._jadwal("riset"); self.habis(); self.assertEqual(len(self.kirim), 2)  # semua ulangan ditolak
    def test_ide_mengaku_laris_dibuang(self):
        self.tayang(); self.llm.antre = [{"ide": [u | {"alasan": "Sedang viral."} for u in IDE["ide"]]}]; kantor._jadwal("riset"); self.habis(); self.assertEqual(self.kirim, [])
    def test_konten_baru(self):
        self.tayang(); self.assertIn("Tidak ada", kantor._jadwal("konten")); self.tua()
        self.llm.antre = [BAIK, LOLOS, BAIK | {"hook": "Botol kecap selalu jatuh?", "caption": "Sudut dapur jadi rapi. Link affiliate di bio."}, LOLOS]  # caption dan hook sama ditolak, lalu diperbaiki
        self.assertIn("P1", kantor._jadwal("konten")); self.habis(); self.assertIn("KONTEN K2 · versi 2 · lolos", self.kirim[-1][1])
        self.assertIn("Tidak ada", kantor._jadwal("konten"))
    def test_ditolak_tidak_ditulis_lagi(self):
        self.llm.antre = [BAIK, LOLOS]; self.habis(); self.orang("tolak", "K1 jelek"); self.tua(); self.assertIn("Tidak ada", kantor._jadwal("konten"))
    def test_pengingat(self):
        self.assertEqual(inti.pengingat(), ""); self.llm.antre = [BAIK, LOLOS]; self.habis(); self.assertIn("/setuju K1", inti.pengingat())
        self.orang("setuju", "K1"); self.assertIn("/tayang K1", inti.pengingat()); self.assertIn("K1 setuju oleh Pemilik", inti.rekap(datetime.now()))
    def test_mingguan(self):
        self.tayang(); R = sys.modules["kantor.riset"]; n = []
        def tanya(a, i):
            n.append(a[:20])
            if "Agen Riset" in a: return "**Ringkasan**\nRamai rak.\n## Yang ramai:\n- Rak naik (https://a.id/x)\n**Sudut konten**\nRahasia", '{"url": "https://a.id/x", "title": "A"}'
            if len(n) == 2: raise OSError("putus")
            return "FOKUS MINGGU INI\nRekam P1.\nRENCANA HARIAN\nSenin: rekam P1\nYANG DIIUKUR\nklik", ""
        with mock.patch.object(R, "tanya", tanya), mock.patch.object(inti, "JADWAL", {"mingguan": inti.JADWAL["mingguan"]}):
            inti.jadwalkan(jam(7, 27)); self.habis(); self.assertEqual(n, [])  # Minggu
            self.assertEqual(inti.jadwal_hari_ini(jam(7, 27))[0][3], "tiap Senin")
            inti.jadwalkan(jam(7, 28)); inti.jadwalkan(jam(8, 28)); self.habis(); self.assertEqual((len(n), self.kirim), (2, []))  # rencana gagal
            with inti.ubah() as db: db.execute("UPDATE pekerjaan SET mulai_setelah=0")
            self.habis(); self.assertEqual(len(n), 3)  # risetnya tidak diulang
        self.assertEqual([t for t, _ in self.kirim], ["laporan"]); x = self.kirim[0][1]
        for b in ("Ramai rak.", "- Rak naik ([1])", "[1] https://a.id/x", "Rekam P1.", "Senin: rekam P1"): self.assertIn(b, x)
        for b in ("Rahasia", "klik", "**"): self.assertNotIn(b, x)
        self.assertEqual(inti.jadwal_hari_ini(jam(9, 28))[1][3], "selesai")
        self.assertIn("mulai", kantor._jadwal("mingguan")); self.assertIn("masih", kantor._jadwal("mingguan"))
del Dasar
if __name__ == "__main__": unittest.main()
