# Elevasi, lereng, dan relief DEMNAS per heksagon H3 res 8

Dibuat 26 Nov 2026 dengan `scripts/build_demnas_h3.py`. Gabungkan ke `data/processed/h3/h3_r8_palu.*` lewat kolom `h3` (603 sel yang sama).

## Sumber
DEMNAS v1.0, Badan Informasi Geospasial (BIG), diunduh 26 Nov 2026 dari https://tanahair.indonesia.go.id/portal-web/unduh/demnas dengan akun Ina-Geoportal. Sembilan ubin 0,125 x 0,125 derajat menutup seluruh Kota Palu:
2015-321, 2015-322, 2015-323, 2015-324, 2015-341, 2015-342, 2115-111, 2115-113, 2115-131 (file asli di `data/raw/demnas/`, 11 MB per ubin).

- Resolusi 0,27 detik busur (sekitar 8,3 m), float32, nodata NaN. File tidak menuliskan CRS; dianggap EPSG:4326 karena batas ubinnya pas di kelipatan 0,125 derajat.
- Metadata ubin dari portal (sama untuk kesembilan ubin): skala 1:25.000, dibuat 2013, sumber "IFSAR Tahun 2003, EGM 2008 + SKL Tahun 2013", metode stereoplotting. Jadi tinggi diukur terhadap geoid EGM2008, kira-kira setara tinggi di atas muka laut.
- Syarat penggunaan dan lisensi DEMNAS belum dicek ulang di portal [unverified]. Cantumkan atribusi "DEMNAS, Badan Informasi Geospasial".

## Metode
1. Sembilan ubin digabung dan dipotong ke kotak batas kota + 0,005 derajat.
2. Lereng dihitung dari gradien beda hingga terpusat pada piksel 8 m (ukuran piksel diubah ke meter di lintang Palu).
3. Tiap piksel yang titik tengahnya di dalam batas kota BNPB dipetakan ke sel H3 lewat titik tengahnya, sama seperti lapisan bahaya dan WorldCover. Totalnya 5.149.277 piksel.

## Kolom (`demnas_h3_r8_palu.csv`)
- `elev_min_m`, `elev_rerata_m`, `elev_median_m`, `elev_maks_m`, `elev_p05_m`, `elev_p95_m` (label: **terukur**): elevasi piksel di dalam sel, meter.
- `relief_m` (terukur): `elev_p95_m - elev_p05_m`. Persentil dipakai, bukan min-maks, supaya satu piksel salah tidak merusak angka.
- `lereng_rerata_deg`, `lereng_p90_deg`, `lereng_pct_gt15`, `lereng_pct_gt30` (label: **diturunkan** dari DEM): lereng dalam derajat dan persen luas sel yang lerengnya di atas 15 dan 30 derajat.
- `relief` (label: **diturunkan**): kelas relief game, aturan di bawah.
- `dem_n_piksel`, `catatan_dem`: jumlah piksel; sel dengan <1.500 piksel (<0,1 km2) ditandai sebagai sel tepi.

Ringkasan kota: elevasi -3 m sampai 1.889 m (median 231 m). Titik tertinggi ada di Ulujadi (lereng Gawalise).

## Aturan relief game
Relief menjadi **atribut di atas medan WorldCover**, bukan pengganti. Contoh: sel bermedan Hutan dengan relief Gunung tampil sebagai "Hutan pegunungan".

| Urutan | Syarat | Relief | Jumlah sel |
|---|---|---|---|
| 1 | elev_rerata >= 1.000 m, atau lereng_rerata >= 25 derajat dan relief_m >= 300 m | Gunung | 103 |
| 2 | lereng_rerata >= 10 derajat, atau relief_m >= 100 m | Bukit | 268 |
| 3 | lainnya | Datar | 232 |

Per kecamatan: Gunung hanya ada di Mantikulore (70) dan Ulujadi (33). Lima kecamatan inti (Palu Barat, Timur, Selatan, Tatanga) hampir seluruhnya Datar. Tawaeli dan Palu Utara bercampur Bukit karena punggung bukit di timur jalan trans-Sulawesi.

Silang dengan medan WorldCover: semua 88 sel Kota bernilai Datar; dari 394 sel Hutan, 103 Gunung, 242 Bukit, 49 Datar.

Alasan ambangnya: 10 derajat kira-kira batas lahan yang mulai sulit untuk permukiman dan jalan; 25 derajat dengan relief 300 m membedakan lereng pegunungan sungguhan dari bukit pendek. Ambang 1.000 m menangkap punggung pegunungan yang landai di puncaknya. Semua ambang ini pilihan desain game, bukan klasifikasi resmi, dan bisa digeser.

## Cek kewajaran
- Lihat `pratinjau_relief.png`: lembah Palu datar di tengah, pegunungan di timur (Poboya/Mantikulore) dan barat (Gawalise/Ulujadi).
- Korelasi Spearman antara `lereng_rerata_deg` dan `tanah_longsor_mean` InaRISK adalah 0,96. Ini **bukan validasi independen**, karena indeks longsor BNPB sendiri memakai lereng sebagai masukan [unverified: metode InaRISK belum dibaca].

## Keterbatasan
- **Data sebelum gempa 2018.** Sumber IFSAR 2003 dan SKL 2013. Perubahan permukaan akibat likuefaksi Petobo, Balaroa, dan Jono Oge, serta penurunan pantai Teluk Palu, tidak terekam.
- DEMNAS menggabungkan beberapa sumber; di kawasan terbangun nilainya bisa sedikit terpengaruh atap dan pohon [unverified]. Untuk skala heksagon 0,75 km2 pengaruhnya kecil.
- Akurasi vertikal per ubin belum dicek terhadap titik kontrol.
