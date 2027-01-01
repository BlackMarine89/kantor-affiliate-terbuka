import http.client, json, os, stat, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parent))
import uji_agen
from uji_agen import BAIK, LOLOS, agen, inti, kantor
video = sys.modules["kantor.video"]
R = {"tolak": "", "judul": "Dapur pagi", "adegan": "Dapur sempit saat pagi.", "prompt": "A narrow home kitchen at sunrise, soft light through a small window, steam rising from a pot, slow push-in camera, realistic."}
AMAN = {"cuplikan": "Cangkir utuh.", "parah": 0, "masalah": ""}
MORPH = {"cuplikan": "Cangkir meleleh.", "parah": 2, "masalah": "Gagang cangkir hilang."}
# LTX tiruan: menerima pilihan yang sama dan menulis catatan kemajuan berbentuk sama.
LTX = '''#!{py}
import subprocess, sys, json, os
a = sys.argv; o = a[a.index("-o") + 1]; p = next(x for x in a if x.startswith("--prompt="))
open({catat!r}, "a").write(json.dumps(a[1:]) + "\\n")
print("Denoising:  38%|###   | 3/8 [00:30<00:51, 10.22s/it]", flush=True)
if "LTXMATI" in p: sys.exit(1)
subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc=s=576x1024:r=24:d=5","-pix_fmt","yuv420p",o], check=True)
'''
# WanGP tiruan: bentuk API-nya sama, tetapi videonya dibuat ffmpeg.
TIRUAN = '''
import subprocess, types, os, json
def init(root, output_dir, cli_args):
    os.makedirs(output_dir, exist_ok=True)
    class S:
        def submit_task(self, s):
            f = os.path.join(output_dir, "a.mp4"); json.dump(s, open(os.path.join(root, "setelan.json"), "w"))
            if "PELAN" in s["prompt"]:
                import time; time.sleep(60)
            ok = "RUSAK" not in s["prompt"]
            if ok: subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc=s=480x832:r=16:d=5","-pix_fmt","yuv420p",f], check=True)
            ev = types.SimpleNamespace(kind="progress", data=types.SimpleNamespace(phase="denoising", current_step=3, total_steps=20))
            r = types.SimpleNamespace(success=ok, generated_files=[f] if ok else [], errors=[] if ok else [types.SimpleNamespace(message="memori habis")])
            return types.SimpleNamespace(events=types.SimpleNamespace(iter=lambda timeout: [ev]), result=lambda: r)
    return S()
'''
class Video(unittest.TestCase):
    orang, habis = uji_agen.Uji.orang, uji_agen.Uji.habis
    def setUp(self):
        uji_agen.Uji.setUp(self); self.w = tempfile.TemporaryDirectory(); w = Path(self.w.name)
        (w / "app/shared").mkdir(parents=True); (w / "venv/bin").mkdir(parents=True); (w / "app/wgp.py").touch(); (w / "app/shared/api.py").write_text(TIRUAN)
        py = w / "venv/bin/python"; py.write_text(f'#!/bin/sh\n[ "$1" = -P ] && shift  # -P baru ada di Python 3.11\nexec "{sys.executable}" "$@"\n'); py.chmod(0o755); self.wgp = w
        self.video = []; self.k.kirim_video = lambda t, b, x: self.video.append((t, b, x))
        self.llm.antre = [BAIK, LOLOS]; self.habis(); self.kirim.clear()
        p = mock.patch.object(video, "dipakai_orang", lambda: False); p.start(); self.addCleanup(p.stop)
    def tearDown(self): self.w.cleanup(); uji_agen.Uji.tearDown(self)
    def siap(self): (inti.rumah() / "wangp.json").write_text(json.dumps({"folder": self.w.name, "menit": 12}))
    def siap_ltx(self):
        a = self.wgp / "ltx"
        for x in ("app/.venv/bin", "model-q8", "gemma-4bit"): (a / x).mkdir(parents=True)
        for x in ("model-q8", "gemma-4bit"): (a / x / "config.json").touch()
        f = a / "app/.venv/bin/ltx-2-mlx"; f.write_text(LTX.format(py=sys.executable, catat=str(self.wgp / "ltx.txt"))); f.chmod(0o755)
        (inti.rumah() / "ltx.json").write_text(json.dumps({"folder": str(a), "menit": 5})); self.siap()
    def ltx(self): f = self.wgp / "ltx.txt"; return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []
    def v(self, raw, id_="1"): return kantor._perintah(video.minta)(raw, source=mock.Mock(user_id=id_, user_name="Rekan"))
    def setuju(self): self.orang("setuju", "K1"); self.habis()
    def test_paket_setelah_disetujui(self):
        self.setuju(); self.assertEqual([t for t, _ in self.kirim], ["sosmed"]); self.assertIn(BAIK["caption"], self.kirim[0][1]); self.assertIn("/tayang K1", self.kirim[0][1])
    def test_ditolak(self):
        self.assertIn("belum siap", self.v("hujan sore di teras")); self.siap()
        self.assertIn("belum disetujui", self.v("K1")); self.assertIn("tidak ditemukan", self.v("K9")); self.assertIn("10 sampai", self.v("hujan")); self.assertIn("tidak dikenali", self.v("K1", ""))
        self.assertEqual(video.daftar(), []); self.assertIn("Belum ada video", self.v(""))
        for i in range(5): self.assertIn(f"V{i + 1} masuk", self.v("hujan sore di teras"))
        self.assertIn("antrean", self.v("hujan sore di teras")); self.assertIn("dibatalkan", self.v("batal V2")); self.assertIn("tidak sedang", self.v("batal V2"))
    def test_penuh(self):
        self.siap(); self.setuju(); self.assertIn("12 menit", self.v("K1 pagi hari")); self.llm.antre = [R]; self.habis()
        b = json.loads(self.llm.panggil[-1]["input"][0]["text"]); self.assertEqual(b["permintaan"], "pagi hari"); self.assertEqual(b["produk_yang_tidak_boleh_tampil"], "Rak")
        self.assertTrue(video.putaran()); self.assertEqual(self.video, []); self.llm.antre = [AMAN]; self.habis(); d = video.daftar()[0]; self.assertEqual((d["status"], d["galat"], d["mesin"]), ("selesai", "", "WanGP"))
        t, f, x = self.video[0]; self.assertEqual(t, "sosmed"); self.assertNotIn("label konten AI", x); self.assertIn("K1", x)
        ukur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,pix_fmt", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip()
        self.assertEqual(ukur, "h264,1080,1920,yuv420p"); s = json.loads((self.wgp / "app/setelan.json").read_text()); self.assertEqual((s["prompt"], s["resolution"]), (R["prompt"], "480x832"))
        self.assertFalse(list(video.folder().glob("kerja-*"))); self.assertFalse(video.putaran()); self.layani(f)
    def layani(self, f):
        sys.path.insert(0, str(Path(video.__file__).parent)); import dasbor; dasbor.riset.siapkan(); dasbor.obrolan.siapkan(); dasbor.posting.siapkan()
        isi = f.read_bytes(); s = dasbor.ThreadingHTTPServer(("127.0.0.1", 0), dasbor.Layanan); dasbor.PORT = s.server_port; threading.Thread(target=s.serve_forever, daemon=True).start()
        def m(j, h={}, metode="GET", b=None):
            c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=10); c.request(metode, j, b, {"Host": f"127.0.0.1:{s.server_port}"} | h); r = c.getresponse(); return r.status, r.read(), r.headers
        self.assertEqual(m("/klip/V1.mp4")[:2], (200, isi)); k, b, h = m("/klip/V1.mp4", {"Range": "bytes=5-9"}); self.assertEqual((k, b, h["Content-Range"]), (206, isi[5:10], f"bytes 5-9/{len(isi)}"))
        self.assertEqual(m("/klip/V1.mp4", {"Range": "bytes=-4"})[1], isi[-4:]); self.assertEqual(m("/klip/V1.mp4", {"Range": f"bytes={len(isi)}-"})[0], 416)
        for j in ("/klip/V9.mp4", "/klip/../kantor.db", "/klip/V1.log"): self.assertEqual(m(j)[0], 404)
        self.assertIn(b"/klip/V1.mp4", m("/klip")[1]); self.assertIn(b'data-video="K1"', m("/hidup")[1]); self.assertEqual(m("/video", metode="POST", b="K1")[0], 403)
        self.assertIn(b"V2 masuk", m("/video", {"X-Kantor": "1"}, "POST", b"K1")[1]); self.assertIn(b"Telegram", m("/video", {"X-Kantor": "1"}, "POST", b"batal V2")[1]); s.shutdown()
    def test_gagal_dan_tolak(self):
        self.siap(); self.v("hujan sore di teras"); self.v("wajah artis terkenal"); self.llm.antre = [R | {"prompt": R["prompt"] + " RUSAK"}, R | {"tolak": "Tidak bisa memakai wajah orang."}]; self.habis()
        self.assertIn("Tidak bisa", self.kirim[-1][1]); video.putaran(); self.habis(); self.assertIn("memori habis", self.kirim[-1][1]); self.assertEqual({x["status"] for x in video.daftar()}, {"gagal"})
    def test_merek_diulang(self):
        self.siap(); self.setuju()
        with inti.ubah() as db: db.execute("UPDATE produk SET nama='Rak Kitchen'")
        self.v("K1"); self.llm.antre = [R, R | {"prompt": R["prompt"].replace("kitchen", "cooking room")}]; self.habis()
        self.assertEqual(video.daftar()[0]["status"], "antri"); self.assertIn("kitchen", self.llm.panggil[-1]["input"][0]["text"])
    def test_batal_saat_jalan(self):
        self.siap(); self.v("hujan sore di teras"); self.llm.antre = [R | {"prompt": R["prompt"] + " PELAN"}]; self.habis()
        t = threading.Thread(target=video.putaran); mulai = time.time(); t.start(); time.sleep(1.5); self.assertIn("dibatalkan", self.v("batal V1")); t.join(20)
        self.assertLess(time.time() - mulai, 15); self.assertEqual(video.daftar()[0]["status"], "batal"); self.habis(); self.assertEqual(self.video, [])
    def test_penulis_gagal_lalu_ulang(self):
        self.siap(); self.v("hujan sore di teras"); self.llm.antre = [RuntimeError("kuota")] * 3
        for _ in range(3):
            self.k.kerjakan_satu()
            with inti.ubah() as db: db.execute("UPDATE pekerjaan SET mulai_setelah=0 WHERE jenis='klip'")
        self.assertEqual(video.daftar()[0]["status"], "gagal"); kantor._ulang(); self.llm.antre = [R]; self.habis(); self.assertEqual(video.daftar()[0]["status"], "antri")
    def test_menunggu_ltx(self):
        self.siap(); self.v("hujan sore di teras"); self.llm.antre = [R]; self.habis()
        with mock.patch.object(video, "dipakai_orang", lambda: True): self.assertFalse(video.putaran())
        d = video.daftar()[0]; self.assertEqual((d["status"], d["maju"]), ("antri", video.TUNGGU)); self.assertIn(video.TUNGGU, self.v(""))
        self.assertTrue(video.putaran()); self.assertEqual(video.daftar()[0]["maju"], video.PERIKSA)
    def minta_ltx(self, *cek, prompt=""):
        self.siap_ltx(); self.assertIn("5 menit", self.v("hujan sore di teras")); self.llm.antre = [R | {"prompt": R["prompt"] + prompt}]; self.habis()
        for c in cek: self.assertTrue(video.putaran()); self.llm.antre = c; self.habis()
        return video.daftar()[0]
    def test_ltx_lolos(self):
        d = self.minta_ltx([AMAN]); self.assertEqual((d["status"], d["mesin"], d["cek"], d["ulang"]), ("selesai", "LTX", video.BERSIH, 0))
        a, = self.ltx(); self.assertIn("--prompt=" + R["prompt"], a); self.assertEqual(a[a.index("-W") + 1], "576"); self.assertIn("LTX", self.video[0][2]); self.assertIn("tidak ada yang terlihat", self.video[0][2])
        k = self.llm.panggil[-1]; self.assertEqual((k["provider"], len(k["input"])), ("openrouter", 2)); self.assertTrue(all(x["data"][:2] == b"\xff\xd8" for x in k["input"]))
        ukur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,r_frame_rate", "-of", "csv=p=0", str(self.video[0][1])], capture_output=True, text=True).stdout.strip(); self.assertEqual(ukur, "1080,1920,24/1")
    def test_morph_dibuat_ulang(self):
        d = self.minta_ltx([MORPH], [AMAN]); self.assertEqual((d["status"], d["ulang"], len(self.video)), ("selesai", 1, 1)); self.assertIn("1 kali dibuat ulang", self.video[0][2])
        a, b = self.ltx(); self.assertNotEqual(a[a.index("-s") + 1], b[b.index("-s") + 1]); self.assertTrue(any("exact shape" in x for x in b))
    def test_morph_terus(self):
        d = self.minta_ltx([MORPH], [MORPH], [MORPH | {"parah": 1}]); self.assertEqual((d["status"], len(self.ltx()), len(self.video)), ("selesai", 3, 1)); self.assertIn("Gagang cangkir hilang", self.video[0][2]); self.assertFalse(video.putaran())
    def test_cadangan(self):
        d = self.minta_ltx([AMAN], prompt=" LTXMATI"); self.assertEqual((d["status"], d["mesin"]), ("selesai", "WanGP")); self.assertIn("WanGP", self.video[0][2])
    def test_pemeriksa_mati(self):
        self.minta_ltx([RuntimeError("503")] * 3)
        for _ in range(2):
            with inti.ubah() as db: db.execute("UPDATE pekerjaan SET mulai_setelah=0 WHERE jenis='cek_klip'")
            self.habis()
        self.assertEqual(video.daftar()[0]["cek"], video.BELUM); self.assertEqual(len(self.video), 1); self.assertIn("belum diperiksa", self.video[0][2])
    def test_model_lain_ditolak(self):
        with self.assertRaises(RuntimeError), mock.patch.object(self.llm, "complete_structured", lambda **k: mock.Mock(parsed=AMAN, model="gemini-3.5-flash-lite")): self.k._lihat("a", [b"x"], video.SKEMA_CEK, "cek_klip")
    def test_batal_saat_diperiksa(self):
        self.siap_ltx(); self.v("hujan sore di teras"); self.llm.antre = [R]; self.habis(); video.putaran(); self.assertIn("dibatalkan", self.v("batal V1")); self.habis(); self.assertEqual(self.video, [])
    def test_kolom_lama(self):
        with inti.buka() as db:
            for x in ("mesin", "ulang", "cek"): db.execute(f"ALTER TABLE klip DROP COLUMN {x}")
        inti.siapkan(); inti.siapkan(); self.siap(); self.v("hujan sore di teras"); self.assertEqual(video.daftar()[0]["ulang"], 0)
class Orang(unittest.TestCase):
    def cek(self, *layar):
        with mock.patch.object(video, "JEDA", 0), mock.patch.object(video.subprocess, "run", side_effect=[mock.Mock(stdout=x) for x in layar]): return video.dipakai_orang()
    def test_kenali(self):
        for x in ("/a/LTX-uji/app/.venv/bin/python /a/.venv/bin/ltx-2-mlx generate -p teh", "zsh /a/WanGP-uji/jalan.sh foto-kopi /a/x", "/a/venv/bin/python -u wgp.py --listen", "/a/Python /a/uji.py"): self.assertTrue(self.cek("ls\n" + x), x)
        self.assertTrue(self.cek("ls", "/a/python /a/ltx-2-mlx generate"))
        x = "/bin/zsh -c grep ltx-2-mlx\nvim wgp.py\n/a/venv/bin/python -P -B /a/wangp_jalan.py {}\n/usr/bin/python3 -B /a/video.py"; self.assertFalse(self.cek(x, x))
if __name__ == "__main__": unittest.main()
