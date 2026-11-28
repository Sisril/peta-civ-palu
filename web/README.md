# Purwarupa peta web Peta Civ Palu

`peta_civ_palu.html` adalah satu file mandiri (data tertanam, ~650 KB). Buka langsung di peramban; internet hanya untuk huruf Google Fonts. Versi terbit: https://claude.ai/artifact/1taNMp3VnphtBKjFDZaMDx

Dibuat ulang dengan `python scripts/build_prototipe_web.py` (butuh pandas, numpy, h3>=4, rasterio). Skrip itu memanggil aturan skor `scripts/build_skor_game.py` dan menyuntikkan data ke `src/peta_civ_palu.template.html`. Ubah tampilan di template, aturan skor di skrip skor.

## v2 (27 Nov 2026): gaya penyajian peta strategi
Diminta pengguna mengikuti cara penyajian https://karpathy.ai/usaciv/ (dipelajari lewat Chrome; aset dan gambarnya tidak disalin, desain dan data milik proyek ini):
- Bilah sumber daya di atas: total penduduk, Food, Production, Gold, tempat usaha, % warga di petak Risiko Tinggi; pencarian kelurahan (tombol /), Bagikan, Bantuan (?), Almanak (aturan skor + sumber).
- Latar: Teluk Palu (laut dari WorldCover kelas air, cincin 6 heksagon di luar kota) dan darat luar kota berkabut; jalan trunk/primary/secondary/tertiary dan sungai OSM; batas kecamatan; nama kecamatan direntang.
- Tekstur medan per petak (pohon, kebun berbaris, rumput, batu, bangunan sesuai kepadatan, bukit, gunung) dan bayangan relief dari DEMNAS (cahaya barat laut).
- Spanduk 45 kelurahan: penduduk + nama + ikon spesialisasi (Lumbung/Bengkel/Pusat dagang/Alam liar = hasil per petak dengan persentil tertinggi). Spanduk saling menghindar; jumlahnya bertambah saat diperbesar.
- Profil kelurahan (klik spanduk): kamera terbang ke kelurahan, garis tepi menyala, label penduduk per petak; panel dengan lencana heksagon, kartu angka, medali peringkat (penduduk total; Gold/Food/Production per petak), tab Warga (piktogram umur), Ekonomi, Lahan, Bahaya.
- Klik petak: panel data asli (rincian skor, angka mentah, label terukur/diturunkan/proksi, konteks BPS, catatan kualitas).
- Bilah lensa bawah + pemilih lensa berkelompok (19 lensa; tanpa lensa agama), peta mini kiri bawah, ikon fasilitas OSM (kesehatan, kampus, pasar, terminal, bandara).
- Tombol **Bus** di bilah bawah menyalakan lapisan rute Bus Trans Palu 2026 (data/processed/transpalu/, label diturunkan): garis penuh = pergi, putus = pulang, titik putih = tempat yang disebut poster (bukan halte). Panel memuat daftar koridor dan urutan jalan per arah; klik garis atau nomor koridor untuk menyorot.
- Alamat mengikuti tampilan: `#at-X-Y-Z` (Z = zoom x 100), `#kel-<nama>`, `#petak-<h3>`, `#bus-<koridor>` (mis. `#bus-2b`, `#bus-semua`), ditambah `-b` (lapisan bus menyala) dan `-l-<lensa>`. Format ini dipilih karena artifact claude.ai hanya meneruskan #nama polos (bukan `#at=x,y,z`).

## v3.1 (28 Nov 2026): perbaikan visual mengikuti rujukan
- Petak menyatu (garis = warna isi); kisi tipis baru muncul mulai zoom 2,2. Bulatan Food/Production/Gold per petak mulai zoom 3,4 dan disembunyikan di profil kelurahan.
- Latar (Teluk Palu + darat luar) dilukis sekali ke kanvas lalu dipasang sebagai gambar: laut menerus dengan perairan dangkal dan buih di pantai, darat luar bertekstur, tepi luar memudar (tanpa siluet heksagon).
- Klik petak: wilayah di luar kelurahannya diredupkan, batas kelurahan bergaris putus emas, petak terpilih bercahaya di atas jalan dan tekstur. Klik spanduk: wilayah luar diredupkan, kamera diarahkan ke petak berpenghuni (85% warga), bukan kotak batas penuh.
- Bug diperbaiki di scripts/build_prototipe_web.py: `sederhana()` membuang semua titik pada cincin tertutup, sehingga batas kelurahan, kecamatan, dan kota di peta kosong sejak v2. Peta v3.1 memakai batas yang sudah diperbaiki.
- Tombol Bagikan memakai alamat situs sendiri bila dibuka di github.io.
- Cadangan versi sebelumnya: web/_cadangan_281126/.
