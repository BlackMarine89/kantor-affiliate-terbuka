import io, json, sys, types, unittest, wave
from datetime import datetime
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parent))
from uji_agen import HARIAN, LLM, agen, inti, kantor
import os, tempfile
LOLOS = {"penilaian": [{"nomor": i, "klaim_produk": "", "didukung_data": True, "masalah": ""} for i in range(1, 140)]}
H, A, R = kantor.harian, sys.modules["kantor.animasi"], sys.modules["kantor.riset"]
N = "Pernahkah kamu melihat tutup panci basah padahal tadi kering sekali"
def info(**k): return {"narasi": N, "tata": "satu", "judul": ["TUTUP PANCI", "KOK BASAH?"], "benda": ["panci"], "teks": ["uap air"], "gerak": "diam", "partikel": "rapat", "tanda": "tidak"} | k
def kel(**k): return {"narasi": "Tutup panci basah padahal tadi kering sekali kata Bapak di dapur", "latar": "dapur", "waktu": "siang", "tokoh": [{"nama": "bapak", "ekspresi": "kaget", "sikap": "tunjuk"}], "benda": ["panci"], "letak": "meja", "kamera": "lebar", "efek": "tidak", "tulisan": ["KOK BASAH"], "ucapan": ""} | k
def ilmu(**k): return {"rancangan": {}, "judul": "Kenapa tutup panci basah?", "caption": "Ternyata ini sebabnya. #dapur", "ringkasan": "Uap jadi embun.", "kalimat_kejutan": "", "adegan": [kel() for _ in range(17)]} | k
def produk(**k): return {"judul": "Kenapa tutup panci basah?", "caption": "Ternyata ini sebabnya. #dapur", "adegan": [info() for _ in range(8)]} | k
def bagian(caption="Siapa pengirimnya? #cerita"):
    n = [N + "."] * 30
    t = {"rancangan": {}, "judul": "Paket Salah Alamat", "caption": caption, "ringkasan": "Raka menerima paket.", "kalimat_kejutan": N + ".", "narasi": n}
    g = {"nomor": 0, "latar": "lorong", "waktu": "malam", "tokoh": [{"nama": "raka", "ekspresi": "kaget", "sikap": "diam"}], "benda": ["paket"], "letak": "meja", "kamera": "lebar", "efek": "tidak", "tulisan": [], "ucapan": "Hah?"}
    return [t, {"masalah": []}, t, {"adegan": [g | {"nomor": i} for i in range(1, 31)]}]
FAKTA = {"topik": "Kenapa tutup panci basah?", "fakta": [{"isi": f"Uap air menjadi embun di tutup yang dingin {i}.", "url": u} for i, u in enumerate(("https://a.id/x", "https://b.org/y", "https://a.id/z"))]}
BUKTI = "https://a.id/x https://b.org/y https://a.id/z"
SAH = {"didukung": [1, 2, 3]}
class Uji(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); os.environ["KANTOR_DATA"] = self.t.name; inti.siapkan(); self.llm = LLM(); self.kirim = []
        self.k = agen.Kantor(types.SimpleNamespace(llm=self.llm), {"GEMINI_API_KEY": "x"}.get, {}.get)
        self.k.kirim = lambda t, x: self.kirim.append((t, x)); self.k.kirim_video = lambda t, f, x: self.kirim.append((t + "+video", x))
        self.riset = mock.patch.object(R, "tanya", return_value=(json.dumps(FAKTA), BUKTI)).start()
        buat = lambda ad, kaki, f, kunci, foto=(), bibit=1, penutur="", kepala="": (f.write_bytes(b"v"), 45.0)[1]
        self.buat = mock.patch.object(A, "buat", side_effect=buat).start(); mock.patch.object(sys.modules["kantor.drama"], "buat", self.buat).start(); self.addCleanup(mock.patch.stopall)
    def tearDown(self): self.t.cleanup()
    def orang(self, c, raw, uid="1"):
        f = {"harian": kantor._perintah(H.perintah), "tayang": kantor._perintah(kantor._tayang)}.get(c) or kantor._putus(c)
        return f(raw, source=types.SimpleNamespace(user_id=uid, user_name="Pemilik"))
    def habis(self):
        while self.k.kerjakan_satu(): pass
    def lagi(self):
        with inti.ubah() as db: db.execute("UPDATE pekerjaan SET mulai_setelah=0")
        self.habis()
    def test_ilmu_sampai_tayang(self):
        self.llm.antre = [SAH, ilmu(), LOLOS]; self.assertIn("C1 mulai", self.orang("harian", "ilmu")); self.habis()
        self.assertEqual([t for t, _ in self.kirim], ["persetujuan+video"]); x = self.kirim[0][1]
        for b in ("/setuju C1", "a.id, b.org", "#dapur"): self.assertIn(b, x)
        self.assertLess(len(x), 1024); self.assertIn("Sumber: a.id, b.org", self.buat.call_args[0][1]); self.assertEqual(self.buat.call_args[0][0][-1]["tata"], "drama")
        self.assertIn("/setuju C1", inti.pengingat()); self.assertIn("C1", inti.ringkasan())
        self.assertIn("belum bisa", self.orang("tayang", "C1 https://tiktok.com/a")); self.assertIn("tidak dikenali", self.orang("setuju", "C1", ""))
        self.assertIn("disetujui", self.orang("setuju", "C1")); self.assertIn("tidak sedang", self.orang("tolak", "C1 x")); self.habis()
        self.assertEqual(self.kirim[-1][0], "sosmed+video"); self.assertIn("/tayang C1", self.kirim[-1][1]); self.assertIn("tayang", self.orang("tayang", "C1 https://tiktok.com/a"))
        self.assertIn("C1 setuju oleh Pemilik", inti.rekap(datetime.now()))
    def test_sumber_palsu_dan_satu_situs_ditolak(self):
        for bukti, sah in (("https://a.id/x", SAH), ("https://a.id/x https://a.id/z", SAH), (BUKTI, {"didukung": [1]})):
            self.riset.return_value = (json.dumps(FAKTA), bukti); self.llm.antre = [sah]; h, _ = H.mulai("ilmu", terjadwal=True)
            with self.assertRaises(RuntimeError): H.tulis(h, self.k._tanya, agen)
        self.assertEqual(self.kirim, [])
    def test_riset_tidak_diulang(self):
        self.llm.antre = [SAH, RuntimeError("kuota"), RuntimeError("kuota")]; self.orang("harian", "cara"); self.habis(); self.llm.antre = [ilmu(), LOLOS]; self.lagi()
        self.assertEqual(self.riset.call_count, 1); self.assertEqual(len(self.kirim), 1)
    def test_tidak_didukung_ditahan(self):
        buruk = {"penilaian": [LOLOS["penilaian"][0] | {"klaim_produk": "sebab palsu", "didukung_data": False}, *LOLOS["penilaian"][1:]]}
        self.llm.antre = [SAH] + [ilmu(), buruk] * 3; self.orang("harian", "ilmu"); self.habis()
        self.assertEqual(self.buat.call_count, 0); self.assertEqual(self.kirim[0][0], "persetujuan"); self.assertIn("DITAHAN", self.kirim[0][1]); self.assertNotIn("/setuju", self.kirim[0][1]); self.assertIn("sebab palsu", self.kirim[0][1])
        self.assertIn("tidak sedang", self.orang("setuju", "C1")); self.llm.antre = [ilmu(), LOLOS]; self.assertIn("C2", self.orang("revisi", "C1 perbaiki")); self.habis()
        self.assertIn("versi 2", self.kirim[-1][1]); self.assertEqual(self.riset.call_count, 1)
    def test_angka_tanpa_sumber(self):
        ad, _ = H.rapikan(produk(adegan=[info(narasi="Suhunya 95 derajat.")]), "ilmu"); m = H._rumus({"jenis": "ilmu"}, ilmu(), ad, None, FAKTA["fakta"], [])
        self.assertIn("95", " ".join(m)); self.assertEqual(H._rumus({"jenis": "ilmu"}, ilmu(), ad, None, [{"isi": "Suhu 95 derajat"}], []), [])
    def test_cerita_berurutan(self):
        self.assertEqual(len(H.ALUR), 12)
        def satu(): self.llm.antre = [*bagian(), LOLOS]; r = self.orang("harian", "cerita"); self.habis(); return r
        satu(); self.assertIn("bagian 1", self.kirim[-1][1]); self.assertEqual(self.buat.call_args[1]["kepala"], "KONTRAKAN NOMOR 7 · PART 1"); x = self.buat.call_args[0][0][-1]; self.assertEqual(x["tulisan"], ["BERSAMBUNG", "PART 2"]); self.assertRegex(x["narasi"], "Ikuti akun|ikuti akun"); self.assertIn("part dua", x["narasi"]); self.assertTrue(H.ambil(1)["caption"].startswith("PART 1 | Kontrakan Nomor 7\n"))
        self.llm.antre = [SAH, ilmu(), LOLOS]; self.assertIn("diganti ilmu", self.orang("harian", "cerita")); self.habis()  # bagian 1 belum diputuskan
        self.orang("tolak", "C1 kurang seru"); self.habis(); satu(); self.assertIn("bagian 1", self.kirim[-1][1]); self.orang("setuju", "C3"); self.habis()
        self.llm.panggil.clear(); self.llm.antre = [*bagian("Part 2: Lalu apa yang terjadi pada paket itu? #lanjutan"), LOLOS]; self.orang("harian", "cerita"); self.habis(); self.assertIn("bagian 2", self.kirim[-1][1]); d = json.loads(self.llm.panggil[0]["input"][0]["text"]); self.assertEqual(H.ambil(4)["caption"], "PART 2 | Kontrakan Nomor 7\nLalu apa yang terjadi pada paket itu? #lanjutan")
        self.assertEqual([x["bagian"] for x in d["cerita_sebelumnya"]], [1]); self.assertIn(H.ALUR[1], d["alur_bagian_ini"])
    def test_cerita_tamat(self):
        with inti.ubah() as db: db.execute("INSERT INTO harian(jenis,bagian,status,dibuat) VALUES('cerita',12,'tayang','2026-01-01')")
        self.assertIn("tamat", H.mulai("cerita")[1])
    def test_produk(self):
        self.assertIn("Belum ada produk", H.mulai("produk")[1])
        with inti.ubah() as db: db.execute("DELETE FROM harian"); db.execute("DELETE FROM pekerjaan")
        p = inti.catat_produk({"url": "https://shopee.co.id/r", "nama": "Spatula silikon", "fakta": "Bahan silikon"})
        with inti.ubah() as db: db.execute("UPDATE produk SET status='disetujui'")
        tanpa = produk(judul="Spatula silikon"); self.llm.antre = [tanpa, LOLOS, tanpa | {"caption": "Cek dulu. Link affiliate di bio. #dapur"}, LOLOS]; self.orang("harian", "produk"); self.habis()
        self.assertEqual(self.llm.antre, []); self.assertIn("affiliate", self.buat.call_args[0][1]); self.assertEqual(self.riset.call_count, 0)
        self.orang("setuju", "C1"); self.habis(); self.assertIn("link produk", self.kirim[-1][1])
    def test_produk_tidak_berulang(self):
        for i, n in enumerate(("Rak Bumbu Dapur Kayu", "Rak Bumbu Dapur Besi", "Kapas Wajah Lembut")): inti.catat_produk({"url": f"https://shopee.co.id/p{i}", "nama": n, "fakta": "x"})
        with inti.ubah() as db: db.execute("UPDATE produk SET status='disetujui'"); db.execute("INSERT INTO harian(jenis,produk_id,status,dibuat) VALUES('drama',1,'tayang',?)", (inti.kini(),))
        with inti.buka() as db: self.assertEqual(inti.produk_segar(db), [3])  # rak kedua sejenis dengan yang baru tayang
        with self.assertRaises(inti.Salah) as e: kantor._buat({"jenis": "drama", "produk": "P2"})
        self.assertIn("P3", str(e.exception)); self.assertIn("mulai", self.orang("harian", "drama P1"))  # manusia boleh memaksa
        with inti.ubah() as db:
            db.execute("DELETE FROM harian WHERE id>1"); self.assertEqual(H._pilih(db, "drama+produk")[1], {"produk_id": 3}); db.execute("UPDATE harian SET dibuat='2026-01-01'"); self.assertEqual(inti.produk_segar(db), [3, 2, 1])
            db.execute("UPDATE harian SET dibuat=?,status='ditolak'", (inti.kini(),)); self.assertEqual(len(inti.produk_segar(db)), 3)
    def test_jadwal(self):
        with mock.patch.object(inti, "JADWAL", {"harian": HARIAN}):
            t = datetime(2026, 12, 28, 6, 5); inti.jadwalkan(t); inti.jadwalkan(t); self.llm.antre = [SAH, ilmu(), LOLOS]
            with mock.patch.object(agen, "datetime", mock.Mock(now=lambda: t)): self.habis()
            self.assertEqual([h["jenis"] for h in H.daftar()], [H.rencana(t.date())]); self.assertEqual(inti.jadwal_hari_ini(t)[0][3], "selesai"); self.assertIn("Kamis: Drama komedi\n", H.ringkasan())
        self.assertEqual({j: H.RENCANA.count(j) for j in H.RENCANA}, {"putar": 3, "drama": 1, "drama+produk": 2, "cerita": 1})
    def test_berhenti_bila_menumpuk(self):
        with inti.ubah() as db:
            for _ in range(6): db.execute("INSERT INTO harian(jenis,status,dibuat) VALUES('ilmu','menunggu','2026-01-01')")
        H.terjadwal(datetime(2026, 12, 28, 6)); H.terjadwal(datetime(2026, 12, 28, 7)); self.habis(); self.assertEqual(len(self.kirim), 1); self.assertIn("6 konten", self.kirim[0][1])
    def test_masukan(self):
        for r in ("resep", "cerita tentang naga", "ilmu " + "x" * 201): self.assertNotIn("mulai", self.orang("harian", r))
        self.assertIn("tidak dikenali", self.orang("harian", "ilmu", "")); self.assertIn("tidak ditemukan", self.orang("setuju", "C9")); self.orang("harian", "ilmu"); self.assertIn("sedang dibuat", self.orang("harian", "cara"))
    def test_foto_produk(self):
        asal = [info(tata=t, teks=["Satu", "Dua"]) for t in ("satu", "satu", "alur", "dekat", "tutup")]; ad = H.pasang_foto(asal)
        self.assertEqual([a["benda"] for a in ad[1:]], [["foto_produk:0"], [], ["foto_produk:1"], ["foto_produk:2"]]); self.assertEqual(ad[0], asal[0]); self.assertEqual([a["tata"] for a in ad], ["satu", "satu", "daftar", "satu", "tutup"])
        self.assertNotIn("foto_produk", str(asal)); h = {"jenis": "produk", "produk_id": 7}; self.assertIn("bukan gambar produk asli", H.kaki(h)); self.assertEqual(H.foto(h), [])
        inti.foto_produk(7).write_bytes(b"j"); inti.foto_produk(7, 2).write_bytes(b"k"); self.assertEqual(H.foto(h), [b"j", b"k"]); self.assertIn("Foto produk dari Shopee", H.kaki(h)); self.assertEqual(H.foto(h | {"jenis": "ilmu"}), [])
    def test_papan_penjelas(self):
        a = [kel(letak="banding", benda=["gelas", "tumbler"], tulisan=["CEPAT", "LAMA"]), kel(letak="banding", benda=["gelas"]), kel(letak="daftar", benda=[], tulisan=["A. Uap", "2. Kotor"], ucapan="x"), kel(letak="urut", benda=["panci", "uap", "air", "es"])] + [kel()] * 8
        r, m = H.rapikan_drama(ilmu(adegan=a), False, True); self.assertEqual(m, []); self.assertEqual([x["letak"] for x in r[:4]], ["banding", "meja", "daftar", "urut"]); self.assertEqual((r[0]["tokoh"], r[2]["tulisan"], r[2]["ucapan"], len(r[3]["benda"])), ([], ["UAP", "KOTOR"], "", 3))
        self.assertEqual(H.rapikan_drama(ilmu(adegan=a), False)[0][0]["letak"], "meja"); self.assertNotIn("kaca_pembesar", json.dumps(H.SKEMA_KELUARGA(H.drama.LETAK + H.drama.PAPAN))); self.assertNotIn("dekat", json.dumps(H.SKEMA_INFO))
    def test_rapikan(self):
        ad, m = H.rapikan({"adegan": [info(tata="banding", benda=["naga"]), info(tata="angka", teks=["banyak"]), info(tata="tutup")] + [info()] * 5}, "ilmu")
        self.assertEqual([a["tata"] for a in ad[:3]], ["satu"] * 3); self.assertEqual(ad[0]["benda"], ["tanya"]); self.assertEqual(m, [])
        self.assertTrue(H.rapikan({"adegan": [info(judul=["X" * 30])] * 2}, "ilmu")[1])
class Suara(unittest.TestCase):
    def test_bagi(self):
        p = [(0, 2), (2.3, 4), (5, 7), (7.2, 8), (9, 12)]; self.assertEqual([len(x) for x in A.bagi(p, [37, 28, 30])], [2, 2, 1])
        with self.assertRaises(RuntimeError): A.bagi(p[:2], [1, 1, 1])
        with self.assertRaises(RuntimeError): A.bagi([(0, 1), (2, 12)], [50, 50])
    def test_baris(self):
        for t in ("Halo!", "Pertama air dipanaskan, lalu jadi uap, lalu jadi embun yang menempel di tutup panci. Selesai.", "Satu dua tiga empat lima enam tujuh delapan sembilan sepuluh"):
            b = A.baris_teks(t); self.assertTrue(all(len(x) <= 2 and all(len(y) <= 24 for y in x) for x in b)); self.assertEqual(" ".join(" ".join(x) for x in b), t)
    def test_dengar_beda_ditolak(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(A.subprocess, "run"), mock.patch.object(A, "_gemini", side_effect=[{"text": ""}, {"text": "Baca dengan ramah"}, {"text": ""}, {"text": "Air mendidih di panci"}]):
            (Path(t) / "a.mp3").write_bytes(b"x")
            with self.assertRaises(RuntimeError): A.dengarkan(Path(t) / "a.wav", ["Air mendidih di panci"], ["k"])
            A.dengarkan(Path(t) / "a.wav", ["Air mendidih di panci"], ["k"])
    def test_arahan_gaya_yang_ikut_dibaca_ditolak(self):
        n = "Pernah merasa meja makan cepat penuh karena banyak piring lauk? Tutupnya transparan, jadi mudah dicek. " * 3
        self.assertTrue(A.tambahan(n, "Read aloud in a warm tone in Indonesian. " + n)); self.assertFalse(A.tambahan(n, n.replace(", jadi", ". Jadi").replace("dicek", "di cek")))
        with tempfile.TemporaryDirectory() as t, mock.patch.object(A.subprocess, "run"), mock.patch.object(A, "_gemini", return_value={"text": "Read aloud in a warm tone. " + n}):
            (Path(t) / "a.mp3").write_bytes(b"x")
            with self.assertRaisesRegex(RuntimeError, "di luar naskah"): A.dengarkan(Path(t) / "a.wav", [n], ["k"])
    def test_awal_suara_didengarkan_sendiri(self):
        n = ["Pernah merasa meja makan cepat penuh karena banyak piring lauk?", "Tutupnya transparan."]
        with tempfile.TemporaryDirectory() as t, mock.patch.object(A.subprocess, "run"), mock.patch.object(A, "_gemini") as g:
            (Path(t) / "awal.mp3").write_bytes(b"x")
            for ucap, lolos in (("Pernah merasa meja makan cepat", True), ("Pernah merasa meja, makan", True), ("Read aloud in a warm, lively storyteller tone", False), ("Read aloud. Pernah merasa meja makan", False), ("", False)):
                g.return_value = {"text": ucap}
                if lolos: A.periksa_awal(Path(t) / "asli.wav", n, ["k"])
                else:
                    with self.assertRaisesRegex(RuntimeError, "awal suara"): A.periksa_awal(Path(t) / "asli.wav", n, ["k"])
    def test_suara_hanya_menerima_naskah(self):
        n = ["Pernah merasa meja penuh?", "Tutupnya transparan."]
        with mock.patch.object(A, "_gemini", side_effect=RuntimeError("berhenti")) as g:
            with self.assertRaises(RuntimeError): A.ucapkan(n, ["k"])
        self.assertEqual(g.call_args[0][1]["contents"][0]["parts"], [{"text": "\n\n".join(n)}])
    def test_kunci_tidak_bocor(self):
        with mock.patch.object(A.urllib.request, "urlopen", side_effect=OSError("rahasia")), self.assertRaises(RuntimeError) as e: A._gemini("m", {}, ["rahasia"])
        self.assertNotIn("rahasia", str(e.exception))
    def test_benda_ada_gambarnya(self): self.assertGreater(len(A.BENDA), 60); self.assertIn("tanya", A.BENDA); self.assertIn("pintu7", A.LATAR)
if __name__ == "__main__": unittest.main()
