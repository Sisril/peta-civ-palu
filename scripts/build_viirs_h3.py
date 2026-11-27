"""Agregasikan cahaya malam VIIRS Black Marble tahunan (VNP46A4, 2025) ke kisi H3 res 8 Kota Palu.

Pakai: python3 scripts/build_viirs_h3.py [folder_h5]
Butuh: h3>=4, h5py, rasterio, geopandas, numpy, pandas; data/processed/h3/h3_r8_palu.geojson.
Masukan: dua ubin VNP46A4.A2025001.h29v09/h30v09 (*.h5, ~80 MB per ubin) dari
  https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/5200/VNP46A4/2025/001/ (perlu akun NASA Earthdata).
  Ubin penuh tidak disimpan di folder proyek; potongan Palu disimpan di data/raw/viirs/.

Langkah:
1. Baca lapisan AllAngle_Composite_Snow_Free (radiansi nW/cm2/sr), _Num, _Quality dari kedua ubin
   (grid 15 detik busur, ~463 m), gabungkan, potong ke kotak batas kota + 0,02 derajat, simpan GeoTIFF 3 pita.
2. Satu piksel VIIRS (~0,21 km2) lebih besar dari seperempat sel H3 (~0,75 km2), jadi titik tengah piksel saja
   terlalu kasar. Tiap piksel dipecah 10x10 sub-piksel (nearest) dan tiap sub-piksel di dalam batas kota
   dipetakan ke sel H3 lewat titik tengahnya. Hasilnya rerata berbobot luas.
3. Per sel: radiansi rerata, maks, jumlah (radiansi x luas), indeks 0-1 skala log, dan mutu.
Keluaran di data/processed/viirs/.
"""
import glob, json, os, sys
import numpy as np, pandas as pd, geopandas as gpd, h3, h5py, rasterio
from rasterio.transform import from_origin
from rasterio.features import geometry_mask
from shapely.geometry import mapping

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H5DIR = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/data/raw/viirs"
RAW = f"{ROOT}/data/raw/viirs"; OUT = f"{ROOT}/data/processed/viirs"
CLIP = f"{RAW}/vnp46a4_2025_palu.tif"
RES = 8; PX = 15 / 3600; SUB = 10
G = "HDFEOS/GRIDS/VIIRS_Grid_DNB_2d/Data Fields/"
os.makedirs(RAW, exist_ok=True); os.makedirs(OUT, exist_ok=True)

kota = gpd.read_file(f"{ROOT}/data/raw/inarisk/batas_kota.geojson").to_crs(4326)
kota_geom = kota.geometry.union_all()
minx, miny, maxx, maxy = kota_geom.bounds
pad = 0.02

# 1. Baca dan potong
if not os.path.exists(CLIP):
    files = sorted(glob.glob(f"{H5DIR}/VNP46A4.A2025001.h*v09.*.h5"))
    assert len(files) == 2, files
    # kanvas potongan di grid VIIRS global (asal -180, 90)
    c0 = int(np.floor((minx - pad + 180) / PX)); c1 = int(np.ceil((maxx + pad + 180) / PX))
    r0 = int(np.floor((90 - (maxy + pad)) / PX)); r1 = int(np.ceil((90 - (miny - pad)) / PX))
    bands = {k: np.full((r1 - r0, c1 - c0), fill, dt) for k, fill, dt in
             [("rad", np.nan, "float32"), ("num", 0, "uint16"), ("q", 255, "uint8")]}
    for f in files:
        with h5py.File(f) as h:
            W = float(h.attrs["WestBoundingCoord"]); N = float(h.attrs["NorthBoundingCoord"])
            tc0 = int(round((W + 180) / PX)); tr0 = int(round((90 - N) / PX))
            a, b = max(r0, tr0), min(r1, tr0 + 2400); c, d = max(c0, tc0), min(c1, tc0 + 2400)
            if a >= b or c >= d: continue
            sl = (slice(a - tr0, b - tr0), slice(c - tc0, d - tc0)); dst = (slice(a - r0, b - r0), slice(c - c0, d - c0))
            rad = h[G + "AllAngle_Composite_Snow_Free"][sl].astype("float32")
            rad[rad == -999.9] = np.nan; rad[rad < -999] = np.nan
            bands["rad"][dst] = rad
            bands["num"][dst] = h[G + "AllAngle_Composite_Snow_Free_Num"][sl]
            bands["q"][dst] = h[G + "AllAngle_Composite_Snow_Free_Quality"][sl]
    tr = from_origin(-180 + c0 * PX, 90 - r0 * PX, PX, PX)
    prof = dict(driver="GTiff", height=r1 - r0, width=c1 - c0, count=3, dtype="float32", crs="EPSG:4326",
                transform=tr, nodata=np.nan, compress="deflate")
    with rasterio.open(CLIP, "w", **prof) as dst:
        dst.write(bands["rad"], 1); dst.write(bands["num"].astype("float32"), 2); dst.write(bands["q"].astype("float32"), 3)
        dst.set_band_description(1, "AllAngle_Composite_Snow_Free radiance nW/cm2/sr")
        dst.set_band_description(2, "AllAngle_Composite_Snow_Free_Num")
        dst.set_band_description(3, "AllAngle_Composite_Snow_Free_Quality")

with rasterio.open(CLIP) as r:
    rad, num, q = r.read(1), r.read(2), r.read(3); tr = r.transform

# 2. Sub-piksel -> sel H3
radS = np.kron(rad, np.ones((SUB, SUB), "float32")); qS = np.kron(q, np.ones((SUB, SUB), "float32"))
numS = np.kron(num, np.ones((SUB, SUB), "float32"))
trS = tr * rasterio.Affine.scale(1 / SUB)
inside = geometry_mask([mapping(kota_geom)], out_shape=radS.shape, transform=trS, invert=True)
rows, cols = np.nonzero(inside)
xs, ys = rasterio.transform.xy(trS, rows, cols)
hexes = gpd.read_file(f"{ROOT}/data/processed/h3/h3_r8_palu.geojson")[["h3", "luas_kota_km2"]]
cells = np.array([h3.latlng_to_cell(y, x, RES) for x, y in zip(xs, ys)])
df = pd.DataFrame({"h3": cells, "rad": radS[rows, cols], "q": qS[rows, cols], "num": numS[rows, cols]})
df = df[df["h3"].isin(set(hexes["h3"]))]

# 3. Statistik per sel
g = df.groupby("h3")
st = pd.DataFrame({
    "viirs_n_subpiksel": g.size(),
    "viirs_rad_rerata": g["rad"].mean(),
    "viirs_rad_maks": g["rad"].max(),
    "viirs_pct_mutu_baik": g["q"].apply(lambda v: (v == 0).mean() * 100),
    "viirs_obs_median": g["num"].median(),
})
out = hexes.set_index("h3").join(st)
# jumlah cahaya: radiansi rerata x luas sel di dalam kota (nW/cm2/sr x km2), mirip "sum of lights"
out["viirs_rad_jumlah"] = out["viirs_rad_rerata"] * out["luas_kota_km2"]
lr = np.log1p(out["viirs_rad_rerata"].clip(lower=0))
out["viirs_indeks"] = lr / lr.max()
out["catatan_viirs"] = np.where(out["viirs_n_subpiksel"].fillna(0) < 100, "sedikit sub-piksel (sel tepi)", "")
out = out.drop(columns=["luas_kota_km2"])
for c in ["viirs_rad_rerata", "viirs_rad_maks", "viirs_rad_jumlah"]: out[c] = out[c].round(2)
for c in ["viirs_indeks"]: out[c] = out[c].round(3)
for c in ["viirs_pct_mutu_baik"]: out[c] = out[c].round(1)
out = out.reset_index()
out.to_csv(f"{OUT}/viirs_h3_r8_palu.csv", index=False)

# Cek kewajaran terhadap proksi lain
ek = pd.read_csv(f"{ROOT}/data/processed/ekonomi_overture/ekonomi_overture_h3_r8.csv")[["h3", "usaha_n"]]
bv = pd.read_csv(f"{ROOT}/data/processed/bangunan_validasi/bangunan_validasi_h3_r8.csv")[["h3", "bangunan_ref_n"]]
wc = pd.read_csv(f"{ROOT}/data/processed/worldcover/worldcover_h3_r8_palu.csv")[["h3", "wc_pct_terbangun"]]
x = out.merge(ek, on="h3").merge(bv, on="h3").merge(wc, on="h3")
kor = {c: round(float(x[["viirs_rad_rerata", c]].corr("spearman").iloc[0, 1]), 2)
       for c in ["usaha_n", "bangunan_ref_n", "wc_pct_terbangun"]}
inq = (rad[np.isfinite(rad)])
meta = dict(
    dibuat="2026-11-26", resolusi_h3=RES, jumlah_sel=int(len(out)),
    sumber=dict(produk="NASA Black Marble VNP46A4 Collection 2 (002), komposit tahunan 2025",
                lapisan="AllAngle_Composite_Snow_Free", satuan="nW/cm2/sr",
                ubin=["h29v09", "h30v09"],
                url="https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/5200/VNP46A4/2025/001/",
                diunduh="2026-11-26 lewat Chrome pengguna (akun NASA Earthdata)",
                file_potongan=os.path.relpath(CLIP, ROOT), resolusi="15 detik busur (~463 m)",
                subpiksel_per_piksel=SUB * SUB, subpiksel_dalam_kota=int(len(df))),
    radiansi_kota=dict(rerata=round(float(df.rad.mean()), 2), median=round(float(df.rad.median()), 2),
                       maks=round(float(df.rad.max()), 2)),
    spearman_viirs_rad_rerata_vs=kor,
    label_kualitas={"viirs_rad_*": "terukur (radiansi satelit)", "viirs_indeks": "proksi (aktivitas ekonomi / Gold)"})
json.dump(meta, open(f"{OUT}/_meta.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(meta, indent=1, ensure_ascii=False))
print(out.describe().T.round(2).to_string())
