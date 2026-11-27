# Validasi kelengkapan bangunan OSM (H3 res 8)

Dibuat 26 Nov 2026 dengan `scripts/validasi_bangunan.py` (`--unduh` untuk menarik ulang data pembanding). Peta cek: `scripts/pratinjau_validasi_bangunan.py`.

## Ringkasnya
- **OSM memuat sekitar 72% bangunan Kota Palu.** OSM (snapshot 26 Nov 2026) punya 128.179 bangunan. Rujukan gabungan OSM + deteksi ML yang mengisi celahnya berjumlah 177.332. Dibanding Google Open Buildings saja (confidence >= 0,74) rasionya 83%.
- **Kekurangannya tidak merata.** Pusat kota (Palu Timur 88%, Palu Barat 80%) cukup baik. Pinggiran utara dan timur (Palu Utara, Tawaeli 65%; Mantikulore, Ulujadi 68%) paling banyak bolong. 142 sel tergolong "kurang" dan memuat sepertiga bangunan rujukan (59.491).
- **Keputusan label:** `bangunan_n` (OSM) **tetap "terukur", dengan catatan "tidak lengkap"**. Tiap objeknya bangunan nyata yang dipetakan, jadi bukan angka turunan, tetapi jumlahnya tidak boleh dibaca sebagai jumlah bangunan sebenarnya. Untuk peta dan pembobotan, pakai kolom baru di bawah.
- **Untuk pembobotan penduduk, pakai `bangunan_bobot_n`** (diturunkan), bukan `bangunan_n`. Kalau lapisan penduduk saat ini (bobot OSM) diganti, sekitar 22.700 dari 404.381 jiwa (5,6%) berpindah sel, kebanyakan dari pusat Talise/Tatura ke pinggiran Talise, Petobo, dan Kabonena (hitungan kasar yang mengabaikan 35 sel lintas kecamatan).

## Berkas
- `bangunan_validasi_h3_r8.geojson` / `.csv`: 603 sel, gabung ke kisi lewat kolom `h3`
- `ringkasan_kecamatan.csv`: jumlah dan rasio per kecamatan
- `_meta.json`: total, rasio kota, parameter, daftar sel perlu cek, label kualitas
- `pratinjau_kelengkapan.png`: OSM vs rujukan vs kelas kelengkapan

## Data pembanding (data/raw/)
| Sumber | Berkas | Isi | Lisensi |
|---|---|---|---|
| Google Open Buildings v3 | `google_open_buildings/gob_v3_palu.csv.gz` | 278.371 titik bangunan di kotak batas Palu (tile S2 `2d8b`), citra sampai 2023, confidence >= 0,65 | CC BY 4.0 atau ODbL |
| Overture Maps buildings rilis 2026-11-18.0 | `overture/overture_buildings_palu.csv.gz` | 248.509 bangunan; tiap baris punya `sumber` (OpenStreetMap / Google Open Buildings / Microsoft ML Buildings) dan `record_id` | ODbL |

Overture **bukan pembanding independen**: ia gabungan OSM ditambah bangunan ML yang tidak tumpang tindih dengan OSM. Karena itu Overture dipakai untuk memisahkan "bangunan ML yang belum ada di OSM", sedangkan Google Open Buildings dipakai sebagai cek independen.

## Kolom
Semua bangunan dihitung dari titik (OSM: titik tengah way; Overture: titik di dalam poligon; Google: titik tengah) yang jatuh di dalam batas kota BNPB.

| Kolom | Arti | Label |
|---|---|---|
| `bangunan_n` | Bangunan OSM (sama dengan kisi H3) | terukur, tidak lengkap |
| `gob_n` | Google Open Buildings, confidence >= 0,74 (ambang presisi 85% Google untuk wilayah ini) | terukur (deteksi ML) |
| `gob_n_semua` | Google, confidence >= 0,65 (semua yang dirilis; presisi lebih rendah) | terukur (deteksi ML) |
| `ovt_n`, `ovt_osm_n`, `ovt_ml_n` | Overture total, yang bersumber OSM, dan yang bersumber ML | terukur |
| `ovt_osm_hilang_n` | Way OSM yang ada di salinan OSM Overture tetapi tidak ada di snapshot Overpass 26 Nov | terukur |
| `bangunan_ref_n` | **Rujukan** = `bangunan_n` + `ovt_ml_n` (OSM terbaru + ML pengisi celah) | terukur (gabungan OSM + ML) |
| `bangunan_ref_per_km2` | `bangunan_ref_n / luas_kota_km2` | diturunkan |
| `rasio_osm_gob`, `rasio_osm_ref` | `bangunan_n` dibagi `gob_n` / `bangunan_ref_n` | diturunkan |
| `kelengkapan_osm` | Dari rasio terkecil: kurang (< 0,7), sedang (0,7-0,9), lengkap (>= 0,9); "sedikit bangunan" kalau rujukan < 50 | diturunkan |
| `perlu_cek_citra` | Sel "kurang" di kelurahan likuefaksi 2018 (Petobo, Balaroa) atau dengan >= 50 way OSM hilang | diturunkan |
| `bangunan_bobot_n` | **Bobot anjuran untuk penduduk**: `bangunan_ref_n`, kecuali sel `perlu_cek_citra` memakai `bangunan_n` | diturunkan |

`bangunan_ref_n` diberi label terukur karena tiap objeknya jejak bangunan yang terdeteksi di citra, bukan perkiraan dari variabel lain. Tetapi 28% di antaranya hasil deteksi ML dengan presisi sekitar 85%, jadi sebagian kecil bisa salah deteksi.

## Angka kota
| | Jumlah | OSM sebagai % |
|---|---|---|
| OSM (Overpass 26 Nov) | 128.179 | |
| Google, conf >= 0,74 | 153.699 | 83% |
| Google, conf >= 0,65 | 200.854 | 64% |
| Overture total | 181.045 | 71% |
| Rujukan (OSM + ML Overture) | 177.332 | 72% |

Palu Timur adalah satu-satunya kecamatan dengan OSM > Google (109%). Kemungkinan karena bangunan baru setelah 2023 sudah dipetakan di OSM tetapi belum ada di citra Google [belum diverifikasi].

## Temuan yang perlu dicek: way OSM yang hilang
3.713 way bangunan OSM ada di salinan OSM rilis Overture 18 Nov 2026 tetapi **tidak ada** di snapshot Overpass kita 26 Nov. Mereka mengumpul di Petobo (1.608), Kawatuna (753), Kabonena (534), dan Silae (433), dan 58% terakhir disunting tahun 2018. Dugaan terkuat: pemeta OSM sedang menghapus atau mengganti tag bangunan yang hancur dalam bencana 28 Sep 2018 [belum diverifikasi; Overpass dan API OSM tidak bisa diakses dari lingkungan kerja ini].

Akibatnya, di zona likuefaksi bangunan ML (Microsoft memakai citra yang tanggalnya beragam, sebagian mungkin sebelum 2018) bisa berupa bangunan yang sudah tidak ada. Karena itu 24 sel `perlu_cek_citra` memakai angka OSM yang lebih hati-hati di `bangunan_bobot_n`. Cara mengeceknya: buka sel itu di citra terbaru (misalnya lapisan Esri/Bing di iD editor) dan lihat apakah permukiman masih berdiri, atau cek riwayat beberapa way di `openstreetmap.org/way/<id>/history`.

## Keterbatasan
- Jumlah, bukan luas atap atau fungsi. Gudang, kios, dan rumah dihitung sama.
- Google v3 memakai citra sampai 2023; OSM 2026. Selisih waktu membuat rasio di daerah yang cepat tumbuh atau dibersihkan kurang pasti.
- Ambang kelas (0,7 dan 0,9) dan batas 50 bangunan adalah pilihan kerja, bisa diubah di bagian atas skrip.
