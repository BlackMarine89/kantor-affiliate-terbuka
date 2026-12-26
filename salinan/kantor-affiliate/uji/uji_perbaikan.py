import json, os, stat, sys, tempfile, time, unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import inti, perbaikan as pb
IQ = ("111111111", "Pemilik")
LOG = "2026-12-26 07:00:01,502 ERROR kantor_affiliate: pekerja kantor tersandung\nTraceback (most recent call last):\n  File \"/x/agen.py\", line 429, in jalan\n    urlopen(timeout=3)\n{}\n"
class Uji(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); r = Path(self.t.name).resolve(); os.environ["KANTOR_DATA"] = str(r / "kantor")
        self.kode = r / "kode"; (self.kode / "uji").mkdir(parents=True); (r / "logs").mkdir()
        (self.kode / "agen.py").write_text("x = 1\n"); (self.kode / "perbaikan.py").write_text("y = 1\n"); (self.kode / "uji/uji_a.py").write_text("print(1)\n")
        self.pesan, self.ubah = [], lambda d: (d / "agen.py").write_text("x = 2\n")
        def claude(d, p): self.ubah(d); return "Penyebabnya x."
        self.tanya = mock.Mock(side_effect=claude); self.r = r; self.log = r / "logs/errors.log"; self.log.write_text("awal\n")
        self.p = [mock.patch.multiple(pb, RUMAH=r, KODE=self.kode, kirim=self.pesan.append, tanya_claude=self.tanya, sudah_masuk=lambda: True, layanan_mati=lambda: [], uji=mock.Mock(return_value=""), mulai_ulang=mock.Mock(), sehat=mock.Mock(return_value=True))]
        [x.start() for x in self.p]; pb.siapkan(); pb.putaran()
    def tearDown(self): [x.stop() for x in self.p]; self.t.cleanup()
    def eror(self, akhir="KeyError: 'a'"):
        with self.log.open("a") as h: h.write(LOG.format(akhir))
        pb.putaran()
    def st(self): return [x["status"] for x in pb.daftar()]
    def test_lapor_lalu_pasang(self):
        self.eror(); self.assertEqual(self.st(), ["siap"]); self.assertEqual((self.kode / "agen.py").read_text(), "x = 1\n")
        self.assertIn("/perbaikan pasang F1", self.pesan[-1]); self.assertIn("+x = 2", pb.beda(1))
        self.assertIn("dipasang dalam", pb.perintah("pasang F1", *IQ)); pb.putaran()
        self.assertEqual(self.st(), ["terpasang"]); self.assertEqual((self.kode / "agen.py").read_text(), "x = 2\n")
    def test_tidak_sehat_dikembalikan(self):
        self.eror(); pb.perintah("pasang F1", *IQ); pb.sehat.side_effect = [False, True]; pb.putaran()
        self.assertEqual(self.st(), ["dibatalkan"]); self.assertEqual((self.kode / "agen.py").read_text(), "x = 1\n"); self.assertIn("berjalan lagi", self.pesan[-1])
    def test_kode_sudah_berubah(self):
        self.eror(); (self.kode / "agen.py").write_text("x = 9\n"); pb.perintah("pasang F1", *IQ); pb.putaran()
        self.assertEqual(self.st(), ["dibatalkan"]); self.assertEqual((self.kode / "agen.py").read_text(), "x = 9\n")
    def test_sama_dan_batas_harian(self):
        self.eror(); self.eror(); self.assertEqual(len(self.st()), 1)
        for i in "bcdef": self.eror(f"KeyError: '{i}'")
        self.assertEqual(len(self.st()), 3)
    def test_gangguan_luar(self):
        for x in ("RuntimeError: HTTP 429", "URLError: getaddrinfo failed"): self.eror(x)
        self.assertEqual(self.st(), ["luar"] * 2); self.tanya.assert_not_called(); self.assertEqual(self.pesan, [])
    def test_berkas_terlarang_dan_uji_gagal(self):
        self.ubah = lambda d: (d / "perbaikan.py").write_text("z"); self.eror(); self.assertEqual(self.st(), ["gagal"]); self.assertEqual(self.tanya.call_count, 2)
        self.ubah = lambda d: (d / "uji/uji_a.py").write_text(""); self.eror("KeyError: 'b'"); self.assertEqual(self.st()[0], "gagal")
        self.ubah = lambda d: (d / "agen.py").write_text("x = 3\n"); pb.uji.return_value = "rusak"; self.eror("KeyError: 'c'"); self.assertEqual(self.st()[0], "gagal")
        with self.assertRaises(inti.Salah): pb.perintah("pasang F1", *IQ)
    def test_akhir_tahun(self):
        self.eror()
        with mock.patch.object(pb, "AKHIR", datetime.now() - timedelta(1)):
            self.tanya.reset_mock(); self.eror("KeyError: 'z'"); pb.putaran()
            self.assertEqual(self.st(), ["ditolak"]); self.tanya.assert_not_called(); self.assertEqual(sum("berakhir" in x for x in self.pesan), 1)
            with self.assertRaises(inti.Salah): pb.perintah("cek", *IQ)
        self.assertEqual(pb.AKHIR, datetime(2027, 1, 1))
    def test_mati_dan_pengirim(self):
        with self.assertRaises(inti.Salah): pb.perintah("mati", "", "")
        pb.perintah("mati", *IQ); self.eror(); self.assertEqual(self.st(), []); pb.perintah("nyala", *IQ); pb.putaran(); self.assertEqual(self.st(), [])
    def test_pekerjaan_dan_rahasia(self):
        with inti.ubah() as db: db.execute("INSERT INTO pekerjaan(kunci,jenis,data,status,coba,galat,diubah) VALUES('konten:1','konten','{}','perlu_dicek',3,?,1)", ("KeyError: 12345678:" + "a" * 35 + " x@y.com 081234567890",))
        self.ubah = lambda d: None; pb.putaran(); x = pb.daftar()[0]
        self.assertEqual(x["status"], "tanpa_ubah"); self.assertNotIn("aaaaaaa", x["laporan"] + x["judul"]); self.assertNotIn("x@y.com", x["laporan"]); self.assertNotIn("0812", x["laporan"])
        pb.putaran(); self.assertEqual(len(self.st()), 1)
    def test_claude_gagal_dicoba_lagi(self):
        self.tanya.side_effect = RuntimeError("Claude menolak: limit"); self.eror(); self.assertEqual(self.st(), ["baru"]); pb.putaran(); self.assertEqual(self.tanya.call_count, 1)
        for _ in range(2):
            with inti.ubah() as db: db.execute("UPDATE perbaikan SET diubah=0")
            pb.putaran()
        self.assertEqual(self.st(), ["gagal"]); self.assertIn("limit", self.pesan[-1])
    def test_layanan_mati(self):
        with mock.patch.object(pb, "layanan_mati", lambda: ["Dashboard"]):
            pb.putaran(); pb.putaran(); self.assertEqual(self.st(), []); pb.putaran(); self.assertEqual(len(self.st()), 1); pb.putaran(); self.assertEqual(len(self.st()), 1)
    def test_cek(self):
        self.ubah = lambda d: None; pb.perintah("cek", *IQ); pb.putaran(); self.assertIn("Sambungan ke Claude berjalan", self.pesan[-1])
    def test_lewat_sesi(self):
        with mock.patch.object(pb, "sudah_masuk", lambda: False), mock.patch("builtins.print") as cetak:
            self.eror(); self.assertEqual(self.st(), ["baru"]); n = len(self.pesan); pb.putaran(); self.assertEqual(len(self.pesan), n)
            pb.sesi("tunggu"); self.assertIn("F1 menunggu", cetak.call_args[0][0]); pb.sesi("mulai", "F1"); pb.putaran(); self.assertEqual(self.st(), ["dikerjakan"])
            with self.assertRaises(SystemExit): pb.sesi("mulai", "F1")
            d = pb.ruang(1) / "baru"; (d / "agen.py").write_text("x = 5\n"); pb.uji.return_value = "rusak"
            with self.assertRaises(SystemExit): pb.sesi("selesai", "F1", "beres")
            self.assertEqual(self.st(), ["dikerjakan"]); pb.uji.return_value = ""; pb.sesi("selesai", "F1", "beres"); self.assertEqual(self.st(), ["siap"]); self.assertIn("pasang F1", self.pesan[-1])
            pb.perintah("pasang F1", *IQ); pb.putaran(); self.assertEqual((self.kode / "agen.py").read_text(), "x = 5\n")
            self.eror("KeyError: 'q'"); pb.sesi("mulai", "F2")
            with inti.ubah() as db: db.execute("UPDATE perbaikan SET diubah=0,dibuat=? WHERE id=2", (time.time() - 7 * 3600,))
            n = len(self.pesan); pb.putaran(); pb.putaran(); self.assertEqual(self.st()[0], "baru"); self.assertEqual(len(self.pesan), n + 1); self.assertIn("belum diambil", self.pesan[-1])
if __name__ == "__main__": unittest.main()
