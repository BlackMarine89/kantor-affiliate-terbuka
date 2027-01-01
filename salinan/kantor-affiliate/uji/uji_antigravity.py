import io, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import antigravity_grup as a

inti = a.inti


class UjiAntigravity(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        os.environ["KANTOR_DATA"] = os.environ["HERMES_HOME"] = self.t.name
        self.addCleanup(os.environ.pop, "HERMES_HOME", None)
        self.addCleanup(os.environ.pop, "KANTOR_DATA", None)
        Path(self.t.name, ".env").write_text("TELEGRAM_ALLOWED_USERS=1,2\nANTIGRAVITY_BOT_TOKEN=9:rahasia\n")
        (inti.rumah() / "antigravity.json").write_text('{"grup": -7, "topik": 377}')
        a.siapkan()
        self.tg = []
        p = mock.patch.object(a, "tg", lambda cara, batas=30, **k: self.tg.append((cara, k)))
        p.start()
        self.addCleanup(p.stop)
        self.n = 0

    def m(self, teks="halo", id_=1, topik=377, grup=-7, **k):
        self.n += 1
        return {"message_id": self.n, "from": {"id": id_, "first_name": "Pemilik"}, "chat": {"id": grup}, "message_thread_id": topik, "text": teks} | k

    def test_diabaikan(self):
        for m in (
            self.m(id_=3),
            self.m(topik=75),
            self.m(topik=None),
            self.m(grup=-8),
            self.m(teks=" "),
            self.m(sender_chat={"id": -7}),
            self.m() | {"from": {"id": 1, "is_bot": True}},
        ):
            self.assertEqual(a.terima(m), "", m)
        self.assertEqual(a.ambil(), [])

    def test_alur(self):
        self.assertEqual(a.terima(self.m("satu")), "tutup")
        (inti.rumah() / "denyut-antigravity").touch()
        m = self.m("dua", 2, reply_to_message={"text": "asal"})
        self.assertEqual(a.terima(m), "baru")
        self.assertEqual(a.terima(m), "")
        with mock.patch.object(a.time, "sleep"), mock.patch("builtins.print") as cetak:
            a.tunggu()
        t = cetak.call_args[0][0]
        self.assertIn("Pemilik dan Rekan adalah 1 tim", t.splitlines()[0])
        b = [json.loads(x) for x in t.splitlines()[1:]]
        self.assertEqual([(x["nomor"], x["teks"]) for x in b], [(1, "satu"), (2, "dua")])
        self.assertEqual(b[1]["membalas"], "asal")
        os.utime(inti.rumah() / "denyut-antigravity", (1, 1))
        self.assertTrue(a.sesi_hidup())
        a.balas(2, "jawaban")
        k = self.tg[-1][1]
        self.assertEqual((k["chat_id"], k["message_thread_id"], k["reply_parameters"]["message_id"]), (-7, 377, 2))
        self.assertFalse(a.sesi_hidup())
        self.assertEqual(a.ambil(), [])
        with self.assertRaises(SystemExit):
            a.balas(99, "x")

    def test_tanda_dan_batas(self):
        m = self.m()
        a.jawab_cepat(m, "baru")
        a.jawab_cepat(m, "tutup")
        a.jawab_cepat(m, "")
        self.assertEqual([x for x, _ in self.tg], ["setMessageReaction", "sendMessage"])
        self.assertIn("tertutup", self.tg[1][1]["text"])
        with mock.patch.object(a, "PER_HARI", 2):
            a.terima(self.m())
            a.terima(self.m())
            self.assertEqual(a.terima(self.m()), "penuh")

    def test_panjang(self):
        teks = ("kata " * 2000).strip()
        a.kirim(teks, 1)
        self.assertGreater(len(self.tg), 2)
        self.assertTrue(all(len(k["text"]) <= a.MAKS_TEKS for _, k in self.tg))
        self.assertEqual(" ".join(k["text"].strip() for _, k in self.tg), teks)

    def test_gambar(self):
        class R(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

        m = {"message_id": 77, "photo": [{"file_id": "kecil"}, {"file_id": "besar", "file_size": 9}]}
        with mock.patch.object(a, "tg", return_value={"file_path": "photos/a.jpg"}) as t, mock.patch.object(
            a, "rahasia", return_value="x"
        ), mock.patch.object(a.urllib.request, "urlopen", side_effect=lambda *args, **kw: R(b"\xff\xd8isi")):
            letak = a.simpan_gambar(m)
            self.assertEqual(t.call_args[1]["file_id"], "besar")
            self.assertEqual(open(letak, "rb").read(), b"\xff\xd8isi")


class Token(unittest.TestCase):
    def test_tidak_bocor(self):
        with mock.patch.object(a, "rahasia", lambda n: "9:rahasia"), mock.patch.object(
            a.urllib.request, "urlopen", side_effect=OSError("https://api.telegram.org/bot9:rahasia/x")
        ), self.assertRaises(RuntimeError) as e:
            a.tg("getMe")
        self.assertNotIn("rahasia", str(e.exception))


if __name__ == "__main__":
    unittest.main()
