import json, os, sys, tempfile, time, unittest
from pathlib import Path
os.environ["KANTOR_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inti, obrolan, riset, dasbor
BUKTI = json.dumps({"web": [{"url": "https://a.id/x-1", "title": "Judul \"A\" <b>", "description": "tumbuh 21,5 persen, Rp42.9 triliun"}]}, indent=2)
class Uji(unittest.TestCase):
    def setUp(self):
        inti.siapkan(); obrolan.siapkan(); riset.siapkan()
        with inti.ubah() as db: db.execute("DELETE FROM riset"); db.execute("DELETE FROM usulan")
    def tunggu(self, j):
        for _ in range(100):
            if riset.daftar(j)[0]["status"] != "menunggu": return riset.daftar(j)[0]
            time.sleep(.02)
    def test_sumber_dan_angka(self):
        t, s, c = riset.sahkan("Naik 21.5 persen (https://a.id/x-1). [Lain](https://palsu.id/z) naik 77 persen. Lagi https://a.id/x-1.", BUKTI)
        self.assertEqual([x["judul"] for x in s], ['Judul "A" <b>']); self.assertIn("([1]).", t); self.assertIn("Lagi [1].", t); self.assertNotIn("palsu.id", t)
        self.assertIn("1 alamat dibuang", c); self.assertIn("77", c); self.assertNotIn("21", c)
    def test_tampil_aman(self):
        riset.tanya = lambda a, i: ("**Ringkasan** <script>x</script> https://a.id/x-1", BUKTI)
        riset.mulai("pasar", "dapur"); self.assertEqual(self.tunggu("pasar")["status"], "selesai")
        h = dasbor.hidup(); self.assertNotIn("<script>x", h); self.assertIn('href="https://a.id/x-1"', h); self.assertIn("&lt;b&gt;", h)
    def test_tanpa_sumber_gagal(self):
        riset.tanya = lambda a, i: ("Laris sekali https://palsu.id", ""); riset.mulai("pasar", "dapur")
        self.assertEqual(self.tunggu("pasar")["status"], "gagal"); self.assertNotIn("Laris sekali", dasbor.hidup())
    def test_batas(self):
        with self.assertRaises(inti.Salah): riset.mulai("pasar", "a")
        with self.assertRaisesRegex(inti.Salah, "bahan"): riset.mulai("marketing")
        riset.tanya = lambda a, i: time.sleep(.2) or ("x https://a.id/x-1", BUKTI)
        riset.mulai("pasar", "dapur")
        with self.assertRaisesRegex(inti.Salah, "masih"): riset.mulai("pasar", "kamar")
        self.tunggu("pasar")
        with inti.ubah() as db: db.executemany("INSERT INTO riset(jenis,topik,status,waktu) VALUES('pasar','t','selesai',?)", [(time.time(),)] * 9)
        with self.assertRaisesRegex(inti.Salah, "hari ini"): riset.mulai("pasar", "dapur")
unittest.main()
