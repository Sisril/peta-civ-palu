"""Agregasikan ESA WorldCover 10 m v200 (2021) ke kisi H3 res 8 Kota Palu.

Pakai: python3 scripts/build_worldcover_h3.py
Butuh: h3>=4, rasterio, geopandas, numpy, pandas; dan data/processed/h3/h3_r8_palu.geojson

Langkah:
1. Jika potongan raster Palu belum ada, unduh dua ubin 3x3 derajat (S03E117, S03E120) dari
   bucket publik ESA, gabungkan, potong ke kotak batas kota + 0,01 derajat, simpan sebagai
   data/raw/worldcover/worldcover_2021_v200_palu.tif. Ubin penuh tidak disimpan.
2. Tiap piksel 10 m yang titik tengahnya di dalam batas kota (BNPB) dipetakan ke sel H3
   lewat titik tengahnya (cara yang sama dengan raster bahaya di build_h3_grid.py).
3. Per sel: persen piksel tiap kelas (wc_pct_<kelas>), kelas dominan, dan jenis medan game.
   Di khatulistiwa luas piksel 0,0000833 derajat hampir seragam (~85,7 m2), jadi persen
   piksel = persen luas.
Keluaran di data/processed/worldcover/ (tabel terpisah, digabung ke kisi lewat kolom h3).
"""
import json, os, tempfile, urllib.request
import numpy as np, pandas as pd, geopandas as gpd, h3, rasterio
from rasterio.merge import merge
from rasterio.features import geometry_mask
from shapely.geometry import mapping

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = f"{ROOT}/data/raw/worldcover"
OUT = f"{ROOT}/data/processed/worldcover"
CLIP = f"{RAW}/worldcover_2021_v200_palu.tif"
URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{}_Map.tif"
TILES = ["S03E117", "S03E120"]
RES = 8
os.makedirs(RAW, exist_ok=True); os.makedirs(OUT, exist_ok=True)

# Kelas WorldCover v200 -> (kode kolom, nama Indonesia)
KELAS = {10: ("pohon", "Tutupan pohon"), 20: ("semak", "Semak belukar"), 30: ("rumput", "Padang rumput"),
         40: ("pertanian", "Lahan pertanian"), 50: ("terbangun", "Lahan terbangun"),
         60: ("terbuka", "Lahan terbuka/vegetasi jarang"), 70: ("salju", "Salju dan es"),
         80: ("air", "Badan air permanen"), 90: ("lahan_basah", "Lahan basah herba"),
         95: ("mangrove", "Mangrove"), 100: ("lumut", "Lumut dan lichen")}

kota = gpd.read_file(f"{ROOT}/data/raw/inarisk/batas_kota.geojson").to_crs(4326)
kota_geom = kota.geometry.union_all()

# 1. Unduh dan potong
if not os.path.exists(CLIP):
    minx, miny, maxx, maxy = kota_geom.bounds
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for t in TILES:
            p = f"{tmp}/{t}.tif"; urllib.request.urlretrieve(URL.format(t), p); paths.append(p)
        srcs = [rasterio.open(p) for p in paths]
        arr, tr = merge(srcs, bounds=(minx - 0.01, miny - 0.01, maxx + 0.01, maxy + 0.01))
        prof = srcs[0].profile
        prof.update(height=arr.shape[1], width=arr.shape[2], transform=tr, compress="deflate", tiled=True)
        with rasterio.open(CLIP, "w", **prof) as dst:
            dst.write(arr)
        for s in srcs: s.close()

# 2. Piksel -> sel H3
hexes = gpd.read_file(f"{ROOT}/data/processed/h3/h3_r8_palu.geojson")[["h3", "luas_kota_km2", "geometry"]]
with rasterio.open(CLIP) as r:
    a = r.read(1); tr = r.transform; nd = r.nodata
inside = geometry_mask([mapping(kota_geom)], out_shape=a.shape, transform=tr, invert=True)
rows, cols = np.nonzero(inside)
xs, ys = rasterio.transform.xy(tr, rows, cols)
pix_cell = np.array([h3.latlng_to_cell(y, x, RES) for x, y in zip(xs, ys)])
v = a[rows, cols]
df = pd.DataFrame({"h3": pix_cell, "k": v})
df = df[df["h3"].isin(set(hexes["h3"])) & (df["k"] != (nd if nd is not None else 0)) & (df["k"] != 0)]

# 3. Persen per kelas, dominan, medan
ct = pd.crosstab(df["h3"], df["k"])
pct = ct.div(ct.sum(axis=1), axis=0) * 100
out = pd.DataFrame({"h3": hexes["h3"]}).set_index("h3")
out["wc_n_piksel"] = ct.sum(axis=1).reindex(out.index).fillna(0).astype(int)
present = [k for k in KELAS if k in pct.columns]
for k in KELAS:
    out[f"wc_pct_{KELAS[k][0]}"] = (pct[k] if k in pct.columns else 0.0)
    out[f"wc_pct_{KELAS[k][0]}"] = out[f"wc_pct_{KELAS[k][0]}"].reindex(out.index).round(1)
# buang kolom kelas yang nol di seluruh kota (salju, lumut)
zero = [c for c in out.columns if c.startswith("wc_pct_") and out[c].fillna(0).eq(0).all()]
out = out.drop(columns=zero)
dom = pct.idxmax(axis=1)
out["wc_kelas_dominan"] = dom.reindex(out.index).map(lambda k: KELAS[int(k)][1] if pd.notna(k) else None)
out["wc_pct_dominan"] = pct.max(axis=1).reindex(out.index).round(1)

def p(row, name):
    v = row.get(f"wc_pct_{name}", 0.0)
    return 0.0 if pd.isna(v) else v

def medan(row):
    """Aturan medan game (urutan penting; lihat README)."""
    if row["wc_n_piksel"] == 0:
        return None
    if p(row, "terbangun") >= 40: return "Kota"
    if p(row, "air") >= 50: return "Perairan"
    if p(row, "mangrove") + p(row, "lahan_basah") >= 30: return "Rawa pesisir"
    if p(row, "pohon") >= 50: return "Hutan"
    if p(row, "pertanian") >= 30: return "Ladang"
    if p(row, "terbangun") >= 15: return "Pinggiran kota"
    if p(row, "terbuka") >= 30: return "Tanah gersang"
    if p(row, "semak") + p(row, "rumput") >= 50: return "Sabana"
    if p(row, "pohon") >= 30: return "Hutan"
    return "Campuran"

out["medan"] = out.apply(medan, axis=1)
out["catatan_wc"] = np.where(out["wc_n_piksel"] < 1000, "sedikit piksel (sel tepi)", "")
out = out.reset_index()
out.to_csv(f"{OUT}/worldcover_h3_r8_palu.csv", index=False)

# ringkasan untuk _meta.json
tot = df["k"].value_counts()
kota_pct = {KELAS[int(k)][1]: round(float(n / tot.sum() * 100), 2) for k, n in tot.items()}
meta = dict(
    dibuat="2026-11-26", resolusi_h3=RES, jumlah_sel=int(len(out)),
    sumber=dict(produk="ESA WorldCover 10 m 2021 v200", ubin=TILES, url=URL.format("<ubin>"),
                lisensi="CC BY 4.0", file_potongan=os.path.relpath(CLIP, ROOT),
                piksel_dalam_kota=int(len(df))),
    persen_kelas_seluruh_kota=dict(sorted(kota_pct.items(), key=lambda x: -x[1])),
    jumlah_sel_per_medan={k: int(v) for k, v in out["medan"].value_counts().items()},
    label_kualitas={"wc_pct_*": "terukur", "wc_kelas_dominan": "diturunkan", "medan": "diturunkan"})
json.dump(meta, open(f"{OUT}/_meta.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(meta, indent=1, ensure_ascii=False))
