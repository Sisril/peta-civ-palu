# Tutupan lahan ESA WorldCover per heksagon H3 res 8

Dibuat 26 Nov 2026 dengan `scripts/build_worldcover_h3.py`. Gabungkan ke `data/processed/h3/h3_r8_palu.*` lewat kolom `h3` (603 sel yang sama).

## Sumber
ESA WorldCover 10 m 2021 v200, versi terbaru yang dirilis ESA (ubin S03E117 dan S03E120 dari bucket publik `esa-worldcover.s3.eu-central-1.amazonaws.com`). Lisensi CC BY 4.0, wajib mencantumkan atribusi: "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium".
Sitasi: Zanaga, D., dkk. (2022). *ESA WorldCover 10 m 2021 v200*. Zenodo. https://doi.org/10.5281/zenodo.7254221 [unverified: zenodo.org dan doi.org tidak bisa dibuka dari lingkungan kerja ini]

Potongan raster untuk Palu disimpan di `data/raw/worldcover/worldcover_2021_v200_palu.tif` (kotak batas kota + 0,01 derajat). Ubin penuhnya tidak disimpan.

## Metode
Tiap piksel 10 m yang titik tengahnya di dalam batas kota BNPB dipetakan ke sel H3 lewat titik tengahnya, sama seperti raster bahaya. Totalnya 4.169.192 piksel, sekitar 357 km2, cocok dengan luas poligon kota. Di khatulistiwa luas piksel hampir seragam, jadi persen piksel sama dengan persen luas.

## Kolom (`worldcover_h3_r8_palu.csv`)
- `wc_pct_<kelas>` (label: **terukur**): persen luas sel di dalam kota per kelas. Kelas yang ada di Palu: `pohon` (10), `semak` (20), `rumput` (30), `pertanian` (40), `terbangun` (50), `terbuka` (60, lahan terbuka/vegetasi jarang), `air` (80), `lahan_basah` (90). Mangrove (95), salju, dan lumut bernilai 0 di seluruh kota sehingga kolomnya dibuang.
- `wc_kelas_dominan`, `wc_pct_dominan` (label: diturunkan): kelas dengan persen terbesar dan persennya.
- `medan` (label: diturunkan): jenis medan game, aturan di bawah.
- `wc_n_piksel`, `catatan_wc`: jumlah piksel; sel dengan <1.000 piksel (<0,09 km2) ditandai sebagai sel tepi.

Komposisi seluruh kota: pohon 63,5%, rumput 20,6%, terbangun 14,2%, terbuka 1,2%, pertanian 0,4%, air 0,2%.

## Usulan pemetaan ke medan game
Kelas dominan saja kurang tepat, karena sel campuran (setengah permukiman, setengah rumput) akan terbaca sebagai alam. Jadi aturannya berupa ambang yang dicek berurutan, dan aturan pertama yang cocok dipakai:

| Urutan | Syarat | Medan | Jumlah sel |
|---|---|---|---|
| 1 | terbangun >= 40% | Kota | 88 |
| 2 | air >= 50% | Perairan | 1 |
| 3 | mangrove + lahan basah >= 30% | Rawa pesisir | 0 |
| 4 | pohon >= 50% | Hutan | 381 |
| 5 | pertanian >= 30% | Ladang | 0 |
| 6 | terbangun >= 15% | Pinggiran kota | 57 |
| 7 | terbuka >= 30% | Tanah gersang | 3 |
| 8 | semak + rumput >= 50% | Sabana | 60 |
| 9 | pohon >= 30% | Hutan | 13 |
| 10 | lainnya | Campuran | 0 |

Alasan ambangnya: aturan Kota diletakkan pertama karena permukiman adalah fakta paling penting bagi pemain. Ambang 40% membuat inti kota (Palu Barat, Palu Timur, Palu Selatan) menjadi Kota, dan median bangunan OSM di sel Kota adalah 1.076 per sel. Ambang 15% untuk Pinggiran kota menangkap koridor pesisir Palu Utara dan Tawaeli. Ladang dan Rawa pesisir tetap disimpan agar aturannya bisa dipakai ulang di kabupaten tetangga (Sigi, Donggala), walau di Palu tidak ada sel yang memenuhi syaratnya.

Cek kewajaran: korelasi Spearman antara `wc_pct_terbangun` dan `bangunan_n` OSM adalah 0,89. Lihat `pratinjau_medan.png`.

## Keterbatasan
- **Data 2021.** Rekonstruksi pascabencana 2018 (hunian tetap, tanggul pantai) setelah 2021 belum terekam.
- **"Pohon" WorldCover longgar.** Kelas ini mencakup tajuk mulai sekitar 10% [unverified, dari definisi produk yang belum dicek ulang]. Lereng timur dan barat lembah Palu yang kering bisa terbaca sebagai Hutan padahal di lapangan lebih mirip sabana berpohon. Ambang `pohon >= 50%` bisa dinaikkan jika hasilnya terasa terlalu hijau.
- **Belum ada relief.** Medan Bukit/Gunung butuh DEM (DEMNAS), yang belum tersedia. Setelah DEMNAS masuk, relief sebaiknya menjadi atribut tambahan di atas medan ini, bukan pengganti.
- Akurasi WorldCover per kelas untuk Sulawesi belum dicek terhadap data lapangan atau citra resolusi tinggi.
- Laut di Teluk Palu ada di luar batas kota BNPB, jadi hampir tidak ada sel Perairan.
