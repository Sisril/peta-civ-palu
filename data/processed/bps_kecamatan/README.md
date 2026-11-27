# Data BPS per kecamatan (label: terukur)

Dibuat 26 Nov 2026 dengan `scripts/ekstrak_bps_dalam_angka.py` dari **Kota Palu Dalam Angka 2026** (BPS Kota Palu, PDF 436 halaman di `data/raw/bps/`). Sebagian besar angka adalah kondisi 2025.

## Berkas
- `bps_kecamatan_long.csv`: format panjang, satu baris = satu angka. Kolom: `tabel` (nomor tabel di buku), `judul_tabel`, `tema`, `kecamatan`, `kecamatan_kode` (huruf besar), `indikator`, `tahun`, `nilai`, `nilai_asli` (teks persis di buku), `satuan`, `sumber_asli` (OPD/survei yang dikutip BPS), `halaman_pdf`. 3.701 baris, 214 indikator, 51 tabel.
- `bps_kecamatan_terbaru.csv`: format lebar, 9 baris (8 kecamatan + Kota Palu), satu kolom per indikator dengan tahun terbaru yang ada di tabel.
- `bps_kecamatan_terbaru.geojson`: isi yang sama dengan geometri batas kecamatan InaRISK/BNPB, plus `kode_kecamatan` (NO_KEC).
- `kamus_indikator.csv`: arti, tahun, satuan, sumber, dan halaman tiap indikator.
- `cek_total_kota.csv`, `cek_negeri_swasta.csv`, `log_ekstraksi.txt`: hasil pemeriksaan (lihat di bawah).

Gabung ke kisi H3 lewat `kecamatan_kode` = kolom `kecamatan` di `data/processed/h3/h3_r8_palu.csv`. Angka kecamatan berlaku untuk seluruh kecamatan; jangan dibaca sebagai nilai per heksagon.

## Isi menurut tema
- **Geografi**: luas (Kemendagri), tinggi dan jarak ke ibu kota, kelurahan tepi laut, topografi (Podes), kawasan hutan (SK MenLHK).
- **Pemerintahan dan keuangan**: jumlah kelurahan, RW, RT; potensi dan realisasi PBB.
- **Penduduk**: jumlah, laju pertumbuhan, kepadatan, rasio jenis kelamin.
- **Pendidikan**: sekolah, guru, murid untuk TK, RA, SD, MI, SMP, MTs, SMA, SMK, MA (negeri/swasta/total, 2024/2025 dan 2025/2026); perguruan tinggi, dosen, mahasiswa; jumlah kelurahan yang punya SD/SMP/SMA/SMK/PT (Podes).
- **Kesehatan**: RS umum, RS khusus, RS bersalin, puskesmas, posyandu, polindes; kelurahan yang punya sarana kesehatan (Podes); kasus DBD; balita gizi buruk/kurang dan ibu hamil KEK.
- **Bencana dan sosial**: kelurahan terdampak banjir/gempa/longsor (Podes), kejadian bencana, huntap (terisi dan belum), keluarga penerima bantuan, RTLH/RLH, kebakaran 2022-2025, kejadian non-kebakaran per bulan.
- **Pertanian dan perikanan**: padi (tanam/panen), lahan sawah, penggunaan lahan, luas panen dan produksi 7 sayuran, produksi 6 buah, populasi ternak, produksi dan nilai perikanan laut/darat 2021-2025.
- **Ekonomi dan infrastruktur**: IKM dan tenaga kerja, koperasi aktif, minimarket/swalayan, restoran/rumah makan, pasar menurut jenis bangunan, panjang jalan menurut kondisi, proyek konstruksi (jumlah dan nilai), menara telekomunikasi, kantor pos dan ekspedisi.

Sengaja tidak diambil: tempat ibadah dan jemaah haji (aturan proyek: tanpa lensa agama); perceraian, KB, disabilitas, biofarmaka, tanaman hias; tabel yang hanya tingkat kota (PDRB, inflasi, hotel, restoran per tahun, listrik); bidang tanah bersertifikat (semua sel "..."); tindak pidana (per Polsek, bukan kecamatan).

## Penduduk per kelurahan: tidak ada di buku ini
Buku Kota Dalam Angka hanya menyajikan penduduk per kecamatan. Angka per kelurahan ada di 8 buku **Kecamatan Dalam Angka 2026**, yang belum diunduh. Karena itu lapisan `data/processed/penduduk/` **tidak** diubah: alokasi H3 masih dari total kecamatan.

Penduduk di buku BPS (tabel 3.1.1, sumber Disdukcapil) berbeda dari angka Dukcapil di Satu Data yang dipakai lapisan penduduk:

| Kecamatan | BPS (buku) | SDI Dukcapil | Selisih |
|---|---:|---:|---:|
| Palu Barat | 47.394 | 47.342 | +0,1% |
| Tatanga | 56.954 | 57.735 | -1,4% |
| Ulujadi | 38.431 | 38.917 | -1,2% |
| Palu Selatan | 73.941 | 74.331 | -0,5% |
| Palu Timur | 45.455 | 45.627 | -0,4% |
| Mantikulore | 87.592 | 89.826 | -2,5% |
| Palu Utara | 26.301 | 26.496 | -0,7% |
| Tawaeli | 23.987 | 24.107 | -0,5% |
| **Kota Palu** | **400.055** | **404.381** | **-1,1%** |

Keduanya data administrasi Dukcapil; kemungkinan besar beda tanggal potong (semester). Buku tidak menyebut semesternya. Lapisan penduduk tetap memakai angka SDI karena sudah punya rincian umur dan keluarga dari sumber yang sama. Untuk panel "data asli", tampilkan keduanya atau sebut sumbernya.

## Cara ekstraksi
pdfplumber membaca posisi kata. Watermark diagonal "palukota.bps.go.id" dibuang dulu (huruf miring Arial-Bold), karena kalau tidak, hurufnya menempel ke angka. Penanda kolom "(2)", "(3)", ... di kepala tabel menjadi jangkar kolom; tiap angka masuk ke baris kecamatan terdekat lalu diurutkan dari kiri ke kanan. Nama kolom ditulis tangan di `SPEC` dalam skrip, setelah halaman-halamannya dilihat sebagai gambar. Kalau jumlah angka di satu baris tidak sama dengan jumlah kolom, angka ditempatkan menurut penanda kolom terdekat dan sel yang kosong menjadi NA; kalau itu pun gagal, baris dilaporkan, bukan ditebak.

Konvensi: "-" di buku = 0; "..." atau "…" = NA; sel kosong = NA. Angka format Indonesia (1.234,5) dan beberapa sel format Inggris (4,500.00) sama-sama dibaca.

## Pemeriksaan dan masalah di buku
Ekstraksi tidak punya baris gagal. Pemeriksaan otomatis menemukan ketidakcocokan **di buku itu sendiri** (sudah dicek dengan gambar halaman):
- `cek_total_kota.csv`: 13 indikator yang jumlah 8 kecamatannya tidak sama dengan baris total, misalnya jumlah TK 2025/2026 (179 vs 169; Ulujadi tertulis 2 + 6 = 18), murid MI swasta, polindes, produksi perikanan laut 2021-2022.
- `cek_negeri_swasta.csv`: 10 baris negeri + swasta tidak sama dengan total, terutama murid MA 2024/2025 (kolom total bergeser).
- **Satuan nilai perikanan laut (5.5.2)**: judul "000 rupiah", tetapi angka kecamatan tampak dalam rupiah penuh, sedangkan baris total tampak dalam ribuan. Pakai dengan hati-hati.
- **Nilai proyek konstruksi (8.1.4)**: 2022-2024 dalam ribu rupiah, 2025 tampak dalam rupiah penuh (ada desimal sen). Jangan bandingkan antartahun tanpa menyesuaikan.
- **PBB (2.4.3)**: judul "(Rp 000)" tetapi angkanya masuk akal sebagai rupiah penuh (potensi kota Rp34 miliar). Disimpan sebagai `pbb_*_rp`.
- Populasi unggas 2025 sama persis dengan 2024 di hampir semua kecamatan (kemungkinan disalin). Buku menyebut tabel ternak "2023 dan 2024", tetapi kolomnya 2024 dan 2025.
- Penggunaan lahan (5.1.5) Palu Utara kosong di buku.
- Footer halaman tertulis "Dalam Angka 2025"; ini salah cetak templat.

## Label kualitas
Semua kolom **terukur** dalam arti angka resmi yang disalin apa adanya, tetapi tingkat kecamatan. Beberapa berasal dari Podes (jumlah kelurahan yang punya fasilitas), yang lain dari laporan OPD; kolom `sumber_asli` menyebutnya. Kalau suatu angka disebar ke heksagon, labelnya menjadi **diturunkan**.
