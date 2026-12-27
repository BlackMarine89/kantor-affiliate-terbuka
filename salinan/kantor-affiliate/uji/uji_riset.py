import json, os, sys, tempfile, time, unittest
from pathlib import Path
os.environ["KANTOR_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inti, obrolan, riset, dasbor
BUKTI = json.dumps({"web": [{"url": "https://a.id/x-1", "title": "Judul \"A\" <b>", "description": "tumbuh 21,5 persen, Rp42.9 triliun"}]}, indent=2)
class Uji(unittest.TestCase):
    def setUp(self):
        inti.siapkan(); obrolan.siapkan(); riset.siapkan(); dasbor.posting.siapkan()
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
    def test_konten_harian_dan_posting_hp(self):
        with inti.ubah() as db:
            db.execute("INSERT INTO harian(id,jenis,judul,status,dibuat) VALUES(901,'ilmu','Cara uap <b>',?,?)", ("disetujui", inti.kini()))
            db.execute("INSERT INTO harian(id,jenis,judul,status,dibuat) VALUES(902,'mitos','Mitos lama',?,?)", ("tayang", inti.kini()))
            db.execute("INSERT INTO harian(id,jenis,judul,status,dibuat) VALUES(903,'cerita','Sedang jalan',?,?)", ("video", inti.kini()))
            db.execute("INSERT INTO posting VALUES(901,'tiktok','gagal','aplikasi <i>macet',?)", (inti.kini(),)); db.execute("INSERT INTO posting VALUES(901,'instagram','ditekan','',?)", (inti.kini(),))
        try:
            h = dasbor.hidup(); self.assertIn("Posting otomatis tidak menyala", h); self.assertIn("/tayang C901 link", h)
            dasbor.posting.atur(nyala=True, akun={"instagram": "a", "tiktok": "b"}, facebook={"nama": "c", "nyala": True})
            h = dasbor.hidup(); self.assertIn("HP mempostingnya ke Instagram (ikut ke Facebook) dan TikTok", h); self.assertNotIn("/tayang C901 link", h)
            self.assertIn("aplikasi &lt;i&gt;macet", h); self.assertIn("sudah ditekan, belum dipastikan", h); self.assertIn("Membuat video C903", h); self.assertNotIn("uap <b>", h)
            self.assertIn("<h3>Tayang</h3><b>1</b>", h); self.assertIn("<h3>Konten dibuat</h3><b>3</b>", h)
        finally:
            with inti.ubah() as db: db.execute("DELETE FROM posting"); db.execute("DELETE FROM harian WHERE id>900"); db.execute("DELETE FROM setelan WHERE kunci='posting'")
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
