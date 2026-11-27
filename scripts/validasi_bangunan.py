"""Validasi kelengkapan bangunan OSM per heksagon H3 res 8 Kota Palu.

Membandingkan jumlah bangunan OSM (kolom bangunan_n di data/processed/h3/) dengan:
- Google Open Buildings v3 (deteksi ML dari citra satelit, independen dari OSM)
- Overture Maps buildings (gabungan OSM + Google + Microsoft ML, sudah dideduplikasi)

Jalankan:
  python scripts/validasi_bangunan.py --unduh   # unduh ulang data pembanding ke data/raw/
  python scripts/validasi_bangunan.py           # hanya olah ulang dari data/raw/
Butuh: pandas geopandas shapely h3 pyarrow (dan s2sphere untuk --unduh).
"""
import argparse, json, os, sys
import numpy as np, pandas as pd, geopandas as gpd, h3, shapely

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, H3DIR = f"{ROOT}/data/raw", f"{ROOT}/data/processed/h3"
OUT = f"{ROOT}/data/processed/bangunan_validasi"
RES = 8
BBOX = (119.74, -0.96, 120.06, -0.64)  # lon_min, lat_min, lon_max, lat_max (batas kota + penyangga)
OVT_RELEASE = "2026-11-18.0"
GOB_TILE = "2d8b"   # sel S2 level 6 yang memuat seluruh Kota Palu
GOB_THR = 0.740     # ambang confidence 85% presisi untuk sel S2 level 4 '2d9' (score_thresholds_s2_level_4.csv)
MIN_REF = 50        # sel dengan < 50 bangunan rujukan tidak diberi bendera (terlalu sedikit untuk rasio)
T_KURANG, T_SEDANG = 0.70, 0.90
LIKUEFAKSI_2018 = ["PETOBO", "BALAROA"]  # kelurahan lokasi likuefaksi 28 Sep 2018 di dalam kota


def unduh():
    import urllib.request, gzip, io
    import pyarrow.fs as pfs, pyarrow.dataset as pds, pyarrow.compute as pc
    os.makedirs(f"{RAW}/google_open_buildings", exist_ok=True)
    os.makedirs(f"{RAW}/overture", exist_ok=True)
    # Google Open Buildings v3, titik (lat, lon, area_in_meters, confidence, plus_code)
    url = f"https://storage.googleapis.com/open-buildings-data/v3/points_s2_level_6_gzip_no_header/{GOB_TILE}_buildings.csv.gz"
    raw = urllib.request.urlopen(url).read()
    g = pd.read_csv(io.BytesIO(gzip.decompress(raw)), header=None,
                    names=["lat", "lon", "area_m2", "confidence", "plus_code"])
    g = g[g.lon.between(BBOX[0], BBOX[2]) & g.lat.between(BBOX[1], BBOX[3])]
    g.to_csv(f"{RAW}/google_open_buildings/gob_v3_palu.csv.gz", index=False)
    # Overture buildings (S3 publik, anonim)
    fs = pfs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=os.environ.get("HTTPS_PROXY"))
    p = f"overturemaps-us-west-2/release/{OVT_RELEASE}/theme=buildings/type=building/"
    files = [f.path for f in fs.get_file_info(pfs.FileSelector(p))]
    F = lambda k: pc.field(("bbox", k))
    flt = (F("xmin") > BBOX[0]) & (F("xmax") < BBOX[2]) & (F("ymin") > BBOX[1]) & (F("ymax") < BBOX[3])
    t = pds.dataset(files, filesystem=fs, format="parquet").to_table(
        columns=["id", "geometry", "sources", "height", "num_floors"], filter=flt).to_pandas()
    geom = gpd.GeoSeries(shapely.from_wkb(t.geometry), crs=4326)
    c = geom.representative_point()
    o = pd.DataFrame({
        "id": t.id, "lat": c.y.round(7), "lon": c.x.round(7),
        "area_m2": geom.to_crs(32750).area.round(1),
        "sumber": [s[0]["dataset"] if len(s) else "" for s in t.sources],
        "record_id": [s[0].get("record_id") for s in t.sources],
        "confidence": [s[0].get("confidence") for s in t.sources],
        "height": t.height, "num_floors": t.num_floors})
    o.to_csv(f"{RAW}/overture/overture_buildings_palu.csv.gz", index=False)
    json.dump(dict(url=url, versi="v3 (citra s.d. 2023)", lisensi="CC BY-4.0 atau ODbL-1.0 (pilih salah satu)",
                   baris_bbox=len(g), bbox=BBOX, ambang_confidence_rilis=0.65),
              open(f"{RAW}/google_open_buildings/_meta.json", "w"), indent=1)
    # nama berkas terpisah agar tidak bertabrakan dengan _meta.json lapisan Overture lain (mis. places)
    json.dump(dict(rilis=OVT_RELEASE, sumber=f"s3://{p}", lisensi="ODbL-1.0", baris_bbox=len(o), bbox=BBOX,
                   catatan="titik = representative_point poligon; sumber = dataset pertama di kolom sources"),
              open(f"{RAW}/overture/_meta_buildings.json", "w"), indent=1)


def ke_sel(df, kota):
    inside = shapely.contains_xy(kota, df.lon.values, df.lat.values)
    d = df[inside]
    return pd.Series([h3.latlng_to_cell(a, b, RES) for a, b in zip(d.lat.values, d.lon.values)], index=d.index)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--unduh", action="store_true")
    if ap.parse_args().unduh:
        unduh()
    kota = gpd.read_file(f"{RAW}/inarisk/batas_kota.geojson").to_crs(4326).union_all()
    shapely.prepare(kota)
    hexes = gpd.read_file(f"{H3DIR}/h3_r8_palu.geojson")[["h3", "luas_kota_km2", "kecamatan", "kelurahan", "bangunan_n", "geometry"]]

    gob = pd.read_csv(f"{RAW}/google_open_buildings/gob_v3_palu.csv.gz")
    ovt = pd.read_csv(f"{RAW}/overture/overture_buildings_palu.csv.gz")
    gob["h3"] = ke_sel(gob, kota); ovt["h3"] = ke_sel(ovt, kota)
    gob, ovt = gob.dropna(subset=["h3"]), ovt.dropna(subset=["h3"])

    cnt = lambda d: hexes["h3"].map(d["h3"].value_counts()).fillna(0).astype(int)
    hexes["gob_n"] = cnt(gob[gob.confidence >= GOB_THR])
    hexes["gob_n_semua"] = cnt(gob)                       # confidence >= 0,65 (ambang rilis)
    hexes["ovt_n"] = cnt(ovt)
    is_osm = ovt.sumber == "OpenStreetMap"
    hexes["ovt_osm_n"] = cnt(ovt[is_osm])
    hexes["ovt_ml_n"] = cnt(ovt[~is_osm])                 # bangunan ML (Google/Microsoft) yang tidak tumpang tindih OSM
    # way OSM yang ada di salinan OSM Overture tetapi tidak ada lagi di snapshot Overpass 26 Nov
    osm_ids = {e["id"] for e in json.load(open(f"{RAW}/osm/osm_bangunan.json"))["elements"]}
    wid = ovt.record_id.where(is_osm).str.extract(r"^w(\d+)@")[0].astype(float)
    hexes["ovt_osm_hilang_n"] = cnt(ovt[is_osm & ~wid.isin(osm_ids)])
    # Rujukan = OSM terbaru + bangunan ML pengisi celah dari Overture
    hexes["bangunan_ref_n"] = hexes["bangunan_n"] + hexes["ovt_ml_n"]
    hexes["bangunan_ref_per_km2"] = (hexes["bangunan_ref_n"] / hexes["luas_kota_km2"].where(hexes["luas_kota_km2"] > 0)).round(1)
    rat = lambda a, b: (a / b.where(b > 0)).round(3)
    hexes["rasio_osm_gob"] = rat(hexes["bangunan_n"], hexes["gob_n"])
    hexes["rasio_osm_ref"] = rat(hexes["bangunan_n"], hexes["bangunan_ref_n"])

    def kelas(r):
        if max(r.gob_n, r.bangunan_ref_n) < MIN_REF:
            return "sedikit bangunan"
        x = min(r.rasio_osm_gob if r.gob_n else 9, r.rasio_osm_ref)
        return "kurang" if x < T_KURANG else ("sedang" if x < T_SEDANG else "lengkap")
    hexes["kelengkapan_osm"] = hexes.apply(kelas, axis=1)
    # Bangunan ML bisa berupa sisa sebelum bencana 2018 (citra lama). Tandai sel "kurang" yang berada di kelurahan
    # likuefaksi 2018, atau yang way OSM-nya banyak hilang sejak salinan OSM Overture (tanda pembersihan oleh pemeta).
    hexes["perlu_cek_citra"] = (hexes.kelengkapan_osm == "kurang") & (
        hexes.kelurahan.isin(LIKUEFAKSI_2018) | (hexes.ovt_osm_hilang_n >= MIN_REF))
    # Bobot yang dianjurkan untuk penduduk: rujukan, kecuali sel perlu cek (pakai OSM yang lebih hati-hati)
    hexes["bangunan_bobot_n"] = np.where(hexes.perlu_cek_citra, hexes.bangunan_n, hexes.bangunan_ref_n)

    os.makedirs(OUT, exist_ok=True)
    cols = ["h3", "kecamatan", "kelurahan", "luas_kota_km2", "bangunan_n", "gob_n", "gob_n_semua", "ovt_n", "ovt_osm_n",
            "ovt_ml_n", "ovt_osm_hilang_n", "bangunan_ref_n", "bangunan_ref_per_km2", "rasio_osm_gob", "rasio_osm_ref",
            "kelengkapan_osm", "perlu_cek_citra", "bangunan_bobot_n"]
    hexes[cols + ["geometry"]].to_file(f"{OUT}/bangunan_validasi_h3_r8.geojson", driver="GeoJSON")
    hexes[cols].to_csv(f"{OUT}/bangunan_validasi_h3_r8.csv", index=False)

    # Ringkasan kota dan per kecamatan
    num = ["bangunan_n", "gob_n", "gob_n_semua", "ovt_n", "ovt_osm_n", "ovt_ml_n", "ovt_osm_hilang_n", "bangunan_ref_n", "bangunan_bobot_n"]
    tot = hexes[num].sum()
    kec = hexes.groupby("kecamatan")[["bangunan_n", "gob_n", "ovt_ml_n", "bangunan_ref_n", "ovt_osm_hilang_n"]].sum()
    kec["rasio_osm_gob"] = (kec.bangunan_n / kec.gob_n).round(3)
    kec["rasio_osm_ref"] = (kec.bangunan_n / kec.bangunan_ref_n).round(3)
    kec["sel_kurang"] = hexes[hexes.kelengkapan_osm == "kurang"].groupby("kecamatan").size().reindex(kec.index).fillna(0).astype(int)
    kec.reset_index().to_csv(f"{OUT}/ringkasan_kecamatan.csv", index=False)
    meta = dict(
        dibuat=pd.Timestamp.now().strftime("%Y-%m-%d"), resolusi_h3=RES, jumlah_sel=len(hexes),
        total=dict((k, int(v)) for k, v in tot.items()),
        rasio_kota=dict(osm_gob=round(tot.bangunan_n / tot.gob_n, 3), osm_gob_semua=round(tot.bangunan_n / tot.gob_n_semua, 3),
                        osm_ref=round(tot.bangunan_n / tot.bangunan_ref_n, 3)),
        sel_per_kelas=hexes.kelengkapan_osm.value_counts().to_dict(),
        bangunan_di_sel_per_kelas=hexes.groupby("kelengkapan_osm").bangunan_ref_n.sum().astype(int).to_dict(),
        sel_perlu_cek_citra=hexes[hexes.perlu_cek_citra].h3.tolist(),
        parameter=dict(gob_confidence_min=GOB_THR, min_bangunan_rujukan=MIN_REF, ambang_kurang=T_KURANG,
                       ambang_sedang=T_SEDANG, kelurahan_likuefaksi_2018=LIKUEFAKSI_2018),
        sumber=dict(osm="data/processed/h3/h3_r8_palu.geojson kolom bangunan_n (snapshot Overpass 2026-11-26)",
                    google_open_buildings="data/raw/google_open_buildings/gob_v3_palu.csv.gz (v3, citra s.d. 2023)",
                    overture=f"data/raw/overture/overture_buildings_palu.csv.gz (rilis {OVT_RELEASE})"),
        label_kualitas=dict(bangunan_n="terukur, tidak lengkap (OSM; ~72% dari rujukan, tidak merata)",
                            gob_n="terukur (deteksi ML)", ovt_n="terukur (gabungan)",
                            bangunan_ref_n="terukur (gabungan OSM + ML)", bangunan_bobot_n="diturunkan",
                            rasio_osm_gob="diturunkan", rasio_osm_ref="diturunkan", kelengkapan_osm="diturunkan",
                            perlu_cek_citra="diturunkan"))
    json.dump(meta, open(f"{OUT}/_meta.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in meta.items() if k != "sel_perlu_cek_citra"}, indent=1, ensure_ascii=False))
    print(len(meta["sel_perlu_cek_citra"]), "sel perlu cek"); print(kec)


if __name__ == "__main__":
    main()
