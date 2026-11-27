"""Air PDAM per kecamatan dan indikator kota "Palu dalam angka".

Sumber (label: terukur, angka dicatat ulang dengan tangan dari PDF karena teks tabelnya rusak oleh
tanda air BPS; setiap angka dicek terhadap total di tabel):
- data/raw/bps/BPS7271-kota_palu_dalam_angka_2026.pdf
    Tabel 6.2.6 (hlm. buku 262 / PDF 314): pelanggan dan pemakaian air minum PDAM per kecamatan, 2025.
    Tabel 6.2.3 (hlm. 259 / PDF 311): pelanggan dan air disalurkan menurut jenis pelanggan, 2025.
    Tabel 6.2.4 (hlm. 260 / PDF 312): produksi air menurut sumber, 2021-2025.
- data/raw/bps/BPS7271-statistik_daerah_kota_palu_2025.pdf (data 2024)
    hlm. PDF 27-28 (IPM, kemiskinan), 21 (ketenagakerjaan), 44 (PDRB), 46-47 (perbandingan kab/kota).

Keluaran:
- data/processed/air_pdam/air_pdam_kecamatan_2025.csv, _meta.json
- data/processed/palu_dalam_angka/indikator_kota_2024.json, perbandingan_sulteng_2024.csv, _meta.json
"""
import json
from pathlib import Path

import pandas as pd

AKAR = Path(__file__).resolve().parents[1]
P = AKAR / "data" / "processed"

# Tabel 6.2.6. Baris pemakaian air di PDF tercetak setengah baris di atas nama kecamatan;
# urutan dicek dengan total: pelanggan 15.361, pemakaian 3.215.804 m3.
AIR = [
    ("PALU BARAT", 1372, 280029), ("TATANGA", 3277, 626256), ("ULUJADI", 1165, 249909),
    ("PALU SELATAN", 511, 124728), ("PALU TIMUR", 4, 2825), ("MANTIKULORE", 7859, 1779489),
    ("PALU UTARA", 1173, 152568), ("TAWAELI", 0, 0),
]
TOTAL_PELANGGAN, TOTAL_M3 = 15361, 3215804

KOTA = {
    "tahun_data": 2024,
    "sumber": "BPS Kota Palu, Statistik Daerah Kota Palu 2025 (Katalog 1101002.7271)",
    "ipm": {"nilai": 84.12, "uhh_tahun": 73.91, "hls_tahun": 16.52, "rls_tahun": 11.75,
            "pengeluaran_disesuaikan_ribu_rp": 15941, "hlm_pdf": 27},
    "kemiskinan": {"p0_pct": 6.63, "miskin_ribu_jiwa": 26.75, "p1": 0.65, "p2": 0.09,
                   "garis_kemiskinan_rp_kapita_bulan": 658112, "hlm_pdf": 28},
    "tenaga_kerja": {"tpak_pct": 70.50, "tpt_pct": 5.63, "hlm_pdf": 21},
    "ekonomi": {"pdrb_adhb_miliar_rp": 32918.74, "pdrb_adhk_miliar_rp": 18768.75, "pertumbuhan_pct": 4.61,
                "pdrb_per_kapita_2023_juta_rp": 79.45, "hlm_pdf": 44,
                "lapangan_usaha_terbesar_pct": {"Konstruksi": 17.13, "Administrasi pemerintahan": 13.43,
                                                "Perdagangan besar dan eceran": 11.40}},
    "air_pdam_2025": {"pelanggan": TOTAL_PELANGGAN, "air_disalurkan_m3": TOTAL_M3,
                      "produksi_menurut_sumber_m3": {"sungai": 1939598, "mata_air": 299111, "air_tanah": 977095},
                      "sumber": "Kota Palu Dalam Angka 2026, Tabel 6.2.4 dan 6.2.6"},
}

# Gambar 27-30 (hlm. PDF 46-47). Angka dibaca dari label grafik, dipasangkan ke nama di sumbu
# lewat posisi x/y kata di PDF. Grafik dan teks buku tidak selalu sepakat (lihat CATATAN).
SULTENG = pd.DataFrame([
    # kab/kota, uhh, rls, ipm, pdrb_kapita_juta
    ("Parigi Moutong", 64.66, 8.05, 69.5, 51.06),
    ("Banggai Laut", 66.31, 8.65, 69.7, 43.55),
    ("Tojo Una-Una", 66.60, 8.56, 69.0, 43.05),
    ("Toli-Toli", 67.03, 8.91, 70.4, 47.35),
    ("Banggai Kepulauan", 67.08, 8.70, 67.7, 43.16),
    ("Donggala", 68.01, 8.00, 68.7, 53.14),
    ("Morowali", 69.41, 9.38, 74.4, 236.44),
    ("Buol", 69.99, 9.20, 70.9, 51.13),
    ("Morowali Utara", 70.06, 9.13, 71.6, None),
    ("Sigi", 70.48, 9.04, 70.9, 46.53),
    ("Banggai", 71.09, 8.81, 72.9, 107.88),
    ("Poso", 71.34, 9.54, 73.7, 50.14),
    ("Kota Palu", 71.56, 11.75, 84.1, 83.86),
], columns=["kabkota", "uhh_tahun", "rls_tahun", "ipm", "pdrb_per_kapita_juta_rp"])
PROV = {"uhh_tahun": 70.84, "rls_tahun": 9.04, "ipm": 72.24}
CATATAN = [
    "UHH Kota Palu di grafik perbandingan (71,56) berbeda dari UHH di bagian IPM buku yang sama (73,91). Kartu kota memakai 73,91 (komponen IPM 84,12); panel perbandingan memakai seri grafik agar sebanding antar kab/kota.",
    "IPM Palu di grafik dan teks perbandingan 84,10/84,1, di bagian IPM 84,12.",
    "Teks buku menyebut IPM terendah Banggai Laut 67,70 dan RLS terendah Morowali 8,00, tetapi label grafik memasangkan 67,7 dengan Banggai Kepulauan dan 8,00 dengan Donggala. Urutan nama di sumbu grafik mungkin tertukar.",
    "PDRB per kapita Morowali Utara tidak terbaca di grafik (label terpotong).",
    "PDRB per kapita Palu 2024 di grafik 83,86 juta; teks hlm. 44 menyebut 79,45 juta untuk 2023.",
]


def main():
    d = pd.DataFrame(AIR, columns=["kecamatan", "pelanggan_pdam", "pemakaian_m3"])
    assert d.pelanggan_pdam.sum() == TOTAL_PELANGGAN and d.pemakaian_m3.sum() == TOTAL_M3
    k = pd.read_csv(P / "penduduk/penduduk_kecamatan_2025.csv")[["kecamatan", "keluarga", "penduduk"]]
    d = d.merge(k, on="kecamatan", how="left")
    d["pelanggan_per_100_kk"] = (100 * d.pelanggan_pdam / d.keluarga).round(1)
    d["m3_per_pelanggan_bulan"] = (d.pemakaian_m3 / d.pelanggan_pdam.where(d.pelanggan_pdam > 0) / 12).round(1)
    d["catatan"] = ""
    d.loc[d.kecamatan == "PALU TIMUR", "catatan"] = "4 pelanggan untuk ~16 rb KK: hampir pasti bukan cakupan nyata; diduga dilayani penyedia lain atau tercatat di kecamatan lain [belum dicek]"
    d.loc[d.kecamatan == "TAWAELI", "catatan"] = "tercatat '-' di tabel: tidak ada pelanggan PDAM Kota Palu/Uwelino; warga diduga memakai sumur, mata air, atau penyedia lain [belum dicek]"
    d.loc[d.kecamatan == "PALU SELATAN", "catatan"] = "511 pelanggan untuk kecamatan terpadat kedua: cakupan sangat rendah, perlu dicek ke PDAM"
    out = P / "air_pdam"; out.mkdir(exist_ok=True)
    d.to_csv(out / "air_pdam_kecamatan_2025.csv", index=False)
    kk = d.keluarga.sum()
    (out / "_meta.json").write_text(json.dumps({
        "dibuat": "2026-11-27", "skrip": "scripts/build_bps_air_statda.py", "label": "terukur",
        "sumber": "BPS Kota Palu, Kota Palu Dalam Angka 2026, Tabel 6.2.6 (PDAM Kota Palu dan PDAM Uwelino), data 2025",
        "pelanggan": TOTAL_PELANGGAN, "pemakaian_m3": TOTAL_M3, "keluarga_dukcapil_2025": int(kk),
        "pelanggan_per_100_kk_kota": round(100 * TOTAL_PELANGGAN / kk, 1),
        "selisih": "Tabel 6.2.3 mencatat 3.218.804 m3, Tabel 6.2.4/6.2.6 3.215.804 m3 (beda 3.000 m3; diduga salah ketik)",
    }, ensure_ascii=False, indent=1))

    out2 = P / "palu_dalam_angka"; out2.mkdir(exist_ok=True)
    (out2 / "indikator_kota_2024.json").write_text(json.dumps(KOTA, ensure_ascii=False, indent=1))
    s = SULTENG.copy()
    for c in ["uhh_tahun", "rls_tahun", "ipm", "pdrb_per_kapita_juta_rp"]:
        s["peringkat_" + c.split("_")[0]] = s[c].rank(ascending=False, method="min").astype("Int64")
    s.to_csv(out2 / "perbandingan_sulteng_2024.csv", index=False)
    (out2 / "_meta.json").write_text(json.dumps({
        "dibuat": "2026-11-27", "skrip": "scripts/build_bps_air_statda.py", "label": "terukur",
        "tingkat": "kota (bukan per heksagon atau kecamatan); jangan dipakai untuk mewarnai petak",
        "sumber": "BPS Kota Palu, Statistik Daerah Kota Palu 2025, data 2024", "provinsi": PROV, "catatan": CATATAN,
    }, ensure_ascii=False, indent=1))
    print(d.to_string())
    print(s.to_string())


if __name__ == "__main__":
    main()
