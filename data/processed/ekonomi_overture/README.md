# Proksi ekonomi ("Gold") per heksagon dari POI Overture Maps

Dibuat 26 Nov 2026 dengan `scripts/build_overture_gold.py`. Tambahkan `--unduh` untuk menarik ulang POI dari S3 Overture.
**Label kualitas: proksi.** Jumlah tempat usaha yang tercatat di peta digital, bukan omzet, PDRB, atau jumlah usaha resmi.

## Berkas
- `ekonomi_overture_h3_r8.csv`: 603 baris, satu per heksagon. Gabungkan ke `data/processed/h3/h3_r8_palu.*` lewat kolom `h3`.
- `poi_overture_palu.csv`: 8.880 titik POI di dalam batas kota (id, nama, kategori, kelompok, confidence, lon/lat, h3). Untuk panel "data asli".
- `_meta.json`: rilis, lisensi, jumlah per tahap, cek kewajaran.
- `pratinjau_gold.png`: peta cek cepat.
- Data mentah: `data/raw/overture/places_palu_bbox.parquet` (9.655 POI dalam kotak batas kota, semua kolom Overture).

## Sumber
Overture Maps Foundation, tema `places`, rilis `2026-11-18.0`, lisensi CDLA-Permissive-2.0. Hampir semua record berasal dari Meta (8.829 dari 8.880); sisanya dari Foursquare, Microsoft, Uberall, AllThePlaces.
Atribusi wajib di peta: "© Overture Maps Foundation".

## Metode
1. Ambil place yang bbox-nya di dalam kotak batas kota InaRISK/BNPB (+0,01°), lalu saring dengan poligon kota: 8.880 POI.
2. Kelompokkan dari `taxonomy.hierarchy[0]`:
   - `usaha`: shopping, food_and_drink, services_and_business, lodging, lifestyle_services, arts_and_entertainment, travel_and_transportation
   - `layanan_publik`: community_and_government, education, health_care
   - `lainnya`: tempat ibadah, situs sejarah, olahraga, entitas geografis, tanpa kategori. Kategori tempat ibadah sengaja dikosongkan di `poi_overture_palu.csv` (aturan proyek: tidak ada lensa agama).
3. Kolom utama hanya memakai POI dengan `confidence >= 0,5` (5.876 POI; 3.758 usaha). Median confidence di Palu 0,60, dan sepertiga POI di bawah 0,5.
4. Titik dipetakan ke poligon heksagon kisi H3 (spatial join).

## Kolom
| kolom | arti |
|---|---|
| `poi_n` | semua POI yakin (conf ≥ 0,5) |
| `usaha_n` | POI kelompok usaha. **Dasar Gold.** |
| `kuliner_n`, `belanja_n`, `jasa_n`, `penginapan_n` | rincian usaha |
| `layanan_publik_n` | kantor pemerintah, sekolah, fasilitas kesehatan. Cocok untuk skor lain (mis. "Amenity"), bukan Gold |
| `poi_n_semua`, `usaha_n_semua` | sama, tanpa ambang confidence (untuk uji kepekaan) |
| `usaha_per_km2` | `usaha_n / luas_kota_km2`. Tidak stabil di sel tepi (lihat `catatan`) |
| `gold_indeks` | `log(1+usaha_n) / log(1+209)`, 0-1. Log dipakai karena sebaran sangat miring |

Tidak ada bobot kategori. Bobot (misalnya hotel > warung) diputuskan nanti saat merumuskan aturan skor game.

## Hasil dan cek kewajaran
- Sebaran sangat timpang: 436 dari 603 sel tanpa usaha sama sekali, 97 sel punya ≥ 5 usaha, maksimum 209 (Lolu Utara).
- Sel teratas: Lolu Utara, Baru, Besusu Tengah, Lolu Selatan, Besusu Timur, Ujuna, Kamonji. Ini koridor niaga pusat kota (Palu Timur dan Palu Barat), sesuai pengetahuan umum tentang Palu [belum dicek dengan data resmi].
- Per kecamatan: Palu Timur 1.087, Mantikulore 817, Palu Selatan 719, Palu Barat 564, Tatanga 258, Ulujadi 188, Palu Utara 80, Tawaeli 45.
- Korelasi Spearman `usaha_n` dengan `bangunan_n` OSM: 0,76. Dibanding 855 POI OSM, Overture memberi sekitar 10 kali lipat titik.

## Keterbatasan
- Bias Meta/Facebook: yang tercatat adalah usaha yang punya halaman Facebook/Instagram. Usaha informal (lapak pasar, kios kecil) dan usaha besar tanpa media sosial kurang terwakili. Pasar tradisional bisa tampak "miskin" padahal ramai.
- Jumlah titik bukan besar ekonomi: satu mal dan satu warung sama-sama dihitung 1.
- Ada duplikat dan tempat yang sudah tutup. `operating_status` hampir selalu kosong di Palu, jadi tidak bisa disaring.
- Pembanding resmi yang lebih kuat untuk validasi nanti: jumlah usaha per kecamatan dari BPS (Kecamatan Dalam Angka) atau data perizinan OSS/NIB dari DPMPTSP, jika bisa diperoleh. Radiansi VIIRS (perlu akun NASA Earthdata) bisa jadi proksi kedua.
