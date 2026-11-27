"""Digitalkan rute Bus Trans Palu 2026 dari poster Diskominfosantik ke jaringan jalan OSM.

Sumber: RUTE-TERBARU-BUS-TRANSPALU-2026-1.pdf (Diskominfosantik Kota Palu, 10 halaman, poster).
Poster hanya memberi URUTAN nama jalan/tempat per koridor (pergi dan pulang), tanpa koordinat dan
tanpa daftar halte. Skrip ini:
  1. mencocokkan tiap nama jalan ke ruas OSM bernama sama (data/raw/osm/osm_jalan.json),
  2. menaruh nama tempat (terminal, pelabuhan, kampus, dsb.) di titik POI Overture/OSM,
  3. menyambung titik-titik itu dengan jalur terpendek di graf jalan OSM, dengan ruas yang namanya
     ada di poster diberi bobot 0,3 agar jalur menempel ke jalan yang disebut.
Hasil: data/processed/transpalu/ (GeoJSON rute, CSV kecocokan nama, README, _meta.json).
Label: diturunkan (lintasan ditebak dari urutan nama jalan, bukan GPS bus).

Pakai: python scripts/build_transpalu.py      Butuh: networkx
"""
import json
import math
from pathlib import Path

import networkx as nx

AKAR = Path(__file__).resolve().parents[1]
OSM = AKAR / "data" / "raw" / "osm" / "osm_jalan.json"
KELUAR = AKAR / "data" / "processed" / "transpalu"

# nama di poster -> nama ruas OSM (None = tidak ditemukan di OSM)
JALAN = {
    "Moh. Hatta": ["Jalan Mohammad Hatta"], "Gatot Subroto": ["Jalan Gatot Subroto"],
    "Sultan Hasanuddin II": ["Jalan Sultan Hasanuddin"], "Hasanuddin II": ["Jalan Sultan Hasanuddin"],
    "Hasanuddin I": ["Jalan Hasanuddin I"], "Sudirman": ["Jalan Jenderal Sudirman"],
    "Sam Ratulangi": ["Jalan Sam Ratulangi"], "Yos Sudarso": ["Jalan Yos Sudarso"],
    "R.E. Martadinata": ["Jalan R.E. Martadinata"], "L. Gadi": None,
    "Trans Sulawesi (utara)": ["Jalan Trans Sulawesi", "Jalan Tollitoli-Palu", "Jalan Kebonsari Tawaeli"],
    "Trans Sulawesi (barat)": ["Jalan Trans Palu-Donggala"],
    "M. Yamin": ["Jalan Profesor Mohamad Yamin"], "R.A. Kartini": ["Jalan Kartini"],
    "W. Monginsidi": ["Jalan Wolter Monginsidi"], "H. Hayun": ["Jalan Haji Hayun"], "Kimaja": ["Jalan Kimaja"],
    "Wahid Hasyim": ["Jalan Wahid Hazyim"], "Djaelangkara": ["Jalan Jaelangkara"], "W.R. Supratman": ["Jalan W.R. Supratman"],
    "Kunduri": ["Jalan Kunduri"], "Kemiri": ["Jalan Kemiri"], "Sis Aljufri": ["Jalan Sis Aljufri"],
    "Gajah Mada": ["Jalan Gajah Mada"], "Juanda": ["Jalan Insinyur Haji Juanda"],
    "Veteran": ["Jalan Veteran", "Jalan Veteran I"], "Bulu Masomba": ["Jalan Bulu Masomba"], "Bulili": ["Jalan Bulili"],
    "Kebun Sari": ["Jalan Kebun Sari"], "Soekarno Hatta": ["Jalan Soekarno-Hatta"], "Untad 1": ["Jalan Untad I"],
    "Sisingamangaraja": ["Jalan Sisingamangaraja"], "Soeprapto": ["Jalan Latjen Soeprapto"],
    "Tombolotutu": ["Jalan Tombolotutu"], "Dewi Sartika": ["Jalan Dewi Sartika"], "Karanjalemba": ["Jalan Karanja Lemba"],
    "Towua": ["Jalan Towua"], "Emmy Saelan": ["Jalan Emy Saelan"], "Chairil Anwar": ["Jalan Chairil Anwar"],
    "Malonda": ["Jalan Malonda"], "Munif Rahman": ["Jalan Munif Rahman"], "Gawalise": ["Jalan Gawalise"],
    "Padanjakaya": ["Jalan Padanjakaya"], "I Gusti Ngurah Rai": ["Jalan I Gusti Ngurah Rai"],
    "Basuki Rahmat": ["Jalan Basuki Rahmat"], "Abd. Rahman Saleh": ["Jalan Abdul Rahman Saleh"],
    "Diponegoro": ["Jalan Diponegoro"], "Imam Bonjol": ["Jalan Imam Bonjol"],
}
# tempat di poster -> (lon, lat, sumber)
TEMPAT = {
    "Taman GOR": (119.87236, -0.89589, "OSM leisure=park 'Taman GOR'"),
    "Pelabuhan Pantoloan": (119.85753, -0.70877, "Overture 'Port Of Pantoloan' / PT Pelindo Cab. Pantoloan"),
    "Terminal Mamboro": (119.88040, -0.80602, "Overture 'Terminal Mamboro Kota Palu'"),
    "Balai Kota": (119.89202, -0.89942, "Overture 'Balai Kota Timur'"),
    "Pasar Manonda": (119.85094, -0.90235, "Overture 'Pasar INPRES MANONDA'"),
    "Kangkung": (119.84904, -0.90079, "Overture 'Hisana Kangkung' (nama kawasan)"),
    "Palola": (119.84745, -0.90110, "Overture 'Warung Palola' (nama kawasan)"),
    "Huntap Petobo": (119.92513, -0.90200, "PERKIRAAN: ujung timur Jalan Kebun Sari OSM; lokasi huntap belum dicek"),
    "Universitas Tadulako": (119.89290, -0.83700, "PERKIRAAN: kampus Untad Bumi Tadulako Tondo"),
    "Bumi Roviega": (119.90433, -0.84452, "Overture 'BTN Bumi Roviga'"),
    "Terminal Tipo": (119.82638, -0.86183, "OSM amenity=bus_station 'Terminal Tipe C Tipo'"),
    "Bandara MSA": (119.90706, -0.91751, "Overture 'Bandar Udara Mutiara'"),
    "Watusampu": (119.80712, -0.80543, "Overture 'SD Inpres Watusampu' (batas Palu-Donggala)"),
    "Cik Ditiro": (119.87419, -0.89275, "Overture POI di Jl Cik Ditiro (jalan tidak bernama di OSM)"),
}
P, J = "tempat", "jalan"
RUTE = {
    ("1", "Pusat Kota - Pelabuhan Pantoloan", "pergi"): [(P, "Taman GOR"), (J, "Moh. Hatta"), (J, "Gatot Subroto"), (J, "Sultan Hasanuddin II"), (J, "Sudirman"), (J, "Sam Ratulangi"), (J, "Yos Sudarso"), (J, "R.E. Martadinata"), (J, "L. Gadi"), (P, "Terminal Mamboro"), (J, "Trans Sulawesi (utara)"), (P, "Pelabuhan Pantoloan")],
    ("1", "Pelabuhan Pantoloan - Pusat Kota", "pulang"): [(P, "Pelabuhan Pantoloan"), (J, "Trans Sulawesi (utara)"), (P, "Terminal Mamboro"), (J, "L. Gadi"), (J, "R.E. Martadinata"), (J, "Yos Sudarso"), (J, "Sam Ratulangi"), (J, "Sudirman"), (J, "Moh. Hatta"), (P, "Taman GOR")],
    ("2A", "Balai Kota - Pasar Manonda", "pergi"): [(P, "Balai Kota"), (J, "M. Yamin"), (J, "R.A. Kartini"), (J, "W. Monginsidi"), (J, "Hasanuddin II"), (J, "Sudirman"), (J, "H. Hayun"), (J, "Kimaja"), (J, "Wahid Hasyim"), (J, "Djaelangkara"), (J, "W.R. Supratman"), (P, "Kangkung"), (P, "Palola"), (J, "Kunduri"), (P, "Pasar Manonda")],
    ("2A", "Pasar Manonda - Pusat Kota", "pulang"): [(P, "Pasar Manonda"), (J, "Kunduri"), (J, "Kemiri"), (J, "Sis Aljufri"), (J, "Gajah Mada"), (J, "Hasanuddin I"), (J, "Sudirman"), (J, "Moh. Hatta"), (J, "Juanda"), (J, "Veteran"), (P, "Balai Kota")],
    ("2B", "Balai Kota - Huntap Petobo", "pergi"): [(P, "Balai Kota"), (J, "Veteran"), (J, "Bulu Masomba"), (J, "Bulili"), (J, "Kebun Sari"), (P, "Huntap Petobo")],
    ("2B", "Huntap Petobo - Balai Kota", "pulang"): [(P, "Huntap Petobo"), (J, "Kebun Sari"), (J, "Bulili"), (J, "Bulu Masomba"), (J, "Veteran"), (P, "Balai Kota")],
    ("2C", "Terminal Mamboro - Balai Kota", "pergi"): [(P, "Terminal Mamboro"), (J, "L. Gadi"), (J, "Soekarno Hatta"), (P, "Universitas Tadulako"), (J, "Untad 1"), (P, "Bumi Roviega"), (J, "Soekarno Hatta"), (J, "Sisingamangaraja"), (J, "Veteran"), (P, "Balai Kota")],
    ("2C", "Balai Kota - Terminal Mamboro", "pulang"): [(P, "Balai Kota"), (J, "Veteran"), (J, "Sisingamangaraja"), (J, "Soekarno Hatta"), (J, "Untad 1"), (P, "Bumi Roviega"), (P, "Universitas Tadulako"), (J, "Soekarno Hatta"), (J, "L. Gadi"), (P, "Terminal Mamboro")],
    ("3A", "Pusat Kota - Karanja Lemba (via M. Yamin)", "pergi"): [(P, "Taman GOR"), (J, "Moh. Hatta"), (J, "Gatot Subroto"), (J, "Soeprapto"), (J, "Tombolotutu"), (J, "Sisingamangaraja"), (J, "M. Yamin"), (J, "Dewi Sartika"), (J, "Karanjalemba")],
    ("3A", "Karanja Lemba - Pusat Kota", "pulang"): [(J, "Karanjalemba"), (J, "Towua"), (J, "Emmy Saelan"), (J, "W. Monginsidi"), (J, "Hasanuddin II"), (J, "Sudirman"), (J, "Moh. Hatta"), (P, "Taman GOR")],
    ("3B", "Pusat Kota - Karanja Lemba (via W. Monginsidi)", "pergi"): [(P, "Taman GOR"), (J, "Moh. Hatta"), (J, "Gatot Subroto"), (J, "W. Monginsidi"), (J, "Emmy Saelan"), (J, "Towua"), (J, "Karanjalemba")],
    ("3B", "Karanja Lemba - Pusat Kota", "pulang"): [(J, "Karanjalemba"), (J, "Dewi Sartika"), (J, "M. Yamin"), (J, "Sisingamangaraja"), (J, "Tombolotutu"), (J, "Soeprapto"), (P, "Cik Ditiro"), (J, "Chairil Anwar"), (J, "Moh. Hatta"), (P, "Taman GOR")],
    ("4A", "Terminal Tipo - Bandara", "pergi"): [(P, "Terminal Tipo"), (J, "Malonda"), (J, "Munif Rahman"), (J, "Gawalise"), (J, "Padanjakaya"), (J, "I Gusti Ngurah Rai"), (J, "Basuki Rahmat"), (J, "Abd. Rahman Saleh"), (P, "Bandara MSA")],
    ("4A", "Bandara - Terminal Tipo", "pulang"): [(P, "Bandara MSA"), (J, "Abd. Rahman Saleh"), (J, "Basuki Rahmat"), (J, "I Gusti Ngurah Rai"), (J, "Padanjakaya"), (J, "Gawalise"), (J, "Munif Rahman"), (J, "Malonda"), (P, "Terminal Tipo")],
    ("4B", "Terminal Tipo - Pusat Kota", "pergi"): [(P, "Terminal Tipo"), (J, "Malonda"), (J, "Diponegoro"), (J, "Imam Bonjol"), (J, "Gajah Mada"), (J, "Hasanuddin I"), (J, "Sudirman"), (J, "Moh. Hatta"), (P, "Taman GOR")],
    ("4B", "Pusat Kota - Terminal Tipo", "pulang"): [(P, "Taman GOR"), (J, "Moh. Hatta"), (J, "Gatot Subroto"), (P, "Cik Ditiro"), (J, "H. Hayun"), (J, "Kimaja"), (J, "Wahid Hasyim"), (J, "Diponegoro"), (J, "Malonda"), (P, "Terminal Tipo")],
    ("4C", "Terminal Tipo - Batas Palu Donggala", "pergi"): [(P, "Terminal Tipo"), (J, "Malonda"), (J, "Trans Sulawesi (barat)"), (P, "Watusampu")],
    ("4C", "Batas Palu Donggala - Terminal Tipo", "pulang"): [(P, "Watusampu"), (J, "Trans Sulawesi (barat)"), (J, "Malonda"), (P, "Terminal Tipo")],
}
WARNA = {"1": "#2f6fd6", "2A": "#e0a21b", "2B": "#d9542b", "2C": "#8a5bd6", "3A": "#16a39a", "3B": "#4cb04a",
         "4A": "#d6428a", "4B": "#7a8a1f", "4C": "#2a9fd6"}
KELAS = {"trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link"}


def jarak(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])); dy = (a[1] - b[1]) * 110570
    return math.hypot(dx, dy)


def main():
    d = json.loads(OSM.read_text())["elements"]
    G = nx.Graph(); pos = {}; per_nama = {}
    for e in d:
        t = e.get("tags", {}); nodes = e.get("nodes"); geom = e.get("geometry")
        if not nodes or not geom or len(nodes) != len(geom):
            continue
        hw = t.get("highway", ""); nama = t.get("name")
        if hw in ("footway", "path", "steps", "cycleway", "pedestrian"):
            continue
        f = 1.0 if hw in KELAS else 1.8
        for n, g in zip(nodes, geom):
            pos[n] = (g["lon"], g["lat"])
            if nama:
                per_nama.setdefault(nama, set()).add(n)
        for a, b in zip(nodes, nodes[1:]):
            L = jarak(pos[a], pos[b])
            if G.has_edge(a, b):
                continue
            G.add_edge(a, b, L=L, f=f, nama=nama)
    # pakai komponen terbesar saja
    besar = max(nx.connected_components(G), key=len)
    G = G.subgraph(besar).copy()
    pos = {n: pos[n] for n in G}
    for k in per_nama:
        per_nama[k] &= set(G.nodes)

    def nodes_jalan(label):
        nm = JALAN.get(label)
        if not nm:
            return set()
        s = set()
        for x in nm:
            s |= per_nama.get(x, set())
        return s

    def terdekat(pt, kand=None):
        kand = kand or G.nodes
        return min(kand, key=lambda n: jarak(pos[n], pt))

    def pasangan(A, B):
        if A & B:
            return next(iter(A & B)), next(iter(A & B))
        best = None
        for a in A:
            for b in B:
                dd = jarak(pos[a], pos[b])
                if best is None or dd < best[0]:
                    best = (dd, a, b)
        return best[1], best[2]

    fitur, cocok = [], []
    for (kor, nama, arah), seq in RUTE.items():
        diskon = set()
        for jenis, lab in seq:
            if jenis == J and JALAN.get(lab):
                diskon |= set(JALAN[lab])
        w = lambda u, v, a: a["L"] * (0.3 if a["nama"] in diskon else a["f"])
        # titik jangkar berurutan
        tok = [(j, l) for j, l in seq if not (j == J and not nodes_jalan(l))]  # buang jalan yang tak ditemukan
        anchors = []
        for i, (jenis, lab) in enumerate(tok):
            if jenis == P:
                anchors.append(terdekat(TEMPAT[lab][:2]))
                continue
            S = nodes_jalan(lab)
            prev = anchors[-1] if anchors else None
            nxt = tok[i + 1] if i + 1 < len(tok) else None
            if prev is not None:
                anchors.append(terdekat(pos[prev], S))
            elif nxt is None or nxt[0] == P:
                pass
            if nxt is None:  # jalan terakhir: ujung terjauh dari titik sebelumnya
                anchors.append(max(S, key=lambda n: jarak(pos[n], pos[anchors[-1]])))
            elif nxt[0] == J:
                a, b = pasangan(S, nodes_jalan(nxt[1]))
                if prev is None:  # jalan pertama tanpa tempat awal: mulai dari ujung terjauh dari persimpangan
                    anchors.append(max(S, key=lambda n: jarak(pos[n], pos[a])))
                anchors += [a, b]
            else:
                if prev is None:
                    anchors.append(max(S, key=lambda n: jarak(pos[n], TEMPAT[nxt[1]][:2])))
                anchors.append(terdekat(TEMPAT[nxt[1]][:2], S))
        jalur = [anchors[0]]
        for a, b in zip(anchors, anchors[1:]):
            if a == b:
                continue
            p = nx.shortest_path(G, a, b, weight=w)
            jalur += p[1:]
        coords = [[round(pos[n][0], 6), round(pos[n][1], 6)] for n in jalur]
        panjang = sum(jarak(pos[a], pos[b]) for a, b in zip(jalur, jalur[1:])) / 1000
        dilewati = {G.edges[a, b]["nama"] for a, b in zip(jalur, jalur[1:])}
        for jenis, lab in seq:
            if jenis == J:
                nm = JALAN.get(lab)
                st = "tidak ditemukan di OSM" if not nm or not nodes_jalan(lab) else ("dilewati" if set(nm) & dilewati else "cocok di OSM, tidak terlewati jalur")
                cocok.append({"koridor": kor, "arah": arah, "jenis": "jalan", "nama_poster": lab, "nama_osm": "; ".join(nm or []), "status": st})
            else:
                cocok.append({"koridor": kor, "arah": arah, "jenis": "tempat", "nama_poster": lab, "nama_osm": TEMPAT[lab][2], "status": "titik"})
        fitur.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": coords},
                      "properties": {"koridor": kor, "rute": nama, "arah": arah, "warna": WARNA[kor], "panjang_km": round(panjang, 1),
                                     "urutan_poster": " > ".join(l for _, l in seq), "label": "diturunkan"}})
        print(f"Koridor {kor} {arah:6s} {panjang:5.1f} km  {nama}")
    titik = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [v[0], v[1]]},
              "properties": {"nama": k, "sumber_lokasi": v[2], "koridor": ", ".join(sorted({kk for (kk, _, _), s in RUTE.items() if (P, k) in s}))}}
             for k, v in TEMPAT.items()]
    KELUAR.mkdir(parents=True, exist_ok=True)
    (KELUAR / "rute_transpalu_2026.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": fitur}, ensure_ascii=False))
    (KELUAR / "titik_poster_transpalu_2026.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": titik}, ensure_ascii=False))
    import csv
    with open(KELUAR / "kecocokan_nama.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(cocok[0])); wr.writeheader(); wr.writerows(cocok)
    meta = {"dibuat": "2026-11-27", "skrip": "scripts/build_transpalu.py", "label": "diturunkan",
            "sumber": "Poster 'Rute Terbaru Bus Trans Palu' Diskominfosantik Kota Palu (PDF 10 hlm, file pengguna RUTE-TERBARU-BUS-TRANSPALU-2026-1.pdf)",
            "jaringan_jalan": "OpenStreetMap (ODbL), data/raw/osm/osm_jalan.json", "rute": len(fitur),
            "nama_jalan_tidak_ditemukan": sorted({c["nama_poster"] for c in cocok if c["status"] == "tidak ditemukan di OSM"}),
            "tidak_terlewati": sorted({f'{c["koridor"]} {c["arah"]}: {c["nama_poster"]}' for c in cocok if c["status"].startswith("cocok")})}
    (KELUAR / "_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    print(json.dumps({k: meta[k] for k in ["nama_jalan_tidak_ditemukan", "tidak_terlewati"]}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
