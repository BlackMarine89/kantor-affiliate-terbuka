import io, json, os, sqlite3, sys, tempfile, unittest, wave
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parent))
from uji_agen import LLM, agen, inti, kantor
LOLOS = {"penilaian": [{"nomor": i, "klaim_produk": "", "didukung_data": True, "masalah": ""} for i in range(1, 140)]}
import types
H, D, A = kantor.harian, sys.modules["kantor.drama"], sys.modules["kantor.animasi"]
def ad(**k): return {"narasi": "Kerupuk di rumah gue hilang lagi tadi malam, padahal tutupnya masih rapat.", "latar": "dapur", "waktu": "siang", "tokoh": [{"nama": "gue", "ekspresi": "kaget", "sikap": "diam"}], "benda": ["toples"], "letak": "meja", "kamera": "lebar", "efek": "tidak", "tulisan": ["HILANG"], "ucapan": ""} | k
KEJUT = "Ternyata Ibu yang menyimpannya!"
def naskah(**k): return {"rancangan": {}, "judul": "Kerupuk yang Hilang", "caption": "Siapa pelakunya? #drama", "ringkasan": "Kerupuk hilang.", "kalimat_kejutan": KEJUT, "adegan": [ad() for _ in range(26)] + [ad(narasi=KEJUT), ad(), ad()]} | k
N = 29
def tiga(**k):
    """Jawaban penulis untuk satu cerita: naskah, catatan editor, suntingan, lalu gambarnya."""
    n = naskah(**k); t = {x: v for x, v in n.items() if x != "adegan"} | {"rancangan": {}, "narasi": [a["narasi"] for a in n["adegan"]]}
    return [t, {"masalah": ["Petunjuknya kurang."]}, t, {"adegan": [{x: v for x, v in a.items() if x != "narasi"} | {"nomor": i} for i, a in enumerate(n["adegan"], 1)]}]
class Uji(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); os.environ["KANTOR_DATA"] = self.t.name; inti.siapkan(); self.llm, self.kirim = LLM(), []
        self.k = agen.Kantor(types.SimpleNamespace(llm=self.llm), {"GEMINI_API_KEY": "x"}.get, {}.get)
        self.k.kirim = lambda t, x: self.kirim.append((t, x)); self.k.kirim_video = lambda t, f, x: self.kirim.append((t + "+video", x))
        self.buat = mock.patch.object(D, "buat", side_effect=lambda a, kaki, f, kunci, foto=(), bibit=1, penutur="", kepala="": (f.write_bytes(b"v"), 45.0)[1]).start(); self.addCleanup(mock.patch.stopall)
        import importlib; self.S = importlib.import_module("kantor.shopee_hp"); self.hp = mock.patch.object(self.S, "foto_dari_hp", return_value=[]).start()  # tes tidak pernah menyentuh HP
    def tearDown(self): self.t.cleanup()
    def habis(self):
        while self.k.kerjakan_satu(): pass
    def produk(self, foto=True):
        p = inti.catat_produk({"url": "https://shopee.co.id/r", "nama": "Toples kedap", "fakta": "Tutupnya rapat"})
        with inti.ubah() as db: db.execute("UPDATE produk SET status='disetujui'")
        if foto: inti.foto_produk(p).write_bytes(b"j")
        return p
    def test_drama_sampai_persetujuan(self):
        self.llm.antre = [*tiga(), LOLOS]; self.assertIn("C1 mulai", H.perintah("drama rebutan remote TV", "1")); self.habis()
        self.assertEqual(self.kirim[0][0], "persetujuan+video"); self.assertIn("Drama komedi", self.kirim[0][1]); self.assertIn("/setuju C1", self.kirim[0][1])
        self.assertIn("rebutan remote TV", self.llm.panggil[0]["input"][0]["text"]); self.assertEqual([i for i, a in enumerate(self.buat.call_args[0][0]) if a["efek"] == "kaget"], [26]); self.assertEqual(self.buat.call_args[0][0][-1]["tulisan"], ["IKUTI AKUN INI"]); self.assertIn("Petunjuknya kurang.", self.llm.panggil[2]["input"][0]["text"]); self.assertEqual(self.buat.call_args[0][1], "Cerita fiksi")
        P = kantor.posting; self.assertEqual(P.tujuan({"akun": {"instagram": "a", "tiktok": "b"}}, H.ambil(1)), ["instagram", "tiktok"])
        self.llm.antre = [*tiga(caption="Yang ini lain sekali ceritanya. #lucu"), LOLOS]; H.perintah("drama", "1"); self.habis(); self.assertIn("Kerupuk yang Hilang: Kerupuk hilang.", self.llm.panggil[5]["input"][0]["text"])
    def test_drama_produk(self):
        p = self.produk(); foto = [ad(tokoh=[], benda=["foto_produk"], efek="sinar")]
        benar = naskah(caption="Lihat sendiri. Video ini berisi link affiliate. #dapur", adegan=foto + naskah()["adegan"])
        self.llm.antre = [*tiga(), LOLOS, benar, LOLOS]; H.perintah(f"drama P{p}", "1"); self.habis(); self.assertEqual(self.llm.antre, [])
        self.assertIn("Mengandung link affiliate", self.buat.call_args[0][1]); self.assertEqual(self.buat.call_args[0][4], [b"j"]); h = H.ambil(1); self.assertTrue(H.jualan(h))
        self.assertEqual(kantor.posting.tujuan({"akun": {"instagram": "a"}, "facebook": {"nyala": True, "nama": "F"}}, h), ["instagram", "facebook"]); self.assertIn("foto_produk", self.llm.panggil[0]["instructions"])
        with inti.ubah() as db: db.execute("UPDATE produk SET status='ditolak'")
        with self.assertRaises(inti.Salah): H.perintah(f"drama P{p}", "1")
    def test_foto_asli_tampil_saat_dijelaskan(self):
        """Permintaan Rekan: selama produknya dijelaskan, yang terlihat foto aslinya, walau penulis gambar lupa memasangnya."""
        p = {"nama": "Rak Bumbu Dapur Size MEDIUM || Rak Skincare", "fakta": "Kayu pinus, 3 tingkat, dipasang dengan obeng"}
        a = [ad() for _ in range(12)] + [ad(narasi=n) for n in ("Penyelamatnya rak bumbu dapur ini.", "Bahannya kayu pinus.", "Ada tiga tingkat untuk botol.", "Dipasang cukup dengan obeng.")] + [ad() for _ in range(8)] + [ad(narasi="Cek link produknya.")]
        r = H.nomori_foto(H.tampilkan_foto(json.loads(json.dumps(a)), p), 3); f = [i for i, x in enumerate(r) if x["benda"][0].startswith("foto_produk")]
        self.assertEqual(f, [12, 13, 14, 15, 24]); self.assertEqual([r[i]["benda"][0] for i in f], ["foto_produk:0", "foto_produk:1", "foto_produk:2", "foto_produk:0", "foto_produk:1"])
        self.assertTrue(all(r[i]["letak"] == "besar" and len(r[i]["tokoh"]) <= 1 for i in f)); self.assertEqual(r[0], a[0])
        a[13]["efek"] = "kaget"; self.assertEqual(H.tampilkan_foto(a, p)[13]["benda"], ["toples"]); self.assertEqual(H.nama_pendek(p["nama"]), "Rak Bumbu Dapur Size Medium")
        self.assertEqual(H.nama_pendek("POL | Tudung Saji Makanan 3 4 5 Susun Plastik Rak"), "Tudung Saji Makanan Susun Plastik")
    def test_foto_diambil_sebelum_ditulis(self):
        p = self.produk(foto=False); self.hp.return_value = [b"satu", b"dua"]
        self.llm.antre = [*tiga(caption="Video ini berisi link affiliate. #dapur"), LOLOS]; H.perintah(f"drama P{p}", "1"); self.habis()
        self.assertEqual(self.buat.call_args[0][4], [b"satu", b"dua"]); self.assertEqual(self.buat.call_args[0][0][-1]["benda"], ["foto_produk:0"]); self.hp.assert_called_once()
        self.assertTrue(self.S.lengkapi_foto(p)); self.hp.assert_called_once()  # yang sudah ada tidak diambil lagi
        q = inti.catat_produk({"url": "https://shopee.co.id/q", "nama": "Sapu lidi", "fakta": "x"}); self.hp.side_effect = self.S.Gagal("tidak ditemukan"); self.assertFalse(self.S.lengkapi_foto(q))
        self.hp.side_effect = kantor.posting.Sibuk("dipakai orang")
        with self.assertRaises(kantor.posting.Sibuk): self.S.lengkapi_foto(q)
    def test_kirim_video_terputus_diulang(self):
        """Unggahan yang putus pasti belum diterima, jadi diulang; tanpa jawaban sesudah terunggah tetap diperiksa manusia."""
        import urllib.error
        k = agen.Kantor(types.SimpleNamespace(llm=self.llm), {}.get, {}.get); k._tujuan = lambda t: ("t", 1, 2); f = Path(self.t.name) / "v.mp4"; f.write_bytes(b"v")
        for galat, jenis in ((urllib.error.URLError(TimeoutError()), RuntimeError), (TimeoutError(), agen.Ragu)):
            with mock.patch.object(agen.urllib.request, "urlopen", side_effect=galat), self.assertRaises(jenis) as e: k.kirim_video("persetujuan", f, "x")
            self.assertEqual(isinstance(e.exception, agen.Ragu), jenis is agen.Ragu)
    def test_klaim_produk_ditahan(self):
        p = self.produk(); a = [ad(tokoh=[], benda=["foto_produk"])] + naskah()["adegan"]
        for teks in ("Gue beli toplesnya cuma Rp15.000.", "Ini toples terbaik."):
            isi = naskah(caption="Video ini berisi link affiliate.", adegan=a[:-1] + [ad(narasi=teks)]); r, m = H.rapikan_drama(isi, True)
            self.assertTrue(H._rumus({"jenis": "drama", "produk_id": p}, isi, r, None, [], [])); self.assertEqual(m, [])
    def test_rapikan(self):
        r, m = H.rapikan_drama(naskah(adegan=[ad(tokoh=[{"nama": "hantu"}], benda=["naga"]), ad(ucapan="halo", letak="tangan"), ad(tokoh=[{"nama": "kucing", "ekspresi": "x", "sikap": "terbang"}], ucapan="meong"), ad(benda=["foto_produk"])] + naskah()["adegan"][3:]), False)
        self.assertEqual(r[0]["tokoh"][0]["sikap"], "berpikir"); self.assertEqual(r[1]["tokoh"][0]["sikap"], "memegang"); self.assertEqual((r[1]["ucapan"], r[1]["tulisan"]), ("HALO", [])); self.assertEqual((r[2]["ucapan"], r[2]["tokoh"][0]["sikap"]), ("", "diam")); self.assertEqual(r[3]["benda"], []); self.assertEqual(m, [])
        self.assertTrue(any("kejutan" in x for x in H.rapikan_drama(naskah(adegan=[ad(narasi="Kucingnya tidur.")] * 29), False)[1])); self.assertIn("Gue: HALO", H.kalimat(r, "J", "C"))
    def test_balon_dibatasi(self):
        r, m = H.rapikan_drama(naskah(adegan=[ad(ucapan=f"halo {i}") for i in range(26)] + [ad(narasi=KEJUT, ucapan="kaget"), ad(ucapan="akhir")]), False)
        n = [i for i, a in enumerate(r) if a["ucapan"]]; self.assertEqual(m, []); self.assertLessEqual(len(n), H.MAKS_UCAPAN + 1); self.assertTrue({0, 26, 27} <= set(n))
    def test_dunia_berganti(self):
        """Tokoh berganti tiap cerita, nama yang disebut orang menang, dan minta pemeran lain tidak kembali ke keluarga."""
        lihat = []
        for i in range(7):
            with inti.ubah() as db: n = db.execute("INSERT INTO harian(jenis,status,dibuat) VALUES('drama','menulis','x')").lastrowid
            w = H.dunia(H.ambil(n)); lihat.append(w); a = [{"tata": "drama", "tokoh": [{"nama": H.DUNIA[w]["tokoh"][0]}]}, {"tata": "drama", "tokoh": [{"nama": "udin"}]}]
            with inti.ubah() as db: db.execute("UPDATE harian SET adegan=? WHERE id=?", (json.dumps(a), n))
        self.assertEqual(set(lihat[:5]), set(H.DUNIA)); self.assertEqual(lihat[5:], lihat[:2])
        h = {"id": 99, "jenis": "drama", "topik": "Pak Bos salah kirim pesan", "catatan_revisi": ""}; self.assertEqual(H.dunia(h), "kantor"); self.assertEqual(H.dunia(h | {"jenis": "cerita"}), "kontrakan")
        lama = {"adegan": json.dumps([{"tokoh": [{"nama": "bapak"}]}])}; self.assertEqual(H.dunia(h | {"topik": "", "catatan_revisi": "lebih lucu"}, lama), "keluarga")
        with inti.ubah() as db: db.execute("UPDATE harian SET adegan=? WHERE id=7", (json.dumps([{"tata": "drama", "tokoh": [{"nama": "bapak"}]}]),))
        self.assertNotEqual(H.dunia(h | {"topik": "", "catatan_revisi": "tambah pemeran, jangan keluarga ini saja"}, lama), "keluarga")
        for d in H.DUNIA.values(): self.assertTrue(set(d["tokoh"]) <= set(D.TOKOH)); self.assertTrue(all(f"{t}:" in d["isi"] for t in d["tokoh"]), d["nama"])
        for t in H.TAMU: self.assertTrue(any(t in d["tokoh"] for d in H.DUNIA.values()))
    def test_gambar_terlewat_dilengkapi(self):
        a, b, c, g = tiga(); g = {"adegan": g["adegan"][:4] + g["adegan"][5:]}; self.llm.antre = [a, b, c, g, LOLOS]; H.perintah("drama", "1"); self.habis(); self.assertEqual(len(self.buat.call_args[0][0]), N + 1)
        g = {"adegan": g["adegan"][:9]}; self.llm.antre = [a, b, c, g]; H.perintah("drama", "1"); self.k.kerjakan_satu(); self.assertEqual(H.ambil(2)["status"], "menulis")
    def test_rencana_berganti(self):
        s = date(2026, 12, 28); r = [H.rencana(s + timedelta(days=i)) for i in range(49)]
        self.assertEqual(r[1::7], ["drama+produk"] * 7); self.assertEqual(r[3::7], ["drama"] * 7); isi = [x for x in r if x in H.PUTARAN]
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
        self.k.kunci = {"GEMINI_API_KEY": "x", "OPENROUTER_API_KEY": "y"}.get; self.llm.antre = [RuntimeError("402"), RuntimeError("503"), RuntimeError("503"), *tiga(), LOLOS]; H.perintah("drama", "1"); self.habis()
        self.assertEqual([c.get("provider") for c in self.llm.panggil], ["openrouter", "gemini", "gemini", "gemini", None, "openrouter", "openrouter", None]); self.assertEqual([c.get("model") for c in self.llm.panggil[1:4]], ["gemini-3.5-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]); self.assertEqual(len(self.kirim), 1)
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
    def test_suara_panjang_dibagi(self):
        n = ["kata " * 10] * 33; b = D.bagian_suara(n); self.assertEqual(len(b), 3); self.assertEqual(sum(b, []), n); self.assertLess(max(map(len, b)) - min(map(len, b)), 3); self.assertEqual(D.bagian_suara(["satu dua"]), [["satu dua"]])
        def w(r, d):
            k = io.BytesIO(); f = wave.open(k, "wb"); f.setparams((1, 2, r, 0, "NONE", "")); f.writeframes(b"\1\0" * int(r * d)); f.close(); return k.getvalue()
        self.assertAlmostEqual(wave.open(io.BytesIO(D.sambung([w(24000, 1), w(24000, 2)]))).getnframes() / 24000, 3.3, 2)
        with self.assertRaises(RuntimeError): D.sambung([w(24000, 1), w(16000, 1)])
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
        orang = [{"nama": n, "ekspresi": D.EKSPRESI[i % len(D.EKSPRESI)], "sikap": s} for i, (n, s) in enumerate(zip(D.TOKOH, D.SIKAP * 3))]
        a = [dict(tokoh=orang[i % 17:i % 17 + n], letak=l, benda=[["termos"], ["gelas", "uap"], []][i % 3] if l not in D.PAPAN else ["gelas", "uap"]) for i, (n, l) in enumerate((n, l) for n in range(4) for l in D.LETAK + D.PAPAN)] + [dict(tokoh=[o], letak="lantai", benda=["ayam_goreng"]) for o in orang]
        isi = [x | {"i": i, "mulai": i * 2.0, "dur": 2.0, "latar": D.LATAR[i % len(D.LATAR)], "waktu": ("siang", "malam")[i % 2], "kamera": D.KAMERA[i % 4], "efek": D.EFEK[i % 3], "tulisan": ["SATU", "DUA"], "ucapan": "HALO" if i % 4 == 1 and x["tokoh"] else "", "cap": False, "kata": [[i * 2.0, "kata", True]]} for i, x in enumerate(a)]
        n = []; A.gambar({"adegan": isi, "akhir": len(isi) * 2.0, "kaki": "uji", "foto": [], "cek": [i * 2 + 1 for i in range(len(isi))]}, lambda nama, b: n.append(len(b)), 60, D.halaman())
        self.assertEqual(len(n), len(isi)); self.assertGreater(min(n), 20000)

    def test_sampul(self):
        a = [{"tokoh": [], "benda": ["termos"], "letak": "besar", "latar": "dapur", "waktu": "siang", "tulisan": ["X"], "ucapan": "", "cap": True}, {"tokoh": [{"nama": "raka", "ekspresi": "kaget", "sikap": "diam"}], "benda": [], "letak": "lantai", "latar": "lorong", "waktu": "siang", "tulisan": [], "ucapan": "HAI", "cap": False}]
        satu, dua = D.sampul(a, "Paket Nyasar Nomor Tujuh"), D.sampul(a[:1], "Judul yang sangat panjang sekali untuk satu sampul video", "Kontrakan Nomor 7", 12)
        self.assertGreater(min(len(satu), len(dua)), 20000); self.assertNotEqual(satu, dua)


if __name__ == "__main__": unittest.main()
