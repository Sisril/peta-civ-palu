"""Sebar jumlah penduduk Dukcapil per kecamatan ke heksagon H3 res 8 (alokasi dasimetrik
berbobot jumlah bangunan OSM).

Pakai: python3 scripts/build_penduduk_h3.py   (jalankan setelah scripts/build_h3_grid.py)
Butuh: h3>=4, geopandas, shapely, openpyxl, pandas, numpy, matplotlib (pratinjau)

Metode singkat (rincian di data/processed/penduduk/README.md):
- Sumber angka: Satu Data Kota Palu, Dinas Kependudukan dan Pencatatan Sipil, tahun 2025
  (tahun terbaru di file). Hanya tersedia per kecamatan; tidak ada angka per kelurahan.
- Tiap titik tengah bangunan OSM dimasukkan ke kecamatan (batas InaRISK/BNPB) dan ke sel H3.
- Bobot bawaan: bangunan_bobot_n dari lapisan validasi bangunan (OSM + ML Overture); --bobot osm untuk OSM saja.
- Penduduk kecamatan k dibagi rata ke semua bangunan di k: jiwa_per_bangunan_k = P_k / B_k.
  Penduduk sel = jumlah (bangunan sel di kecamatan k x jiwa_per_bangunan_k). Sel tanpa bangunan = 0.
- Total per kecamatan tetap sama dengan angka Dukcapil (sifat pyknophylactic).
- Kelompok umur dan jumlah keluarga dialokasikan dengan bobot yang sama, jadi komposisi umur
  di dalam satu kecamatan dianggap seragam.
"""
import json, os, re, sys
import numpy as np, pandas as pd, geopandas as gpd, h3, openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = f"{ROOT}/data/raw"
SDI = f"{RAW}/sdi/dinas-kependudukan-dan-pencatatan-sipil"
H3DIR = f"{ROOT}/data/processed/h3"
OUT = f"{ROOT}/data/processed/penduduk"
RES, TAHUN, UTM = 8, 2025, "EPSG:32750"
os.makedirs(OUT, exist_ok=True)


# 1. Baca tabel Dukcapil (format SDI: baris 2 = tahun, baris "[72.71.0x] Kecamatan ...")
def read_sdi(fname):
    ws = openpyxl.load_workbook(f"{SDI}/{fname}", data_only=True).active
    rows = [r for r in ws.iter_rows(values_only=True) if any(c is not None for c in r)]
    years = list(rows[1])
    col = years.index(TAHUN)
    col0 = years.index(2021)
    out, cur = [], None
    for r in rows[2:]:
        lab = str(r[0]).strip()
        m = re.match(r"\[(72\.71\.\d\d)\]\s*Kecamatan\s+(.+)", lab)
        if m:
            cur = m.group(2).strip().upper()
            out.append((cur, "total", r[col], r[col0]))
        elif cur and lab.startswith("-"):
            out.append((cur, lab.lstrip("- ").strip(), r[col], r[col0]))
        elif cur is None:
            out.append(("KOTA", "total", r[col], r[col0]))
    return pd.DataFrame(out, columns=["kec", "item", "v", "v2021"])

pop = read_sdi("jumlah-penduduk-menurut-kecamatan.xlsx")
kota_total = int(pop.query("kec=='KOTA'")["v"].iloc[0])
pop = pop.query("kec!='KOTA'").set_index("kec")
kel = read_sdi("jumlah-keluarga.xlsx").query("kec!='KOTA'").set_index("kec")["v"]
umur = read_sdi("jumlah-penduduk-berdasarkan-kecamatan-dan-kelompok-umur.xlsx").query("kec!='KOTA'")
umur_g = umur[umur.item != "total"].copy()
lo = umur_g["item"].str.extract(r"(\d+)")[0].astype(int)  # "> 75" -> 75; "44 - 49" (salah ketik) -> 44
umur_g["grp"] = np.where(lo < 15, "0_14", np.where(lo < 65, "15_64", "65plus"))
umur_k = umur_g.pivot_table(index="kec", columns="grp", values="v", aggfunc="sum")
cek = umur_k.sum(axis=1) - pop["v"]
assert (cek.abs() == 0).all(), f"jumlah kelompok umur tidak cocok: {cek.to_dict()}"
assert pop["v"].sum() == kota_total

kec_tab = pd.DataFrame({"penduduk": pop["v"].astype(int), "penduduk_2021": pop["v2021"].astype(int),
                        "keluarga": kel.astype(int)}).join(umur_k.astype(int).add_prefix("umur_"))
kec_tab["lpp_2021_2025_pct"] = ((kec_tab.penduduk / kec_tab.penduduk_2021) ** (1 / 4) - 1) * 100

# 2. Batas kecamatan InaRISK dan bangunan OSM
kec_poly = gpd.read_file(f"{RAW}/inarisk/batas_kecamatan.geojson").to_crs(4326)[["NAMA_KEC", "geometry"]]
assert set(kec_poly.NAMA_KEC) == set(kec_tab.index), (set(kec_poly.NAMA_KEC), set(kec_tab.index))
osm = json.load(open(f"{RAW}/osm/osm_bangunan.json"))
pts = [(e["center"]["lat"], e["center"]["lon"]) for e in osm["elements"] if "center" in e]
b = gpd.GeoDataFrame({"lat": [p[0] for p in pts], "lon": [p[1] for p in pts]},
                     geometry=gpd.points_from_xy([p[1] for p in pts], [p[0] for p in pts]), crs=4326)
b = gpd.sjoin(b, kec_poly, how="inner", predicate="within").drop(columns="index_right")
b["h3"] = [h3.latlng_to_cell(la, lo_, RES) for la, lo_ in zip(b.lat, b.lon)]

grid = pd.read_csv(f"{H3DIR}/h3_r8_palu.csv")
b = b[b.h3.isin(set(grid.h3))]
kec_tab["bangunan_osm"] = b.NAMA_KEC.value_counts().reindex(kec_tab.index).fillna(0).astype(int)
assert (kec_tab.bangunan_osm > 0).all()
kec_poly_utm = kec_poly.to_crs(UTM).set_index("NAMA_KEC")
kec_tab["luas_bnpb_km2"] = (kec_poly_utm.area / 1e6).reindex(kec_tab.index)

# 3. Bobot bangunan per bagian (sel, kecamatan)
# Bawaan: bangunan_bobot_n dari data/processed/bangunan_validasi (OSM + bangunan ML Overture,
# kecuali sel perlu_cek_citra yang tetap OSM). Pakai --bobot osm untuk bobot OSM saja.
piece = b.groupby(["h3", "NAMA_KEC"]).size().rename("n_osm").reset_index()
VAL = f"{ROOT}/data/processed/bangunan_validasi/bangunan_validasi_h3_r8.csv"
BOBOT = "osm" if "--bobot" in sys.argv and sys.argv[sys.argv.index("--bobot") + 1] == "osm" else "validasi"
if BOBOT == "validasi":
    bobot = pd.read_csv(VAL).set_index("h3")["bangunan_bobot_n"]
    osm_cell = piece.groupby("h3").n_osm.sum()
    # sel ber-OSM: porsi antarkecamatan mengikuti titik OSM, jumlah mengikuti bobot
    piece["n"] = piece.n_osm * piece.h3.map(bobot) / piece.h3.map(osm_cell)
    # sel tanpa OSM tapi ada bangunan ML: masuk ke kecamatan dominan sel (luas terbesar)
    extra = grid[["h3", "kecamatan"]].assign(n=grid.h3.map(bobot).fillna(0))
    extra = extra[(extra.n > 0) & ~extra.h3.isin(osm_cell.index)].rename(columns={"kecamatan": "NAMA_KEC"})
    piece = pd.concat([piece, extra.assign(n_osm=0)], ignore_index=True)
else:
    piece["n"] = piece.n_osm.astype(float)
kec_tab["bangunan_bobot"] = piece.groupby("NAMA_KEC").n.sum().reindex(kec_tab.index)
kec_tab["jiwa_per_bangunan"] = kec_tab.penduduk / kec_tab.bangunan_bobot
piece["w"] = piece.n / piece.NAMA_KEC.map(kec_tab.bangunan_bobot)  # porsi kecamatan
cols = {"penduduk_2025": "penduduk", "keluarga_2025": "keluarga", "penduduk_0_14": "umur_0_14",
        "penduduk_15_64": "umur_15_64", "penduduk_65plus": "umur_65plus"}
for new, src in cols.items():
    piece[new] = piece.w * piece.NAMA_KEC.map(kec_tab[src])
agg = piece.groupby("h3")[list(cols)].sum()
nkec = piece.groupby("h3").NAMA_KEC.nunique()
piece_bobot = piece.groupby("h3").n.sum()
src_kec = piece.sort_values("n", ascending=False).groupby("h3").NAMA_KEC.agg(lambda s: "; ".join(s))

out = grid[["h3", "kecamatan", "kelurahan", "luas_kota_km2", "bangunan_n", "catatan", "lat", "lon"]].copy()
out["bangunan_bobot_n"] = out.h3.map(piece_bobot).fillna(0).round(0).astype(int)
out = out.join(agg, on="h3")
for c in cols:
    out[c] = out[c].fillna(0.0)
out["kecamatan_sumber"] = out.h3.map(src_kec).fillna("")
out["jiwa_per_km2"] = np.where(out.luas_kota_km2 > 0, out.penduduk_2025 / out.luas_kota_km2, 0.0)
out["catatan"] = out.catatan.fillna("")
out.loc[out.h3.map(nkec).fillna(0) > 1, "catatan"] = out.catatan.where(out.catatan == "", out.catatan + "; ") + \
    "sel lintas kecamatan"
# Bulatkan untuk tampilan; kolom *_2025 desimal disimpan agar total tetap persis
out["penduduk_2025_bulat"] = out.penduduk_2025.round().astype(int)
for c in list(cols) + ["jiwa_per_km2"]:
    out[c] = out[c].round(2 if c != "jiwa_per_km2" else 1)

# Cek: total per kecamatan dan kota
tot_k = piece.groupby("NAMA_KEC").penduduk_2025.sum()
assert np.allclose(tot_k.reindex(kec_tab.index), kec_tab.penduduk), "total kecamatan tidak terjaga"
assert abs(out.penduduk_2025.sum() - kota_total) < 1

out = out[["h3", "kecamatan", "kelurahan", "kecamatan_sumber", "luas_kota_km2", "bangunan_n", "bangunan_bobot_n",
           "penduduk_2025", "penduduk_2025_bulat", "jiwa_per_km2", "keluarga_2025",
           "penduduk_0_14", "penduduk_15_64", "penduduk_65plus", "catatan", "lat", "lon"]]
out.to_csv(f"{OUT}/h3_r8_penduduk.csv", index=False)
hexgeo = gpd.read_file(f"{H3DIR}/h3_r8_palu.geojson")[["h3", "geometry"]]
gout = hexgeo.merge(out, on="h3", how="right")
gout.to_file(f"{OUT}/h3_r8_penduduk.geojson", driver="GeoJSON")

kec_out = kec_tab.reset_index().rename(columns={"kec": "kecamatan"})
kec_out["jiwa_per_bangunan"] = kec_out.jiwa_per_bangunan.round(2)
kec_out["bangunan_bobot"] = kec_out.bangunan_bobot.round(0).astype(int)
kec_out["lpp_2021_2025_pct"] = kec_out.lpp_2021_2025_pct.round(2)
kec_out["luas_bnpb_km2"] = kec_out.luas_bnpb_km2.round(2)
kec_out.to_csv(f"{OUT}/penduduk_kecamatan_2025.csv", index=False)

# 4. Pratinjau
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(13, 8))
    gout.plot(column="penduduk_2025", cmap="YlOrRd", legend=True, ax=ax[0], edgecolor="#999", linewidth=0.2,
              legend_kwds={"label": "jiwa per heksagon (2025)", "shrink": 0.6})
    gout.assign(d=np.log10(gout.jiwa_per_km2.clip(lower=1))).plot(
        column="d", cmap="viridis", legend=True, ax=ax[1], edgecolor="#999", linewidth=0.2,
        legend_kwds={"label": "log10 jiwa/km2", "shrink": 0.6})
    for a in ax:
        kec_poly.boundary.plot(ax=a, color="k", linewidth=0.6); a.set_axis_off()
    ax[0].set_title("Penduduk per heksagon (diturunkan)"); ax[1].set_title("Kepadatan (jiwa/km2, skala log)")
    fig.suptitle("Dukcapil 2025 per kecamatan, disebar dengan bobot bangunan " + ("OSM + ML Overture" if BOBOT == "validasi" else "OSM"))
    fig.tight_layout(); fig.savefig(f"{OUT}/pratinjau_penduduk_h3.png", dpi=110)
except ImportError:
    pass

meta = dict(
    dibuat="2026-11-26", resolusi_h3=RES, jumlah_sel=len(out), tahun_data=TAHUN,
    total_penduduk=kota_total, total_keluarga=int(kec_tab.keluarga.sum()),
    sel_berpenduduk=int((out.penduduk_2025 > 0).sum()),
    metode="dasimetrik per (sel x kecamatan); total kecamatan terjaga",
    bobot=("bangunan_bobot_n dari data/processed/bangunan_validasi (OSM + ML Overture; sel perlu_cek_citra = OSM)" if BOBOT == "validasi" else "titik tengah bangunan OSM"),
    sumber=dict(
        penduduk=f"{os.path.relpath(SDI, ROOT)}/jumlah-penduduk-menurut-kecamatan.xlsx (Dukcapil via Satu Data Kota Palu)",
        keluarga=f"{os.path.relpath(SDI, ROOT)}/jumlah-keluarga.xlsx",
        umur=f"{os.path.relpath(SDI, ROOT)}/jumlah-penduduk-berdasarkan-kecamatan-dan-kelompok-umur.xlsx",
        batas="data/raw/inarisk/batas_kecamatan.geojson (BNPB)",
        bobot=dict(file="data/raw/osm/osm_bangunan.json", timestamp_osm=osm["osm3s"]["timestamp_osm_base"],
                   lisensi="ODbL", bangunan_dipakai=int(len(b))),
        kisi="data/processed/h3/h3_r8_palu.csv"),
    jiwa_per_bangunan=kec_tab.jiwa_per_bangunan.round(2).to_dict(),
    label_kualitas={"penduduk_2025, keluarga_2025, penduduk_*umur*, jiwa_per_km2": "diturunkan",
                    "penduduk_kecamatan_2025.csv (angka Dukcapil)": "terukur (administratif, per kecamatan)"})
json.dump(meta, open(f"{OUT}/_meta.json", "w"), indent=1, ensure_ascii=False)
print(kec_out.to_string())
print(json.dumps({k: meta[k] for k in ["total_penduduk", "sel_berpenduduk", "jumlah_sel"]}))
print(out.sort_values("penduduk_2025", ascending=False).head(10)[["h3", "kelurahan", "bangunan_n", "penduduk_2025", "jiwa_per_km2"]].to_string())
print(out.jiwa_per_km2.describe())
