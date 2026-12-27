import os, sys, tempfile, unittest
from pathlib import Path
os.environ["KANTOR_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harian, hp, inti, posting as p


def b(teks="", id="", kotak=(0, 0, 10, 10), kelas="", sakelar=False, nyala=False):
    return {"teks": teks, "id": id, "kelas": kelas, "kotak": list(kotak), "sakelar": sakelar, "nyala": nyala}


class Uji(unittest.TestCase):
    def setUp(self):
        inti.siapkan(); p.siapkan(); p._tidur = lambda n: None
        with inti.ubah() as db:
            for t in ("harian", "posting", "pekerjaan", "keputusan"): db.execute(f"DELETE FROM {t}")
        p.atur(True, {"instagram": "a", "tiktok": "b", "lain": "c"})
        hp.tulis(tersambung=True, keterangan="ok"); hp.adb = lambda *a, **k: ""
        self.pesan, self.tekan, self.asli = [], [], (p.ALUR, p.kirim_berkas, p.buka_pengunggah)
        self.jumlah = [3, 4]
        p.kirim_berkas = lambda i: "content://x"; p.buka_pengunggah = lambda a, u: None
        p.ALUR = {a: (lambda akun: self.jumlah.pop(0) if self.jumlah else 3, self.siap, self.tekan.append) for a in p.NAMA}
        self.galat = None

    def tearDown(self): p.ALUR, p.kirim_berkas, p.buka_pengunggah = self.asli

    def siap(self, caption):
        if self.galat: raise self.galat
        return b("Post")

    def konten(self, jenis="mitos", status="menunggu"):
        with inti.ubah() as db:
            return db.execute("INSERT INTO harian(jenis,topik,judul,caption,status,dibuat) VALUES(?,?,?,?,?,?)", (jenis, "t", "J", "Halo #a", status, inti.kini())).lastrowid

    def isi(self, q):
        with inti.buka() as db: return [tuple(r) for r in db.execute(q)]

    def kerja(self, i, a="instagram"): p.kerjakan({"harian": i, "app": a}, lambda t, x: self.pesan.append((t, x)))

    def test_setuju_langsung_antre_sekali(self):
        i = self.konten()
        self.assertIn("Instagram dan TikTok", harian.putuskan(i, "setuju", "1", "I"))
        self.assertEqual(self.isi("SELECT jenis FROM pekerjaan"), [("posting",), ("posting",)])
        with self.assertRaises(inti.Salah): harian.putuskan(i, "setuju", "1", "I")
        with self.assertRaises(inti.Salah): p.minta(i)

    def test_produk_dan_posisi_mati_tetap_manusia(self):
        self.assertIn("/tayang", harian.putuskan(self.konten("produk"), "setuju", "1", "I"))
        p.perintah(["posting", "mati"])
        self.assertIn("/tayang", harian.putuskan(self.konten(), "setuju", "1", "I"))
        self.assertEqual({r[0] for r in self.isi("SELECT jenis FROM pekerjaan")}, {"harian_paket"})

    def test_belum_disetujui_tidak_bisa(self):
        for s in ("menunggu", "ditolak", "ditahan", "direvisi"):
            with self.assertRaises(inti.Salah): p.minta(self.konten(status=s))
        i = self.konten(status="disetujui"); p.minta(i)
        with inti.ubah() as db: db.execute("UPDATE harian SET status='ditolak'")
        self.kerja(i); self.assertEqual(self.tekan, [])

    def test_tayang(self):
        i = self.konten(status="disetujui"); p.minta(i); self.kerja(i)
        self.assertEqual(len(self.tekan), 1); self.assertIn("sudah tayang", self.pesan[0][1])
        self.assertEqual(self.isi("SELECT status,url_post FROM harian"), [("tayang", "https://www.instagram.com/a/")])
        self.kerja(i); self.assertEqual(len(self.tekan), 1)
        with self.assertRaises(inti.Salah): p.minta(i)
        self.galat = p.Gagal("x"); self.jumlah = []; self.kerja(i, "tiktok"); self.assertEqual(len(self.tekan), 1)
        self.galat = None; self.assertNotIn("Instagram", p.minta(i))
        self.jumlah = [0, 1]; self.kerja(i, "tiktok"); self.assertEqual(len(self.tekan), 2)

    def test_gagal_sebelum_ditekan_bisa_diulang(self):
        self.galat = p.Gagal("caption beda"); i = self.konten(status="disetujui"); p.minta(i); self.kerja(i)
        self.assertEqual(self.tekan, []); self.assertIn("caption beda", self.pesan[0][1])
        self.galat = None; self.jumlah = [3, 4]; p.minta(i); self.kerja(i); self.assertEqual(len(self.tekan), 1)

    def test_sudah_ditekan_tidak_pernah_diulang(self):
        i = self.konten(status="disetujui"); p.minta(i)
        def rusak(x): self.tekan.append(x); raise p.Gagal("macet")
        p.ALUR["instagram"] = (*p.ALUR["instagram"][:2], rusak)
        self.kerja(i); self.assertEqual(len(self.tekan), 1); self.assertIn("tidak mengulang", self.pesan[0][1])
        self.kerja(i); self.assertEqual(len(self.tekan), 1)
        with inti.ubah() as db: db.execute("UPDATE posting SET status='ditekan'")
        with self.assertRaises(inti.Salah): p.minta(i)

    def test_mati_membatalkan_antrean(self):
        i = self.konten(status="disetujui"); p.minta(i); p.atur(False); self.kerja(i)
        self.assertEqual((self.tekan, self.pesan), ([], []))

    def layar_ig(self, **nyala):
        baris = {"Add AI label": 700, "a, Threads · Public": 1270, "Toko A, Facebook · Publik": 1460, "Your story": 1620}
        l = [b("", "caption_input_text_view"), b("Share", "share_button", kotak=(560, 2000, 1035, 2120))]
        for n, y in baris.items():
            l += [b(kotak=(880, y, 1035, y + 130), sakelar=True, nyala=n in nyala.get("on", ())), b(n, kotak=(885, y + 20, 1035, y + 110))]
        p.layar = lambda: l; p.isi_caption = lambda k, t: None
        p.ketuk = lambda x, jeda=0: x.update(nyala=not x["nyala"])
        self.addCleanup(lambda a=self.ig: [setattr(p, n, f) for n, f in a.items()])
        return l, lambda: {n for n, x in p.pilihan(l).items() if x["nyala"]}
    ig = {n: getattr(p, n) for n in ("layar", "isi_caption", "ketuk")}

    def test_ig_label_ai_menyala_lainnya_mati(self):
        l, on = self.layar_ig(on=("a, Threads · Public", "Your story", "Toko A, Facebook · Publik"))
        self.assertEqual(p.siap_ig("x")["id"], "share_button"); self.assertEqual(on(), {"Add AI label"})
        p.ketuk = lambda x, jeda=0: None; l[2]["nyala"] = False
        with self.assertRaisesRegex(p.Gagal, "tidak mau sesuai"): p.siap_ig("x")
        del l[2:4]
        with self.assertRaisesRegex(p.Gagal, "label AI"): p.siap_ig("x")

    def test_ig_facebook_hanya_bila_diminta(self):
        with self.assertRaises(inti.Salah): p.perintah(["posting", "facebook", "nyala"])
        l, on = self.layar_ig(on=("Your story",)); p.atur(facebook={"nama": "Toko A", "nyala": True}); p.CATATAN.clear()
        self.addCleanup(lambda: p.atur(facebook={"nama": "", "nyala": False}))
        p.siap_ig("x"); self.assertEqual(on(), {"Add AI label", "Toko A, Facebook · Publik"}); self.assertEqual(p.CATATAN, [])
        p.perintah(["posting", "facebook", "mati"]); p.siap_ig("x"); self.assertEqual(on(), {"Add AI label"})
        p.perintah(["posting", "facebook", "nyala"]); del l[6:8]; p.siap_ig("x"); self.assertEqual(len(p.CATATAN), 1)

    def test_ig_tidak_mengetuk_yang_tertutup_tombol_share(self):
        l, on = self.layar_ig(); diketuk = []; asli = p.ketuk
        for x in l[4:]: x["kotak"][1] += 700; x["kotak"][3] += 700
        l[4]["nyala"] = True; p.ketuk = lambda x, jeda=0: (diketuk.append(x), asli(x))
        with self.assertRaisesRegex(p.Gagal, "berbagi"): p.siap_ig("x")
        self.assertEqual(diketuk, [])

    def test_ig_pertanyaan_hanya_untuk_reel_ini(self):
        l, on = self.layar_ig(); q = b("Yes, share all reels", "igds_alert_dialog_primary_button"); l.append(q)
        with self.assertRaisesRegex(p.Gagal, "tidak dikenal"): p.siap_ig("x")
        q["teks"] = "Don't share this reel"; asli = p.ketuk
        p.ketuk = lambda x, jeda=0: l.remove(q) if x is q else asli(x)
        p.siap_ig("x"); self.assertEqual(on(), {"Add AI label"})

    def test_hitungan_tiktok(self):
        n = lambda *t: p.nilai_tt([x for v in t for x in (b(id="cover"), b(v, "tv_play_count"))])
        self.assertGreater(n("0", "121"), n("121")); self.assertGreater(n(*["3"] * 9), n("1.2K", *["3"] * 8))
        self.assertLess(n("1,250"), n("1.2K")); self.assertGreater(n("5"), p.nilai_tt([]))

    def test_caption_harus_persis(self):
        asli = p.papan_ketik; p.papan_ketik = lambda: True
        try:
            with self.assertRaisesRegex(p.Gagal, "tidak sama"): p.isi_caption(lambda: b("Halo #ku"), "Halo #kulkas")
            p.isi_caption(lambda: b("Halo #kulkas "), "Halo #kulkas")
        finally: p.papan_ketik = asli


unittest.main()
