import hashlib, json, os, re, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inti, shopee

def baris(no="A1", nilai="1500.5", status="COMPLETED", sub="", barang=None, **k):
    return {"purchaseTime": 1798000000, "conversionId": 1, "utmContent": sub, "orders": [{"orderId": no, "orderStatus": status, "items": barang or [{"itemTotalCommission": nilai, "fraudStatus": "VERIFIED"}]}]} | k

class Palsu:
    """Meniru Shopee: memeriksa tanda tangan sendiri dan membagi halaman."""
    def __init__(self, *halaman): self.halaman, self.query = list(halaman), []
    def __call__(self, isi, kepala):
        m = re.fullmatch(r"SHA256 Credential=(\d+), Timestamp=(\d+), Signature=([0-9a-f]{64})", kepala["Authorization"])
        if m[3] != hashlib.sha256((m[1] + m[2] + isi + "rahasia").encode()).hexdigest():
            return {"errors": [{"message": "Invalid Signature", "extensions": {"code": 10020}}]}
        self.query.append(json.loads(isi)["query"]); n = len(self.query) - 1
        return {"data": {"conversionReport": {"nodes": self.halaman[n], "pageInfo": {"hasNextPage": n < len(self.halaman) - 1, "scrollId": f"s{n}"}}}}

class Uji(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); os.environ["KANTOR_DATA"] = self.t.name; inti.siapkan()
        self.kunci, self.pesan = ("123456", "rahasia"), []; shopee.log.disabled = True
        p = mock.patch.object(shopee, "kunci", lambda: self.kunci); p.start(); self.addCleanup(p.stop); self.addCleanup(self.t.cleanup)
    def layani(self, f):
        p = mock.patch.object(shopee, "_kirim", f); p.start(); self.addCleanup(p.stop); return f
    def putar(self, maju=0):
        shopee._lihat = 0
        if maju: shopee._tulis(shopee.baca() | {"coba": time.time() - maju})
        shopee.putaran(lambda t, s: self.pesan.append(s))
    def isi(self):
        with inti.buka() as db: return {r["pesanan"]: (r["nilai"], r["status"], r["konten_id"]) for r in db.execute("SELECT * FROM komisi")}
    def test_halaman_dan_jumlah(self):
        dua = [{"itemTotalCommission": "1000", "fraudStatus": "VERIFIED"}, {"itemTotalCommission": "500"}, {"itemTotalCommission": "9000", "fraudStatus": "FRAUD"}]
        s = self.layani(Palsu([baris(), baris("A2", barang=dua)], [baris("A2", "250", conversionId=2)])); self.putar()
        self.assertEqual(self.isi(), {"A1": (1500, "selesai", None), "A2": (1750, "selesai", None)})
        self.assertNotIn("scrollId:", s.query[0]); self.assertIn('scrollId:"s0"', s.query[1]); self.assertIn("2 pesanan", self.pesan[0]); self.assertEqual(shopee.keadaan()[0], "ok")
    def test_batal(self):
        self.layani(Palsu([baris(status="PENDING"), baris("B", status="CANCELLED"), baris("C", status="UNPAID")])); self.putar(); self.assertEqual(self.isi(), {"A1": (1500, "menunggu", None)})
        self.layani(Palsu([baris(status="CANCELLED")])); self.putar(7 * 3600); self.assertEqual(self.isi(), {"A1": (0, "dibatalkan", None)}); self.assertEqual(len(self.pesan), 1)
    def test_sub_id(self):
        p = inti.catat_produk({"url": "https://shopee.co.id/a-i.1.2", "nama": "Rak", "harga": 1, "komisi_persen": 1, "fakta": "x"}); inti.ajukan_produk(p); inti.putuskan("P", p, "setuju", "1", "x")
        k = inti.simpan_konten(p, 1, {"hook": "a", "naskah": "b", "caption": "c", "gambar": []}, [], "m")
        self.layani(Palsu([baris(sub=f"K{k}----"), baris("B", sub="K99----"), baris("C", sub="toko-k%d" % k)])); self.putar(); self.assertEqual([v[2] for v in self.isi().values()], [k, None, k])
    def test_setengah_tidak_disimpan(self):
        self.layani(Palsu([baris(), baris("A2", "abc")])); self.putar(); self.assertEqual(self.isi(), {}); self.assertEqual(shopee.keadaan()[0], "gagal"); self.assertEqual(self.pesan, [])
    def test_kunci_salah_sekali_dikabari(self):
        self.layani(Palsu([baris()])); self.kunci = ("123456", "keliru"); self.putar(); self.putar(2 * 3600); self.assertEqual(len(self.pesan), 1); self.assertIn("isi-kunci.sh shopee", self.pesan[0]); self.assertNotIn("keliru", self.pesan[0] + json.dumps(shopee.baca()))
        self.kunci = ("123456", "rahasia"); self.putar(); self.assertIn("tersambung", self.pesan[1])
    def test_gangguan_sesaat(self):
        def putus(*_): raise OSError("putus")
        self.layani(putus); self.putar(); self.putar(); self.putar(2 * 3600); self.assertEqual(self.pesan, []); self.putar(2 * 3600); self.putar(2 * 3600); self.assertEqual(len(self.pesan), 1)
        self.layani(Palsu([])); self.putar(2 * 3600); self.assertIn("tersambung", self.pesan[1])
    def test_belum_diisi_dan_jeda(self):
        self.kunci = ("", ""); s = self.layani(Palsu([], [])); self.putar(); self.assertEqual((s.query, self.pesan), ([], [])); self.assertEqual(shopee.keadaan()[0], "awas")
        self.kunci = ("123456", "rahasia"); self.layani(s2 := Palsu([])); self.putar(); self.putar(); self.putar(3600); self.assertEqual(len(s2.query), 1)
    def test_kode_shopee(self):
        self.layani(lambda *_: {"errors": [{"message": "x", "extensions": {"code": 10035}}]}); self.putar(); self.assertIn("belum diberi akses", self.pesan[0])
if __name__ == "__main__": unittest.main()
