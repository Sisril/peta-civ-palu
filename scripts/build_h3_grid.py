"""Bangun kisi H3 resolusi 8 untuk Kota Palu, lalu agregasikan raster bahaya InaRISK
dan jumlah/kepadatan bangunan OSM ke setiap heksagon.

Pakai: python3 scripts/build_h3_grid.py
Butuh: h3>=4, rasterio, geopandas, shapely, numpy, pandas

Metode singkat (rincian di data/processed/h3/README.md):
- Kisi: semua sel H3 res 8 yang bersinggungan dengan batas Kota Palu (InaRISK/BNPB),
  lalu dipotong dengan batas kota. Luas dihitung di UTM 50S (EPSG:32750).
- Bahaya: tiap piksel 100 m yang titik tengahnya di dalam batas kota dipetakan ke sel H3
  lewat titik tengahnya. Piksel nodata di dalam kota dianggap 0 (di luar zona bahaya).
  Statistik per sel: rerata, maksimum, dan persen piksel kelas tinggi (>= 0,667).
- Bangunan: titik tengah way building=* OSM dihitung per sel; kepadatan = jumlah / luas
  daratan sel di dalam kota (km2).
"""
import json, os, glob
import numpy as np, pandas as pd, geopandas as gpd, h3, rasterio
from rasterio.features import geometry_mask
from shapely.geometry import shape, Polygon, mapping

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = f"{ROOT}/data/raw"
OUT = f"{ROOT}/data/processed/h3"
RES = 8
UTM = "EPSG:32750"
T_SEDANG, T_TINGGI = 0.334, 0.667  # ambang kelas indeks bahaya BNPB (rendah/sedang/tinggi)
os.makedirs(OUT, exist_ok=True)

# 1. Batas
kota = gpd.read_file(f"{RAW}/inarisk/batas_kota.geojson").to_crs(4326)
kota_geom = kota.geometry.union_all()
kel = gpd.read_file(f"{RAW}/inarisk/batas_kelurahan.geojson").to_crs(4326)[["NAMA_KEC", "NAMA_KEL", "KODE_DESA_", "geometry"]]

# 2. Kisi H3
def to_h3shape(g):
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    return h3.LatLngMultiPoly(*[h3.LatLngPoly([(y, x) for x, y in p.exterior.coords],
                                              *[[(y, x) for x, y in r.coords] for r in p.interiors]) for p in polys])
cells = sorted(h3.h3shape_to_cells_experimental(to_h3shape(kota_geom), RES, contain="overlap"))
hexes = gpd.GeoDataFrame({"h3": cells},
                         geometry=[Polygon([(lng, lat) for lat, lng in h3.cell_to_boundary(c)]) for c in cells], crs=4326)
hexes_utm = hexes.to_crs(UTM)
kota_utm = kota.to_crs(UTM).geometry.union_all()
hexes["luas_sel_km2"] = hexes_utm.area / 1e6
hexes["luas_kota_km2"] = hexes_utm.intersection(kota_utm).area / 1e6
hexes = hexes[hexes["luas_kota_km2"] > 1e-4].reset_index(drop=True)
hexes["frac_dalam_kota"] = hexes["luas_kota_km2"] / hexes["luas_sel_km2"]

# Kelurahan/kecamatan dominan (luas terbesar)
inter = gpd.overlay(hexes[["h3", "geometry"]].to_crs(UTM), kel.to_crs(UTM), how="intersection", keep_geom_type=True)
inter["a"] = inter.area
dom = inter.sort_values("a", ascending=False).drop_duplicates("h3").set_index("h3")
hexes["kecamatan"] = hexes["h3"].map(dom["NAMA_KEC"])
hexes["kelurahan"] = hexes["h3"].map(dom["NAMA_KEL"])
hexes["kode_kelurahan"] = hexes["h3"].map(dom["KODE_DESA_"]).astype("Int64")

# 3. Raster bahaya
cell_set = set(hexes["h3"])
meta_hazard = {}
first = True
for f in sorted(glob.glob(f"{RAW}/inarisk/bahaya_*.tif")):
    name = os.path.basename(f)[:-4].replace("bahaya_", "")
    with rasterio.open(f) as r:
        a = r.read(1).astype("float64"); nd = r.nodata; tr = r.transform
        if first:  # peta piksel -> sel H3 dihitung sekali (semua raster satu grid)
            inside = geometry_mask([mapping(kota_geom)], out_shape=a.shape, transform=tr, invert=True)
            rows, cols = np.nonzero(inside)
            xs, ys = rasterio.transform.xy(tr, rows, cols)
            pix_cell = np.array([h3.latlng_to_cell(y, x, RES) for x, y in zip(xs, ys)])
            keep = np.isin(pix_cell, list(cell_set))
            rows, cols, pix_cell = rows[keep], cols[keep], pix_cell[keep]
            shape0, first = a.shape, False
        assert a.shape == shape0
    v = a[rows, cols]
    valid = v != nd
    v0 = np.where(valid, v, 0.0)
    df = pd.DataFrame({"h3": pix_cell, "v": v0, "valid": valid, "tinggi": valid & (v0 >= T_TINGGI)})
    g = df.groupby("h3").agg(n=("v", "size"), mean=("v", "mean"), max=("v", "max"),
                             n_valid=("valid", "sum"), n_tinggi=("tinggi", "sum"))
    hexes[f"{name}_mean"] = hexes["h3"].map(g["mean"]).round(4)
    hexes[f"{name}_max"] = hexes["h3"].map(g["max"]).round(4)
    hexes[f"{name}_pct_tinggi"] = (hexes["h3"].map(g["n_tinggi"] / g["n"]) * 100).round(1)
    meta_hazard[name] = dict(file=os.path.relpath(f, ROOT), piksel_kota=int(len(v)), piksel_bernilai=int(valid.sum()))
hexes["n_piksel_100m"] = hexes["h3"].map(pd.Series(pix_cell).value_counts()).fillna(0).astype(int)

# 4. Bangunan OSM
osm = json.load(open(f"{RAW}/osm/osm_bangunan.json"))
pts = [(e["center"]["lat"], e["center"]["lon"]) for e in osm["elements"] if "center" in e]
bpts = gpd.GeoSeries(gpd.points_from_xy([p[1] for p in pts], [p[0] for p in pts]), crs=4326)
in_kota = bpts.within(kota_geom).values
bcell = pd.Series([h3.latlng_to_cell(la, lo, RES) for (la, lo), k in zip(pts, in_kota) if k])
bc = bcell.value_counts()
hexes["bangunan_n"] = hexes["h3"].map(bc).fillna(0).astype(int)
hexes["bangunan_per_km2"] = (hexes["bangunan_n"] / hexes["luas_kota_km2"]).round(1)
# sel yang sebagian kecil di dalam kota punya penyebut kecil -> tandai
hexes["catatan"] = np.where(hexes["frac_dalam_kota"] < 0.25, "sel tepi: <25% luas di dalam kota", "")

# 5. Tulis
for c in ["luas_sel_km2", "luas_kota_km2", "frac_dalam_kota"]:
    hexes[c] = hexes[c].round(4)
hexes["lat"] = [h3.cell_to_latlng(c)[0] for c in hexes["h3"]]
hexes["lon"] = [h3.cell_to_latlng(c)[1] for c in hexes["h3"]]
hexes.to_file(f"{OUT}/h3_r8_palu.geojson", driver="GeoJSON")
hexes.drop(columns="geometry").to_csv(f"{OUT}/h3_r8_palu.csv", index=False)
meta = dict(
    dibuat="2026-11-26", resolusi_h3=RES, jumlah_sel=len(hexes),
    luas_kota_km2=round(float(hexes["luas_kota_km2"].sum()), 2),
    sumber=dict(batas="data/raw/inarisk/batas_kota.geojson (BNPB)", bahaya=meta_hazard,
                bangunan=dict(file="data/raw/osm/osm_bangunan.json", timestamp_osm=osm["osm3s"]["timestamp_osm_base"],
                              lisensi="ODbL", objek_total=len(pts), objek_dalam_kota=int(in_kota.sum()))),
    statistik_bahaya="rerata, maksimum, % piksel >= 0.667; nodata di dalam kota = 0",
    label_kualitas={"bahaya_*": "diturunkan", "bangunan_n": "terukur (kelengkapan OSM belum divalidasi)",
                    "bangunan_per_km2": "diturunkan"})
json.dump(meta, open(f"{OUT}/_meta.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(meta, indent=1, ensure_ascii=False))
