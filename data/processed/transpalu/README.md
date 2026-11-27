# Rute Bus Trans Palu 2026 (label: diturunkan)

Dibuat 27 Nov 2026 dengan `scripts/build_transpalu.py`.

## Sumber
- Poster "Rute Terbaru Bus Trans Palu" Diskominfosantik Kota Palu, PDF 10 halaman berupa gambar, disalin dari laptop pengguna ke `data/raw/transpalu/RUTE-TERBARU-BUS-TRANSPALU-2026-1.pdf`. Tidak ada URL publik yang dicek.
- Jaringan jalan: OpenStreetMap (ODbL), `data/raw/osm/osm_jalan.json`.
- Titik tempat: OSM dan Overture Maps (sumber per titik ada di `titik_poster_transpalu_2026.geojson`, kolom `sumber_lokasi`).

Poster hanya memuat **urutan nama jalan dan tempat** untuk 9 koridor (1, 2A, 2B, 2C, 3A, 3B, 4A, 4B, 4C), masing-masing arah pergi dan pulang. Poster tidak memuat koordinat, jadwal, tarif, atau lokasi halte.

## Cara kerja
1. Urutan poster ditulis tangan ke dict `RUTE` (18 arah). Nama jalan poster dipetakan ke nama OSM di `JALAN`, dan tempat ke koordinat di `TEMPAT`.
2. Graf jalan dibangun dari node OSM (networkx), lalu diambil komponen terhubung terbesar.
3. Bobot ruas = panjang × 0,3 bila nama ruas ada di daftar jalan rute itu; × 1,0 untuk jalan utama lain; × 1,8 untuk jalan kecil. Akibatnya rute terpendek cenderung melewati jalan yang disebut poster.
4. Jangkar tiap rute: titik tempat, persimpangan antar jalan berurutan (pasangan node terdekat), dan ujung jalan di awal atau akhir rute. Antarjangkar disambung dengan jalur terpendek.

## Berkas
- `rute_transpalu_2026.geojson`: 18 LineString (`koridor`, `rute`, `arah`, `warna`, `panjang_km`, `urutan_poster`, `label`).
- `titik_poster_transpalu_2026.geojson`: 14 tempat yang disebut poster (`nama`, `sumber_lokasi`, `koridor`).
- `kecocokan_nama.csv`: status tiap nama poster (dilewati, titik, atau tidak ditemukan).
- `_meta.json`.

## Panjang hasil (km, pergi / pulang)
1: 24,2 / 23,4 · 2A: 7,6 / 5,7 · 2B: 19,7 / 19,7 · 2C: 16,5 / 16,7 · 3A: 13,9 / 7,6 · 3B: 6,8 / 14,0 · 4A: 21,0 / 20,9 · 4B: 12,7 / 13,1 · 4C: 7,5 / 7,5.

Panjang ini hasil perunutan, bukan angka resmi. Asimetri 3A/3B (pergi lewat M. Yamin, pulang lewat W. Monginsidi, dan sebaliknya) mengikuti poster.

## Keterbatasan
- **Bukan halte.** Titik putih di peta adalah tempat yang disebut poster. Lokasi halte resmi belum tersedia sebagai data terbuka.
- **Jl. L. Gadi** (koridor 1, antara R.E. Martadinata dan Terminal Mamboro) tidak ditemukan di OSM. Rute melewati jalan terpendek di sana.
- **Perkiraan lokasi:** Huntap Petobo (ujung timur Jl. Kebun Sari OSM) dan Universitas Tadulako. Keduanya belum dicek ke citra.
- Titik Overture "Pelabuhan Pantoloan" salah tempat (-0,934); dipakai titik pelabuhan sebenarnya (-0,7088).
- Bentuk garis adalah turunan, bukan rekaman GPS bus. Beberapa simpul bisa memutar pendek di persimpangan (mis. koridor 2B dekat Birobuli).
- Untuk memperbaiki: ubah `TEMPAT` atau `JALAN` di skrip, jalankan ulang skrip, lalu `scripts/build_prototipe_web.py`.
