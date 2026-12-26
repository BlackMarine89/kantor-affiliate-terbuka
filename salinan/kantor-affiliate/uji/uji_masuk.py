import json, sys, time, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parent))
from uji_agen import Uji as Dasar, inti, kantor
m = kantor.masuk
class Masuk(unittest.TestCase):
    tearDown, orang = Dasar.tearDown, Dasar.orang
    def setUp(self):
        Dasar.setUp(self); self.buka = mock.Mock(return_value=True); self.cek = mock.Mock()
        for p in (mock.patch.object(m.peramban, "terbuka", self.buka), mock.patch.object(m, "_periksa", self.cek)): p.start(); self.addCleanup(p.stop)
    def l(self, raw="", id_="222222222"): return kantor._perintah(m.perintah)(raw, source=mock.Mock(user_id=id_, user_name="Rekan"))
    def p(self): m._lihat = 0; m.putaran(self.k.kirim)
    def hasil(self, **a): (inti.rumah() / "akun.json").write_text(json.dumps({"waktu": time.time() + 1, "akun": {k: {"masuk": v} for k, v in a.items()}}))
    def test_alur(self):
        self.p(); self.assertIn("Cmd+Q", self.l()); self.p(); self.cek.assert_not_called()
        self.buka.return_value = False; self.p(); self.p(); self.cek.assert_called_once(); self.assertIn("sedang diperiksa", self.l()); self.assertEqual(self.kirim, [])
        self.hasil(TikTok=True, Instagram=True); self.p(); self.p(); self.assertEqual(len(self.kirim), 1); self.assertEqual(self.kirim[0][0], "laporan"); self.assertIn("Semua akun siap", self.kirim[0][1]); self.assertEqual(m.baca()["akun"], {"TikTok": True, "Instagram": True})
    def test_sebagian(self):
        self.buka.return_value = False; self.assertIn("sekarang", self.l()); self.p(); self.hasil(TikTok=True, Shopee=False, Instagram=None); self.p()
        for x in ("✅ TikTok", "❌ Shopee", "❔ Instagram", "/sudahlogin lagi"): self.assertIn(x, self.kirim[0][1])
    def test_captcha(self):
        t = m.laporan({"oleh": "Rekan"}, {"akun": {"TikTok": {"masuk": True}, "Shopee Affiliate": {"masuk": None, "galat": "diminta verifikasi captcha"}}})
        self.assertIn("captcha", t); self.assertIn("tidak perlu login ulang", t); self.assertNotIn("belum login", t)
    def test_macet_dan_batal(self):
        self.buka.return_value = False; self.l(); self.p()
        with mock.patch.object(m, "BATAS_PERIKSA", -1): self.p()
        self.assertIn("tidak selesai", self.kirim[0][1]); self.buka.return_value = True; self.l()
        with mock.patch.object(m, "TUNGGU", -1): self.p()
        self.assertIn("dibatalkan", self.kirim[1][1]); self.p(); self.assertEqual(len(self.kirim), 2)
    def test_tolak(self):
        self.assertIn("kata sandi", self.l("rahasia123")); self.assertIn("tidak dikenali", self.l(id_="")); self.assertEqual(m.baca(), {})
if __name__ == "__main__": unittest.main()
