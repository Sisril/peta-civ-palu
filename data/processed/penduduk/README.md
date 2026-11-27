# Penduduk per heksagon H3 res 8 (label: diturunkan)

Dibuat 26 Nov 2026 dengan `scripts/build_penduduk_h3.py`. Jalankan setelah `scripts/build_h3_grid.py`, karena skrip ini membaca kisi di `data/processed/h3/`.

## Berkas
- `h3_r8_penduduk.csv`: 603 sel, bisa digabung ke `data/processed/h3/h3_r8_palu.csv` lewat kolom `h3`
- `h3_r8_penduduk.geojson`: tabel yang sama dengan geometri heksagon
- `penduduk_kecamatan_2025.csv`: angka asli Dukcapil per kecamatan (label: terukur, administratif) plus jumlah bangunan OSM, jiwa per bangunan, dan luas poligon BNPB
- `_meta.json`: sumber, total, jiwa per bangunan per kecamatan, label kualitas
- `pratinjau_penduduk_h3.png`: peta cek cepat

## Sumber
Dinas Kependudukan dan Pencatatan Sipil Kota Palu lewat Satu Data Kota Palu, tahun 2025 (tahun terbaru di file):
`jumlah-penduduk-menurut-kecamatan.xlsx`, `jumlah-keluarga.xlsx`, `jumlah-penduduk-berdasarkan-kecamatan-dan-kelompok-umur.xlsx`.
Total Kota Palu 404.381 jiwa dan 135.997 keluarga.

Angka ini adalah penduduk terdaftar (data administrasi kependudukan), bukan proyeksi BPS. Orang yang tinggal di Palu tetapi ber-KTP daerah lain, misalnya banyak mahasiswa, tidak terhitung. Data SDI hanya ada per kecamatan; tidak ada angka per kelurahan di 161 file SDI.

## Metode: alokasi dasimetrik berbobot bangunan
Bobot = kolom `bangunan_bobot_n` dari `data/processed/bangunan_validasi/` (diperbarui 26 Nov 2026): OSM ditambah bangunan ML Overture yang tidak ada di OSM, total 171.827. Sel `perlu_cek_citra` (24 sel, sebagian besar Petobo) tetap memakai angka OSM karena bangunan ML di sana mungkin sisa sebelum bencana 2018. OSM saja hanya memuat sekitar 72% bangunan, dan kekurangannya paling besar di pinggiran. Versi bobot OSM saja masih bisa dibuat dengan `--bobot osm`.
1. Setiap titik tengah bangunan OSM dimasukkan ke kecamatan menurut batas InaRISK/BNPB dan ke sel H3 res 8. Di sel lintas kecamatan, bobot sel dibagi antarkecamatan menurut porsi titik OSM. Sel tanpa bangunan OSM tetapi punya bangunan ML (74 sel, 393 bangunan) masuk ke kecamatan dominan sel.
2. Penduduk kecamatan dibagi rata ke semua bobot bangunannya: `jiwa_per_bangunan = penduduk kecamatan / bobot bangunan kecamatan`. Hasilnya 1,8 (Mantikulore) sampai 2,9 (Tatanga).
3. Penduduk sel = bobot bangunan sel di tiap kecamatan dikali jiwa per bangunan kecamatan itu, lalu dijumlahkan.
4. Total tiap kecamatan dan total kota sama persis dengan angka Dukcapil (dicek di skrip).

Sel tanpa bangunan mendapat 0 jiwa. 387 dari 603 sel berpenduduk (313 dengan bobot OSM saja). Dibanding bobot OSM saja, sekitar 21.400 jiwa (5,3%) berpindah sel, terutama dari Palupi, Petobo, Lasoani, dan Balaroa ke Duyu, Poboya, Talise, dan Buluri. Tambahan di Poboya perlu dicek: bangunan ML di sana bisa jadi bangunan tambang emas, bukan rumah.

## Kolom
- `penduduk_2025`: jiwa (desimal, agar total persis); `penduduk_2025_bulat`: dibulatkan untuk tampilan
- `jiwa_per_km2`: `penduduk_2025 / luas_kota_km2`. Untuk sel tepi (lihat `catatan`) penyebutnya kecil, jadi angkanya bisa melonjak
- `keluarga_2025`: jumlah keluarga (KK), dialokasikan dengan bobot yang sama
- `penduduk_0_14`, `penduduk_15_64`, `penduduk_65plus`: kelompok umur, dialokasikan dengan bobot yang sama
- `kecamatan_sumber`: kecamatan yang menyumbang penduduk ke sel itu (urut dari bangunan terbanyak)
- `kecamatan`, `kelurahan`, `luas_kota_km2`, `bangunan_n`, `lat`, `lon`: disalin dari kisi H3
- `bangunan_bobot_n`: bobot bangunan yang dipakai (dari lapisan validasi)

## Keterbatasan
- Semua bangunan diberi bobot sama. 97% bangunan OSM Palu hanya bertag `building=yes`, jadi rumah, toko, kantor, dan gudang tidak bisa dibedakan. Sel pusat niaga dan kampus kemungkinan kelebihan penduduk, sel permukiman padat kekurangan.
- Kelompok umur dan rasio penduduk/keluarga dianggap seragam di dalam satu kecamatan. Jangan membaca perbedaan komposisi umur antarsel di kecamatan yang sama.
- Bangunan ML Overture bisa salah deteksi atau mencakup bangunan non-hunian (gudang, tambang). Kalau bobot kurang lengkap di satu kecamatan, jiwa per bangunan di sana naik, tetapi total kecamatan tetap benar.
- Zona likuefaksi 2018 (Balaroa, Petobo): belum dicek dengan citra apakah bangunan OSM di sana masih berdiri.
- Luas resmi kecamatan (Dukcapil, total 395 km2) berbeda dari poligon BNPB (357 km2). Kepadatan di sini memakai luas poligon BNPB.
- Untuk tampilan publik: 82 sel yang lebih dari separuh luasnya kelas tinggi likuefaksi InaRISK menampung sekitar 238 ribu jiwa (59% penduduk kota) menurut alokasi ini. Itu terjadi karena kelas likuefaksi InaRISK menutup sebagian besar dataran lembah Palu, bukan hanya lokasi 2018.

## Langkah lanjut yang bisa memperbaiki lapisan ini
- Angka per kelurahan dari BPS Kecamatan Dalam Angka 2026 sebagai kendala kedua (alokasi dari kelurahan, bukan kecamatan)
- Bobot luas atap (Google Open Buildings) atau pengecualian bangunan non-hunian (POI Overture) sebagai pengganti jumlah bangunan
- Cek citra untuk 24 sel `perlu_cek_citra` dan bangunan ML di Poboya
