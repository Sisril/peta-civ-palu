# Cahaya malam VIIRS (NASA Black Marble 2025) per heksagon H3 res 8

Dibuat 26 Nov 2026 dengan `scripts/build_viirs_h3.py`. Gabungkan ke `data/processed/h3/h3_r8_palu.*` lewat kolom `h3` (603 sel yang sama). Ini **proksi Gold kedua**, pendamping `gold_indeks` Overture di `data/processed/ekonomi_overture/`.

## Sumber
NASA Black Marble VNP46A4 Collection 2 (versi 002), komposit tahunan 2025, ubin h29v09 dan h30v09. Diunduh 26 Nov 2026 lewat akun NASA Earthdata pengguna dari https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/5200/VNP46A4/2025/001/.
- Lapisan yang dipakai: `AllAngle_Composite_Snow_Free` (radiansi semua sudut pandang, periode bebas salju; di Palu sepanjang tahun bebas salju), satuan nW/cm2/sr, grid 15 detik busur (~463 m).
- Ubin penuh (~80 MB per ubin) disimpan di laptop pengguna (`~/Desktop/peta-civ-palu/data/raw/viirs/`), tidak di folder proyek. Folder proyek menyimpan potongan Palu `data/raw/viirs/vnp46a4_2025_palu.tif` (3 pita: radiansi, jumlah observasi, flag mutu).
- Data NASA bebas dipakai; cantumkan "NASA Black Marble VNP46A4, LAADS DAAC". Sitasi produk: Román, M. O., dkk. (2018). NASA's Black Marble nighttime lights product suite. *Remote Sensing of Environment, 210*, 113-143. https://doi.org/10.1016/j.rse.2018.03.017 [unverified: DOI dari ingatan, belum dibuka]

Komposit EOG VNL v2 (Colorado School of Mines) tidak dipakai karena butuh akun EOG terpisah dan domainnya diblokir proxy sesi cloud.

## Metode
Satu piksel VIIRS (~0,21 km2) cukup besar dibanding sel H3 (~0,75 km2), sehingga cara "titik tengah piksel ke sel" yang dipakai lapisan lain terlalu kasar di sini. Tiap piksel dipecah menjadi 10 x 10 sub-piksel (~46 m) dengan nilai yang sama, lalu tiap sub-piksel di dalam batas kota dipetakan ke sel H3 lewat titik tengahnya. Hasilnya rerata berbobot luas.

## Kolom (`viirs_h3_r8_palu.csv`)
- `viirs_rad_rerata`, `viirs_rad_maks` (label: **terukur**): radiansi rerata berbobot luas dan maksimum di dalam sel, nW/cm2/sr.
- `viirs_rad_jumlah` (terukur): `viirs_rad_rerata x luas_kota_km2`, mirip "sum of lights". Cocok untuk menjumlah per kecamatan.
- `viirs_indeks` (label: **proksi**): `log1p(rad_rerata) / maks`, skala 0-1, cara yang sama dengan `gold_indeks` Overture supaya keduanya bisa dibandingkan atau digabung.
- `viirs_pct_mutu_baik`: persen sub-piksel dengan flag mutu 0. Nilainya 100% di semua sel; arti persis tiap flag belum dicek di panduan produk [unverified].
- `viirs_obs_median`: median jumlah malam pengamatan yang dipakai komposit (15 sampai 50).
- `viirs_n_subpiksel`, `catatan_viirs`: sel penuh sekitar 350 sub-piksel; sel dengan <100 ditandai sel tepi. Tujuh sel tepi kosong.

Ringkasan kota: radiansi median 1,8, rerata 6,3, maksimum 83,8 nW/cm2/sr.

## Cek kewajaran
Korelasi Spearman `viirs_rad_rerata` dengan: bangunan rujukan (`bangunan_ref_n`) 0,85; WorldCover terbangun 0,86; usaha Overture (`usaha_n`) 0,72. Pusat terang ada di Lolu Utara dan Tanamodindi, sama dengan puncak `gold_indeks` Overture.

Perbedaan dua proksi justru berguna. Ada 59 sel yang cukup terang (>5 nW) tapi tidak punya satu pun usaha Overture, terutama di Tondo (11), Poboya (9), Petobo (8), Buluri dan Watusampu (masing-masing 5). Sel paling terang di seluruh kota (49,7 nW, di -0,864; 119,930) masuk Kelurahan Poboya, jauh dari pusat dagang. Dugaan yang perlu dicek di citra:
- Poboya: area tambang emas dan pengolahannya [unverified].
- Tondo, Petobo, Pombewe: hunian tetap pascabencana 2018 yang dibangun setelah 2021, sehingga belum ada di WorldCover maupun Overture [unverified].
- Buluri dan Watusampu: tambang batuan (galian C) di pesisir barat [unverified].

Jadi VIIRS menangkap aktivitas yang tidak terlihat di peta usaha digital, tetapi tidak membedakan cahaya toko, cahaya tambang, dan lampu jalan.

## Keterbatasan
- **Pendaran (blooming).** Cahaya terang menyebar ke piksel tetangga, sehingga sel gelap di samping pusat kota bisa terbaca terang. Pecahan 10 x 10 tidak menghilangkan efek ini, hanya membagi luasnya dengan adil.
- Cahaya bukan omzet. Lampu jalan, pelabuhan, bandara, dan tambang ikut terhitung; pasar tradisional yang tutup sore hampir tidak terlihat.
- Satu tahun (2025). Untuk melihat pemulihan pascabencana, unduh juga 2017-2019 (folder tahun lain di alamat yang sama) dan jalankan ulang dengan nama file baru.
