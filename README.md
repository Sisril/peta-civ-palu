# Peta Civ Kota Palu

Peta Kota Palu bergaya gim strategi (heksagon, sumber daya Food/Production/Gold, lensa Risiko) yang diisi data nyata. Tampilan depan memakai bahasa gim; panel "data asli" pada setiap petak menampilkan angka mentah, sumber, dan label kualitas (**terukur / diturunkan / proksi**).

**Lihat peta:** https://sisril.github.io/peta-civ-palu/

Wilayah: batas administrasi Kota Palu (8 kecamatan, 46 kelurahan), dibagi ke 603 sel H3 resolusi 8 (~0,74 km² per sel). Gaya penyajian terinspirasi https://karpathy.ai/usaciv/ (aset dan kode tidak disalin).

## Isi repositori

| Folder / file | Isi |
|---|---|
| `index.html` | Peta web mandiri (data tertanam, ~700 KB). Salinan `web/peta_civ_palu.html` untuk GitHub Pages |
| `web/` | Peta hasil build, template `web/src/peta_civ_palu.template.html`, dan catatan versi (`web/README.md`) |
| `scripts/` | Skrip Python pembuat setiap lapisan dan peta web |
| `data/processed/<lapisan>/` | Hasil olahan per lapisan, masing-masing dengan `README.md` (metode, keterbatasan) dan `_meta.json` |
| `data/katalog.csv` | Katalog semua sumber data beserta URL |
| `CLAUDE.md` | Catatan kerja proyek: status data, keputusan, pekerjaan yang belum selesai |

Data mentah (`data/raw/`, ~205 MB) **tidak** disertakan. Sebagian besar terlalu besar, dan sebagian (DEMNAS, PDF BPS, poster Trans Palu) tidak untuk didistribusikan ulang. Unduh dari sumber aslinya (tabel di bawah).

## Sumber data

| Lapisan | Sumber | Lisensi / catatan | Label |
|---|---|---|---|
| Batas kota, kecamatan, kelurahan; 8 raster bahaya | BNPB InaRISK, https://inarisk.bnpb.go.id | Data pemerintah; cantumkan sumber | terukur |
| Jalan, bangunan, fasilitas, lahan, transportasi | OpenStreetMap (Overpass), https://www.openstreetmap.org/copyright | ODbL | terukur |
| Validasi bangunan | Google Open Buildings v3; Overture Maps buildings | CC BY 4.0 / ODbL; CDLA-Permissive-2.0 | diturunkan |
| Tempat usaha (proksi Gold) | Overture Maps places rilis 2026-11-18.0, https://overturemaps.org | CDLA-Permissive-2.0 (sumber utama Meta) | proksi |
| Tutupan lahan / medan | ESA WorldCover 10 m 2021 v200, https://esa-worldcover.org | CC BY 4.0 | terukur / diturunkan |
| Elevasi, lereng, relief | DEMNAS BIG v1.0 (Ina-Geoportal, perlu akun) | Unduh sendiri; tidak didistribusikan ulang | terukur / diturunkan |
| Cahaya malam (proksi Gold kedua) | NASA Black Marble VNP46A4 2025, https://ladsweb.modaps.eosdis.nasa.gov (perlu akun Earthdata) | Data NASA terbuka | proksi |
| Penduduk per kecamatan 2025 | Satu Data Kota Palu (Dukcapil), https://sdi.palukota.go.id | Data terbuka pemerintah kota | diturunkan (disebar ke heksagon) |
| Indikator per kecamatan | BPS, *Kota Palu Dalam Angka 2026*, https://palukota.bps.go.id | Cantumkan sumber | terukur |
| Rute Bus Trans Palu 2026 | Poster Diskominfosantik Kota Palu, dirunut ke jalan OSM | Hanya urutan nama jalan; bukan halte resmi | diturunkan |

Rincian setiap file (URL unduhan, tanggal) ada di `data/katalog.csv`. Metode dan keterbatasan tiap lapisan ada di `README.md` foldernya.

## Keterbatasan utama

- Gold adalah **proksi** (50% POI Overture + 50% cahaya malam VIIRS). Overture condong ke usaha yang punya halaman media sosial; usaha informal dan pasar tradisional kurang terwakili.
- Penduduk hanya tersedia per kecamatan, lalu disebar ke heksagon dengan bobot jumlah bangunan. Angka per petak adalah perkiraan.
- OSM baru memuat ~72% bangunan (dibanding rujukan Google + Overture), paling lemah di Palu Utara, Tawaeli, Mantikulore, Ulujadi.
- DEMNAS berasal dari data sebelum gempa 2018.
- Rute bus dirunut dari nama jalan di poster; titik putih adalah tempat yang disebut poster, bukan halte.

## Cara membangun ulang

Butuh Python 3.10+ dan paket: `pandas numpy geopandas shapely h3>=4 rasterio h5py pyarrow openpyxl pdfplumber networkx scipy matplotlib`.

```bash
pip install pandas numpy geopandas shapely "h3>=4" rasterio h5py pyarrow openpyxl pdfplumber networkx scipy matplotlib
```

1. Unduh data mentah ke `data/raw/<sumber>/` sesuai `data/katalog.csv` (nama folder: `inarisk`, `osm`, `overture`, `google_open_buildings`, `worldcover`, `demnas`, `viirs`, `bps`, `sdi`, `transpalu`).
2. Jalankan skrip lapisan, kurang lebih berurutan:
   ```bash
   python scripts/build_h3_grid.py            # kisi H3 + bahaya InaRISK + bangunan OSM
   python scripts/validasi_bangunan.py        # OSM vs Google/Overture
   python scripts/build_penduduk_h3.py        # penduduk ke heksagon
   python scripts/build_overture_gold.py      # tempat usaha (--unduh untuk tarik ulang)
   python scripts/build_worldcover_h3.py      # medan
   python scripts/build_demnas_h3.py          # elevasi dan relief
   python scripts/build_viirs_h3.py           # cahaya malam
   python scripts/ekstrak_bps_dalam_angka.py  # tabel BPS per kecamatan
   python scripts/build_transpalu.py          # rute Trans Palu
   python scripts/build_akses.py              # jangkauan bus dan jarak ke fasilitas (butuh shapely, scipy)
   python scripts/build_bps_air_statda.py     # air PDAM per kecamatan dan indikator kota BPS
   python scripts/build_skor_game.py          # aturan skor Food/Production/Gold/Risiko
   python scripts/build_prototipe_web.py      # menghasilkan web/peta_civ_palu.html
   ```
   Karena `data/processed/` sudah ada di repo ini, Anda bisa langsung menjalankan dua langkah terakhir untuk mengubah aturan skor atau tampilan (catatan: `build_prototipe_web.py` tetap membaca beberapa file `data/raw/` untuk batas kecamatan dan kota InaRISK, serta latar laut, jalan, dan sungai).
3. Salin hasil ke halaman depan: `cp web/peta_civ_palu.html index.html`, lalu commit dan push. GitHub Pages memperbarui situs dalam satu-dua menit.

Ubah tampilan di `web/src/peta_civ_palu.template.html`; ubah aturan skor di dict `ATURAN` dalam `scripts/build_skor_game.py`.

## Kutipan

Sisril, Ilmu Pemerintahan FISIP Universitas Tadulako (2026). *Peta Civ Kota Palu*. https://github.com/Sisril/peta-civ-palu
