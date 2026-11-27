"""Proksi ekonomi ("Gold") per heksagon H3 res 8 dari POI Overture Maps (tema places).

Pakai:
  python3 scripts/build_overture_gold.py            # agregasi dari data/raw/overture/ yang sudah ada
  python3 scripts/build_overture_gold.py --unduh    # unduh ulang POI dari S3 Overture lalu agregasi
Butuh: pyarrow, geopandas, shapely, pandas, numpy (+ kisi data/processed/h3/h3_r8_palu.geojson)

Metode singkat (rincian di data/processed/ekonomi_overture/README.md):
- POI: semua place Overture yang bbox-nya di dalam kotak batas Kota Palu (+0,01 derajat),
  lalu disaring dengan poligon batas kota InaRISK/BNPB.
- Kelompok: dari taxonomy.hierarchy[0] Overture. "usaha" = belanja, kuliner, jasa & bisnis,
  penginapan, gaya hidup, hiburan, transportasi & otomotif. "layanan_publik" = pemerintahan,
  pendidikan, kesehatan. Sisanya "lainnya" (termasuk tempat ibadah, yang sengaja tidak dirinci).
- Ambang keyakinan: kolom utama memakai confidence >= 0,5. Kolom *_semua tanpa ambang.
- Indeks Gold 0-1 = log(1 + usaha_n) / log(1 + maks usaha_n). Tanpa bobot kategori.
"""
import json, os, sys
import numpy as np, pandas as pd, geopandas as gpd
import pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq
from shapely import from_wkb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = f"{ROOT}/data/raw/overture"
OUT = f"{ROOT}/data/processed/ekonomi_overture"
RILIS = "2026-11-18.0"
CONF = 0.5
os.makedirs(RAW, exist_ok=True); os.makedirs(OUT, exist_ok=True)

kota = gpd.read_file(f"{ROOT}/data/raw/inarisk/batas_kota.geojson").to_crs(4326)
kota_geom = kota.geometry.union_all()

# 1. Unduh (opsional)
if "--unduh" in sys.argv:
    import pyarrow.fs as pfs
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    fs = pfs.S3FileSystem(anonymous=True, region="us-west-2", **({"proxy_options": proxy} if proxy else {}))
    d = ds.dataset(f"overturemaps-us-west-2/release/{RILIS}/theme=places/type=place/", filesystem=fs, format="parquet")
    x0, y0, x1, y1 = kota.total_bounds
    m = 0.01
    f = ((pc.field("bbox", "xmin") >= x0 - m) & (pc.field("bbox", "xmax") <= x1 + m) &
         (pc.field("bbox", "ymin") >= y0 - m) & (pc.field("bbox", "ymax") <= y1 + m))
    pq.write_table(d.to_table(filter=f), f"{RAW}/places_palu_bbox.parquet", compression="zstd")

# 2. POI di dalam kota
t = pq.read_table(f"{RAW}/places_palu_bbox.parquet").to_pandas()
n_bbox = len(t)
g = gpd.GeoDataFrame(t, geometry=from_wkb(t.geometry.values), crs=4326)
g = g[g.within(kota_geom)].copy()

TOP_KE_KELOMPOK = {
    "shopping": "usaha", "food_and_drink": "usaha", "services_and_business": "usaha",
    "lodging": "usaha", "lifestyle_services": "usaha", "arts_and_entertainment": "usaha",
    "travel_and_transportation": "usaha",
    "community_and_government": "layanan_publik", "education": "layanan_publik", "health_care": "layanan_publik",
}
TOP_KE_SUB = {"shopping": "belanja", "food_and_drink": "kuliner", "services_and_business": "jasa",
              "lodging": "penginapan"}
def top(tx):
    h = None if tx is None else tx.get("hierarchy")
    return h[0] if h is not None and len(h) else None
g["kategori_atas"] = g.taxonomy.map(top)
g["kelompok"] = g.kategori_atas.map(TOP_KE_KELOMPOK).fillna("lainnya")
g["sub"] = g.kategori_atas.map(TOP_KE_SUB)
g["nama"] = g.names.map(lambda n: None if n is None else n.get("primary"))
g["lon"], g["lat"] = g.geometry.x, g.geometry.y

# 3. Petakan ke kisi H3 lewat titik (spatial join, sehingga sama persis dengan poligon kisi yang dipotong)
hexes = gpd.read_file(f"{ROOT}/data/processed/h3/h3_r8_palu.geojson")[["h3", "luas_kota_km2", "geometry"]]
g = gpd.sjoin(g, hexes[["h3", "geometry"]], how="left", predicate="within").drop(columns="index_right")
g = g[~g.h3.isna()].drop_duplicates("id")

# Titik untuk peta web (tanpa kelompok "lainnya" yang memuat tempat ibadah dirinci)
pts = g[["id", "nama", "basic_category", "kategori_atas", "kelompok", "confidence", "lon", "lat", "h3"]].copy()
pts.loc[pts.kelompok == "lainnya", ["basic_category", "kategori_atas"]] = None
pts.round({"confidence": 3, "lon": 6, "lat": 6}).to_csv(f"{OUT}/poi_overture_palu.csv", index=False)

# 4. Agregasi
yakin = g[g.confidence >= CONF]
def hitung(df, mask, nama):
    return df[mask(df)].groupby("h3").size().rename(nama)
cols = [
    hitung(yakin, lambda d: d.kelompok.notna(), "poi_n"),
    hitung(yakin, lambda d: d.kelompok == "usaha", "usaha_n"),
    hitung(yakin, lambda d: d["sub"] == "kuliner", "kuliner_n"),
    hitung(yakin, lambda d: d["sub"] == "belanja", "belanja_n"),
    hitung(yakin, lambda d: d["sub"] == "jasa", "jasa_n"),
    hitung(yakin, lambda d: d["sub"] == "penginapan", "penginapan_n"),
    hitung(yakin, lambda d: d.kelompok == "layanan_publik", "layanan_publik_n"),
    hitung(g, lambda d: d.kelompok.notna(), "poi_n_semua"),
    hitung(g, lambda d: d.kelompok == "usaha", "usaha_n_semua"),
]
agg = hexes[["h3", "luas_kota_km2"]].set_index("h3").join(pd.concat(cols, axis=1)).fillna(0)
for c in agg.columns:
    if c.endswith("_n") or c.endswith("_semua"):
        agg[c] = agg[c].astype(int)
agg["usaha_per_km2"] = np.where(agg.luas_kota_km2 > 0, agg.usaha_n / agg.luas_kota_km2, 0).round(1)
mx = agg.usaha_n.max()
agg["gold_indeks"] = (np.log1p(agg.usaha_n) / np.log1p(mx)).round(3) if mx > 0 else 0.0
agg["catatan"] = np.where(agg.luas_kota_km2 < 0.25 * 0.754, "sel tepi: kepadatan tidak stabil", "")
agg = agg.drop(columns="luas_kota_km2").reset_index()
agg.to_csv(f"{OUT}/ekonomi_overture_h3_r8.csv", index=False)

# 5. Cek kewajaran: korelasi dengan bangunan OSM
grid = pd.read_csv(f"{ROOT}/data/processed/h3/h3_r8_palu.csv")[["h3", "bangunan_n", "kecamatan"]]
cek = grid.merge(agg, on="h3")
rho = cek[["usaha_n", "bangunan_n"]].corr(method="spearman").iloc[0, 1]
per_kec = cek.groupby("kecamatan").usaha_n.sum().sort_values(ascending=False)

meta = {
    "dibuat": pd.Timestamp.now().strftime("%Y-%m-%d"),
    "sumber": {
        "dataset": "Overture Maps Foundation, tema places, tipe place",
        "rilis": RILIS,
        "url": f"s3://overturemaps-us-west-2/release/{RILIS}/theme=places/type=place/",
        "lisensi": "CDLA-Permissive-2.0 (atribusi: Overture Maps Foundation; data sumber terutama Meta)",
        "penyedia_record": pd.Series([s["dataset"] for x in g.sources for s in x]).value_counts().to_dict(),
    },
    "poi_dalam_bbox": int(n_bbox),
    "poi_dalam_kota": int(len(g)),
    "poi_confidence_ge_ambang": int(len(yakin)),
    "ambang_confidence": CONF,
    "poi_per_kelompok_yakin": yakin.kelompok.value_counts().to_dict(),
    "sel_dengan_usaha": int((agg.usaha_n > 0).sum()),
    "jumlah_sel": int(len(agg)),
    "spearman_usaha_vs_bangunan_osm": round(float(rho), 3),
    "usaha_per_kecamatan": {k: int(v) for k, v in per_kec.items()},
    "label_kualitas": {"semua kolom": "proksi"},
}
json.dump(meta, open(f"{OUT}/_meta.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(meta, indent=1, ensure_ascii=False))
