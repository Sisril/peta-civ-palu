"""Bangun purwarupa peta web Peta Civ Palu (satu file HTML mandiri, data tertanam).

v2 (27 Nov 2026): tampilan gim strategi penuh: laut Teluk Palu dan wilayah luar kota sebagai
latar, jalan dan sungai OSM, ikon fasilitas, spanduk kelurahan, bayangan relief, peta mini.

Pakai:  python scripts/build_prototipe_web.py
Hasil:  web/peta_civ_palu.html
Butuh:  pandas, numpy, h3>=4, rasterio (untuk laut dari WorldCover)
"""
import json
import math
import re
from pathlib import Path

import h3
import numpy as np
import pandas as pd

import build_skor_game as sg

AKAR = Path(__file__).resolve().parents[1]
TEMPLATE = AKAR / "web" / "src" / "peta_civ_palu.template.html"
KELUAR = AKAR / "web" / "peta_civ_palu.html"
OSM = AKAR / "data" / "raw" / "osm"
WC_TIF = AKAR / "data" / "raw" / "worldcover" / "worldcover_2021_v200_palu.tif"
BAHAYA = ["banjir", "banjir_bandang", "cuaca_ekstrim", "gelombang_ekstrim_dan_abrasi",
          "likuefaksi", "tanah_longsor", "tsunami"]
CINCIN_K = 6          # lebar latar di luar kota, dalam langkah heksagon
JALAN_KELAS = {"trunk": 1, "trunk_link": 1, "primary": 1, "primary_link": 1, "secondary": 2,
               "secondary_link": 2, "tertiary": 3, "tertiary_link": 3}
FASILITAS = {"hospital": "kesehatan", "university": "kampus", "college": "kampus",
             "marketplace": "pasar", "bus_station": "terminal"}


def bersih(v, nd=None):
    if isinstance(v, (np.bool_, bool)):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, (float, np.floating)):
        if math.isnan(v):
            return None
        if nd is not None:
            v = round(float(v), nd)
            return int(v) if v == int(v) else v
        return float(v)
    return v


def kolom(s, nd=None):
    return [bersih(x, nd) for x in s.tolist()]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def sederhana(pts, tol=0.00012):
    """Douglas-Peucker sederhana pada daftar [lng, lat]."""
    if len(pts) < 3:
        return pts
    if len(pts) > 3 and np.allclose(pts[0], pts[-1]):
        # cincin tertutup: titik awal = titik akhir, jadi garis acuan nol dan semua titik terbuang.
        # Belah di titik terjauh dari titik awal, sederhanakan kedua belahan.
        a0 = np.array(pts[0])
        far = int(np.argmax([np.hypot(*(np.array(p) - a0)) for p in pts[1:-1]])) + 1
        return sederhana(pts[:far + 1], tol)[:-1] + sederhana(pts[far:], tol)
    a, b = np.array(pts[0]), np.array(pts[-1])
    ab = b - a
    n = np.hypot(*ab) or 1e-12
    d = [abs(ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) / n for p in pts[1:-1]]
    i = int(np.argmax(d)) + 1
    if d[i - 1] > tol:
        return sederhana(pts[:i + 1], tol)[:-1] + sederhana(pts[i:], tol)
    return [pts[0], pts[-1]]


def garis(path, filt, tol):
    d = json.loads(path.read_text())
    out = []
    for e in d["elements"]:
        t = e.get("tags", {})
        k = filt(t)
        if k is None or "geometry" not in e:
            continue
        pts = [[g["lon"], g["lat"]] for g in e["geometry"] if g]
        pts = [[round(x, 5), round(y, 5)] for x, y in sederhana(pts, tol)]
        if len(pts) >= 2:
            out.append({"k": k, "n": t.get("name", ""), "p": pts})
    return out


def batas(path, nama_prop):
    g = json.loads(Path(path).read_text())
    out = []
    for f in g["features"]:
        geom = f["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            pts = sederhana([list(p[:2]) for p in poly[0]], 0.00008)
            out.append({"n": f["properties"].get(nama_prop, ""), "p": [[round(x, 5), round(y, 5)] for x, y in pts]})
    return out


def hillshade(h):
    """Bayangan relief per heksagon dari bidang miring yang dicocokkan ke elevasi tetangga.
    Cahaya dari barat laut (seperti peta topografi). Hasil -1..1."""
    elev = dict(zip(h.h3, h.elev_rerata_m))
    out = []
    for c in h.h3:
        lat0, lng0 = h3.cell_to_latlng(c)
        rows, z = [], []
        for n in h3.grid_disk(c, 1):
            if n in elev and not pd.isna(elev[n]):
                la, ln = h3.cell_to_latlng(n)
                rows.append([(ln - lng0) * 111.32, (la - lat0) * 110.57, 1.0])
                z.append(elev[n])
        if len(z) < 4:
            out.append(0.0)
            continue
        (gx, gy, _), *_ = np.linalg.lstsq(np.array(rows), np.array(z), rcond=None)  # m per km
        # normal permukaan dan cahaya dari barat laut, ketinggian 45 derajat
        nx, ny, nz = -gx / 1000, -gy / 1000, 1.0
        L = np.array([-1, 1, 1.414]) / 2.0
        s = (nx * L[0] + ny * L[1] + nz * L[2]) / math.sqrt(nx * nx + ny * ny + nz * nz)
        out.append(round(float((s - 0.707) * 3), 3))
    return np.clip(out, -1, 1)


def cincin(kota):
    """Heksagon latar di luar kota: Laut (air WorldCover >= 50%) atau Darat luar kota."""
    import rasterio
    kota = set(kota)
    sel = set()
    for c in kota:
        sel |= set(h3.grid_disk(c, CINCIN_K))
    sel -= kota
    sel = sorted(sel)
    src = rasterio.open(WC_TIF)
    b = src.bounds
    hasil = []
    for c in sel:
        bnd = h3.cell_to_boundary(c)
        lat0, lng0 = h3.cell_to_latlng(c)
        titik = [(lng0, lat0)] + [(lng0 + f * (ln - lng0), lat0 + f * (la - lat0)) for la, ln in bnd for f in (0.4, 0.8)]
        dalam = [(x, y) for x, y in titik if b.left < x < b.right and b.bottom < y < b.top]
        if len(dalam) < len(titik) * 0.6:
            jenis = None
        else:
            v = [x[0] for x in src.sample(dalam)]
            jenis = "laut" if sum(1 for x in v if x == 80) >= 0.5 * len(v) else "darat"
        hasil.append((c, jenis))
    # sel di luar cakupan raster: laut bila sebagian besar tetangganya laut (Teluk Palu ke utara)
    tahu = {c: j for c, j in hasil if j}
    for _ in range(4):
        for c, j in hasil:
            if tahu.get(c):
                continue
            nb = [tahu.get(n) for n in h3.grid_ring(c, 1) if tahu.get(n)]
            if nb:
                tahu[c] = "laut" if nb.count("laut") > len(nb) / 2 else "darat"
    return [{"h3": c, "j": tahu.get(c, "darat"),
             "g": [[round(ln, 5), round(la, 5)] for la, ln in h3.cell_to_boundary(c)]} for c, _ in hasil]


def fasilitas():
    out = []
    d = json.loads((OSM / "osm_fasilitas.json").read_text())
    for e in d["elements"]:
        t = e.get("tags", {})
        k = FASILITAS.get(t.get("amenity"))
        if not k:
            continue
        if "lat" in e:
            lat, lon = float(e["lat"]), float(e["lon"])
        elif "center" in e:
            cc = e["center"] if isinstance(e["center"], dict) else json.loads(e["center"].replace("'", '"'))
            lat, lon = float(cc["lat"]), float(cc["lon"])
        else:
            continue
        out.append({"k": k, "n": t.get("name") or {"kesehatan": "Fasilitas kesehatan", "kampus": "Kampus",
                                                    "pasar": "Pasar", "terminal": "Terminal"}[k],
                    "p": [round(lon, 5), round(lat, 5)]})
    d = json.loads((OSM / "osm_transport.json").read_text())
    for e in d["elements"]:
        t = e.get("tags", {})
        if t.get("aeroway") == "aerodrome":
            cc = e["center"] if isinstance(e["center"], dict) else json.loads(e["center"].replace("'", '"'))
            out.append({"k": "bandara", "n": t.get("name", "Bandara"), "p": [round(float(cc["lon"]), 5), round(float(cc["lat"]), 5)]})
    lay = json.loads((AKAR / "data/processed/akses/fasilitas_layanan.geojson").read_text())
    for f in lay["features"]:
        pr = f["properties"]
        if pr["jenis"] == "kesehatan" and any(x in (pr["nama"] or "").lower() for x in ["rumah sakit", "rsu", "rs "]) and pr["sumber"] == "OSM":
            continue   # rumah sakit OSM sudah masuk dari amenity=hospital
        nm = pr["nama"] or {"kesehatan": "Fasilitas kesehatan", "sekolah": "Sekolah", "kantor": "Kantor kelurahan/kecamatan",
                            "taman": "Taman", "spbu": "SPBU"}[pr["jenis"]]
        k = pr["jenis"] if pr["jenis"] != "kesehatan" else "klinik"
        out.append({"k": k, "n": nm + (f" ({pr['jenjang']})" if pr.get("jenjang") else ""), "p": [round(v, 5) for v in f["geometry"]["coordinates"]],
                    "s": pr["sumber"]})
    # buang duplikat nama yang berdekatan
    lihat, uniq = set(), []
    for f in out:
        key = (f["n"], round(f["p"][0], 2), round(f["p"][1], 2))
        if key not in lihat:
            lihat.add(key); uniq.append(f)
    return uniq


def transit():
    """Rute Bus Trans Palu 2026 (hasil scripts/build_transpalu.py), disederhanakan untuk web."""
    d = AKAR / "data/processed/transpalu"
    if not (d / "rute_transpalu_2026.geojson").exists():
        return None
    g = json.loads((d / "rute_transpalu_2026.geojson").read_text())
    t = json.loads((d / "titik_poster_transpalu_2026.geojson").read_text())
    rute = []
    for f in g["features"]:
        pr = f["properties"]
        pts = [[round(x, 5), round(y, 5)] for x, y in sederhana(f["geometry"]["coordinates"], 0.00006)]
        rute.append({"k": pr["koridor"], "r": pr["rute"], "a": pr["arah"], "w": pr["warna"],
                     "km": pr["panjang_km"], "u": pr["urutan_poster"], "p": pts})
    titik = [{"n": f["properties"]["nama"], "s": f["properties"]["sumber_lokasi"], "k": f["properties"]["koridor"],
              "p": [round(v, 5) for v in f["geometry"]["coordinates"]]} for f in t["features"]]
    return {"rute": rute, "titik": titik,
            "sumber": "Poster Rute Terbaru Bus Trans Palu 2026 (Pemkot Palu); jalur dicocokkan ke jaringan jalan OSM"}


def bobot_kelurahan(h):
    """Matriks bobot luas sel x kelurahan dari batas resmi (InaRISK/Kemendagri, 46 kelurahan).

    Sebelumnya kelurahan = pemilik irisan terbesar tiap sel, sehingga kelurahan kecil (Siranindi)
    tidak punya sel sama sekali. Sekarang setiap angka kelurahan = jumlah nilai sel x pangsa luas
    sel (bagian dalam kota) yang jatuh di kelurahan itu."""
    from shapely.geometry import Polygon, shape
    from shapely.ops import unary_union
    g = json.loads((AKAR / "data/raw/inarisk/batas_kelurahan.geojson").read_text())
    kel = [(f["properties"]["NAMA_KEL"], f["properties"]["NAMA_KEC"], shape(f["geometry"]).buffer(0)) for f in g["features"]]
    kota = unary_union([k[2] for k in kel])
    W = np.zeros((len(h), len(kel)))
    for i, c in enumerate(h.h3):
        poly = Polygon([(lng, lat) for lat, lng in h3.cell_to_boundary(c)])
        dalam = poly.intersection(kota).area
        if dalam <= 0:
            continue
        for j, (_, _, kp) in enumerate(kel):
            if poly.intersects(kp):
                W[i, j] = poly.intersection(kp).area / dalam
    return kel, W


def kelurahan(h, o):
    kel, W = bobot_kelurahan(h)
    v = pd.DataFrame({"pop": h.penduduk_2025.fillna(0), "food": o.food, "prod": o.production, "gold": o.gold,
                      "usaha": h.usaha_n.fillna(0), "luas": h.luas_kota_km2.fillna(0),
                      "tinggi": (o.risiko == 3) * h.penduduk_2025.fillna(0),
                      "u65": h.penduduk_65plus.fillna(0), "u0": h.penduduk_0_14.fillna(0), "kk": h.keluarga_2025.fillna(0),
                      "b_ref": h.bangunan_ref_n.fillna(0), "kuliner": h.kuliner_n.fillna(0), "belanja": h.belanja_n.fillna(0),
                      "jasa": h.jasa_n.fillna(0), "inap": h.penginapan_n.fillna(0),
                      "pop_jauh_bus": h.pop_jauh_bus.fillna(0) if "pop_jauh_bus" in h else 0})
    a = pd.DataFrame(W.T @ v.values, columns=v.columns)
    a.insert(0, "kel", [k[0] for k in kel]); a.insert(1, "kec", [k[1] for k in kel])
    a["n"] = W.sum(axis=0)
    for k in ["food", "prod", "gold"]:
        a[k + "_rel"] = (a[k] / a.n).rank(pct=True)
    def spes(r):
        if r["pop"] < 500:
            return "alam"
        rel = {"food": r.food_rel, "prod": r.prod_rel, "gold": r.gold_rel}
        return max(rel, key=rel.get)
    a["spes"] = a.apply(spes, axis=1)
    a["rank_pop"] = a["pop"].rank(ascending=False, method="min").astype(int)
    a["rank_usaha"] = a["usaha"].rank(ascending=False, method="min").astype(int)
    for k in ["gold", "food", "prod"]:   # per petak, supaya kelurahan luas tidak otomatis juara
        a["rank_" + k] = (a[k] / a.n).rank(ascending=False, method="min").astype(int)
    a["tinggi_pct"] = np.where(a["pop"] > 0, 100 * a.tinggi / a["pop"].replace(0, np.nan), 0)
    a["bus_pct"] = np.where(a["pop"] > 0, 100 * (1 - a.pop_jauh_bus / a["pop"].replace(0, np.nan)), 0)
    a["slug"] = a.kel.map(slug)
    rec = [{k: bersih(val, 1) for k, val in r.items()} for r in a.to_dict("records")]
    for j, r in enumerate(rec):
        w = W[:, j]
        sel = np.where(w >= 0.25)[0]
        if len(sel) == 0:
            sel = np.where(w >= 0.02)[0]
        r["cells"] = [int(i) for i in sel]
        r["w"] = [round(float(w[i]), 3) for i in sel]
        kp = kel[j][2]
        lp = kp.representative_point()
        # letak spanduk: pusat bangunan terbanyak di kelurahan bila ada, kalau tidak titik wakil poligon
        if r["pop"] and r["pop"] > 0:
            best = max(sel, key=lambda i: w[i] * (h.penduduk_2025.fillna(0).iloc[i]))
            la, ln = h3.cell_to_latlng(h.h3.iloc[best])
            from shapely.geometry import Point
            if not kp.contains(Point(ln, la)):
                ln, la = lp.x, lp.y
        else:
            ln, la = lp.x, lp.y
        r["lbl"] = [round(ln, 5), round(la, 5)]
        polys = list(kp.geoms) if kp.geom_type == "MultiPolygon" else [kp]
        r["geo"] = [[[round(x, 5), round(y, 5)] for x, y in sederhana([list(c) for c in pp.exterior.coords], 0.00005)]
                    for pp in polys if pp.area > 1e-7]
    return rec


def main():
    h = sg.muat()
    osm = pd.read_csv(sg.P / "bangunan_validasi" / "bangunan_validasi_h3_r8.csv")[["h3", "bangunan_n"]]
    h = h.drop(columns=["bangunan_n"]).merge(osm, on="h3", how="left")
    o = sg.skor(h)
    ak = pd.read_csv(sg.P / "akses" / "akses_h3_r8.csv").drop(columns=["kecamatan", "kelurahan"])
    h = h.merge(ak, on="h3", how="left")

    c = {
        "h3": kolom(h.h3), "kec": kolom(h.kecamatan), "kel": kolom(h.kelurahan), "kel_slug": [slug(x) for x in h.kelurahan],
        "frac": kolom(h.frac_dalam_kota, 3), "luas": kolom(h.luas_kota_km2, 3),
        "medan": kolom(o.medan), "medan_game": kolom(o.medan_game), "relief": kolom(o.relief), "pesisir": kolom(o.pesisir),
        "food": kolom(o.food), "food_r": kolom(o.food_rincian), "prod": kolom(o.production), "prod_r": kolom(o.production_rincian),
        "gold": kolom(o.gold), "gold_gab": kolom(o.gold_gabungan, 3), "gold_beda": kolom(o.gold_beda_sumber),
        "risk": kolom(o.risiko), "bahaya_utama": kolom(o.bahaya_utama), "bahaya_tinggi": kolom(o.bahaya_tinggi),
        "berlapis": kolom(o.bahaya_berlapis_n), "risk_idx": kolom(o.risiko_indeks, 3),
        "cuaca_lvl": kolom(o.cuaca_ekstrim_level), "terpapar": kolom(o.penduduk_terpapar_tinggi, 0),
        "tanda": kolom(o.tanda_kualitas),
        "pop": kolom(h.penduduk_2025, 0), "jiwa_km2": kolom(h.jiwa_per_km2, 0), "kk": kolom(h.keluarga_2025, 0),
        "u0": kolom(h.penduduk_0_14, 0), "u15": kolom(h.penduduk_15_64, 0), "u65": kolom(h.penduduk_65plus, 0),
        "b_osm": kolom(h.bangunan_n), "b_ref": kolom(h.bangunan_ref_n), "b_km2": kolom(h.bangunan_ref_per_km2, 0),
        "b_rasio": kolom(h.rasio_osm_ref, 2), "b_lengkap": kolom(h.kelengkapan_osm), "b_cek": kolom(h.perlu_cek_citra),
        "usaha": kolom(h.usaha_n), "kuliner": kolom(h.kuliner_n), "belanja": kolom(h.belanja_n), "jasa": kolom(h.jasa_n),
        "inap": kolom(h.penginapan_n), "publik": kolom(h.layanan_publik_n), "g_ovt": kolom(h.gold_indeks, 3),
        "v_rad": kolom(h.viirs_rad_rerata, 2), "v_idx": kolom(h.viirs_indeks, 3),
        "elev": kolom(h.elev_rerata_m, 0), "elev_min": kolom(h.elev_min_m, 0), "elev_max": kolom(h.elev_maks_m, 0),
        "relief_m": kolom(h.relief_m, 0), "lereng": kolom(h.lereng_rerata_deg, 1), "lereng30": kolom(h.lereng_pct_gt30, 0),
        "shade": [float(x) for x in hillshade(h)],
    }
    for k in ["pohon", "rumput", "pertanian", "terbangun", "terbuka", "air", "lahan_basah"]:
        c[f"wc_{k}"] = kolom(h[f"wc_pct_{k}"], 1)
    for b in BAHAYA:
        c[f"hz_{b}"] = kolom(h[f"{b}_mean"], 3)
        c[f"hp_{b}"] = kolom(h[f"{b}_pct_tinggi"], 0)
    for k, col in {"bus_pct": "bus_pct_500", "bus_m": "bus_jarak_m", "jauh_bus": "pop_jauh_bus", "faskes_m": "kesehatan_jarak_m",
                   "sekolah_m": "sekolah_jarak_m", "kantor_m": "kantor_jarak_m", "taman_m": "taman_jarak_m", "spbu_m": "spbu_jarak_m"}.items():
        c[k] = kolom(h[col], 0)
    c["nonusaha"] = kolom(o.cahaya_non_usaha, 3)
    c["geo"] = [[[round(lng, 5), round(lat, 5)] for lat, lng in h3.cell_to_boundary(x)] for x in h.h3]
    c["ctr"] = [[round(lng, 5), round(lat, 5)] for lat, lng in (h3.cell_to_latlng(x) for x in h.h3)]

    bps = pd.read_csv(sg.P / "bps_kecamatan" / "bps_kecamatan_terbaru.csv")
    bps = bps[bps.kecamatan_kode != "KOTA PALU"]
    kb = ["luas_km2", "penduduk_jiwa", "kepadatan_jiwa_km2", "kelurahan_n", "ikan_laut_ton", "lahan_sawah_ha",
          "lahan_pertanian_bukan_sawah_ha", "ikm_n", "koperasi_aktif", "huntap_n", "huntap_terisi", "rtlh_n",
          "ibukota_kecamatan"]
    kb = [k for k in kb if k in bps.columns]
    bpsd = {r.kecamatan_kode: {k: bersih(getattr(r, k), 2) for k in kb} | {"nama": r.kecamatan} for r in bps.itertuples()}

    data = {
        "dibuat": "2026-11-27", "n": len(h), "c": c, "aturan": sg.ATURAN, "bps": bpsd,
        "kel": kelurahan(h, o), "latar": cincin(h.h3),
        "jalan": garis(OSM / "osm_jalan.json", lambda t: JALAN_KELAS.get(t.get("highway")), 0.00012),
        "sungai": garis(OSM / "osm_lahan.json", lambda t: 1 if t.get("waterway") == "river" else None, 0.00015),
        "fasilitas": fasilitas(),
        "transit": transit(),
        "air": {r.kecamatan: {"pel": int(r.pelanggan_pdam), "m3": int(r.pemakaian_m3), "p100": bersih(r.pelanggan_per_100_kk, 1),
                              "cat": r.catatan if isinstance(r.catatan, str) else ""}
                for r in pd.read_csv(sg.P / "air_pdam/air_pdam_kecamatan_2025.csv").itertuples()},
        "kota": json.loads((sg.P / "palu_dalam_angka/indikator_kota_2024.json").read_text()),
        "sulteng": {"rows": [{k: bersih(v, 2) for k, v in r.items()} for r in pd.read_csv(sg.P / "palu_dalam_angka/perbandingan_sulteng_2024.csv").to_dict("records")],
                    **{k: v for k, v in json.loads((sg.P / "palu_dalam_angka/_meta.json").read_text()).items() if k in ("provinsi", "catatan")}},
        "batas_kec": batas(AKAR / "data/raw/inarisk/batas_kecamatan.geojson", "NAMA_KEC"),
        "batas_kota": batas(AKAR / "data/raw/inarisk/batas_kota.geojson", "NAMA_KAB"),
    }
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    html = TEMPLATE.read_text().replace("/*__DATA__*/null", js)
    KELUAR.write_text(html)
    lt = pd.Series([x["j"] for x in data["latar"]]).value_counts().to_dict()
    print(f"{KELUAR} {len(html)/1024:.0f} KB; latar {lt}; jalan {len(data['jalan'])}; sungai {len(data['sungai'])}; "
          f"fasilitas {len(data['fasilitas'])}; kelurahan {len(data['kel'])}")


if __name__ == "__main__":
    main()
