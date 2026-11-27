"""Aturan skor game Peta Civ Kota Palu: Food, Production, Gold, Risiko per heksagon H3 res 8.

Membaca lapisan olahan di data/processed/ (kisi bahaya, bangunan rujukan, penduduk, Overture,
VIIRS, WorldCover, DEMNAS, BPS per kecamatan), lalu menghitung skor game dengan aturan
yang semuanya ada di dict ATURAN di bawah. Ubah angka di sana, jalankan ulang, selesai.

Pakai:
    python scripts/build_skor_game.py                    # ambang Hutan bawaan (50/30)
    python scripts/build_skor_game.py --hutan 60 40      # coba ambang Hutan lain

Hasil: data/processed/skor_game/skor_game_h3_r8.csv, _meta.json, aturan_skor.json.
Butuh: pandas, numpy.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

AKAR = Path(__file__).resolve().parents[1]
P = AKAR / "data" / "processed"
KELUAR = P / "skor_game"

# ---------------------------------------------------------------------------
# SEMUA ATURAN DI SINI. Angka = pilihan desain game, bukan klasifikasi resmi.
# ---------------------------------------------------------------------------
ATURAN = {
    # Ambang medan WorldCover. "utama" = aturan 4, "sisa" = aturan 9 di README worldcover.
    # Bawaan 50/30 sama dengan lapisan worldcover. Varian lain: 60/40, 70/50.
    "hutan_ambang": {"utama": 50, "sisa": 30},
    # Kelas "Kebun campur" (disetujui 27 Nov 2026): sel Hutan WorldCover yang landai, rendah, dan dekat
    # permukiman dibaca sebagai kebun campur (kelapa, kakao, buah) dan bukan hutan alam. Hipotesis;
    # belum dicek ke citra. Matikan dengan "aktif": False.
    "kebun_campur": {"aktif": True, "relief": ["Datar", "Bukit"], "elev_maks_m": 400, "bangunan_min_per_km2": 10},
    "food": {
        "dasar_medan": {"Kota": 1, "Pinggiran kota": 1, "Sabana": 2, "Hutan": 1, "Kebun campur": 2, "Ladang": 3,
                        "Rawa pesisir": 1, "Perairan": 1, "Tanah gersang": 0, "Campuran": 1},
        "bonus_pertanian_wc_pct": 10,      # +1 bila WorldCover pertanian >= 10% sel
        # Bonus kebun tingkat kecamatan (BPS) dimatikan sejak ada kelas Kebun campur per petak.
        # Isi angka (mis. 20) untuk menyalakan lagi: +1 bila lahan pertanian BPS >= x% luas kecamatan.
        "bonus_kebun_bps_pct": None,
        "bonus_kebun_relief": ["Datar", "Bukit"],  # ...dan sel bukan Kota/Gunung
        "bonus_pesisir": 1,                # +1 sel pesisir di kecamatan yang punya tangkapan ikan laut (BPS)
        "penalti_gunung": -1,
    },
    "production": {
        "dasar_medan": {"Kota": 1, "Pinggiran kota": 1, "Hutan": 1, "Kebun campur": 1},  # lainnya 0
        "bonus_relief": {"Bukit": 1, "Gunung": 1},
        "bangunan_per_km2": [[300, 1], [1000, 2], [2000, 3]],  # bangunan rujukan per km2 -> bonus
    },
    "gold": {
        "bobot_overture": 0.5, "bobot_viirs": 0.5, "skala": 4,   # Gold = round(skala * gabungan)
        "beda_sumber": 0.4,  # |overture - viirs| >= ini -> tanda "dua sumber tidak sepakat"
        # Cahaya tanpa usaha (27 Nov, tindak lanjut evaluasi): sel terang VIIRS tanpa satu pun usaha
        # Overture kemungkinan besar tambang, galian C, huntap, atau lampu jalan, bukan ekonomi
        # dagang. Di sel ini VIIRS tidak ikut Gold; cahayanya ditampilkan terpisah (cahaya_non_usaha).
        "cahaya_tanpa_usaha": {"viirs_rad_min": 5.0, "usaha_maks": 0},
    },
    "risiko": {
        # bahaya_multi TIDAK dipakai (jenuh). Ambang mengikuti kelas BNPB 0,333 / 0,667.
        # cuaca_ekstrim tidak ikut menentukan level (bahaya angin/hujan wilayah, bukan sifat tanah
        # atau lokasi); tetap tampil di panel. Pindahkan ke "bahaya" bila ingin dihitung.
        "bahaya": ["banjir", "banjir_bandang", "gelombang_ekstrim_dan_abrasi",
                   "likuefaksi", "tanah_longsor", "tsunami"],
        "bahaya_info": ["cuaca_ekstrim"],
        "tinggi": {"mean": 0.667, "pct_tinggi": 25},
        "sedang": {"mean": 0.333, "pct_tinggi": 5},
        "rendah": {"mean": 0.1},
        "berlapis_mean": 0.333,
    },
}

NAMA_BAHAYA = {"banjir": "Banjir", "banjir_bandang": "Banjir bandang", "cuaca_ekstrim": "Cuaca ekstrem",
               "gelombang_ekstrim_dan_abrasi": "Gelombang ekstrem & abrasi", "likuefaksi": "Likuefaksi",
               "tanah_longsor": "Tanah longsor", "tsunami": "Tsunami"}
LEVEL_RISIKO = ["Aman", "Rendah", "Sedang", "Tinggi"]


def muat():
    h = pd.read_csv(P / "h3" / "h3_r8_palu.csv")
    lap = [
        ("ekonomi_overture/ekonomi_overture_h3_r8.csv", ["h3", "usaha_n", "kuliner_n", "belanja_n", "jasa_n",
                                                         "penginapan_n", "layanan_publik_n", "gold_indeks"]),
        ("penduduk/h3_r8_penduduk.csv", ["h3", "penduduk_2025", "jiwa_per_km2", "keluarga_2025",
                                         "penduduk_0_14", "penduduk_15_64", "penduduk_65plus"]),
        ("bangunan_validasi/bangunan_validasi_h3_r8.csv", ["h3", "bangunan_ref_n", "bangunan_ref_per_km2",
                                                           "rasio_osm_ref", "kelengkapan_osm", "perlu_cek_citra"]),
        ("viirs/viirs_h3_r8_palu.csv", ["h3", "viirs_rad_rerata", "viirs_rad_maks", "viirs_indeks"]),
        ("worldcover/worldcover_h3_r8_palu.csv", None),
        ("demnas/demnas_h3_r8_palu.csv", ["h3", "elev_rerata_m", "elev_min_m", "elev_maks_m", "relief_m",
                                          "lereng_rerata_deg", "lereng_pct_gt30", "relief"]),
    ]
    for f, kol in lap:
        d = pd.read_csv(P / f)
        if kol:
            d = d[kol]
        d = d.drop(columns=[c for c in d.columns if c in h.columns and c != "h3"])
        h = h.merge(d, on="h3", how="left")
    b = pd.read_csv(P / "bps_kecamatan" / "bps_kecamatan_terbaru.csv")
    b = b[b.kecamatan_kode != "KOTA PALU"].copy()
    b["bps_pertanian_pct"] = 100 * (b.lahan_sawah_ha.fillna(0) + b.lahan_pertanian_bukan_sawah_ha.fillna(0)) / (b.luas_km2 * 100)
    b = b[["kecamatan_kode", "ikan_laut_ton", "lahan_sawah_ha", "lahan_pertanian_bukan_sawah_ha", "bps_pertanian_pct",
           "ikm_n", "huntap_n", "rtlh_n", "kepadatan_jiwa_km2"]].rename(columns={
        "kecamatan_kode": "kecamatan", "ikan_laut_ton": "bps_ikan_laut_ton", "lahan_sawah_ha": "bps_sawah_ha",
        "lahan_pertanian_bukan_sawah_ha": "bps_pertanian_bukan_sawah_ha", "ikm_n": "bps_ikm_n",
        "huntap_n": "bps_huntap_n", "rtlh_n": "bps_rtlh_n", "kepadatan_jiwa_km2": "bps_kepadatan_jiwa_km2"})
    return h.merge(b, on="kecamatan", how="left")


def medan(r, utama, sisa):
    """Salinan aturan scripts/build_worldcover_h3.py dengan ambang Hutan yang bisa diubah.
    CSV worldcover tidak menyimpan kolom semak/mangrove, jadi untuk ambang bawaan kolom `medan`
    asli dipakai apa adanya; aturan ini hanya dipakai untuk sel yang hasilnya berubah."""
    g = lambda k: 0 if pd.isna(r.get(f"wc_pct_{k}")) else r[f"wc_pct_{k}"]
    if g("terbangun") >= 40: return "Kota"
    if g("air") >= 50: return "Perairan"
    if g("lahan_basah") >= 30: return "Rawa pesisir"
    if g("pohon") >= utama: return "Hutan"
    if g("pertanian") >= 30: return "Ladang"
    if g("terbangun") >= 15: return "Pinggiran kota"
    if g("terbuka") >= 30: return "Tanah gersang"
    if g("rumput") >= 50: return "Sabana"
    if g("pohon") >= sisa: return "Hutan"
    return "Campuran"


def hitung_medan(h, utama, sisa):
    asli = h["medan"].copy()
    if (utama, sisa) == (50, 30):
        return asli
    baru = h.apply(lambda r: medan(r, utama, sisa), axis=1)
    # hanya sel yang aturan Hutan-nya terpengaruh ambang yang diganti; sisanya tetap kolom asli
    kena = (asli == "Hutan") & (baru != "Hutan")
    return asli.where(~kena, baru)


def skor(h, A=ATURAN):
    o = pd.DataFrame({"h3": h.h3})
    m = hitung_medan(h, A["hutan_ambang"]["utama"], A["hutan_ambang"]["sisa"])
    KC = A.get("kebun_campur", {})
    if KC.get("aktif"):
        kc = ((m == "Hutan") & h.relief.isin(KC["relief"]) & (h.elev_rerata_m < KC["elev_maks_m"])
              & (h.bangunan_ref_per_km2.fillna(0) >= KC["bangunan_min_per_km2"]))
        m = m.where(~kc, "Kebun campur")
    o["medan"] = m
    o["relief"] = h.relief
    o["medan_game"] = [f"{a} pegunungan" if r == "Gunung" else (f"{a} berbukit" if r == "Bukit" else a)
                       for a, r in zip(m, h.relief)]
    o["pesisir"] = (h.tsunami_max.fillna(0) > 0) | (h.gelombang_ekstrim_dan_abrasi_max.fillna(0) > 0)

    # FOOD
    F = A["food"]
    f = m.map(F["dasar_medan"]).fillna(1).astype(int)
    rinci = [[f"dasar {x} +{v}"] for x, v in zip(m, f)]
    def tambah(mask, v, teks):
        nonlocal f
        f = f + np.where(mask, v, 0)
        for i in np.where(mask)[0]:
            rinci[i].append(teks)
    tambah((h.wc_pct_pertanian.fillna(0) >= F["bonus_pertanian_wc_pct"]).values, 1, "pertanian WorldCover +1")
    kebun = np.zeros(len(h), dtype=bool) if F["bonus_kebun_bps_pct"] is None else (
        (h.bps_pertanian_pct.fillna(0) >= F["bonus_kebun_bps_pct"]) & h.relief.isin(F["bonus_kebun_relief"])
        & ~m.isin(["Kota", "Perairan"])).values
    tambah(kebun, 1, "kebun/ladang kecamatan (BPS) +1")
    tambah((o.pesisir & (h.bps_ikan_laut_ton.fillna(0) > 0)).values, F["bonus_pesisir"], "pesisir, ada tangkapan ikan laut (BPS) +1")
    tambah((h.relief == "Gunung").values, F["penalti_gunung"], "pegunungan -1")
    o["food"] = np.clip(f, 0, None)
    o["food_rincian"] = ["; ".join(x) for x in rinci]

    # PRODUCTION
    Pr = A["production"]
    p = m.map(Pr["dasar_medan"]).fillna(0).astype(int)
    rp = [[f"dasar {x} +{v}"] for x, v in zip(m, p)]
    br = h.relief.map(Pr["bonus_relief"]).fillna(0).astype(int)
    p = p + br
    for i in np.where(br > 0)[0]:
        rp[i].append(f"{h.relief.iloc[i].lower()} +{br.iloc[i]}")
    dens = h.bangunan_ref_per_km2.fillna(0)
    bb = np.zeros(len(h), dtype=int)
    for ambang, v in Pr["bangunan_per_km2"]:
        bb = np.where(dens >= ambang, v, bb)
    p = p + bb
    for i in np.where(bb > 0)[0]:
        rp[i].append(f"bangunan {dens.iloc[i]:.0f}/km2 +{bb[i]}")
    o["production"] = p
    o["production_rincian"] = ["; ".join(x) for x in rp]

    # GOLD: Overture + VIIRS
    G = A["gold"]
    go, gv = h.gold_indeks.fillna(0), h.viirs_indeks.fillna(0)
    ct = G["cahaya_tanpa_usaha"]
    non = (h.viirs_rad_rerata.fillna(0) > ct["viirs_rad_min"]) & (h.usaha_n.fillna(0) <= ct["usaha_maks"])
    o["cahaya_non_usaha"] = np.where(non, gv, 0).round(3)
    gv = gv.where(~non, 0)
    gab = G["bobot_overture"] * go + G["bobot_viirs"] * gv
    o["gold_gabungan"] = gab.round(3)
    o["gold"] = np.floor(G["skala"] * gab + 0.5).astype(int)
    beda = (go - gv)
    o["gold_beda_sumber"] = np.where(beda.abs() >= G["beda_sumber"],
                                     np.where(beda < 0, "terang VIIRS, sedikit usaha Overture", "banyak usaha Overture, redup VIIRS"), "")

    # RISIKO
    R = A["risiko"]
    mean = pd.DataFrame({b: h[f"{b}_mean"].fillna(0) for b in R["bahaya"]})
    pct = pd.DataFrame({b: h[f"{b}_pct_tinggi"].fillna(0) for b in R["bahaya"]})
    lvl_b = pd.DataFrame(0, index=h.index, columns=R["bahaya"])
    lvl_b[mean >= R["rendah"]["mean"]] = 1
    lvl_b[(mean >= R["sedang"]["mean"]) | (pct >= R["sedang"]["pct_tinggi"])] = 2
    lvl_b[(mean >= R["tinggi"]["mean"]) | (pct >= R["tinggi"]["pct_tinggi"])] = 3
    o["risiko"] = lvl_b.max(axis=1)
    o["risiko_label"] = o.risiko.map(dict(enumerate(LEVEL_RISIKO)))
    # bahaya utama = level tertinggi, lalu mean tertinggi
    kunci = lvl_b * 10 + mean
    o["bahaya_utama"] = [NAMA_BAHAYA[k] if l > 0 else "" for k, l in zip(kunci.idxmax(axis=1), o.risiko)]
    o["bahaya_tinggi"] = ["; ".join(NAMA_BAHAYA[b] for b in R["bahaya"] if lvl_b.at[i, b] == 3) for i in h.index]
    o["bahaya_berlapis_n"] = (mean >= R["berlapis_mean"]).sum(axis=1)
    o["risiko_indeks"] = mean.max(axis=1).round(3)
    for b in R["bahaya_info"]:
        o[f"{b}_level"] = np.select([h[f"{b}_mean"].fillna(0) >= R["tinggi"]["mean"],
                                     h[f"{b}_mean"].fillna(0) >= R["sedang"]["mean"],
                                     h[f"{b}_mean"].fillna(0) >= R["rendah"]["mean"]], ["Tinggi", "Sedang", "Rendah"], "Aman")
    o["penduduk_terpapar_tinggi"] = np.where(o.risiko == 3, h.penduduk_2025.fillna(0), 0).round(0)

    # TANDA KUALITAS
    tanda = []
    for i in h.index:
        t = []
        if isinstance(h.catatan.iloc[i], str) and "tepi" in h.catatan.iloc[i]:
            t.append("sel tepi (<25% di dalam kota)")
        if bool(h.perlu_cek_citra.iloc[i]) is True:
            t.append("bangunan perlu cek citra")
        if o.cahaya_non_usaha.iloc[i] > 0:
            t.append("Gold: cahaya malam tanpa usaha (dugaan tambang/galian C/huntap), tidak dihitung")
        if o.gold_beda_sumber.iloc[i]:
            t.append("Gold: " + o.gold_beda_sumber.iloc[i])
        if isinstance(h.kelengkapan_osm.iloc[i], str) and "rendah" in h.kelengkapan_osm.iloc[i]:
            t.append("OSM kurang lengkap")
        tanda.append("; ".join(t))
    o["tanda_kualitas"] = tanda
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hutan", nargs=2, type=int, metavar=("UTAMA", "SISA"))
    a = ap.parse_args()
    if a.hutan:
        ATURAN["hutan_ambang"] = {"utama": a.hutan[0], "sisa": a.hutan[1]}
    h = muat()
    o = skor(h)
    KELUAR.mkdir(parents=True, exist_ok=True)
    o.to_csv(KELUAR / "skor_game_h3_r8.csv", index=False)
    (KELUAR / "aturan_skor.json").write_text(json.dumps(ATURAN, indent=2, ensure_ascii=False))
    ring = {
        "dibuat": "2026-11-26", "skrip": "scripts/build_skor_game.py", "sel": len(o),
        "hutan_ambang": ATURAN["hutan_ambang"],
        "label_kualitas": {"medan": "diturunkan", "relief": "diturunkan", "food": "diturunkan",
                           "production": "diturunkan", "gold": "proksi", "risiko": "diturunkan"},
        "sebaran": {k: o[k].value_counts().sort_index().to_dict() for k in ["medan", "food", "production", "gold", "risiko_label"]},
        "masukan": ["h3/h3_r8_palu.csv", "ekonomi_overture/ekonomi_overture_h3_r8.csv", "viirs/viirs_h3_r8_palu.csv",
                    "worldcover/worldcover_h3_r8_palu.csv", "demnas/demnas_h3_r8_palu.csv",
                    "bangunan_validasi/bangunan_validasi_h3_r8.csv", "penduduk/h3_r8_penduduk.csv",
                    "bps_kecamatan/bps_kecamatan_terbaru.csv"],
    }
    (KELUAR / "_meta.json").write_text(json.dumps(ring, indent=2, ensure_ascii=False, default=int))
    print(json.dumps(ring["sebaran"], indent=1, ensure_ascii=False, default=int))
    return h, o


if __name__ == "__main__":
    main()
