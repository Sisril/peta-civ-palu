"""Agregasikan DEMNAS (BIG, ~8 m) ke kisi H3 res 8 Kota Palu: elevasi, lereng, relief.

Pakai: python3 scripts/build_demnas_h3.py
Butuh: h3>=4, rasterio, geopandas, numpy, pandas; 9 ubin DEMNAS di data/raw/demnas/
       (diunduh manual dari https://tanahair.indonesia.go.id/portal-web/unduh/demnas, perlu akun Ina-Geoportal)
       dan data/processed/h3/h3_r8_palu.geojson.

Langkah:
1. Gabungkan 9 ubin (0,125 x 0,125 derajat, 0,27 detik busur, float32, nodata NaN, tanpa CRS tertulis;
   dianggap EPSG:4326) lalu potong ke kotak batas kota + 0,005 derajat.
2. Lereng (derajat) dihitung dari gradien beda hingga terpusat. Ukuran piksel diubah ke meter:
   dx = res * 111320 * cos(lat), dy = res * 110574.
3. Tiap piksel yang titik tengahnya di dalam batas kota BNPB dipetakan ke sel H3 lewat titik tengahnya
   (cara yang sama dengan build_h3_grid.py dan build_worldcover_h3.py).
4. Per sel: statistik elevasi dan lereng, lalu kelas relief game (Datar/Bukit/Gunung).
Keluaran di data/processed/demnas/.
"""
import glob, json, os
import numpy as np, pandas as pd, geopandas as gpd, h3, rasterio
from rasterio.merge import merge
from rasterio.features import geometry_mask
from shapely.geometry import mapping

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = f"{ROOT}/data/raw/demnas"
OUT = f"{ROOT}/data/processed/demnas"
RES = 8
os.makedirs(OUT, exist_ok=True)

kota = gpd.read_file(f"{ROOT}/data/raw/inarisk/batas_kota.geojson").to_crs(4326)
kota_geom = kota.geometry.union_all()
minx, miny, maxx, maxy = kota_geom.bounds

# 1. Mosaik dan potong
tiles = sorted(glob.glob(f"{RAW}/DEMNAS_*_v1.0.tif"))
srcs = [rasterio.open(p) for p in tiles]
pad = 0.005
dem, tr = merge(srcs, bounds=(minx - pad, miny - pad, maxx + pad, maxy + pad), nodata=np.nan)
dem = dem[0].astype("float64")
res = srcs[0].res[0]
for s in srcs: s.close()

# 2. Lereng
lat_c = (miny + maxy) / 2
dx = res * 111320 * np.cos(np.radians(lat_c)); dy = res * 110574
gy, gx = np.gradient(dem, dy, dx)
lereng = np.degrees(np.arctan(np.hypot(gx, gy)))

# 3. Piksel -> sel H3
hexes = gpd.read_file(f"{ROOT}/data/processed/h3/h3_r8_palu.geojson")[["h3", "geometry"]]
inside = geometry_mask([mapping(kota_geom)], out_shape=dem.shape, transform=tr, invert=True)
inside &= np.isfinite(dem)
rows, cols = np.nonzero(inside)
xs, ys = rasterio.transform.xy(tr, rows, cols)
cells = np.array([h3.latlng_to_cell(y, x, RES) for x, y in zip(xs, ys)])
df = pd.DataFrame({"h3": cells, "z": dem[rows, cols], "s": lereng[rows, cols]})
df = df[df["h3"].isin(set(hexes["h3"]))]
df = df[np.isfinite(df["s"])]

# 4. Statistik per sel
g = df.groupby("h3")
st = pd.DataFrame({
    "dem_n_piksel": g.size(),
    "elev_min_m": g["z"].min(), "elev_rerata_m": g["z"].mean(), "elev_median_m": g["z"].median(),
    "elev_maks_m": g["z"].max(),
    "elev_p05_m": g["z"].quantile(0.05), "elev_p95_m": g["z"].quantile(0.95),
    "lereng_rerata_deg": g["s"].mean(), "lereng_p90_deg": g["s"].quantile(0.90),
    "lereng_pct_gt15": g["s"].apply(lambda v: (v > 15).mean() * 100),
    "lereng_pct_gt30": g["s"].apply(lambda v: (v > 30).mean() * 100),
})
st["relief_m"] = st["elev_p95_m"] - st["elev_p05_m"]
out = pd.DataFrame({"h3": hexes["h3"]}).set_index("h3").join(st)
out["dem_n_piksel"] = out["dem_n_piksel"].fillna(0).astype(int)


def relief(row):
    """Kelas relief game (lihat README). Atribut di atas medan WorldCover, bukan pengganti."""
    if row["dem_n_piksel"] == 0:
        return None
    if row["elev_rerata_m"] >= 1000 or (row["lereng_rerata_deg"] >= 25 and row["relief_m"] >= 300):
        return "Gunung"
    if row["lereng_rerata_deg"] >= 10 or row["relief_m"] >= 100:
        return "Bukit"
    return "Datar"


out["relief"] = out.apply(relief, axis=1)
out["catatan_dem"] = np.where(out["dem_n_piksel"] < 1500, "sedikit piksel (sel tepi)", "")
for c in [c for c in out.columns if c.endswith("_m") or c.endswith("_deg") or "_pct_" in c]:
    out[c] = out[c].round(1)
out = out.reset_index()
out.to_csv(f"{OUT}/demnas_h3_r8_palu.csv", index=False)

# Sel dengan medan WorldCover untuk ringkasan silang
wc = pd.read_csv(f"{ROOT}/data/processed/worldcover/worldcover_h3_r8_palu.csv")[["h3", "medan"]]
x = out.merge(wc, on="h3", how="left")
silang = pd.crosstab(x["medan"], x["relief"])

meta = dict(
    dibuat="2026-11-26", resolusi_h3=RES, jumlah_sel=int(len(out)),
    sumber=dict(produk="DEMNAS v1.0 (Badan Informasi Geospasial)",
                portal="https://tanahair.indonesia.go.id/portal-web/unduh/demnas",
                ubin=[os.path.basename(p) for p in tiles], resolusi_derajat=res,
                resolusi_m_kira=round(res * 111320, 1),
                piksel_dalam_kota=int(len(df)),
                catatan="file tanpa CRS tertulis, dianggap EPSG:4326; tinggi terhadap geoid (EGM2008 menurut metadata portal)"),
    elevasi_kota=dict(min=round(float(df.z.min()), 1), median=round(float(df.z.median()), 1),
                      maks=round(float(df.z.max()), 1)),
    jumlah_sel_per_relief={k: int(v) for k, v in out["relief"].value_counts().items()},
    silang_medan_relief={m: {k: int(v) for k, v in r.items() if v} for m, r in silang.iterrows()},
    label_kualitas={"elev_*, lereng_*, relief_m": "terukur (lereng: diturunkan dari DEM)",
                    "relief": "diturunkan"})
json.dump(meta, open(f"{OUT}/_meta.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(meta, indent=1, ensure_ascii=False))
print(out.describe().T.round(1).to_string())
