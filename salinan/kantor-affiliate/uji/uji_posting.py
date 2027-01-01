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

    def test_produk_ke_semua_sosmed_dengan_link(self):
        t0 = harian.putuskan(self.konten("produk"), "setuju", "1", "I"); self.assertIn("Instagram", t0); self.assertIn("TikTok", t0)
        with inti.ubah() as db: db.execute("DELETE FROM pekerjaan")
        p.atur(facebook={"nama": "Toko A", "nyala": True}); self.addCleanup(lambda: p.atur(facebook={"nama": "", "nyala": False}))
        t = harian.putuskan(self.konten("produk"), "setuju", "1", "I"); self.assertIn("Facebook", t); self.assertIn("TikTok", t); self.assertIn("Instagram", t)
        self.assertEqual(len(self.isi("SELECT 1 FROM pekerjaan")), 3)
        self.assertNotIn("Facebook", harian.putuskan(self.konten(), "setuju", "1", "I"))

    def produk(self, status="disetujui", link="https://s.shopee.co.id/abc"):
        import shopee_hp; asli = shopee_hp._arah; self.addCleanup(lambda: setattr(shopee_hp, "_arah", asli))
        shopee_hp._arah = lambda l: "https://shopee.co.id/x/11111/22222?utm_source=an_1"
        p.atur(facebook={"nama": "Toko A", "nyala": True}); self.addCleanup(lambda: p.atur(facebook={"nama": "", "nyala": False}))
        i = self.konten("produk", "disetujui")
        with inti.ubah() as db:
            db.execute("INSERT OR REPLACE INTO setelan VALUES('affiliate_shopee','an_1')")
            n = db.execute("INSERT INTO produk(marketplace,nama,url,url_kunci,link_aff,status,dibuat) VALUES('shopee','Rak Bumbu Dapur','u',?,?,?,'x')", (f"k{i}{status}{link}", link, status)).lastrowid
            db.execute("UPDATE harian SET produk_id=? WHERE id=?", (n, i))
        self.lihat = [False, True]; self.bekal = []
        p.ALUR["facebook"] = (lambda akun, cap: self.lihat.pop(0) if self.lihat else True, lambda *a: (self.bekal.append(a), self.siap(a[0]))[1], self.tekan.append)
        p.minta(i); return i

    def test_facebook_dengan_link_komisi(self):
        i = self.produk(); self.kerja(i, "facebook")
        self.assertEqual(self.bekal, [("Halo #a", "Toko A", "https://s.shopee.co.id/abc", "Rak Bumbu Dapur")]); self.assertEqual(len(self.tekan), 1)
        self.assertIn("link komisi", self.pesan[0][1]); self.assertEqual(self.isi("SELECT status FROM harian"), [("tayang",)])

    def test_facebook_tidak_menekan_bila_link_salah_dobel_atau_ditolak(self):
        i = self.produk(link=""); self.kerja(i, "facebook"); self.assertIn("link komisi", self.pesan[-1][1])
        i = self.produk(status="ditolak"); self.kerja(i, "facebook"); self.assertIn("ditolak", self.pesan[-1][1])
        i = self.produk(); self.lihat = [True, True]; self.kerja(i, "facebook"); self.assertIn("sudah ada", self.pesan[-1][1])
        i = self.produk(link="https://s.shopee.co.id/abd")
        with inti.ubah() as db: db.execute("UPDATE setelan SET nilai='an_2' WHERE kunci='affiliate_shopee'")
        self.kerja(i, "facebook"); self.assertIn("tidak memakai kode affiliate", self.pesan[-1][1]); self.assertEqual(self.tekan, [])

    def test_hp_dipakai_orang_menunggu(self):
        import time
        i = self.konten(status="disetujui"); p.minta(i); hp.sentuh().unlink() if hp.sentuh().exists() else None
        p._sh = lambda s, t=0: "lastUserActivityTime=5 (2000 ms ago)" if "power" in s else ""
        self.addCleanup(lambda a=self.sh: setattr(p, "_sh", a))
        with self.assertRaises(p.Sibuk): self.kerja(i)
        self.assertEqual(self.isi("SELECT status FROM posting WHERE app='instagram'"), [("antri",)])
        hp.sentuh().touch(); os.utime(hp.sentuh(), (time.time() - 1,) * 2); self.kerja(i); self.assertEqual(len(self.tekan), 1)
    sh = staticmethod(p._sh)

    def layar_fb(self, **n):
        l = [b("Share now", kotak=(260, 2010, 1000, 2130)), b("Boost reel, " + ("On" if n.get("iklan") else "Off"), sakelar=True, nyala=bool(n.get("iklan"))),
             b("Add AI label, x", kotak=(0, 1680, 1080, 1868), sakelar=True), b("Add affiliate link, Rak", kotak=(0, 580, 1080, 700)), b("Add affiliate link", kotak=(0, 600, 1080, 650)),
             b("New reel"), b("Toko A"), b("Who can see this reel?, Public"), b("Sharing to Instagram, Off")]
        asli = {k: getattr(p, k) for k in ("layar", "isi_caption", "ketuk", "pasang_link", "_sh")}; self.addCleanup(lambda: [setattr(p, k, f) for k, f in asli.items()])
        p.layar = lambda: l; p.isi_caption = p.pasang_link = lambda *a: None; p._sh = lambda *a, **k: "InspirationCameraActivity"
        def ketuk(x, jeda=0):
            x["nyala"] = not x["nyala"]
            if x["teks"].startswith("Boost"): x["teks"] = "Boost reel, " + ("On" if x["nyala"] else "Off")
        p.ketuk = ketuk; return l

    def test_fb_label_ai_nyala_iklan_mati(self):
        l = self.layar_fb(iklan=True); f = lambda: p.siap_fb("x", "Toko A", "l", "n")
        self.assertEqual(f()["teks"], "Share now"); self.assertEqual((l[1]["nyala"], l[2]["nyala"]), (False, True))
        l[8]["teks"] = "Sharing to Instagram, On"
        with self.assertRaisesRegex(p.Gagal, "Instagram"): f()
        l[8]["teks"] = "Sharing to Instagram, Off"; l[3]["teks"] = "z"
        with self.assertRaisesRegex(p.Gagal, "tidak terpasang"): f()
        l[6]["teks"] = "Orang Lain"
        with self.assertRaisesRegex(p.Gagal, "akun lain"): f()

    def test_fb_kolom_caption_dikenali(self):
        l = self.layar_fb(); k = b("Halo", kotak=(34, 1056, 1046, 1180)) | {"kelas": "android.widget.AutoCompleteTextView"}; l.append(k); dapat = []
        p.isi_caption = lambda cari, c: dapat.append(cari()); p.siap_fb("Halo", "Toko A", "l", "n"); self.assertIs(dapat[0], k)

    def test_fb_formulir_link(self):
        l = [b("Add affiliate link"), b("Create custom link"), b("URL", kotak=(70, 620, 140, 660)), b("URL,,", kotak=(40, 550, 1040, 726)), b("Link name (optional)", kotak=(70, 880, 400, 920)),
             b("Link name (optional),,", kotak=(40, 806, 1040, 982)), b("Save"), b("Product added"), b("Share now"), b("Tudung Saji Makanan Susun Plastik Rak")]
        self.layar_fb(); asli = p.ketuk; tekan = []; self.addCleanup(lambda: setattr(p, "ketuk", asli)); p.pasang_link = self.link
        p.layar = lambda: l; p.ketuk = lambda x, j=0: tekan.append(x["teks"])
        def sh(s, t=0): l.append(b(s.split(" ", 2)[2].strip("'").replace("%s", " "))); return ""
        p._sh = sh; p.pasang_link("https://s.shopee.co.id/abc", "POL | Tudung Saji Makanan 3 4 5 Susun Plastik Rak")
        self.assertEqual(tekan[2:4], ["URL,,", "Link name (optional),,"]); self.assertTrue(any(x["teks"] == "Tudung Saji Makanan Susun Plastik" for x in l))
        l.pop(9)
        with self.assertRaisesRegex(p.Gagal, "bukan produk"): p.pasang_link("https://s.shopee.co.id/abc", "Sikat Kloset Duduk Jongkok")
    link = staticmethod(p.pasang_link)

    def test_posisi_mati_tetap_manusia(self):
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

    def test_ig_label_ai_nyala_lainnya_mati(self):
        l, on = self.layar_ig(on=("a, Threads · Public", "Your story", "Toko A, Facebook · Publik"))
        self.assertEqual(p.siap_ig("x")["id"], "share_button"); self.assertEqual(on(), {"Add AI label"})
        p.ketuk = lambda x, jeda=0: None; l[2]["nyala"] = False
        with self.assertRaisesRegex(p.Gagal, "tidak mau sesuai"): p.siap_ig("x")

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

    def test_threads_dan_youtube_menyusul_sekali(self):
        i = self.konten(status="disetujui"); p.minta(i); self.kerja(i)
        with self.assertRaises(inti.Salah): p.minta(i)
        p.atur(akun={"instagram": "a", "tiktok": "b", "threads": "a", "youtube": "Y"})
        t = p.minta(i); self.assertIn("Threads dan YouTube", t); self.assertNotIn("Instagram", t)
        self.lihat = [False, True]; self.bekal = []
        for a in ("threads", "youtube"): p.ALUR[a] = (lambda akun, c: self.lihat.pop(0) if self.lihat else True, lambda *x: (self.bekal.append(x), b("Post"))[1], self.tekan.append)
        self.kerja(i, "threads"); self.assertEqual(self.bekal, [("Halo #a", "a")]); self.assertEqual(len(self.tekan), 2); self.assertIn("label AI", self.pesan[-1][1])
        self.kerja(i, "youtube"); self.assertEqual(len(self.tekan), 2); self.assertIn("sudah ada", self.pesan[-1][1])  # sudah diunggah orang

    def test_judul_youtube(self):
        h = {"judul": "Paket Nyasar", "jenis": "cerita", "bagian": 2, "caption": "x #KontrakanNomor7 #" + "a" * 90}
        self.assertEqual(p.judul_yt(h), "PART 2 | Kontrakan Nomor 7: Paket Nyasar #KontrakanNomor7")
        self.assertLessEqual(len(p.judul_yt(h | {"judul": "kata " * 40})), 100); self.assertTrue(p.judul_yt(h | {"jenis": "drama"}).startswith("Paket Nyasar"))

    def test_nama_tiktok_dengan_gambar_dan_ganti_akun(self):
        asli = (p.buka, p.layar); self.addCleanup(lambda: (setattr(p, "buka", asli[0]), setattr(p, "layar", asli[1]))); p.buka = lambda *a: None
        p.layar = lambda: [b("@baru\ufffc")]; self.assertEqual(p.profil_tt("baru"), 0)
        with self.assertRaisesRegex(p.Gagal, "akun tiktok baru"): p.profil_tt("lama")
        self.assertIn("@baru", p.perintah(["posting", "akun", "tiktok", "@baru"])); self.assertEqual(p.setelan()["akun"], {"instagram": "a", "tiktok": "baru"})
        p.perintah(["posting", "akun", "tiktok", "mati"]); self.assertEqual(p.setelan()["akun"], {"instagram": "a"})
        with self.assertRaises(inti.Salah): p.perintah(["posting", "akun", "x", "baru"])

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
