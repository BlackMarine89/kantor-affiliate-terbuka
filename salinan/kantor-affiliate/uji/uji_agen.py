import importlib.util, json, os, sys, tempfile, types, unittest, urllib.error, io
from pathlib import Path
from unittest import mock
P = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location("kantor", P / "__init__.py", submodule_search_locations=[str(P)])
kantor = importlib.util.module_from_spec(s); sys.modules["kantor"] = kantor; s.loader.exec_module(kantor)
inti, agen = kantor.inti, sys.modules["kantor.agen"]; agen.JEDA_ULANG = 0
HARIAN = inti.JADWAL.pop("harian")  # diuji di uji_harian.py; di sini tidak boleh memanggil riset sungguhan
BAIK = {"hook": "Dapur sempit?", "naskah": "0-3 detik: dapur.", "caption": "Rak bumbu. Link affiliate di bio.", "gambar": ["rak"]}
LOLOS = {"penilaian": [{"nomor": i, "klaim_produk": "", "didukung_data": True, "masalah": ""} for i in range(1, 40)]}

class LLM:
    def __init__(self): self.antre, self.panggil = [], []
    def complete_structured(self, **k):
        self.panggil.append(k); r = self.antre.pop(0)
        if isinstance(r, Exception): raise r
        return types.SimpleNamespace(parsed=r, provider=k.get("provider", "nvidia"), model=k.get("model", "utama"))

class Uji(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); os.environ["KANTOR_DATA"] = self.t.name; inti.siapkan()
        self.llm = LLM(); self.env = {"TELEGRAM_BOT_TOKEN": "1:x"}; self.kirim = []
        self.k = agen.Kantor(types.SimpleNamespace(llm=self.llm), self.env.get, {"grup": -1, "topik": {"persetujuan": 4, "laporan": 5}}.get)
        self.k.kirim = lambda t, x: self.kirim.append((t, x))
        p = inti.catat_produk({"url": "https://shopee.co.id/r", "nama": "Rak"}); inti.ajukan_produk(p); self.orang("setuju", f"P{p}")
    def tearDown(self): self.t.cleanup()
    def orang(self, c, raw, uid="111111111"):
        return {"setuju": kantor._putus("setuju"), "revisi": kantor._putus("revisi"), "tolak": kantor._putus("tolak"), "tayang": kantor._perintah(kantor._tayang), "komisi": kantor._perintah(kantor._komisi)}[c](raw, source=types.SimpleNamespace(user_id=uid, user_name="Pemilik"))
    def habis(self):
        while self.k.kerjakan_satu(): pass
    def test_penuh(self):
        self.llm.antre = [BAIK, LOLOS]; self.habis()
        self.assertEqual([t for t, _ in self.kirim], ["persetujuan"] * 2); self.assertIn("/setuju K1", self.kirim[1][1])
        self.assertIn("disetujui", self.orang("setuju", "K1")); self.assertIn("tidak sedang", self.orang("setuju", "K1"))
        self.assertIn("tayang", self.orang("tayang", "K1 https://tiktok.com/a")); self.assertIn("Rp12.500", self.orang("komisi", "K1 12.500 A1"))
    def test_perbaiki_sekali_lalu_tahan(self):
        self.llm.antre = [BAIK | {"hook": "Terbaik!"}, LOLOS] * 2; self.habis()
        self.assertEqual(len(self.llm.panggil), 4); self.assertIn("DITAHAN", self.kirim[-1][1]); self.assertNotIn("/setuju", self.kirim[-1][1])
    def test_pemeriksa_mati_tidak_meloloskan(self):
        self.llm.antre = [BAIK, RuntimeError("kuota")]; self.habis()
        self.assertEqual(inti.papan()["konten"], []); self.assertEqual(inti.papan()["pekerjaan"][0]["status"], "antri")
    def test_kalimat_terlewat_tidak_lolos(self):
        kurang = {"penilaian": LOLOS["penilaian"][:2]}
        self.llm.antre = [BAIK, kurang, kurang]; self.habis()
        self.assertEqual(inti.papan()["konten"], []); self.assertEqual(inti.papan()["pekerjaan"][0]["status"], "antri")
    def test_gemini_dan_cadangan(self):
        self.env["GEMINI_API_KEY"] = "x"; self.llm.antre = [RuntimeError("402"), BAIK, LOLOS]; self.habis()
        self.assertEqual([c.get("provider") for c in self.llm.panggil], ["gemini", None, None])
    def test_anonim_ditolak(self):
        self.llm.antre = [BAIK, LOLOS]; self.habis(); self.assertIn("tidak dikenali", self.orang("setuju", "K1", ""))
    def test_kirim_ragu_tidak_diulang(self):
        del self.k.kirim; self.llm.antre = [BAIK, LOLOS]
        with mock.patch.object(agen.urllib.request, "urlopen", side_effect=TimeoutError) as m: self.habis(); self.habis()
        self.assertEqual(m.call_count, 2); self.assertEqual({j["status"] for j in inti.papan()["pekerjaan"]}, {"perlu_dicek"})
        self.assertNotIn("1:x", json.dumps(inti.papan()["pekerjaan"]))
if __name__ == "__main__": unittest.main()
