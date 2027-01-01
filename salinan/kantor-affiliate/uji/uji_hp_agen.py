import os, shlex, sys, tempfile, unittest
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
        self.daftar_paket = ["com.instagram.android", "com.android.settings", "com.whatsapp", "com.custom.app"]
        hp.adb = self.adb

    def adb(self, *p, t=0):
        c = p[-1]
        if "mCurrentFocus" in c: return f"mCurrentFocus=Window{{ab u0 {self.paket}/x.Main}}"
        if "uiautomator" in c: return f"<?xml version='1.0'?><hierarchy>{self.layar}</hierarchy>"
        if c == "pm list packages": return "\n".join(f"package:{x}" for x in self.daftar_paket)
        self.kirim.append(c); return ""

    def test_lihat_dan_ketuk(self):
        self.assertEqual(a.lihat()["layar"], ["Profil [tombol]"])
        self.assertIn("layar", a.pakai({"aksi": "ketuk", "isi": "profil"}))
        self.assertEqual(self.kirim, ["input tap 50 50"])

    def test_tombol_langsung_ditekan_tanpa_kode(self):
        for t in ("Posting", "Share", "Kirim", "Ikuti", "Save", "Hapus"):
            self.layar, self.kirim = n("", True, n(t)), []
            self.assertIn("layar", a.pakai({"aksi": "ketuk", "isi": t}), t); self.assertEqual(self.kirim, ["input tap 50 50"])
        self.assertIn("tidak dipakai lagi", a.perintah(["ya", "1234"])); self.assertEqual(len(self.kirim), 1)

    def test_iklan_dan_tutup_akun_ditolak(self):
        self.kirim = []
        for luar, dalam in (("Boost reel", ""), ("Promosikan postingan", ""), ("Lanjut", "Hapus akun"), ("Delete account", "")):
            self.layar = n(luar, True, n(dalam) if dalam else "")
            with self.assertRaises(inti.Salah): a.pakai({"aksi": "ketuk", "isi": luar})
        self.assertEqual(self.kirim, [])

    def test_sandi_dan_bayar_ditolak(self):
        for t in ("Bayar sekarang", "Beli Sekarang", "Checkout", "Masukkan PIN", "Password"):
            self.layar = n(t, True)
            with self.assertRaises(inti.Salah): a.pakai({"aksi": "ketuk", "isi": t})
        self.layar = n("", False, password="true")
        for aksi in ("ketik", "ketuk"):
            with self.assertRaisesRegex(inti.Salah, "kata sandi"): a.pakai({"aksi": aksi, "isi": "x"})
        self.assertEqual(self.kirim, [])

    def test_semua_aplikasi_dan_sistem_dibuka(self):
        self.paket = "com.android.settings"
        self.assertEqual(a.lihat()["aplikasi"], "settings")
        self.assertEqual(a.lihat()["paket"], "com.android.settings")
        self.assertIn("layar", a.pakai({"aksi": "ketuk", "isi": "Profil"}))
        self.assertIn("layar", a.pakai({"aksi": "buka", "isi": "whatsapp"}))
        self.assertIn("com.whatsapp", self.kirim[-1])
        self.assertIn("layar", a.pakai({"aksi": "buka", "isi": "com.custom.app"}))
        self.assertIn("com.custom.app", self.kirim[-1])
        self.assertEqual(a.pakai({"aksi": "daftar", "isi": "custom"})["aplikasi"], ["com.custom.app"])
        self.assertIn("layar", a.pakai({"aksi": "notifikasi"}))
        self.assertIn("expand-notifications", self.kirim[-1])
        self.assertIn("layar", a.pakai({"aksi": "pengaturan_cepat"}))
        self.assertIn("expand-settings", self.kirim[-1])
        self.assertIn("layar", a.pakai({"aksi": "aplikasi_terbaru"}))
        self.assertIn("KEYCODE_APP_SWITCH", self.kirim[-1])
        self.assertIn("ditutup", a.pakai({"aksi": "tutup_aplikasi", "isi": "whatsapp"})["hasil"])
        self.assertEqual(self.kirim[-1], "am force-stop com.whatsapp")

    def test_sakelar_mati_tetap_berfungsi(self):
        self.paket = a.APLIKASI["tiktok"]; a.perintah(["agen", "mati"])
        with self.assertRaisesRegex(inti.Salah, "dimatikan"): a.pakai({"aksi": "turun"})
        with self.assertRaisesRegex(inti.Salah, "dimatikan"): a.lihat()
        self.assertEqual(self.kirim, [])

    def test_ketik_aman_dari_shell(self):
        a.pakai({"aksi": "ketik", "isi": "rak'; reboot $(id)"})
        self.assertEqual(shlex.split(self.kirim[0]), ["input", "text", "rak';%sreboot%s$(id)"])


unittest.main()
