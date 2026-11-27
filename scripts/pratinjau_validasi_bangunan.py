# Pratinjau peta untuk data/processed/bangunan_validasi/. Jalankan dari akar proyek setelah validasi_bangunan.py.
import geopandas as gpd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
d=gpd.read_file('data/processed/bangunan_validasi/bangunan_validasi_h3_r8.geojson')
kec=gpd.read_file('data/raw/inarisk/batas_kecamatan.geojson').to_crs(4326)
fig,ax=plt.subplots(1,3,figsize=(18,8))
for a,col,t in [(ax[0],'bangunan_n','Bangunan OSM'),(ax[1],'bangunan_ref_n','Bangunan rujukan (OSM + ML Overture)')]:
    d.plot(col,ax=a,cmap='viridis',legend=True,vmax=2500); a.set_title(t)
cmap={'lengkap':'#1a9850','sedang':'#fee08b','kurang':'#d73027','sedikit bangunan':'#e0e0e0'}
d.plot(color=d.kelengkapan_osm.map(cmap),ax=ax[2],edgecolor='white',linewidth=.2); ax[2].set_title('Kelengkapan OSM (garis hitam tebal = perlu cek citra)')
from matplotlib.patches import Patch; ax[2].legend(handles=[Patch(color=v,label=k) for k,v in cmap.items()],loc='lower left')
d[d.perlu_cek_citra].boundary.plot(ax=ax[2],color='k',linewidth=1.6)
for a in ax: kec.boundary.plot(ax=a,color='k',linewidth=.5); a.set_axis_off()
plt.tight_layout(); plt.savefig('data/processed/bangunan_validasi/pratinjau_kelengkapan.png',dpi=90)
