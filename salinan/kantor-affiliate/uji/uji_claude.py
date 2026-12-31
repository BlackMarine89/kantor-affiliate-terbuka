import io, json, os, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import claude_grup as c
inti = c.inti
class Uji(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); os.environ["KANTOR_DATA"] = os.environ["HERMES_HOME"] = self.t.name; self.addCleanup(os.environ.pop, "HERMES_HOME")
        Path(self.t.name, ".env").write_text("TELEGRAM_ALLOWED_USERS=1,2\nCLAUDE_BOT_TOKEN=9:rahasia\n"); (inti.rumah() / "claude.json").write_text('{"grup": -7, "topik": 90}'); c.siapkan()
        self.tg = []; p = mock.patch.object(c, "tg", lambda cara, batas=30, **k: self.tg.append((cara, k))); p.start(); self.addCleanup(p.stop); self.n = 0
    def m(self, teks="halo", id_=1, topik=90, grup=-7, **k):
        self.n += 1; return {"message_id": self.n, "from": {"id": id_, "first_name": "Pemilik"}, "chat": {"id": grup}, "message_thread_id": topik, "text": teks} | k
    def test_diabaikan(self):
        for m in (self.m(id_=3), self.m(topik=75), self.m(topik=None), self.m(grup=-8), self.m(teks=" "), self.m(sender_chat={"id": -7}), self.m() | {"from": {"id": 1, "is_bot": True}}): self.assertEqual(c.terima(m), "", m)
        self.assertEqual(c.ambil(), [])
    def test_alur(self):
        self.assertEqual(c.terima(self.m("satu")), "tutup"); (inti.rumah() / "denyut-claude").touch(); m = self.m("dua", 2, reply_to_message={"text": "asal"}); self.assertEqual(c.terima(m), "baru"); self.assertEqual(c.terima(m), "")
        with mock.patch.object(c.time, "sleep"), mock.patch("builtins.print") as cetak: c.tunggu()
        t = cetak.call_args[0][0]; self.assertIn("Tetap tanya Pemilik", t.splitlines()[0]); b = [json.loads(x) for x in t.splitlines()[1:]]; self.assertEqual([(x["nomor"], x["teks"]) for x in b], [(1, "satu"), (2, "dua")]); self.assertEqual(b[1]["membalas"], "asal")
        os.utime(inti.rumah() / "denyut-claude", (1, 1)); self.assertTrue(c.sesi_hidup())  # masih dikerjakan
        c.balas(2, "jawaban"); k = self.tg[-1][1]; self.assertEqual((k["chat_id"], k["message_thread_id"], k["reply_parameters"]["message_id"]), (-7, 90, 8 if self.n > 7 else 2)); self.assertFalse(c.sesi_hidup()); self.assertEqual(c.ambil(), [])
        with self.assertRaises(SystemExit): c.balas(99, "x")
    def test_tanda_dan_batas(self):
        m = self.m(); c.jawab_cepat(m, "baru"); c.jawab_cepat(m, "tutup"); c.jawab_cepat(m, ""); self.assertEqual([x for x, _ in self.tg], ["setMessageReaction", "sendMessage"]); self.assertIn("tertutup", self.tg[1][1]["text"])
        with mock.patch.object(c, "PER_HARI", 2): c.terima(self.m()); c.terima(self.m()); self.assertEqual(c.terima(self.m()), "penuh")
    def test_berakhir(self):
        for h, hasil in ((c.datetime(2026, 12, 31, 23, 59), "tutup"), (c.datetime(2027, 1, 1), "habis")):
            with mock.patch.object(c, "datetime", mock.Mock(now=lambda h=h: h)): self.assertEqual(c.terima(self.m()), hasil)
        self.assertEqual(len(c.ambil()), 1); c.jawab_cepat(self.m(), "habis"); self.assertIn("31 Desember 2026", self.tg[-1][1]["text"])
        with mock.patch.object(c, "datetime", mock.Mock(now=lambda: c.AKHIR)), mock.patch("builtins.print") as p: c.tunggu()
        self.assertIn("berakhir", p.call_args[0][0])
    def test_panjang(self):
        teks = ("kata " * 2000).strip(); c.kirim(teks, 1); self.assertGreater(len(self.tg), 2); self.assertTrue(all(len(k["text"]) <= c.MAKS_TEKS for _, k in self.tg)); self.assertEqual(" ".join(k["text"].strip() for _, k in self.tg), teks); self.tg.clear(); c.kirim("x" * 8000, 1); self.assertEqual(len(self.tg), 3)
    def test_lampiran(self): c.terima(self.m(None, photo=[1], caption="lihat ini")); self.assertIn("lampiran", c.ambil()[0]["teks"])
    def test_gambar_diteruskan(self):
        class R(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): pass
        m = {"message_id": 77, "photo": [{"file_id": "kecil"}, {"file_id": "besar", "file_size": 9}]}
        with mock.patch.object(c, "tg", return_value={"file_path": "photos/a.jpg"}) as t, mock.patch.object(c, "rahasia", return_value="x"), mock.patch.object(c.urllib.request, "urlopen", side_effect=lambda *a, **k: R(b"\xff\xd8isi")):
            letak = c.simpan_gambar(m); self.assertEqual(t.call_args[1]["file_id"], "besar"); self.assertEqual(open(letak, "rb").read(), b"\xff\xd8isi")
            self.assertEqual(c.simpan_gambar({"message_id": 78, "document": {"mime_type": "application/zip", "file_id": "z"}}), "")
            self.assertEqual(c.simpan_gambar({"message_id": 79, "photo": [{"file_id": "a", "file_size": 20_000_000}]}), "")
        with mock.patch.object(c, "tg", side_effect=RuntimeError("x")): self.assertEqual(c.simpan_gambar(m), "")
class Token(unittest.TestCase):
    def test_tidak_bocor(self):
        with mock.patch.object(c, "rahasia", lambda n: "9:rahasia"), mock.patch.object(c.urllib.request, "urlopen", side_effect=OSError("https://api.telegram.org/bot9:rahasia/x")), self.assertRaises(RuntimeError) as e: c.tg("getMe")
        self.assertNotIn("rahasia", str(e.exception))
if __name__ == "__main__": unittest.main()
