"""Bongkar bundel JSON hasil unduhan Chrome ke data/raw/. Pakai: python3 scripts/unpack_bundles.py <folder_downloads>"""
import json, base64, sys, os, re, csv, glob
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dl = sys.argv[1]
def slug(s): return re.sub(r'[^a-z0-9]+','-',(s or '').lower()).strip('-')[:80]
cat = []
# SDI
for f in sorted(glob.glob(os.path.join(dl,'sdi_palu_bundle*.json')))[-1:]:
    d = json.load(open(f))
    for i,x in enumerate(d['files']):
        org = slug(x['org']); os.makedirs(f"{root}/data/raw/sdi/{org}", exist_ok=True)
        ext = os.path.splitext(x['url'])[1] or '.'+x['format'].lower()
        path = f"data/raw/sdi/{org}/{slug(x['dataset'])}{'' if i==0 else ''}{ext}"
        n=2
        while os.path.exists(f"{root}/{path}"): path = re.sub(r'(-\d+)?(\.\w+)$', f'-{n}\\2', path); n+=1
        if x.get('b64'): open(f"{root}/{path}",'wb').write(base64.b64decode(x['b64']))
        cat.append(dict(sumber='Satu Data Kota Palu', instansi=x['org'], dataset=x['dataset'], format=x['format'], file=path if x.get('b64') else '', url=x['url'], diperbarui=x['modified'][:10], status='ok' if x.get('b64') else 'gagal: '+x.get('error','')))
# OSM
for f in sorted(glob.glob(os.path.join(dl,'osm_palu_bundle*.json')))[-1:]:
    d = json.load(open(f))
    for k,v in d['layers'].items():
        p=f"data/raw/osm/osm_{k}.json"; json.dump(v, open(f"{root}/{p}",'w'))
        cat.append(dict(sumber='OpenStreetMap (Overpass)', instansi='Kontributor OSM, lisensi ODbL', dataset=k, format='Overpass JSON', file=p, url='https://overpass-api.de', diperbarui=d['fetched'][:10], status=f"ok ({len(v['elements'])} objek)"))
# InaRISK
for f in sorted(glob.glob(os.path.join(dl,'inarisk_palu_bundle*.json')))[-1:]:
    d = json.load(open(f))
    names={'admin_4':'batas_kelurahan','admin_3':'batas_kecamatan','admin_2':'batas_kota'}
    for k,n in names.items():
        if k in d:
            p=f"data/raw/inarisk/{n}.geojson"; json.dump(d[k], open(f"{root}/{p}",'w'))
            cat.append(dict(sumber='BNPB InaRISK (batas administrasi)', instansi='BNPB', dataset=n, format='GeoJSON', file=p, url='https://gis.bnpb.go.id/server/rest/services/Basemap/batas_administrasi/MapServer', diperbarui=d['fetched'][:10], status=f"ok ({len(d[k].get('features',[]))} poligon)"))
    for k,v in d.get('rasters',{}).items():
        p=f"data/raw/inarisk/{k.replace('layer_','')}.tif"; open(f"{root}/{p}",'wb').write(base64.b64decode(v['b64']))
        cat.append(dict(sumber='BNPB InaRISK', instansi='BNPB', dataset=k, format='GeoTIFF 100 m', file=p, url=v['url'].split('exportImage')[0], diperbarui=d['fetched'][:10], status='ok'))
    json.dump({'bbox':d.get('bbox'),'mapservers':d.get('mapservers')}, open(f"{root}/data/raw/inarisk/_meta.json",'w'), indent=1)
os.makedirs(f"{root}/data", exist_ok=True)
with open(f"{root}/data/katalog.csv",'w',newline='') as fh:
    w=csv.DictWriter(fh, fieldnames=list(cat[0].keys())); w.writeheader(); w.writerows(cat)
print(len(cat),'entri katalog')
