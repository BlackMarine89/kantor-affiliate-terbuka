import io, json, os, sqlite3, sys, tempfile, unittest, wave
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parent))
from uji_agen import LLM, agen, inti, kantor
LOLOS = {"penilaian": [{"nomor": i, "klaim_produk": "", "didukung_data": True, "masalah": ""} for i in range(1, 80)]}
import types
H, D, A = kantor.harian, sys.modules["kantor.drama"], sys.modules["kantor.animasi"]
def ad(**k): return {"narasi": "Kerupuk di rumah gue hilang lagi tadi malam.", "latar": "dapur", "waktu": "siang", "tokoh": [{"nama": "gue", "ekspresi": "kaget", "sikap": "diam"}], "benda": ["toples"], "letak": "meja", "kamera": "lebar", "efek": "tidak", "tulisan": ["HILANG"], "ucapan": ""} | k
KEJUT = "Ternyata Ibu yang menyimpannya!"
def naskah(**k): return {"rancangan": {}, "judul": "Kerupuk yang Hilang", "caption": "Siapa pelakunya? #drama", "ringkasan": "Kerupuk hilang.", "kalimat_kejutan": KEJUT, "adegan": [ad() for _ in range(11)] + [ad(narasi=KEJUT), ad()]} | k
class Uji(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); os.environ["KANTOR_DATA"] = self.t.name; inti.siapkan(); self.llm, self.kirim = LLM(), []
        self.k = agen.Kantor(types.SimpleNamespace(llm=self.llm), {"GEMINI_API_KEY": "x"}.get, {}.get)
        self.k.kirim = lambda t, x: self.kirim.append((t, x)); self.k.kirim_video = lambda t, f, x: self.kirim.append((t + "+video", x))
        self.buat = mock.patch.object(D, "buat", side_effect=lambda a, kaki, f, kunci, foto=(), bibit=1: (f.write_bytes(b"v"), 45.0)[1]).start(); self.addCleanup(mock.patch.stopall)
    def tearDown(self): self.t.cleanup()
    def habis(self):
        while self.k.kerjakan_satu(): pass
    def produk(self, foto=True):
        p = inti.catat_produk({"url": "https://shopee.co.id/r", "nama": "Toples kedap", "fakta": "Tutupnya rapat"})
        with inti.ubah() as db: db.execute("UPDATE produk SET status='disetujui'")
        if foto: inti.foto_produk(p).write_bytes(b"j")
        return p
    def test_drama_sampai_persetujuan(self):
        self.llm.antre = [naskah(), naskah(), LOLOS]; self.assertIn("C1 mulai", H.perintah("drama rebutan remote TV", "1")); self.habis()
        self.assertEqual(self.kirim[0][0], "persetujuan+video"); self.assertIn("Drama komedi", self.kirim[0][1]); self.assertIn("/setuju C1", self.kirim[0][1])
        self.assertIn("rebutan remote TV", self.llm.panggil[0]["input"][0]["text"]); self.assertEqual([i for i, a in enumerate(self.buat.call_args[0][0]) if a["efek"] == "kaget"], [11]); self.assertEqual(self.buat.call_args[0][1], "Cerita fiksi · Animasi dan suara AI")
        P = kantor.posting; self.assertEqual(P.tujuan({"akun": {"instagram": "a", "tiktok": "b"}}, H.ambil(1)), ["instagram", "tiktok"])
        self.llm.antre = [naskah(), naskah(caption="Yang ini lain sekali ceritanya. #lucu"), LOLOS]; H.perintah("drama", "1"); self.habis(); self.assertIn("Kerupuk yang Hilang: Kerupuk hilang.", self.llm.panggil[3]["input"][0]["text"])
    def test_drama_produk(self):
        p = self.produk(); tanpa = naskah(); foto = [ad(tokoh=[], benda=["foto_produk"], efek="sinar")]
        benar = naskah(caption="Lihat sendiri. Video ini berisi link affiliate. #dapur", adegan=foto + naskah()["adegan"])
        self.llm.antre = [tanpa, tanpa, LOLOS, benar, LOLOS]; H.perintah(f"drama P{p}", "1"); self.habis(); self.assertEqual(self.llm.antre, [])
        self.assertIn("Mengandung link affiliate", self.buat.call_args[0][1]); self.assertEqual(self.buat.call_args[0][4], [b"j"]); h = H.ambil(1); self.assertTrue(H.jualan(h))
        self.assertEqual(kantor.posting.tujuan({"akun": {"instagram": "a"}, "facebook": {"nyala": True, "nama": "F"}}, h), ["facebook"]); self.assertIn("foto_produk", self.llm.panggil[0]["instructions"])
        with inti.ubah() as db: db.execute("UPDATE produk SET status='ditolak'")
        with self.assertRaises(inti.Salah): H.perintah(f"drama P{p}", "1")
    def test_klaim_produk_ditahan(self):
        p = self.produk(); a = [ad(tokoh=[], benda=["foto_produk"])] + naskah()["adegan"]
        for teks in ("Gue beli toplesnya cuma Rp15.000.", "Ini toples terbaik."):
            isi = naskah(caption="Video ini berisi link affiliate.", adegan=a[:-1] + [ad(narasi=teks)]); r, m = H.rapikan_drama(isi, True)
            self.assertTrue(H._rumus({"jenis": "drama", "produk_id": p}, isi, r, None, [], [])); self.assertEqual(m, [])
    def test_rapikan(self):
        r, m = H.rapikan_drama(naskah(adegan=[ad(tokoh=[{"nama": "hantu"}], benda=["naga"]), ad(ucapan="halo", letak="tangan"), ad(tokoh=[{"nama": "kucing", "ekspresi": "x", "sikap": "terbang"}], ucapan="meong"), ad(benda=["foto_produk"])] + naskah()["adegan"][3:]), False)
        self.assertEqual(r[0]["tokoh"][0]["sikap"], "berpikir"); self.assertEqual(r[1]["tokoh"][0]["sikap"], "memegang"); self.assertEqual((r[1]["ucapan"], r[1]["tulisan"]), ("HALO", [])); self.assertEqual((r[2]["ucapan"], r[2]["tokoh"][0]["sikap"]), ("", "diam")); self.assertEqual(r[3]["benda"], []); self.assertEqual(m, [])
        self.assertTrue(any("kejutan" in x for x in H.rapikan_drama(naskah(adegan=[ad(narasi="Kucingnya tidur.")] * 13), False)[1])); self.assertIn("Gue: HALO", H.kalimat(r, "J", "C"))
    def test_balon_dibatasi(self):
        r, m = H.rapikan_drama(naskah(adegan=[ad(ucapan=f"halo {i}") for i in range(11)] + [ad(narasi=KEJUT, ucapan="kaget"), ad(ucapan="akhir")]), False)
        n = [i for i, a in enumerate(r) if a["ucapan"]]; self.assertEqual(m, []); self.assertLessEqual(len(n), 7); self.assertTrue({0, 11, 12} <= set(n))
    def test_rencana_berganti(self):
        s = date(2026, 12, 28); r = [H.rencana(s + timedelta(days=i)) for i in range(49)]
        self.assertEqual(r[1::7], ["produk"] * 7); self.assertEqual(r[3::7], ["drama"] * 7); isi = [x for x in r if x in H.PUTARAN]
        self.assertEqual(len(isi), 21)
        for i in range(15): self.assertEqual(len(set(isi[i:i + 7])), 7)
    def test_ide(self):
        ide = {"ide": [{"jenis": j, "judul": __import__("hashlib").md5(f"{j}{i}".encode()).hexdigest(), "isi": "Isi."} for j in H.IDE_JENIS for i in range(4)]}
        self.llm.antre = [ide]; H.minta_ide(); self.assertIn("sedang", H.minta_ide()); self.habis(); d = H.ide(); self.assertTrue(all(len(x) == 3 for x in d.values()))
        x = d["drama"][0]; self.assertIn("C1 mulai", H.pakai_ide(x["id"])); self.assertEqual(H.ambil(1)["topik"], f"{x['judul']}: Isi."); self.assertEqual(len(H.ide()["drama"]), 2)
        with self.assertRaises(inti.Salah): H.pakai_ide(x["id"])
        self.assertIn("Belum dibuat", H.pakai_ide(d["tebak"][0]["id"])); self.assertEqual(len(H.ide()["tebak"]), 3)
    def test_ide_kurang_tidak_menghapus(self):
        with inti.ubah() as db: db.execute("INSERT INTO ide_konten(jenis,judul,dibuat) VALUES('drama','Ide lama','x')")
        self.llm.antre = [{"ide": []}]; H.minta_ide(); self.k.kerjakan_satu(); self.assertEqual(len(H.ide()["drama"]), 1)
    def test_urutan_penulis(self):
        self.k.kunci = {"GEMINI_API_KEY": "x", "OPENROUTER_API_KEY": "y"}.get; self.llm.antre = [RuntimeError("402"), naskah(), naskah(), LOLOS]; H.perintah("drama", "1"); self.habis()
        self.assertEqual([c.get("provider") for c in self.llm.panggil], ["openrouter", "gemini", "openrouter", None]); self.assertEqual(len(self.kirim), 1)
    def test_nama_lain(self):
        self.llm.antre = [RuntimeError()] * 2; H.perintah("fyi", "1"); self.assertEqual(H.ambil(1)["jenis"], "ilmu")
        with self.assertRaises(inti.Salah): H.perintah("produk topik bebas", "1")
    def test_basis_data_lama(self):
        lama = inti.SKEMA.replace("jenis TEXT NOT NULL, topik TEXT NOT NULL DEFAULT '', judul TEXT NOT NULL DEFAULT '',\n  bagian", "jenis TEXT NOT NULL CHECK(jenis IN('cara','ilmu','mitos','cerita','produk')), topik TEXT NOT NULL DEFAULT '', judul TEXT NOT NULL DEFAULT '',\n  bagian"); self.assertNotEqual(lama, inti.SKEMA)
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"KANTOR_DATA": t}):
            db = sqlite3.connect(Path(t) / "kantor.db"); db.executescript(lama); db.execute("INSERT INTO harian(id,jenis,judul,status,dibuat) VALUES(7,'cara','Mesin','menunggu','x')"); db.commit(); db.close()
            inti.siapkan(); inti.siapkan(); self.assertEqual(H.ambil(7)["judul"], "Mesin")
            with inti.ubah() as b: self.assertEqual(b.execute("INSERT INTO harian(jenis,status,dibuat) VALUES('drama','menulis','x')").lastrowid, 8)
class Waktu(unittest.TestCase):
    def test_pasangkan(self):
        k = [(0, "a" * 20), (0, "b" * 20), (1, "c" * 40)]; self.assertEqual(D.pasangkan([(0, 1), (1.4, 2.4), (3, 4), (4.1, 5.1)], k), [(0, 1, 0, 1), (1, 2, 1, 2), (2, 3, 2, 4)])
        with self.assertRaises(RuntimeError): D.pasangkan([], k)
    def test_susun_dan_musik(self):
        R = 24000; b = io.BytesIO(); w = wave.open(b, "wb"); w.setparams((1, 2, R, 0, "NONE", "")); w.writeframes(b"\1\0" * R * 5); w.close()
        a = [{"narasi": "Satu dua tiga empat.", "efek": "tidak"}, {"narasi": "Lima enam tujuh delapan!", "efek": "kaget"}]
        a = [x | {"tokoh": [], "waktu": "siang", "kamera": "lebar", "tulisan": [], "ucapan": ""} for x in a]
        with tempfile.TemporaryDirectory() as t, mock.patch.object(D, "_potong", return_value=[(0, 2), (3, 5)]):
            isi, akhir = D.susun(b.getvalue(), a, Path(t)); self.assertEqual([len(x["kata"]) for x in isi], [4, 4]); self.assertAlmostEqual(isi[0]["dur"] + isi[1]["dur"], akhir, 2); self.assertTrue(isi[1]["kata"][3][2])
            D.musik(isi, akhir, 3, Path(t) / "m.wav"); self.assertGreater((Path(t) / "m.wav").stat().st_size, akhir * R)
    def test_gambar_lengkap(self):
        js = D.halaman().decode(); self.assertIn("function layar(", js); self.assertNotIn("function orang(", js)
        for x in (*D.SIKAP,): self.assertIn(f"{x}:[[", js)
        for x in D.LATAR: self.assertRegex(js, rf"[\n{{]{x}:\(t,m\)")
class Gambar(unittest.TestCase):
    @unittest.skipUnless(Path(A.CHROME).exists(), "butuh Chrome")
    def test_semua_susunan_tergambar(self):
        """Setiap letak, tempat, sikap, dan jumlah tokoh benar-benar digambar; satu galat di drama.js menggagalkan uji ini."""
        orang = [{"nama": n, "ekspresi": D.EKSPRESI[i % len(D.EKSPRESI)], "sikap": s} for i, (n, s) in enumerate(zip(D.TOKOH * 3, D.SIKAP))]
        a = [dict(tokoh=orang[i % 11:i % 11 + n], letak=l, benda=[["termos"], ["gelas", "uap"], []][i % 3] if l not in D.PAPAN else ["gelas", "uap"]) for i, (n, l) in enumerate((n, l) for n in range(4) for l in D.LETAK + D.PAPAN)] + [dict(tokoh=[o], letak="lantai", benda=["ayam_goreng"]) for o in orang]
        isi = [x | {"i": i, "mulai": i * 2.0, "dur": 2.0, "latar": D.LATAR[i % len(D.LATAR)], "waktu": ("siang", "malam")[i % 2], "kamera": D.KAMERA[i % 4], "efek": D.EFEK[i % 3], "tulisan": ["SATU", "DUA"], "ucapan": "HALO" if i % 4 == 1 and x["tokoh"] else "", "cap": False, "kata": [[i * 2.0, "kata", True]]} for i, x in enumerate(a)]
        n = []; A.gambar({"adegan": isi, "akhir": len(isi) * 2.0, "kaki": "uji", "foto": [], "cek": [i * 2 + 1 for i in range(len(isi))]}, lambda nama, b: n.append(len(b)), 60, D.halaman())
        self.assertEqual(len(n), len(isi)); self.assertGreater(min(n), 20000)
if __name__ == "__main__": unittest.main()
