# Kantor Affiliate

Tim agen AI yang membantu affiliate Shopee dan TikTok Shop/Tokopedia: mencari ide produk, menulis konten, memeriksa klaim, dan mencatat komisi. Dikendalikan dari grup Telegram, dan manusia yang mengambil semua keputusan.

Status: tahap awal, berjalan di satu Mac. **Masukan sangat diterima**, termasuk dari yang tidak menulis kode.

## Cara memberi masukan

- [Laporkan masalah atau usulkan ide](../../issues/new/choose)
- Ingin mengubah kode atau dokumen? Baca [CONTRIBUTING.md](CONTRIBUTING.md)
- Menemukan celah keamanan atau kunci yang bocor? Jangan buka issue. Ikuti [SECURITY.md](SECURITY.md)

## Alur kerja

| Langkah | Siapa | Perintah Telegram |
|---|---|---|
| Kirim produk dan ajukan | Manusia | kirim link, lalu `Ajukan P1` |
| Setujui produk | Manusia | `/setuju P1`, `/tolak P1 alasan` |
| Tulis dan periksa konten | Agen AI | otomatis |
| Setujui konten | Manusia | `/setuju K1`, `/revisi K1 catatan`, `/tolak K1 alasan` |
| Rekam dan posting | Manusia | `/tayang K1 link` |
| Catat komisi | Manusia | `/komisi K1 12500 NOMORPESANAN` |
| Buat klip suasana (opsional) | Agen AI | `/video` |

`P` berarti produk dan `K` berarti konten. Perintah lain: `/papan`, `/ide`, `/atur`, `/jadwal`, `/hp`, `/perbaikan`.

Kantor ini sengaja tidak memposting sendiri, tidak mengarang testimoni, dan menahan klaim yang tidak didukung data produk.

## Isi repo

| Lokasi | Isi |
|---|---|
| `salinan/kantor-affiliate/` | Plugin Hermes (Python, tanpa pustaka tambahan) dan ujinya di `uji/` |
| `salinan/config.yaml`, `salinan/SOUL.md` | Setelan dan arahan Hermes |
| `salinan/layanan/` | Layanan launchd untuk macOS |
| `isi-kunci.sh` | Mengisi kunci API ke komputer sendiri |
| `samarkan.py`, `simpan-github.sh` | Menyamarkan data pribadi dan memeriksa kunci sebelum diunggah |
| `RANCANGAN.md` | Keputusan dan alasan di balik rancangan |

## Mencoba kodenya

Uji tidak memerlukan kunci API, Telegram, atau Hermes. Perlu Python 3.9 ke atas:

```bash
for f in salinan/kantor-affiliate/uji/uji_*.py uji/uji_*.py; do python3 -B "$f" || echo "GAGAL: $f"; done
```

`uji_video.py` dan satu uji di `uji_hp.py` memerlukan ffmpeg di `/opt/homebrew/bin/ffmpeg`. `uji_video.py` juga memakai `caffeinate`, yang hanya ada di macOS.

Untuk menjalankan kantornya sendiri diperlukan macOS dan Hermes. Belum ada pemasang otomatis. `/video` memerlukan LTX atau WanGP yang dipasang terpisah, dengan lisensinya masing-masing. ID Telegram, ID grup, dan `/Users/NAMA` di repo ini hanya contoh; ganti dengan milik Anda. Kunci API disimpan di `~/.hermes-affiliate/.env` dan tidak pernah masuk repo.

Dashboard tidak memakai kata sandi. Jangan membukanya ke internet.

## Lisensi

[MIT](LICENSE). Bebas dipakai dan diubah, asalkan pemberitahuan hak ciptanya tetap disertakan.
