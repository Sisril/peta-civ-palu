# Palu dalam angka: indikator tingkat kota, 2024 (label: terukur)

Sumber: BPS Kota Palu, *Statistik Daerah Kota Palu 2025* (Katalog 1101002.7271), data tahun 2024. Salinan PDF ada di `data/raw/bps/`. Dibuat dengan `scripts/build_bps_air_statda.py`.

Angka ini berlaku untuk seluruh kota. **Jangan dipakai untuk mewarnai heksagon atau kelurahan.** Di peta, angka ini hanya muncul di Almanak.

## `indikator_kota_2024.json`
- **IPM** 84,12: UHH 73,91 th, HLS 16,52 th, RLS 11,75 th, pengeluaran per kapita disesuaikan Rp15,94 juta per tahun (PDF hlm. 27).
- **Kemiskinan:** P0 6,63% (26,75 ribu jiwa), P1 0,65, P2 0,09, garis kemiskinan Rp658.112 per kapita per bulan (PDF hlm. 28).
- **Tenaga kerja:** TPAK 70,50%, TPT 5,63% (PDF hlm. 21).
- **Ekonomi:** PDRB ADHB Rp32.918,74 miliar, ADHK Rp18.768,75 miliar, pertumbuhan 4,61%. Lapangan usaha terbesar: konstruksi 17,13% (PDF hlm. 44).

## `perbandingan_sulteng_2024.csv`
Berisi UHH, RLS, IPM, dan PDRB per kapita untuk 13 kabupaten/kota (Gambar 27–30, PDF hlm. 46–47), plus peringkat masing-masing. Angka dibaca dari label grafik dan dipasangkan ke nama sumbu lewat posisi kata di PDF.

## Ketidaksesuaian di dalam buku
- UHH Palu di grafik perbandingan 71,56, sedangkan di bagian IPM 73,91. Kartu kota memakai 73,91; tabel perbandingan memakai seri grafik.
- IPM Palu tertulis 84,10 atau 84,1 di bagian perbandingan, tetapi 84,12 di bagian IPM.
- Teks menyebut IPM terendah adalah Banggai Laut (67,70) dan RLS terendah Morowali (8,00). Grafik justru memasangkan 67,7 dengan Banggai Kepulauan dan 8,00 dengan Donggala. Urutan nama sumbu grafik mungkin tertukar.
- PDRB per kapita Morowali Utara tidak terbaca (label terpotong). Karena itu, peringkat PDRB per kapita Palu (ke-3 dari 12 yang terbaca) bisa saja ke-4.
- PDRB per kapita Palu: 83,86 juta di grafik (2024), 79,45 juta di teks (2023).
