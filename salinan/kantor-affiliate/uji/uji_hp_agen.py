import os, sys, tempfile, unittest
from pathlib import Path
os.environ["KANTOR_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hp, hp_agen as a, inti

def n(teks="", klik=False, isi="", **k):
    k = {"text": teks, "clickable": str(klik).lower(), "bounds": "[0,0][100,100]", "class": "android.view.View", **{x.replace("_", "-"): y for x, y in k.items()}}
    return "<node " + " ".join(f'{x}="{y}"' for x, y in k.items()) + f">{isi}</node>"


class Uji(unittest.TestCase):
    def setUp(self):
        inti.siapkan(); a.atur(True); a.time.sleep = lambda s: None
        hp.tulis(tersambung=True, keterangan="ok")
        self.paket, self.layar, self.kirim = a.APLIKASI["instagram"], n("Profil", True), []
        hp.adb = self.adb

    def adb(self, *p, t=0):
        c = p[-1]
        if "mCurrentFocus" in c: return f"mCurrentFocus=Window{{ab u0 {self.paket}/x.Main}}"
        if "uiautomator" in c: return f"<?xml version='1.0'?><hierarchy>{self.layar}</hierarchy>"
        self.kirim.append(c); return ""

    def test_lihat_dan_ketuk(self):
        self.assertEqual(a.lihat()["layar"], ["Profil [tombol]"])
        self.assertIn("layar", a.pakai({"aksi": "ketuk", "isi": "profil"}))
        self.assertEqual(self.kirim, ["input tap 50 50"])

    def test_tombol_berakibat_menunggu_manusia(self):
        for t in ("Posting", "Bagikan", "Share", "Kirim", "Hapus", "Ikuti", "Follow", "Minta tinjauan", "Log out", "Save"):
            self.layar = n("", True, n(t))
            self.assertIn("menunggu_manusia", a.pakai({"aksi": "ketuk", "isi": t}), t)
        self.layar = n("Lanjut", True, n("Hapus akun"))
        self.assertIn("menunggu_manusia", a.pakai({"aksi": "ketuk", "isi": "Lanjut"}))
        self.layar = n("Akun privat", True, checkable="true")
        self.assertIn("menunggu_manusia", a.pakai({"aksi": "ketuk", "isi": "Akun privat"}))
        self.assertEqual(self.kirim, [])

    def test_kode_sekali_pakai(self):
        self.layar = n("Posting", True)
        kode = a.pakai({"aksi": "ketuk", "isi": "Posting"})["menunggu_manusia"].split("/hp ya ")[1][:4]
        with self.assertRaises(inti.Salah): a.perintah(["ya", "0000"])
        self.assertIn("ditekan", a.perintah(["ya", kode])); self.assertEqual(len(self.kirim), 1)
        with self.assertRaises(inti.Salah): a.perintah(["ya", kode])
        self.assertEqual(len(self.kirim), 1)

    def test_kode_batal_bila_layar_berubah(self):
        self.layar = n("Kirim", True, n("ke A"))
        kode = a.pakai({"aksi": "ketuk", "isi": "Kirim"})["menunggu_manusia"].split("/hp ya ")[1][:4]
        self.layar = n("Kirim", True, n("ke B"))
        with self.assertRaisesRegex(inti.Salah, "berubah"): a.lanjut(kode)
        self.assertEqual(self.kirim, [])

    def test_sandi_dan_bayar_ditolak(self):
        for t in ("Bayar sekarang", "Beli Sekarang", "Checkout", "Masukkan PIN", "Password"):
            self.layar = n(t, True)
            with self.assertRaises(inti.Salah): a.pakai({"aksi": "ketuk", "isi": t})
        self.layar = n("", False, password="true")
        for aksi in ("ketik", "ketuk"):
            with self.assertRaisesRegex(inti.Salah, "kata sandi"): a.pakai({"aksi": aksi, "isi": "x"})
        self.assertEqual(self.kirim, [])

    def test_aplikasi_lain_dan_sakelar_mati(self):
        self.paket = "com.whatsapp"
        for x in ({"aksi": "ketuk", "isi": "Profil"}, {"aksi": "ketik", "isi": "x"}, {"aksi": "turun"}, {"aksi": "buka", "isi": "whatsapp"}):
            with self.assertRaises(inti.Salah): a.pakai(x)
        with self.assertRaises(inti.Salah): a.lihat()
        self.paket = a.APLIKASI["tiktok"]; a.perintah(["agen", "mati"])
        with self.assertRaisesRegex(inti.Salah, "dimatikan"): a.pakai({"aksi": "turun"})
        self.assertEqual(self.kirim, [])

    def test_ketik_aman_dari_shell(self):
        a.pakai({"aksi": "ketik", "isi": "rak'; reboot $(id)"})
        import shlex
        self.assertEqual(shlex.split(self.kirim[0]), ["input", "text", "rak';%sreboot%s$(id)"])


unittest.main()
