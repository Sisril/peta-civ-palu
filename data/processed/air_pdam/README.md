# Air PDAM per kecamatan, 2025 (label: terukur)

Sumber: BPS Kota Palu, *Kota Palu Dalam Angka 2026*, Tabel 6.2.6 (hlm. 262; PDF hlm. 314), dari PDAM Kota Palu dan PDAM Uwelino. Data tahun 2025. Dibuat dengan `scripts/build_bps_air_statda.py`.

Teks tabel di PDF rusak oleh tanda air, jadi angka dicatat ulang dengan tangan dari gambar halaman. Di PDF, baris pemakaian air tercetak setengah baris di atas nama kecamatannya. Urutannya dicek dengan total tabel: 15.361 pelanggan dan 3.215.804 m³.

| Kecamatan | Pelanggan | per 100 KK | Pemakaian m³ |
|---|---|---|---|
| Mantikulore | 7.859 | 25,8 | 1.779.489 |
| Tatanga | 3.277 | 17,3 | 626.256 |
| Palu Utara | 1.173 | 13,7 | 152.568 |
| Ulujadi | 1.165 | 9,2 | 249.909 |
| Palu Barat | 1.372 | 8,5 | 280.029 |
| Palu Selatan | 511 | 2,0 | 124.728 |
| Palu Timur | 4 | 0,0 | 2.825 |
| Tawaeli | – | 0 | – |

"Per 100 KK" = pelanggan dibagi keluarga Dukcapil 2025 (`data/processed/penduduk/penduduk_kecamatan_2025.csv`). Satu pelanggan bisa melayani lebih dari satu keluarga, jadi angka ini bukan persen rumah tangga yang memakai air PDAM.

## Yang perlu dicek
- **Palu Timur** (4 pelanggan untuk ±16 ribu KK) dan **Tawaeli** (tanpa pelanggan) hampir pasti tidak mencerminkan akses air bersih yang sebenarnya. Dugaan: warga memakai sumur bor atau dangkal, dilayani penyedia lain (Kabupaten Donggala atau Sigi, atau swasta), atau pelanggan tercatat di kecamatan tetangga [belum dicek]. Perlu konfirmasi ke PDAM Kota Palu.
- Palu Selatan (kecamatan terpadat kedua) hanya punya 511 pelanggan.
- Total kota setara ±10 pelanggan per 100 keluarga. Produksi 2025 berasal dari sungai 1,94 juta m³, air tanah 0,98 juta m³, dan mata air 0,30 juta m³ (Tabel 6.2.4).
- Tabel 6.2.3 mencatat air disalurkan 3.218.804 m³, sedangkan Tabel 6.2.4 dan 6.2.6 mencatat 3.215.804 m³. Selisih 3.000 m³ diduga salah ketik.
- Judul Tabel 6.2.3 menyebut "menurut kecamatan", padahal isinya menurut jenis pelanggan (sosial, niaga, dan seterusnya). Angka per kecamatan ada di Tabel 6.2.6.

## Di peta
Lensa "Pelanggan PDAM" (grup Layanan) memberi satu warna per kecamatan. Profil kelurahan menampilkan angka kecamatannya.
