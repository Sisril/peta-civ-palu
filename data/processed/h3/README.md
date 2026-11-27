# Kisi H3 resolusi 8 Kota Palu

Dibuat 26 Nov 2026 dengan `scripts/build_h3_grid.py` (jalankan ulang kapan saja; semua input dari `data/raw/`).

## Berkas
- `h3_r8_palu.geojson`: 603 heksagon (EPSG:4326) dengan semua kolom di bawah
- `h3_r8_palu.csv`: tabel yang sama tanpa geometri (ada `lat`/`lon` titik tengah sel)
- `_meta.json`: sumber, jumlah piksel/objek, label kualitas
- `pratinjau_h3_r8.png`: peta cek cepat (bangunan, likuefaksi, tsunami, longsor)

## Kisi
Semua sel H3 res 8 (rata-rata 0,75 km2) yang bersinggungan dengan batas kota InaRISK/BNPB. Luas dihitung di UTM 50S.
- `luas_sel_km2`: luas heksagon penuh; `luas_kota_km2`: bagian yang di dalam batas kota; `frac_dalam_kota`: rasionya
- 76 sel tepi punya <25% luas di dalam kota (kolom `catatan`). 12 sel tepi terlalu kecil untuk memuat titik tengah piksel 100 m, sehingga kolom bahayanya kosong.
- `kecamatan`, `kelurahan`, `kode_kelurahan`: wilayah dengan irisan luas terbesar di sel itu
- Total luas di dalam kota 357 km2 menurut poligon BNPB. Angka resmi luas wilayah bisa berbeda (cek `data/raw/sdi/.../luas-wilayah.xlsx`).

## Bahaya InaRISK (label: diturunkan)
8 raster BNPB (100 m, indeks 0-1). Tiap piksel yang titik tengahnya di dalam kota dipetakan ke sel H3 lewat titik tengahnya.
Nodata di dalam kota dianggap 0, yaitu di luar zona bahaya (asumsi; raster InaRISK hanya memberi nilai pada zona terpapar).
Per jenis bahaya ada tiga kolom:
- `<bahaya>_mean`: rerata indeks di seluruh sel (termasuk 0). Cocok untuk warna peta.
- `<bahaya>_max`: indeks tertinggi. Menangkap kantong bahaya kecil, tapi peka terhadap satu piksel.
- `<bahaya>_pct_tinggi`: persen luas sel dengan indeks >= 0,667 (kelas tinggi BNPB). Paling mudah dijelaskan ke publik.

Catatan per lapisan:
- `multi` jenuh (median rerata 0,96), jadi lemah untuk membedakan sel. Lebih baik pakai lapisan tunggal.
- `gelombang_ekstrim_dan_abrasi` hanya bernilai 0 atau 0,333, sehingga `pct_tinggi` selalu 0.
- Cek kewajaran: sel Balaroa dan sebagian besar Petobo masuk kelas tinggi likuefaksi, sesuai lokasi likuefaksi 2018.

## Bangunan OSM
Titik tengah 129.735 way `building=*` dari Overpass (snapshot OSM 2026-11-26 04:24 UTC, ODbL); 128.179 di dalam kota.
- `bangunan_n` (label: terukur, kelengkapan OSM belum divalidasi): jumlah bangunan per sel
- `bangunan_per_km2` (label: diturunkan): `bangunan_n / luas_kota_km2`. Untuk sel tepi penyebutnya kecil, jadi angkanya bisa melonjak.
Keterbatasan: relasi multipolygon tidak ikut, dan yang dihitung jumlah, bukan luas atap. Kelengkapan OSM sudah divalidasi di `data/processed/bangunan_validasi/`: OSM memuat sekitar 72% bangunan, dengan pinggiran utara dan timur paling bolong. Untuk kepadatan atau pembobotan pakai `bangunan_ref_n` / `bangunan_bobot_n` dari lapisan itu.
