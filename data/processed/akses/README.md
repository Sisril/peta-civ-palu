# Akses layanan per heksagon (label: diturunkan)

Dibuat 27 Nov 2026 dengan `scripts/build_akses.py`, sebagai tindak lanjut evaluasi perspektif (kelompok 1).

## Isi `akses_h3_r8.csv` (gabung lewat `h3`)
- `n_bangunan`: bangunan rujukan (Overture buildings: OSM + ML Google/Microsoft) di sel.
- `bus_pct_500`: % bangunan yang berjarak ≤ 500 m (garis lurus) dari rute Bus Trans Palu (`data/processed/transpalu/`).
- `bus_jarak_m`: median jarak bangunan ke rute terdekat.
- `pop_dekat_bus`, `pop_jauh_bus`: penduduk sel (Dukcapil 2025, disebar menurut bangunan) × pangsa bangunan dekat atau jauh dari rute.
- `kesehatan_jarak_m`, `sekolah_jarak_m`, `kantor_jarak_m`, `taman_jarak_m`, `spbu_jarak_m`: median jarak bangunan ke fasilitas terdekat per jenis.
- Sel tanpa bangunan memakai titik pusat sel.

## `fasilitas_layanan.geojson`
Titik fasilitas dari OSM (snapshot Overpass 26 Nov 2026) dan Overture Maps (POI confidence ≥ 0,5). Duplikat jenis sama dalam 60 m dibuang dan OSM didahulukan. Jenisnya:
- kesehatan: OSM hospital, clinic, doctors; Overture hospital, clinic, health, dan nama berisi puskesmas, rumah sakit, atau klinik;
- sekolah: OSM school; Overture elementary, middle, dan high school; jenjang dibaca dari nama;
- kantor: nama kantor lurah, kelurahan, camat, atau kecamatan;
- taman: OSM leisure=park/garden;
- spbu: OSM fuel, Overture gas_station (DPPU dan SPBE dibuang).

Jumlahnya ada di `_meta.json`. Overpass diblokir proxy sesi cloud, jadi data OSM belum bisa diperbarui dari sini.

## Hasil utama
- 68,9% warga (≈278.800 jiwa) tinggal ≤ 500 m dari salah satu rute; ≈125.600 jiwa di luar jangkauan.
- Jangkauan terendah: Tatanga 43,5%, Tawaeli 51,7%, Palu Utara 52,4%. Tertinggi: Palu Timur 89,3%.

## Keterbatasan
- **Rute, bukan halte.** Poster resmi tidak memuat halte. Akses sebenarnya bisa lebih buruk, terutama di koridor panjang.
- **Jarak garis lurus**, bukan jarak jalan atau waktu tempuh. Sungai, lereng, dan jalan buntu tidak diperhitungkan.
- **Fasilitas tidak lengkap.** Sekolah dan faskes di OSM/Overture belum mencakup semuanya; daya tampung dan jenjang layanan (mis. puskesmas vs praktik dokter) tidak dibedakan.
- **Lokasi huntap tidak tersedia** sebagai data terbuka. Peta hanya bisa menyandingkan jangkauan bus per kecamatan dengan jumlah huntap BPS.
- Penduduk per sel masih hasil penyebaran angka kecamatan (lihat `data/processed/penduduk/README.md`).
