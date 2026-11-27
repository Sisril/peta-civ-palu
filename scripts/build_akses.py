"""Akses layanan per heksagon: jangkauan Bus Trans Palu dan jarak ke fasilitas dasar.

Tindak lanjut evaluasi perspektif (27 Nov 2026), kelompok 1.

Masukan
- data/processed/h3/h3_r8_palu.csv dan data/processed/penduduk/h3_r8_penduduk.csv
- data/raw/overture/overture_buildings_palu.csv.gz (bangunan OSM + ML; titik pusat)
- data/processed/transpalu/rute_transpalu_2026.geojson
- data/raw/osm/osm_fasilitas.json (snapshot Overpass 26 Nov) dan
  data/processed/ekonomi_overture/poi_overture_palu.csv (confidence >= 0,5)

Cara
- Koordinat diproyeksikan sederhana ke meter (equirectangular di lintang -0,9; galat < 0,1% untuk Palu).
- Jangkauan bus: bangunan yang berada <= 500 m dari garis rute mana pun. Karena penduduk tiap sel
  disebar menurut bangunan, warga "terjangkau" = penduduk sel x pangsa bangunan terjangkau.
  500 m = jarak jalan kaki ~6-7 menit, ambang yang lazim dipakai untuk halte bus. Catatan: rute
  bukan halte; jarak ke halte sebenarnya bisa lebih jauh.
- Jarak ke fasilitas: median jarak garis lurus dari bangunan di sel ke fasilitas terdekat per jenis.

Keluaran: data/processed/akses/akses_h3_r8.csv, fasilitas_layanan.geojson, _meta.json
"""
import gzip
import json
import math
import re
from pathlib import Path

import h3
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from shapely import contains_xy
from shapely.geometry import LineString
from shapely.ops import unary_union

AKAR = Path(__file__).resolve().parents[1]
P = AKAR / "data" / "processed"
KELUAR = P / "akses"
LAT0 = -0.9
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110574
BUS_M = 500


def xy(lon, lat):
    return np.asarray(lon) * KX, np.asarray(lat) * KY


def titik_osm(e):
    if "lat" in e:
        return float(e["lon"]), float(e["lat"])
    c = e.get("center")
    if c is None:
        return None
    if not isinstance(c, dict):
        c = json.loads(str(c).replace("'", '"'))
    return float(c["lon"]), float(c["lat"])


KANTOR_RE = re.compile(r"kantor (lurah|kelurahan|camat|kecamatan)|^kelurahan |^kecamatan |kantor desa", re.I)


def fasilitas():
    out = []
    d = json.loads((AKAR / "data/raw/osm/osm_fasilitas.json").read_text())
    for e in d["elements"]:
        t = e.get("tags", {})
        a, nama = t.get("amenity"), t.get("name", "")
        k = None
        if a in ("hospital", "clinic", "doctors") or t.get("healthcare"):
            k = "kesehatan"
        elif a == "school":
            k = "sekolah"
        elif a == "fuel":
            k = "spbu"
        elif t.get("leisure") in ("park", "garden") or t.get("landuse") == "village_green":
            k = "taman"
        elif (t.get("office") == "government" or a == "townhall") and KANTOR_RE.search(nama):
            k = "kantor"
        if not k:
            continue
        p = titik_osm(e)
        if p:
            out.append({"jenis": k, "nama": nama, "lon": p[0], "lat": p[1], "sumber": "OSM"})
    po = pd.read_csv(P / "ekonomi_overture/poi_overture_palu.csv")
    po = po[po.confidence >= 0.5]
    cat = po.basic_category.astype(str)
    peta = {"kesehatan": cat.isin(["hospital", "clinic", "health"]) | po.nama.str.contains("puskesmas|rumah sakit|klinik", case=False, na=False),
            "sekolah": cat.isin(["elementary_school", "middle_school", "high_school"]),
            "spbu": cat.eq("gas_station") | po.nama.str.contains("spbu|pertamina", case=False, na=False),
            "kantor": po.nama.map(lambda n: bool(KANTOR_RE.search(str(n))))}
    for k, m in peta.items():
        for r in po[m].itertuples():
            out.append({"jenis": k, "nama": r.nama, "lon": r.lon, "lat": r.lat, "sumber": "Overture"})
    f = pd.DataFrame(out)
    f = f[~((f.jenis == "spbu") & f.nama.str.contains("DPPU|SPBE|Aviation", case=False, na=False))]
    # buang duplikat: jenis sama dalam 60 m (utamakan OSM)
    f = f.sort_values("sumber", key=lambda s: s.ne("OSM")).reset_index(drop=True)
    x, y = xy(f.lon, f.lat)
    simpan = np.ones(len(f), bool)
    for k in f.jenis.unique():
        idx = np.where(f.jenis == k)[0]
        tr = cKDTree(np.c_[x[idx], y[idx]])
        for a, b in sorted(tr.query_pairs(60)):
            if simpan[idx[a]]:
                simpan[idx[b]] = False
    f = f[simpan].reset_index(drop=True)
    # jenjang sekolah dari nama
    def jenjang(n):
        n = str(n).upper()
        for j, pola in [("SD", r"\bSD|\bMI\b|SEKOLAH DASAR|ELEMENTARY"), ("SMP", r"\bSMP|\bMTS|SEKOLAH MENENGAH PERTAMA|JUNIOR"),
                        ("SMA/SMK", r"\bSMA|\bSMK|\bMA\b|SEKOLAH MENENGAH ATAS|HIGH SCHOOL")]:
            if re.search(pola, n):
                return j
        return ""
    f["jenjang"] = np.where(f.jenis == "sekolah", f.nama.map(jenjang), "")
    return f


def main():
    KELUAR.mkdir(parents=True, exist_ok=True)
    g = pd.read_csv(P / "h3/h3_r8_palu.csv")[["h3", "kecamatan", "kelurahan"]]
    pend = pd.read_csv(P / "penduduk/h3_r8_penduduk.csv")[["h3", "penduduk_2025"]]
    g = g.merge(pend, on="h3", how="left")
    sel = set(g.h3)

    with gzip.open(AKAR / "data/raw/overture/overture_buildings_palu.csv.gz", "rt") as fh:
        b = pd.read_csv(fh, usecols=["lat", "lon"])
    b["h3"] = [h3.latlng_to_cell(a, o, 8) for a, o in zip(b.lat, b.lon)]
    b = b[b.h3.isin(sel)].reset_index(drop=True)
    bx, by = xy(b.lon, b.lat)

    # jangkauan bus
    rute = json.loads((P / "transpalu/rute_transpalu_2026.geojson").read_text())
    garis = [LineString(np.c_[xy(*np.array(f["geometry"]["coordinates"]).T)]) for f in rute["features"]]
    semua = unary_union(garis)
    zona = semua.buffer(BUS_M)
    b["dekat_bus"] = contains_xy(zona, bx, by)
    # jarak tiap bangunan ke rute (sampel titik rute tiap 25 m, cukup teliti untuk median)
    pts = []
    for ln in garis:
        n = max(2, int(ln.length / 25))
        pts += [ln.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, n)]
    b["jarak_bus"] = cKDTree(np.array(pts)).query(np.c_[bx, by])[0]

    f = fasilitas()
    fx, fy = xy(f.lon, f.lat)
    for k in ["kesehatan", "sekolah", "kantor", "taman", "spbu"]:
        m = (f.jenis == k).values
        b["jarak_" + k] = cKDTree(np.c_[fx[m], fy[m]]).query(np.c_[bx, by])[0]

    agg = b.groupby("h3").agg(n_bangunan=("lat", "size"), bus_pct_500=("dekat_bus", "mean"),
                              bus_jarak_m=("jarak_bus", "median"),
                              **{f"{k}_jarak_m": (f"jarak_{k}", "median") for k in ["kesehatan", "sekolah", "kantor", "taman", "spbu"]})
    o = g.merge(agg, on="h3", how="left")
    # sel tanpa bangunan: pakai pusat sel
    kosong = o.n_bangunan.isna()
    if kosong.any():
        cl = np.array([h3.cell_to_latlng(x) for x in o.h3[kosong]])
        cx, cy = xy(cl[:, 1], cl[:, 0])
        o.loc[kosong, "bus_jarak_m"] = cKDTree(np.array(pts)).query(np.c_[cx, cy])[0]
        o.loc[kosong, "bus_pct_500"] = (o.loc[kosong, "bus_jarak_m"] <= BUS_M).astype(float)
        for k in ["kesehatan", "sekolah", "kantor", "taman", "spbu"]:
            m = (f.jenis == k).values
            o.loc[kosong, f"{k}_jarak_m"] = cKDTree(np.c_[fx[m], fy[m]]).query(np.c_[cx, cy])[0]
        o.loc[kosong, "n_bangunan"] = 0
    pop = o.penduduk_2025.fillna(0)
    o["pop_dekat_bus"] = (pop * o.bus_pct_500).round(0)
    o["pop_jauh_bus"] = (pop - o.pop_dekat_bus).round(0)
    for c in [c for c in o.columns if c.endswith("_jarak_m")]:
        o[c] = o[c].round(0)
    o["bus_pct_500"] = (100 * o.bus_pct_500).round(1)
    o = o.drop(columns=["penduduk_2025"])
    o.to_csv(KELUAR / "akses_h3_r8.csv", index=False)

    fc = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(r.lon, 6), round(r.lat, 6)]},
         "properties": {"jenis": r.jenis, "nama": r.nama, "jenjang": r.jenjang, "sumber": r.sumber}} for r in f.itertuples()]}
    (KELUAR / "fasilitas_layanan.geojson").write_text(json.dumps(fc, ensure_ascii=False))

    tot = pop.sum()
    meta = {"dibuat": "2026-11-27", "skrip": "scripts/build_akses.py", "label": "diturunkan",
            "ambang_bus_m": BUS_M, "bangunan_n": int(len(b)),
            "warga_dekat_bus": int(o.pop_dekat_bus.sum()), "warga_jauh_bus": int(o.pop_jauh_bus.sum()),
            "pct_warga_dekat_bus": round(100 * o.pop_dekat_bus.sum() / tot, 1),
            "fasilitas": f.groupby(["jenis", "sumber"]).size().unstack(fill_value=0).to_dict("index"),
            "jenjang_sekolah": f[f.jenis == "sekolah"].jenjang.replace("", "tidak terbaca").value_counts().to_dict()}
    (KELUAR / "_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(json.dumps(meta, ensure_ascii=False, indent=1))
    kec = o.assign(pop=pop).groupby("kecamatan")[["pop", "pop_dekat_bus", "pop_jauh_bus"]].sum()
    kec["pct_dekat"] = (100 * kec.pop_dekat_bus / kec["pop"]).round(1)
    print(kec)


if __name__ == "__main__":
    main()
