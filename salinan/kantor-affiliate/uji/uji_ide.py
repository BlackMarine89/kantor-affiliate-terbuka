import json, sys, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parent))
from uji_agen import BAIK, LOLOS, Uji as Dasar, agen, inti, kantor
IDE = "P1 https://www.tiktok.com/@a/video/1?x=2 dibuka dengan botol kecap jatuh lagi di dapur sempit, lalu rak dipasang"
LAIN = BAIK | {"hook": "Botol jatuh terus?", "caption": "Dapur jadi lega. Link affiliate di bio."}
class Ide(unittest.TestCase):
    setUp, tearDown, orang, habis = Dasar.setUp, Dasar.tearDown, Dasar.orang, Dasar.habis
    def i(self, raw, id_="222222222"): return kantor._perintah(inti.catat_ide)(raw, source=mock.Mock(user_id=id_, user_name="Rekan"))
    def awal(self): self.llm.antre = [BAIK, LOLOS]; self.habis(); self.kirim.clear(); self.llm.panggil.clear()
    def bahan(self, n): return json.loads(self.llm.panggil[n]["input"][0]["text"])
    def test_ditulis_dan_revisi(self):
        self.awal(); self.assertIn("Ide dari Rekan dicatat", self.i(IDE)); self.assertIn("masih ditulis", self.i(IDE))
        self.llm.antre = [LAIN, LOLOS]; self.habis(); x = self.kirim[-1][1]
        self.assertIn("lolos", x); self.assertIn("Dari ide Rekan: https://www.tiktok.com/@a/video/1?x=2", x)
        self.assertIn("botol kecap", self.bahan(0)["ide_pola"]); self.assertNotIn("tiktok", str(self.bahan(0))); self.assertNotIn("ide_pola", self.bahan(1))
        self.orang("revisi", "K2 lebih singkat"); self.llm.antre = [LAIN | {"hook": "Dapur berantakan?", "caption": "Rapi seketika. Link affiliate di bio."}, LOLOS]; self.habis()
        self.assertIn("ide_pola", self.bahan(2)); self.assertIn("Dari ide Rekan", self.kirim[-1][1])
    def test_menyalin_ditahan(self):
        self.awal(); self.i(IDE); self.llm.antre = [LAIN | {"hook": "Botol kecap jatuh lagi di dapur!"}, LOLOS] * 2; self.habis()
        self.assertEqual(len(self.llm.panggil), 4); self.assertIn("DITAHAN", self.kirim[-1][1]); self.assertIn("Menyalin", self.kirim[-1][1])
        self.assertEqual(agen.menyalin("satu dua tiga", ["satu dua tiga"]), "")
    def test_ditolak(self):
        self.awal()
        for r, k in (("", "penjelasan"), ("P1 https://tiktok.com/a", "tidak menonton"), ("K1 " + "a" * 20, "kode P"), ("P1 " + "a " * 400, "terlalu panjang"), ("P9 dibuka dengan barang jatuh", "")): self.assertIn(k, self.i(r))
        self.assertIn("tidak dikenali", self.i(IDE, id_=""))
        p = inti.catat_produk({"url": "https://shopee.co.id/b", "nama": "Lap"}); self.assertIn("belum disetujui", self.i(f"P{p} dibuka dengan meja yang kotor"))
        with inti.buka() as db: self.assertEqual(db.execute("SELECT COUNT(*) FROM ide").fetchone()[0], 0)
del Dasar
if __name__ == "__main__": unittest.main()
