# Skor game per heksagon: Food, Production, Gold, Risiko

Dibuat 26 Nov 2026 dengan `scripts/build_skor_game.py`. 603 sel H3 res 8 yang sama dengan `data/processed/h3/`; gabung lewat kolom `h3`. Semua angka aturan ada di dict `ATURAN` di bagian atas skrip, dan salinannya ditulis ke `aturan_skor.json` setiap kali skrip jalan. Ubah angkanya di skrip, jalankan ulang, lalu jalankan `scripts/build_prototipe_web.py` untuk memperbarui peta web.

Semua skor di sini adalah **pilihan desain game**, bukan klasifikasi resmi. Tugasnya membuat perbedaan antarwilayah yang nyata terlihat oleh publik, dengan jejak yang bisa dibuka sampai ke angka mentah.

## Berkas
- `skor_game_h3_r8.csv`: satu baris per sel (kolom di bawah)
- `aturan_skor.json`: aturan yang dipakai saat berkas dibuat
- `_meta.json`: sebaran skor, ambang Hutan yang dipakai, label kualitas, daftar masukan

## Masukan
| Lapisan | Kolom yang dipakai | Label asal |
|---|---|---|
| `worldcover/` | `medan`, `wc_pct_*` | medan diturunkan, persen terukur |
| `demnas/` | `relief` (Datar/Bukit/Gunung) | diturunkan |
| `bangunan_validasi/` | `bangunan_ref_per_km2` | diturunkan dari hitungan terukur |
| `ekonomi_overture/` | `gold_indeks` | proksi |
| `viirs/` | `viirs_indeks` | proksi |
| `h3/` | `<bahaya>_mean`, `<bahaya>_pct_tinggi`, `tsunami_max`, `gelombang_..._max` | diturunkan (model InaRISK) |
| `penduduk/` | `penduduk_2025` (hanya untuk paparan) | diturunkan |
| `bps_kecamatan/` | `ikan_laut_ton`, `lahan_sawah_ha`, `lahan_pertanian_bukan_sawah_ha`, `luas_km2` | terukur, tingkat kecamatan |

`bahaya_multi` tidak dipakai sama sekali karena jenuh (hampir semua sel ~1).

## Medan game
Medan = kolom `medan` WorldCover, ditambah relief DEMNAS sebagai kata sifat: "Hutan pegunungan", "Sabana berbukit", dan seterusnya (`medan_game`).

**Ambang Hutan bisa diubah.** `ATURAN["hutan_ambang"]` berisi dua ambang: `utama` (aturan 4 di README WorldCover, bawaan 50%) dan `sisa` (aturan 9, bawaan 30%). Dari baris perintah: `python scripts/build_skor_game.py --hutan 60 40`. Peta web memuat tiga varian siap pakai (50/30, 60/40, 70/50) di menu "Ambang Hutan".

Temuan penting untuk keputusan ini: menaikkan ambang hampir tidak mengurangi Hutan. Hasilnya 394 sel (50/30), 387 (60/40), dan 371 (70/50). Sebabnya, median tutupan pohon di sel Hutan adalah 96%, dan seperempatnya di atas 99,9%. Jadi kalau Hutan terasa terlalu banyak, masalahnya bukan ambang melainkan cara WorldCover membaca kebun campur sebagai pohon. Petunjuknya dari BPS: lahan pertanian bukan sawah tercatat 8.371 ha di Mantikulore (41% luas kecamatan) dan 3.176 ha di Tawaeli (54%), sementara WorldCover hanya membaca 0,4% kota sebagai pertanian. Itulah alasan aturan Food di bawah memberi bonus "kebun kecamatan".

Varian yang tidak bawaan diturunkan ulang dari kolom `wc_pct_*`. CSV WorldCover tidak menyimpan kolom semak dan mangrove, jadi hanya sel yang berhenti menjadi Hutan yang dihitung ulang; sel lain tetap memakai kolom `medan` asli.

## Kelas Kebun campur (sejak 27 Nov 2026)
Disetujui pengguna 27 Nov 2026 sebagai pengganti menaikkan ambang Hutan. Sel bermedan Hutan diubah menjadi **Kebun campur** bila memenuhi semua syarat berikut (`ATURAN["kebun_campur"]`):
- relief Datar atau Bukit (bukan Gunung),
- elevasi rerata < 400 m,
- bangunan rujukan >= 10 per km2 (ada permukiman di dekatnya).

Hasilnya 88 sel: Tawaeli 35, Mantikulore 29, Palu Utara 12, Ulujadi 10, Tatanga 2. Hutan turun dari 394 ke 306 sel. Alasannya: tajuk pohon di lereng bawah dekat kampung di lembah Palu umumnya kebun kelapa, kakao, dan buah, bukan hutan alam, dan BPS mencatat lahan pertanian bukan sawah yang besar di Mantikulore dan Tawaeli. Ini **hipotesis yang belum dicek ke citra resolusi tinggi** (label: diturunkan). Food dasar Kebun campur 2, Production dasar 1.

Bonus Food "kebun kecamatan" dari BPS (+1 untuk semua sel landai di kecamatan berlahan pertanian >= 20%) dimatikan sejak kelas ini ada, supaya kebun tidak dihitung dua kali. Nyalakan lagi dengan mengisi `bonus_kebun_bps_pct`.

## Food (label: diturunkan)
| Komponen | Nilai |
|---|---|
| Dasar menurut medan | Ladang 3; Sabana 2; Kebun campur 2; Kota, Pinggiran kota, Hutan, Perairan, Rawa pesisir, Campuran 1; Tanah gersang 0 |
| WorldCover pertanian >= 10% sel | +1 |
| Kebun kecamatan (BPS): lahan pertanian >= 20% luas kecamatan | dimatikan sejak 27 Nov (lihat Kebun campur) |
| Pesisir (sel tersentuh zona tsunami atau gelombang InaRISK) di kecamatan yang punya tangkapan ikan laut menurut BPS | +1 |
| Relief Gunung | -1 (minimum 0) |

Sebaran (27 Nov, dengan Kebun campur): 0 = 105 sel, 1 = 308, 2 = 183, 3 = 7.

Catatan: "pesisir" diturunkan dari peta bahaya, bukan dari garis pantai. Bonus kebun berlaku rata untuk satu kecamatan, jadi tidak membedakan petak di dalamnya. Palu Utara kosong di tabel pertanian BPS sehingga tidak mendapat bonus ini.

## Production (label: diturunkan)
| Komponen | Nilai |
|---|---|
| Dasar menurut medan | Kota, Pinggiran kota, Hutan, Kebun campur 1; lainnya 0 |
| Relief Bukit atau Gunung | +1 (lereng = bahan bangunan, galian C, tambang) |
| Bangunan rujukan per km2 | >= 300: +1; >= 1.000: +2; >= 2.000: +3 |

Sebaran: 0 = 24, 1 = 63, 2 = 400, 3 = 66, 4 = 50. Tertinggi di Palu Timur (rerata 3,7) dan Palu Barat (3,2). Nilai 2 mendominasi karena kebanyakan sel adalah Hutan berbukit; ini sengaja meniru logika game (bukit dan hutan memberi Production), tetapi membuat lensa Production kurang tajam di luar kota.

## Gold (label: proksi)
`gold_gabungan = 0,5 * gold_indeks (Overture) + 0,5 * viirs_indeks (VIIRS)`, lalu `gold = round(4 * gold_gabungan)`.

Kedua indeks sudah berskala log 0-1. Overture menangkap usaha yang tampil di peta digital (bias ke usaha yang punya halaman media sosial); VIIRS menangkap cahaya malam, termasuk jalan, tambang, dan permukiman tanpa usaha tercatat. Saling menambal kelemahan masing-masing.

Sebaran: 0 = 300, 1 = 180, 2 = 68, 3 = 46, 4 = 9. Lima sel Gold 4 ada di Lolu Utara, Lolu Selatan, Ujuna, dan Kamonji.

`gold_beda_sumber` menandai sel dengan selisih indeks >= 0,4. Ada 105 sel, semuanya "terang VIIRS, sedikit usaha Overture" (tidak ada kebalikannya). Ini mencakup 59 sel yang sudah dicatat di README VIIRS (Tondo, Poboya, Petobo, Buluri/Watusampu: dugaan tambang, huntap, galian C).

**Cahaya tanpa usaha (sejak 27 Nov 2026).** Sel yang terang di VIIRS (> 5 nW/cm²/sr) tetapi tidak punya satu pun usaha Overture (59 sel: terutama Tondo, Poboya, Petobo, Buluri, Watusampu) tidak lagi mendapat Gold dari VIIRS. Cahayanya kemungkinan berasal dari tambang, galian C, huntap, atau lampu jalan, bukan dari perdagangan. Nilainya disimpan di kolom `cahaya_non_usaha` dan tampil sebagai lensa "Cahaya tanpa usaha". Total Gold kota turun dari 490 ke 427.

## Risiko (label: diturunkan)

**Status 27 Nov 2026: skala ini disimpan apa adanya atas keputusan pengguna; jangan diubah sebelum ada keputusan baru.**
Per bahaya, level ditentukan dari rerata indeks InaRISK di sel (`_mean`) dan persen piksel berkelas tinggi (`_pct_tinggi`, piksel >= 0,667):

| Level | Syarat (salah satu) |
|---|---|
| Tinggi (3) | rerata >= 0,667, atau >= 25% piksel berkelas tinggi |
| Sedang (2) | rerata >= 0,333, atau >= 5% piksel berkelas tinggi |
| Rendah (1) | rerata >= 0,1 |
| Aman (0) | lainnya |

`risiko` = level tertinggi dari enam bahaya: banjir, banjir bandang, gelombang ekstrem dan abrasi, likuefaksi, tanah longsor, tsunami. Ambang 0,333/0,667 mengikuti pembagian kelas rendah-sedang-tinggi BNPB. Persen piksel tinggi ikut dihitung supaya zona likuefaksi atau tsunami yang hanya menutup sebagian sel tidak tenggelam oleh rerata.

**Cuaca ekstrem tidak ikut menentukan level** (pilihan desain, bisa dibalik dengan memindahkan `cuaca_ekstrim` dari `bahaya_info` ke `bahaya` di `ATURAN`). Alasannya, bahaya angin dan hujan ekstrem bekerja di tingkat wilayah, bukan sifat tanah atau letak petak. Indeks cuaca ekstrem tinggi (>= 0,667) di 113 sel, kebanyakan di lembah kota. Kalau ikut dihitung, sel Tinggi naik dari 356 ke 406 dan penduduk di sel Tinggi dari 287.746 ke 352.492 jiwa (87% kota), sehingga lensa Risiko hampir seragam merah. Levelnya tetap tersimpan di `cuaca_ekstrim_level` dan tampil di panel.

Sebaran: Aman 87, Rendah 28, Sedang 132, Tinggi 356. Penduduk di sel Tinggi: 287.746 jiwa (71% kota). Bahaya penentu di sel Tinggi: longsor 244 sel (pegunungan, sedikit penduduk) dan likuefaksi 88 sel (lembah kota, padat penduduk). Angka ini tidak dilunakkan: Palu memang duduk di atas tanah aluvial yang rawan likuefaksi menurut InaRISK. Untuk game, artinya Risiko tidak cocok jadi pembeda utama di dalam kota; `risiko_indeks` (rerata tertinggi, 0-1) dan `bahaya_berlapis_n` memberi gradasi tambahan.

## Kolom `skor_game_h3_r8.csv`
- `medan`, `relief`, `medan_game`, `pesisir`
- `food`, `food_rincian`; `production`, `production_rincian` (rincian = komponen yang menyumbang, untuk panel "data asli")
- `gold`, `gold_gabungan`, `gold_beda_sumber`
- `risiko` (0-3), `risiko_label`, `bahaya_utama`, `bahaya_tinggi` (semua bahaya berlevel Tinggi), `bahaya_berlapis_n` (jumlah bahaya dengan rerata >= 0,333), `risiko_indeks`, `cuaca_ekstrim_level`, `penduduk_terpapar_tinggi`
- `tanda_kualitas`: catatan per sel (sel tepi, bangunan perlu cek citra, OSM kurang lengkap, dua sumber Gold tidak sepakat). 167 sel punya minimal satu catatan.

## Label kualitas
Label skor mengikuti masukan terlemah: Food, Production, Risiko, medan, dan relief = **diturunkan**; Gold = **proksi**. Panel "data asli" di peta web menampilkan label setiap angka mentah secara terpisah.

## Keterbatasan
- Semua bobot dan ambang adalah keputusan desain yang belum diuji ke pengguna atau ke pakar lokal.
- Data dari tahun berbeda: WorldCover 2021, DEMNAS sebelum 2018, InaRISK [tahun model belum dicek, unverified], Overture dan VIIRS 2025-2026, penduduk 2025.
- Food tidak memakai produksi pangan per petak, karena data itu tidak ada di bawah tingkat kecamatan.
- Production tidak membedakan jenis bangunan (rumah, gudang, pabrik); 97% bangunan OSM bertag `building=yes`.
