# Rancangan: Kantor Agen Affiliate

Tanggal: 25 Desember 2026. Status: Tahap 1 terpasang (mode manual); belum dicoba dengan produk asli.

## Tujuan

Tim agen AI yang membantu Pemilik mencari komisi sebagai affiliate di Shopee dan TikTok Shop/Tokopedia: memilih produk, membuat konten, menyiapkan link, dan belajar dari hasil penjualan.

## Keputusan Pemilik

- Peran: affiliate/kreator, bukan seller dan bukan jasa untuk klien.
- Marketplace: Shopee dan TikTok Shop/Tokopedia sekaligus.
- Pola kerja: tim agen, dashboard, dan persetujuan Telegram, dengan database, bot Telegram, dan akun sendiri.
- Bot Hermes untuk affiliate memakai API LLM sendiri. Kunci, kuota, dan tagihannya tidak diambil dari sistem lain.

## Alur kerja

1. **Riset** mengumpulkan produk dan memberi skor.
2. **Pemilik** menyetujui produk di Telegram.
3. **Konten** membuat hook, naskah video, caption, dan daftar gambar yang perlu diambil.
4. **Pemeriksa** menolak klaim tanpa sumber, testimoni palsu, dan konten tanpa keterangan affiliate.
5. **Pemilik** menyetujui konten. Versi pertama: Pemilik memposting sendiri, lalu mengirim link postingannya.
6. **Analis** mencocokkan komisi dengan konten dan menyarankan mana yang diulang atau dihentikan.

## Tim agen

| Agen | Tugas | Butuh persetujuan |
|---|---|---|
| Koordinator | Membagi tugas, laporan pagi, menjawab di Telegram | Tidak |
| Riset | Mencari dan menilai produk | Produk terpilih |
| Konten | Naskah, caption, variasi hook | Setiap konten |
| Pemeriksa | Cek klaim, aturan, dan duplikasi | Tidak, tetapi bisa menahan |
| Analis | Komisi, konversi, saran mingguan | Tidak |

Skor produk memakai komisi per penjualan (rupiah), jumlah terjual, rating, reputasi toko, dan kemudahan dibuat video. Bobotnya bisa diubah, dan alasan skor selalu ditampilkan.

## Sambungan marketplace

Setiap marketplace memakai modul sendiri dengan fungsi yang sama: ambil produk, buat link, ambil laporan. Setiap modul punya dua mode:

- **Manual**, tersedia sejak hari pertama: Pemilik menempel link produk atau mengunggah file laporan.
- **API**, dinyalakan setelah akses resmi disetujui.

| Marketplace | Yang sudah diketahui | Yang belum pasti |
|---|---|---|
| Shopee | Affiliate API menyediakan daftar penawaran, link pendek, dan laporan konversi | Syarat akses untuk akun Indonesia |
| TikTok Shop | Affiliate API menyediakan pencarian produk, link promosi, dan data pesanan; perlu daftar sebagai developer | Ketersediaan untuk Indonesia dan untuk kreator perorangan |
| Tokopedia | Punya program affiliate yang terhubung dengan TikTok | Syarat terbaru; halaman resminya gagal dibuka saat dicek |

Tidak ada scraping dan tidak ada login otomatis ke akun marketplace, karena berisiko membuat akun diblokir.

## Teknis

- Plugin Hermes `kantor-affiliate` (folder `kantor/`) dengan Python bawaan dan SQLite, berjalan di Mac ini. FastAPI tidak dipakai karena belum diperlukan. Uji: `kantor/uji/`.
- Agen Konten (juga ide produk harian) menulis dengan Gemini 3.5 Flash Lite; bila gagal, memakai NVIDIA. Pemeriksa memakai model utama (NVIDIA). Grok dimatikan 26 Desember 2026.
- Dashboard web di http://127.0.0.1:8866: produk, konten, komisi, unggah CSV, dan pekerjaan bermasalah. Keputusan hanya lewat perintah Telegram: /setuju, /tolak, /revisi.
- Bot Telegram sendiri, terpisah dari bot lain. Pemilik dan Rekan punya akses penuh, termasuk menyetujui tindakan. Topik grup Kantor Affiliate: General, Riset Produk, Konten, Persetujuan, Laporan.
- Terminal, file, browser, dan kendali komputer ditutup untuk Telegram.
- Bot Hermes terpisah untuk affiliate, dengan folder konfigurasi sendiri; tidak membaca konfigurasi atau `.env` milik sistem lain.
- LLM utama lewat NVIDIA, pembacaan gambar lewat Gemini, cadangan kunci NVIDIA kedua, Gemini, lalu OpenRouter (DeepSeek), dengan kunci khusus affiliate. Model diatur di `hermes/config.yaml`; batas biaya harian dipasang pada kunci di situs OpenRouter.
- Bila kunci LLM affiliate kosong atau habis kuota, agen berhenti dan memberi tahu Pemilik; tidak pernah beralih ke kunci sistem lain.
- Kunci API disimpan di `.env` yang diisi Pemilik sendiri dan tidak masuk git.

## Pencegahan masalah

Pencegahan untuk masalah berikut dibuat sejak awal:

| Masalah yang dicegah | Pencegahan |
|---|---|
| Satu persetujuan diproses dua kali; email terkirim ganda | Setiap aksi punya kunci unik di database dan hanya bisa diambil satu proses |
| Penanda "fakta belum diverifikasi" ikut tayang di caption | Catatan internal dan teks publik disimpan di kolom berbeda |
| Posting dilaporkan gagal padahal tayang | Ada status "perlu dicek"; tidak pernah mengulang otomatis |
| Pengingat yang sama muncul berkali-kali | Satu masalah satu pengingat, sampai statusnya berubah |

## Tahapan

**Tahap 1, inti (mode manual).** Database, input produk lewat link, skor, pembuatan konten, pemeriksa, persetujuan di dashboard dan Telegram, serta impor laporan komisi.
Selesai bila satu produk dari tiap marketplace bisa berjalan dari link sampai konten disetujui, dan komisinya tercatat.

**Tahap 2, API resmi.** Sambungan Shopee dan TikTok, masing-masing dinyalakan saat aksesnya disetujui.

**Tahap 3, otomatisasi.** Laporan pagi, saran mingguan, dan posting terjadwal lewat jalur resmi bila tersedia.

## Yang perlu disiapkan Pemilik

- Akun Shopee Affiliate dan akun TikTok yang memenuhi syarat affiliate.
- Pengajuan akses API di kedua platform; bisa berjalan sambil Tahap 1 dibuat.
- Bot Telegram baru dari BotFather.
- Kunci NVIDIA khusus affiliate.
- Kunci OpenRouter khusus affiliate, dengan batas kredit harian (menyusul).
- Niche awal, misalnya dapur, kopi, atau perawatan rumah.

## Di luar lingkup

Komentar atau DM massal, akun palsu, pembelian sendiri untuk komisi, dan testimoni buatan.

## HP Samsung dan dashboard (25 Desember 2026)

- HP: Samsung milik Rekan, lewat Wireless debugging. Layanan `id.kantoraffiliate.hp` (`kantor/hp.py`) menyambung ulang sendiri dan mencatat status tiap 20 detik.
- Perintah Telegram: `/hp` status, `/buka P1` membuka produk di HP, `/caption K1` menampilkan caption yang sudah disetujui di menu bagikan.
- Batas: kantor tidak mengetuk layar dan tidak memposting. Agen AI tidak membaca isi layar atau pesan. Orang yang menekan tombol posting.
- Dashboard: http://127.0.0.1:8866 di Mac mini ini. Dari perangkat lain lewat Tailscale: http://ALAMAT-TAILSCALE:8866, tanpa kata sandi (keputusan Pemilik, 26 Desember 2026). Tidak terbuka di Wi-Fi atau internet. Isinya tim agen, keputusan yang menunggu, alur kerja, kesehatan sistem, komisi, dan isi konten. Tampilan memakai tab, kartu krem, dan kepala hijau tua dengan logo TikTok dan Shopee; menyetujui tetap hanya lewat Telegram.

## Chrome khusus kantor (25 Desember 2026)

- Profil: `~/.hermes-affiliate/chrome-kantor`, terpisah dari Chrome pribadi. Buka lewat `buka-chrome-kantor.command`.
- Login dilakukan sendiri oleh pemilik. Simpan kata sandi, isi otomatis, dan sinkronisasi akun Google dimatikan.
- Kantor belum tersambung ke Chrome ini (tidak ada port kendali). Rencana: baca performa dan unduh laporan komisi, tanpa memposting.
- Folder profil berisi sesi login, jadi jangan disalin atau dibagikan.

## Pemeriksa konten (diperketat 25 Desember 2026)

- Setiap kalimat hook, naskah, caption, dan gambar dinilai terhadap data produk. Klaim tanpa dukungan data ditahan. Kalimat yang terlewat membuat pemeriksaan gagal, bukan lolos.
- Uji model asli: 8 dari 8 contoh benar (3 layak, 5 bermasalah). Alur penuh 86 detik.
- Chrome kantor hanya dibuka otomatis lewat layanan `id.kantoraffiliate.akun`. Menjalankan Chrome langsung dari proses lain menghapus login.

## Jadwal harian (26 Desember 2026)

- 07.00 laporan pagi · 08.00 lima ide produk dari Agen Riset · 09.00 konten sudut baru · 12.00 dan 17.00 pengingat (hanya bila ada yang perlu dikerjakan) · 20.00 rekap malam.
- Konten baru: maksimal 2 produk per hari, jeda 3 hari per produk, hanya produk yang disetujui dan kontennya sudah tayang. Berhenti bila 6 konten belum diputuskan atau diposting, atau konten terakhir produk itu ditolak.
- Ide produk adalah saran jenis barang, bukan data penjualan. Manusia tetap mencari link dan datanya.
- Bila Mac mati pada jamnya, tugas dikejar sampai 3 jam kemudian; lewat dari itu dilewati.
- `/jadwal` melihat, `/jadwal riset` dan `/jadwal konten` menjalankan sekarang, `/jadwal mati` dan `/jadwal nyala` untuk semua jadwal.

## Tab HP Samsung dan Chat Hermes (26 Desember 2026)

- HP Samsung: status, baterai, suhu, dan riwayat yang dilakukan kantor di HP. Layar bisa dilihat (tidak bisa disentuh) setelah menekan Tampilkan layar, atas izin Rekan; gambarnya tidak disimpan, tidak diberikan ke model AI, dan berhenti setelah 10 menit. `/hp layar mati` menutupnya.
- Chat Hermes: dashboard meneruskan pesan ke API lokal Hermes (127.0.0.1:8642, berkunci). Satu percakapan bersama untuk semua yang membuka dashboard.
- Karena dashboard tanpa kata sandi, chat hanya punya alat web dan papan kantor. Perintah garis miring ditolak; menyetujui tetap di Telegram.

## Tab Riset & marketing (26 Desember 2026)

- Riset pasar: Hermes mencari di web lewat API lokal. Alamat yang tidak ada di hasil pencarian dibuang, angka yang tidak ada di sana ditandai, dan laporan tanpa sumber terbukti tidak ditampilkan.
- Rencana 7 hari: disusun dari produk, konten, komisi, ide, dan riset terbaru kantor.
- Dijalankan lewat tombol, paling banyak 10 kali sehari untuk masing-masing. Jadwal: tiap Senin pukul 07.00 riset lalu rencana, ringkasannya ke topik Laporan (bila Mac mati, dikejar sampai pukul 10.00). `/jadwal mingguan` menjalankannya sekarang. Kode: `riset.py`.

## Setelan lewat Telegram: /atur (26 Desember 2026)

- Pemilik dan Rekan mengubah jam tugas, tugas nyala/mati, hari dan topik riset mingguan, jumlah dan gaya konten. Kode: `atur.py`; nilainya di tabel `setelan`.
- Tiap perubahan mencatat pengubahnya di tabel `perubahan`. `/atur riwayat` menampilkannya, `/atur kembali` membatalkannya.
- Tidak ada alat AI yang bisa mengubah setelan. Persetujuan manusia, pemeriksa klaim, dan larangan memposting tidak termasuk setelan. Gaya konten tidak dilihat pemeriksa.
- Kunci API tetap lewat `isi-kunci.sh` di Terminal. Untuk Shopee: klik dua kali `isi-kunci-shopee.command`.

## Konten dari ide video: /ide (26 Desember 2026)

- `/ide P1 link penjelasan`: polanya (pembuka, urutan adegan) dipakai Agen Konten untuk menulis versi sendiri. Produk harus sudah disetujui.
- Topik Telegram **Ide Konten** (id 36): bot membalas tanpa disebut, merangkum pola, dan menyiapkan perintah `/ide`.
- Link hanya disimpan sebagai rujukan di kartu persetujuan; videonya tidak dibuka atau diunduh.
- Hook dan caption yang menyalin 6 kata berurutan dari penjelasan ditahan. Pemeriksa klaim tidak melihat ide, jadi klaim dari video itu tidak ikut lolos. Revisi tetap memakai ide yang sama.

## Laporan eror ke Claude (sampai 31 Desember 2026)

- `perbaikan.py` dijalankan launchd (`id.kantoraffiliate.perbaikan`) tiap 2 menit, terpisah dari bot. Yang dilaporkan: pekerjaan yang gagal 3 kali, eror di log, dan layanan yang mati lebih dari 4 menit.
- Kuota, kunci, dan jaringan dicatat sebagai gangguan luar dan tidak dikirim ke Claude. Paling banyak 3 eror per hari; eror yang sama tidak dilaporkan ulang selama 7 hari.
- Claude bekerja di salinan kode, tanpa terminal, internet, kunci, atau data kantor. Hasilnya harus lolos semua uji lama di dalam pagar macOS.
- Pemasangan menunggu manusia: `/perbaikan pasang F1`. Bila kantor tidak sehat sesudahnya, kode lama dikembalikan otomatis.
- Laporan diambil sesi Claude milik Pemilik lewat `perbaikan.py tunggu / mulai F1 / selesai F1 "ringkasan"`, jadi tidak perlu login di Mac ini. Bila tidak diambil 6 jam, bot mengingatkan sekali sehari. `masuk-claude.sh` hanya pilihan cadangan. Mulai 1 Januari 2027 tidak ada lagi laporan ke Claude.

## Lapor login (/sudahlogin)

- Rekan login di Chrome kantor, mengirim `/sudahlogin`, lalu menutup Chrome dengan Cmd+Q. Kantor menunggu sampai 24 jam, memeriksa TikTok, Shopee Affiliate, dan Instagram, lalu melapor di topik Laporan.
- Chrome tidak pernah ditutup paksa. Hasil terakhir ada di `kantor/masuk.json`.

## Shopee Open API

- Login Shopee Affiliate di Chrome kantor berhasil, tetapi pemeriksaan otomatis ditahan captcha. Karena itu datanya dibaca lewat Open API resmi, bukan lewat halaman web (keputusan Pemilik, 26 Desember 2026).
- App ID dan Secret diisi lewat `isi-kunci-shopee.command` dan disimpan di `~/.hermes-affiliate/.env`. Pembacaan mulai sendiri dalam sekitar 1 menit.
- `shopee.py` hanya membaca `conversionReport` 85 hari terakhir tiap 6 jam: pesanan, status, komisi, dan Sub ID. Pesanan batal bernilai nol. Data klik tidak ada di laporan ini.
- Sub ID berisi kode konten, misalnya K5, supaya komisi terhubung ke kontennya.
- Nama kolom berasal dari dokumentasi komunitas dan belum diuji dengan kunci asli.
- 26 Desember 2026: akun Rekan belum punya akses Open API (App ID kosong, tombol Terapkan tidak aktif). Pembacanya dibiarkan terpasang dan diam sampai kunci diisi. Sementara itu komisi masuk lewat unggah CSV di dashboard atau `/komisi`.

## GitHub

- Repo ini publik. Unggah perubahan dengan `./simpan-github.sh "catatan"`. Data pribadi diganti contoh memakai `~/.hermes-affiliate/samaran.txt`, dan skrip berhenti bila masih ada kunci atau data pribadi yang ikut.
- Kode yang berjalan tetap di `~/.hermes-affiliate`; folder `salinan/` hanya salinannya. Kunci API, login, dan database tidak diunggah.
- Masukan yang digabung di GitHub tidak otomatis terpasang di kantor. Periksa, pasang ke `~/.hermes-affiliate`, lalu simpan dengan `--sudah-dipasang`.

## Video suasana dan bot Claude

- `/video` di topik Sosial Media membuat klip suasana 5 detik untuk latar konten (`video.py`, layanan `id.kantoraffiliate.video`). Mesinnya LTX, cadangannya WanGP; keduanya dipasang terpisah dan lokasinya ditulis di `kantor/ltx.json` dan `kantor/wangp.json`. Program itu tidak ikut di repo ini dan punya lisensi sendiri.
- Kantor menunggu bila LTX atau WanGP sedang dipakai orang. Tiap klip diperiksa model gambar; bentuk yang berubah aneh dibuat ulang paling banyak dua kali.
- Klip dikirim ke Telegram dengan keterangan bahwa ini buatan AI. Manusia yang menggabungkan dan memposting.
- Bot Telegram kedua meneruskan pesan di topik Claude ke sesi Claude Code yang sedang terbuka (`claude_grup.py`, layanan `id.kantoraffiliate.claude`). Hanya pengguna terdaftar, tulisan saja, 60 pesan per 24 jam, dan berhenti setelah 31 Desember 2026. Pesan grup dianggap data, bukan persetujuan Pemilik.

## Konten harian: /harian (27 Desember 2026)

- Satu video animasi bernarasi dibuat tiap hari pukul 06.00 (`harian.py`, `animasi.py`): Senin cara kerja, Selasa produk, Rabu ilmu, Kamis cerita, Jumat produk, Sabtu cerita, Minggu mitos. Bila belum ada produk yang disetujui, atau bagian cerita sebelumnya belum disetujui, jadwalnya diganti ilmu.
- Fakta harus didukung sedikitnya dua situs. Naskah yang tidak lolos pemeriksa setelah tiga kali ditulis akan ditahan dan videonya tidak dibuat.
- Gambarnya digambar oleh kode sendiri, suaranya dibuat dengan AI, dan keterangan itu tertulis di video.
- Berhenti membuat yang baru bila enam konten belum diputuskan atau belum diposting.

## Agen memakai HP: hp_lihat dan hp_pakai (27 Desember 2026)

- HP ini khusus untuk kantor, dan pemiliknya mengizinkan pemakaian penuh. Ini menggantikan batas "hanya dilihat" di bagian HP Samsung di atas.
- Agen membaca tulisan di layar lalu mengetuk, mengetik, dan menggeser (`hp_agen.py`), hanya di Instagram, Threads, Facebook, TikTok, dan Shopee. Chat di dashboard tidak mendapat alat ini.
- Tombol langsung ditekan tanpa kode konfirmasi (keputusan pemilik, 27 Desember 2026). Agen diinstruksikan menekan tombol yang berakibat ke luar hanya bila pemilik memintanya di percakapan; ini instruksi untuk model, bukan kunci di program. Setiap ketukan tercatat.
- Kata sandi, kode OTP, pembayaran, iklan berbayar, dan penutupan akun diblokir di program berdasarkan tulisan tombolnya. `/hp agen mati` menutup semuanya.

## Posting otomatis lewat HP (27 Desember 2026)

- Keputusan pemilik: konten harian nonproduk yang di-`/setuju` langsung diposting HP ke Instagram, Facebook, dan TikTok (`posting.py`). Risiko akun dibatasi sudah diketahui. Mati secara bawaan; `/hp posting nyala` dan `/hp posting mati` mengaturnya.
- Nama akun disimpan di basis data kantor (`posting.atur(...)`), bukan di kode atau `config.yaml`.
- Tombol terakhir hanya ditekan bila akunnya benar, caption di layar sama persis, dan label AI menyala. Di Instagram, tujuan berbagi yang tidak diminta dimatikan untuk reel itu saja.
- Statusnya ditulis sebelum tombol ditekan. Yang sudah ditekan tidak pernah diulang sendiri, supaya tidak ada posting dobel.
- Sakelar dikenali dari namanya, dan hanya yang benar-benar terlihat yang diketuk: bagian yang tertutup tombol Share tetap terbaca oleh uiautomator, sehingga mengetuknya berarti menekan Share.
- Konten produk diposting ke Facebook saja, lihat bagian berikutnya.
- Kelemahan: bergantung pada tampilan aplikasi berbahasa Inggris dan ukuran layar 1080x2316. Bila tampilannya berubah, posting berhenti dan melapor.

## Alur affiliate Shopee lewat HP (27 Desember 2026)

- `/hp produk` atau `/hp produk rak bumbu` mencari di menu Shopee Affiliate Program di HP (`shopee_hp.py`), memilih satu produk, menyalin link komisinya, dan mengambil foto produk dari layar. Halaman produk dan tombol beli tidak pernah dibuka. Produk pilihan agen langsung berstatus disetujui; videonya tetap menunggu `/setuju`.
- Link hanya dipakai bila mengarah ke shopee.co.id dan memuat kode affiliate kantor. Kode itu disimpan di setelan basis data (`affiliate_shopee`), bukan di kode program.
- Video produk memakai foto dari Shopee sesudah adegan pembuka. Bila fotonya tidak terambil, videonya memakai ilustrasi dan keterangan di video menyebutkannya.
- Setelah `/setuju`, HP mengisi link di kolom "Add affiliate link" Facebook Reels. Tombol terakhir hanya ditekan bila akun, caption, dan produk di pratinjau link benar, label AI menyala, dan Boost mati.
- Pekerjaan otomatis menunggu bila HP disentuh orang dalam 90 detik terakhir.
- Sudah dicoba di HP nyata sampai sebelum tombol "Share now". Posting produk sungguhan belum pernah dijalankan saat catatan ini ditulis.
