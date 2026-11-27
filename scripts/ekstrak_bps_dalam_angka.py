"""Ekstrak tabel per kecamatan dari BPS "Kota Palu Dalam Angka 2026" ke CSV rapi.

Cara kerja: pdfplumber membaca posisi kata di tiap halaman. Penanda kolom "(2)", "(3)", ...
di kepala tabel dipakai sebagai jangkar; setiap angka dimasukkan ke baris kecamatan terdekat
(menurut posisi vertikal), lalu diurutkan dari kiri ke kanan dan dicocokkan dengan nama kolom
di SPEC. Baris yang jumlah angkanya tidak sama dengan jumlah kolom dilaporkan, tidak ditebak.

Jalankan:  python scripts/ekstrak_bps_dalam_angka.py
Hasil:     data/processed/bps_kecamatan/
"""
import json, re, sys
from pathlib import Path
import pdfplumber, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / 'data/raw/bps/BPS7271-kota_palu_dalam_angka_2026.pdf'
OUT = ROOT / 'data/processed/bps_kecamatan'
KEC = ['Palu Barat', 'Tatanga', 'Ulujadi', 'Palu Selatan', 'Palu Timur', 'Mantikulore', 'Palu Utara', 'Tawaeli', 'Kota Palu']
ALIAS = {'jumlah/total': 'Kota Palu', 'jumlah': 'Kota Palu', 'total': 'Kota Palu',
         'nama provinsi': 'Kota Palu'}  # baris total tabel 1.1.4 salah label di buku
NUM = re.compile(r'^(?:\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d{1,3}(?:,\d{3})+\.\d+|\d+(?:[.,]\d+)?|-|–|…|\.\.\.|x)$')
SEK = ['2024/2025', '2025/2026']

def cols(prefix, years, groups=('negeri', 'swasta', 'total')):
    return [(f'{prefix}_{g}', y) for g in groups for y in years]

def by_year(names, years):
    return [(n, y) for n in names for y in years]

# (kode tabel, judul, tema, satuan default, sumber asli, {halaman: [(indikator, tahun), ...]})
SPEC = [
 ('1.1.1', 'Luas daerah menurut kecamatan', 'geografi', None, 'Kemendagri (Permendagri 137/2017)',
   {58: [('luas_km2', '2025')], 59: [('luas_pct_kota', '2025'), ('jumlah_pulau', '2025')]}),
 ('1.1.2', 'Tinggi wilayah dan jarak ke ibu kota', 'geografi', None, 'Kemendagri',
   {60: [('tinggi_mdpl', '2025'), ('jarak_ke_ibukota_km', '2025')]}),
 ('1.1.3', 'Jumlah kelurahan menurut letak (tepi laut)', 'geografi', 'kelurahan', 'BPS, Podes',
   {61: by_year(['kel_tepi_laut', 'kel_bukan_tepi_laut'], ['2023', '2024', '2025'])}),
 ('1.1.4', 'Jumlah kelurahan menurut topografi', 'geografi', 'kelurahan', 'BPS, Podes',
   {62: by_year(['kel_topografi_lembah', 'kel_topografi_lereng_puncak', 'kel_topografi_dataran'], ['2023', '2024', '2025'])}),
 ('1.1.5', 'Luas kawasan hutan', 'geografi', 'ha', 'SK MenLHK SK.6624/2021',
   {63: [('hutan_apl_ha', '2025'), ('hutan_lindung_ha', '2025'), ('hutan_produksi_terbatas_ha', '2025')],
    64: [('kawasan_suaka_alam_ha', '2025'), ('luas_wilayah_hutan_tabel_ha', '2025')]}),
 ('2.1.2', 'Jumlah kelurahan, RW, dan RT', 'pemerintahan', 'unit', 'BPS (Perka 29/2018)',
   {81: [('kelurahan_n', '2025'), ('rw_n', '2025'), ('rt_n', '2025')]}),
 ('2.4.3', 'Potensi dan realisasi PBB', 'keuangan', None, 'Bapenda Kota Palu',
   {95: [('pbb_potensi_rp', '2025'), ('pbb_realisasi_rp', '2025'), ('pbb_realisasi_pct', '2025')]}),
 ('3.1.1', 'Penduduk, laju pertumbuhan, kepadatan, rasio jenis kelamin', 'penduduk', None, 'Disdukcapil Kota Palu',
   {113: [('penduduk_jiwa', '2025'), ('laju_pertumbuhan_pct', '2025')],
    114: [('penduduk_pct_kota', '2025'), ('kepadatan_jiwa_km2', '2025')],
    115: [('rasio_jenis_kelamin', '2025')]}),
 ('4.1.1', 'Sekolah, guru, murid TK (Kemendikdasmen)', 'pendidikan', None, 'Dapodik',
   {137: cols('tk_sekolah', SEK), 138: cols('tk_guru', SEK), 139: cols('tk_murid', SEK)}),
 ('4.1.2', 'Sekolah, guru, murid RA (Kemenag; semua swasta)', 'pendidikan', None, 'Kemenag, EMIS',
   {140: by_year(['ra_sekolah_total', 'ra_guru_total', 'ra_murid_total'], SEK)}),
 ('4.1.3', 'Sekolah, guru, murid SD', 'pendidikan', None, 'Dapodik',
   {141: cols('sd_sekolah', SEK), 142: cols('sd_guru', SEK), 143: cols('sd_murid', SEK)}),
 ('4.1.4', 'Sekolah, guru, murid MI (Kemenag)', 'pendidikan', None, 'Kemenag, EMIS',
   {144: cols('mi_sekolah', SEK), 145: cols('mi_guru', SEK), 146: cols('mi_murid', SEK)}),
 ('4.1.5', 'Sekolah, guru, murid SMP', 'pendidikan', None, 'Dapodik',
   {147: cols('smp_sekolah', SEK), 148: cols('smp_guru', SEK), 149: cols('smp_murid', SEK)}),
 ('4.1.6', 'Sekolah, guru, murid MTs (Kemenag)', 'pendidikan', None, 'Kemenag, EMIS',
   {150: cols('mts_sekolah', SEK), 151: cols('mts_guru', SEK), 152: cols('mts_murid', SEK)}),
 ('4.1.7', 'Sekolah, guru, murid SMA', 'pendidikan', None, 'Dapodik',
   {153: cols('sma_sekolah', SEK), 154: cols('sma_guru', SEK), 155: cols('sma_murid', SEK)}),
 ('4.1.8', 'Sekolah, guru, murid SMK', 'pendidikan', None, 'Dapodik',
   {156: cols('smk_sekolah', SEK), 157: cols('smk_guru', SEK), 158: cols('smk_murid', SEK)}),
 ('4.1.9', 'Sekolah, guru, murid MA (Kemenag)', 'pendidikan', None, 'Kemenag, EMIS',
   {159: cols('ma_sekolah', SEK), 160: cols('ma_guru', SEK), 161: cols('ma_murid', SEK)}),
 ('4.1.10', 'Perguruan tinggi, dosen, mahasiswa', 'pendidikan', None, 'Perguruan tinggi di Kota Palu',
   {162: cols('pt_n', SEK), 163: cols('pt_dosen', SEK), 164: cols('pt_mahasiswa', SEK)}),
 ('4.1.11', 'Jumlah kelurahan yang memiliki fasilitas sekolah', 'pendidikan', 'kelurahan', 'BPS, Podes',
   {165: by_year(['kel_ada_sd'], ['2023', '2024', '2025']), 166: by_year(['kel_ada_smp'], ['2023', '2024', '2025']),
    167: by_year(['kel_ada_sma'], ['2023', '2024', '2025']), 168: by_year(['kel_ada_smk'], ['2023', '2024', '2025']),
    169: by_year(['kel_ada_pt'], ['2023', '2024', '2025'])}),
 ('4.2.1', 'Jumlah kelurahan yang memiliki sarana kesehatan', 'kesehatan', 'kelurahan', 'BPS, Podes',
   {174: by_year(['kel_ada_rsu'], ['2023', '2024', '2025']), 175: by_year(['kel_ada_rs_khusus'], ['2023', '2024', '2025']),
    176: by_year(['kel_ada_puskesmas'], ['2023', '2024', '2025']), 177: by_year(['kel_ada_pustu'], ['2023', '2024', '2025']),
    178: by_year(['kel_ada_polindes'], ['2023', '2024', '2025']), 179: by_year(['kel_ada_apotek'], ['2023', '2024', '2025'])}),
 ('4.2.3', 'Rumah sakit, puskesmas, posyandu', 'kesehatan', 'unit', 'Dinas Kesehatan Kota Palu',
   {181: by_year(['rs_umum', 'rs_khusus'], ['2024', '2025']), 182: by_year(['rs_bersalin', 'puskesmas'], ['2024', '2025']),
    183: by_year(['posyandu', 'polindes'], ['2024', '2025'])}),
 ('4.2.4', 'Kasus kejadian luar biasa', 'kesehatan', 'kasus', 'Dinas Kesehatan Kota Palu',
   {184: [('kasus_dbd', '2025'), ('kasus_covid19', '2025')]}),
 ('4.2.6', 'Gizi buruk/kurang balita dan ibu hamil KEK', 'kesehatan', 'orang', 'Dinas Kesehatan Kota Palu',
   {186: [('balita_gizi_buruk', '2025'), ('balita_gizi_kurang', '2025'), ('ibu_hamil_kek', '2025')]}),
 ('4.6.1', 'Jumlah kelurahan yang mengalami bencana alam', 'bencana', 'kelurahan', 'BPS, Podes',
   {235: [('kel_bencana_banjir', '2025'), ('kel_bencana_gempa', '2025'), ('kel_bencana_longsor', '2025')]}),
 ('4.6.2', 'Jumlah kejadian bencana alam', 'bencana', 'kejadian', '(tidak disebut)',
   {236: [('bencana_banjir', '2025'), ('bencana_banjir_bandang', '2025'), ('bencana_longsor', '2025'),
          ('bencana_gempa', '2025'), ('bencana_tsunami', '2025'), ('bencana_puting_beliung', '2025')]}),
 ('4.6.3', 'Hunian tetap (huntap) korban bencana', 'bencana', 'unit', 'BPBD Kota Palu',
   {237: [('huntap_n', '2025'), ('huntap_terisi', '2025'), ('huntap_belum_terisi', '2025')]}),
 ('4.6.4', 'Keluarga penerima bantuan', 'sosial', 'keluarga', 'Dinas Sosial Kota Palu',
   {238: [('keluarga_penerima_bantuan', '2025')]}),
 ('4.6.6', 'Rumah tidak layak huni (RTLH) dan layak huni (RLH)', 'sosial', 'rumah', 'Dinas Perumahan dan Kawasan Permukiman Kota Palu',
   {240: [('rumah_n', '2025'), ('rtlh_n', '2025'), ('rlh_n', '2025')]}),
 ('4.6.7', 'Kejadian kebakaran', 'bencana', 'kejadian', '(tidak disebut)',
   {241: by_year(['kebakaran'], ['2022', '2023', '2024', '2025'])}),
 ('4.6.8', 'Kejadian non-kebakaran per bulan', 'bencana', 'kejadian', '(tidak disebut)',
   {242: [('non_kebakaran', f'2025-{m:02d}') for m in range(1, 13)]}),
 ('5.1.2', 'Luas tanam dan luas panen padi', 'pertanian', 'ha', 'BPS, SP Tanaman Pangan (angka sementara)',
   {257: [('padi_luas_tanam_ha', '2025'), ('padi_luas_panen_ha', '2025')]}),
 ('5.1.4', 'Penggunaan lahan sawah', 'pertanian', 'ha', 'BPS, SP Tanaman Pangan (angka sementara)',
   {259: [('sawah_padi_1x_ha', '2025'), ('sawah_padi_2x_ha', '2025'), ('sawah_padi_3x_ha', '2025')],
    260: [('sawah_tanaman_lain_ha', '2025'), ('sawah_tidak_ditanami_ha', '2025'), ('sawah_total_ha', '2025')]}),
 ('5.1.5', 'Penggunaan lahan (sawah, pertanian bukan sawah, bukan pertanian)', 'pertanian', 'ha', 'BPS, SP Tanaman Pangan (angka sementara)',
   {261: [('lahan_sawah_ha', '2025'), ('lahan_pertanian_bukan_sawah_ha', '2025'), ('lahan_bukan_pertanian_ha', '2025')]}),
 ('5.2.1', 'Luas panen sayuran', 'pertanian', 'ha', 'BPS, SPH-SBS',
   {262: by_year(['panen_bawang_merah_ha', 'panen_terung_ha'], ['2024', '2025']),
    263: by_year(['panen_cabai_rawit_ha', 'panen_bayam_ha'], ['2024', '2025']),
    264: by_year(['panen_petsai_ha', 'panen_tomat_ha', 'panen_kangkung_ha'], ['2024', '2025'])}),
 ('5.2.2', 'Produksi sayuran', 'pertanian', 'kuintal', 'BPS, SPH-SBS',
   {265: by_year(['produksi_bawang_merah_ku', 'produksi_terung_ku'], ['2024', '2025']),
    266: by_year(['produksi_cabai_rawit_ku', 'produksi_bayam_ku'], ['2024', '2025']),
    267: by_year(['produksi_petsai_ku', 'produksi_tomat_ku', 'produksi_kangkung_ku'], ['2024', '2025'])}),
 ('5.2.13', 'Produksi buah-buahan', 'pertanian', 'kuintal', 'BPS-Kementan (Ditjen Hortikultura)',
   {282: by_year(['produksi_mangga_ku', 'produksi_nangka_ku'], ['2024', '2025']),
    283: by_year(['produksi_belimbing_ku', 'produksi_pisang_ku'], ['2024', '2025']),
    284: by_year(['produksi_pepaya_ku', 'produksi_anggur_ku'], ['2024', '2025'])}),
 ('5.4.1', 'Populasi ternak', 'pertanian', 'ekor', 'Dinas Pertanian dan Ketahanan Pangan Kota Palu',
   {288: by_year(['ternak_sapi', 'ternak_kerbau', 'ternak_kuda'], ['2024', '2025']),
    289: by_year(['ternak_kambing', 'ternak_domba', 'ternak_babi'], ['2024', '2025']),
    290: by_year(['ternak_ayam_pedaging', 'ternak_ayam_petelur'], ['2024', '2025']),
    291: by_year(['ternak_ayam_buras', 'ternak_itik'], ['2024', '2025'])}),
 ('5.5.1', 'Produksi perikanan laut', 'perikanan', 'ton', 'Dinas Pertanian dan Ketahanan Pangan Kota Palu',
   {292: by_year(['ikan_laut_ton'], ['2021', '2022', '2023', '2024', '2025'])}),
 ('5.5.2', 'Nilai produksi perikanan laut', 'perikanan', 'rupiah (lihat catatan)', 'Dinas Pertanian dan Ketahanan Pangan Kota Palu',
   {293: by_year(['ikan_laut_nilai'], ['2021', '2022', '2023', '2024', '2025'])}),
 ('5.5.3', 'Produksi perikanan darat', 'perikanan', 'ton', 'Dinas Pertanian dan Ketahanan Pangan Kota Palu',
   {294: by_year(['ikan_darat_ton'], ['2021', '2022', '2023', '2024', '2025'])}),
 ('5.5.4', 'Nilai produksi perikanan darat', 'perikanan', 'rupiah', 'Dinas Pertanian dan Ketahanan Pangan Kota Palu',
   {295: by_year(['ikan_darat_nilai_rp'], ['2021', '2022', '2023', '2024', '2025'])}),
 ('6.1.6', 'Industri kecil menengah dan tenaga kerja', 'ekonomi', None, 'Disperindag Kota Palu',
   {308: [('ikm_n', '2025'), ('ikm_tenaga_kerja', '2025')]}),
 ('8.1.1', 'Panjang jalan menurut kondisi', 'infrastruktur', 'km', 'Dinas PU Kota Palu',
   {336: [('jalan_baik_km', '2025'), ('jalan_sedang_km', '2025'), ('jalan_rusak_ringan_km', '2025'), ('jalan_rusak_berat_km', '2025')]}),
 ('8.1.3', 'Proyek konstruksi tercatat', 'infrastruktur', 'proyek', 'Dinas PU Kota Palu dan LPSE',
   {339: by_year(['proyek_konstruksi_n'], ['2022', '2023', '2024', '2025'])}),
 ('8.1.4', 'Nilai proyek konstruksi tercatat', 'infrastruktur', 'lihat catatan', 'Dinas PU Kota Palu',
   {340: by_year(['proyek_konstruksi_nilai'], ['2022', '2023', '2024', '2025'])}),
 ('8.2.1', 'Menara telekomunikasi', 'infrastruktur', 'menara', 'Diskominfo Kota Palu',
   {345: by_year(['menara_telekomunikasi'], ['2022', '2023', '2024', '2025'])}),
 ('8.2.3', 'Jumlah kelurahan yang memiliki kantor pos dan ekspedisi', 'infrastruktur', 'kelurahan', 'BPS, Podes',
   {347: [('kel_ada_kantor_pos', '2025'), ('kel_ada_pos_keliling', '2025'), ('kel_ada_ekspedisi_swasta', '2025')]}),
 ('8.2.4', 'Kantor pos pembantu', 'infrastruktur', 'unit', 'PT Pos Indonesia Cabang Palu',
   {348: by_year(['kantor_pos_pembantu'], ['2022', '2023', '2024', '2025'])}),
 ('9.1.1', 'Koperasi aktif', 'ekonomi', 'unit', 'Dinas Koperasi, UMKM dan Tenaga Kerja Kota Palu',
   {361: by_year(['koperasi_aktif'], ['2021', '2022', '2023', '2024', '2025'])}),
 ('11.1', 'Sarana perdagangan', 'ekonomi', 'unit', 'BPS, Podes',
   {401: [('minimarket_swalayan', '2025'), ('restoran_rumah_makan', '2025')]}),
 ('11.3', 'Pasar menurut jenis bangunan', 'ekonomi', 'unit', 'BPS, Podes',
   {403: [('pasar_bangunan_permanen', '2025'), ('pasar_semi_permanen', '2025'), ('pasar_tanpa_bangunan', '2025')]}),
]

def norm(s):
    return re.sub(r'[\s\.]+', ' ', s).strip().lower()

def page_rows(page):
    # buang watermark diagonal "https://palukota.bps.go.id" (Arial-Bold, matriks miring)
    page = page.filter(lambda o: o.get('object_type') != 'char' or abs(o['matrix'][1]) < 0.01)
    words = page.extract_words()
    marks = [w for w in words if re.match(r'^\(\d+\)$', w['text'])]
    ys = [round(m['top']) for m in marks]
    my = max(set(ys), key=lambda y: sum(abs(m['top'] - y) < 3 for m in marks))
    marks = sorted([m for m in marks if abs(m['top'] - my) < 4], key=lambda m: m['x0'])
    first_data_x = marks[1]['x0'] if len(marks) > 1 else 200
    xlim = (first_data_x + marks[0]['x1']) / 2
    below = [w for w in words if w['top'] > my + 3]
    stop = min([w['top'] for w in below if w['text'].startswith(('Catatan', 'Sumber', 'CaCatatan'))] + [1e9])
    below = [w for w in below if w['top'] < stop - 1]
    lab_lines = {}
    for w in below:
        if w['x1'] <= xlim + 5 and not NUM.match(w['text']):
            lab_lines.setdefault(round(w['top'] / 3), []).append(w)
    rows = []
    for ws in lab_lines.values():
        lab = norm(' '.join(x['text'] for x in sorted(ws, key=lambda x: x['x0'])))
        name = next((k for k in KEC if lab == norm(k)), None) or ALIAS.get(lab)
        if name:
            rows.append(dict(name=name, y=(ws[0]['top'] + ws[0]['bottom']) / 2, toks=[]))
    for w in below:
        if NUM.match(w['text']) and w['x0'] > xlim - 5 and rows:
            yc = (w['top'] + w['bottom']) / 2
            r = min(rows, key=lambda r: abs(r['y'] - yc))
            if abs(r['y'] - yc) <= 14:
                r['toks'].append(((w['x0'] + w['x1']) / 2, w['text']))
    colx = [(m['x0'] + m['x1']) / 2 for m in marks[1:]]
    return {r['name']: sorted(r['toks']) for r in rows}, colx, [r['name'] for r in rows]

def align(toks, colx, n):
    """Kalau jumlah angka kurang dari jumlah kolom, tempatkan tiap angka ke penanda kolom terdekat.
    Hanya dipakai bila jumlah penanda kolom sama dengan jumlah kolom SPEC dan tiap angka jatuh di kolom berbeda."""
    if len(colx) != n:
        return None
    out = [None] * n
    for x, t in toks:
        i = min(range(n), key=lambda i: abs(colx[i] - x))
        if out[i] is not None:
            return None
        out[i] = t
    return out

def parse(v):
    if v in ('-', '–'):
        return 0.0
    if v in ('…', '...', 'x'):
        return None
    if re.match(r'^\d{1,3}(\.\d{3})+(,\d+)?$', v):
        return float(v.replace('.', '').replace(',', '.'))
    if re.match(r'^\d{1,3}(,\d{3})+\.\d+$', v):  # format Inggris (mis. 4,500.00) di beberapa sel
        return float(v.replace(',', ''))
    if re.match(r'^\d+,\d+$', v):
        return float(v.replace(',', '.'))
    if re.match(r'^\d+\.\d{1,2}$', v):   # titik desimal gaya Inggris (mis. 0.02)
        return float(v)
    return float(v)

def main():
    recs, issues = [], []
    with pdfplumber.open(PDF) as pdf:
        for kode, judul, tema, satuan, sumber, pages in SPEC:
            for pg, names in pages.items():
                rows, colx, found = page_rows(pdf.pages[pg - 1])
                for kec in KEC:
                    toks = rows.get(kec)
                    if toks is None:
                        issues.append(f'{kode} p{pg} {kec}: baris tidak ada di halaman')
                        continue
                    if len(toks) == len(names):
                        vals = [t for _, t in toks]
                    else:
                        vals = align(toks, colx, len(names))
                        if vals is None:
                            issues.append(f'GAGAL {kode} p{pg} {kec}: {len(toks)} angka, harap {len(names)}: {[t for _, t in toks]}')
                            continue
                        issues.append(f'{kode} p{pg} {kec}: sel kosong di buku -> NA pada kolom '
                                      + ', '.join(f'{n[0]} {n[1]}' for n, v in zip(names, vals) if v is None))
                    for (ind, th), v in zip(names, vals):
                        if v is None:
                            recs.append(dict(tabel=kode, judul_tabel=judul, tema=tema, kecamatan=kec, indikator=ind,
                                             tahun=th, nilai=None, nilai_asli='', satuan=satuan or '',
                                             sumber_asli=sumber, halaman_pdf=pg))
                            continue
                        recs.append(dict(tabel=kode, judul_tabel=judul, tema=tema, kecamatan=kec,
                                         indikator=ind, tahun=th, nilai=parse(v), nilai_asli=v,
                                         satuan=satuan or '', sumber_asli=sumber, halaman_pdf=pg))
    df = pd.DataFrame(recs)
    return df, issues

IBUKOTA = {'Palu Barat': 'Lere', 'Tatanga': 'Pengawu', 'Ulujadi': 'Tipo', 'Palu Selatan': 'Birobuli Selatan',
           'Palu Timur': 'Besusu Barat', 'Mantikulore': 'Talise', 'Palu Utara': 'Mamboro', 'Tawaeli': 'Lembara'}  # tabel 1.1.1 kolom (2)

def cek_total(df):
    """Bandingkan jumlah 8 kecamatan dengan baris Kota Palu di buku."""
    out = []
    for (tab, ind, th), g in df.groupby(['tabel', 'indikator', 'tahun']):
        kec = g[g.kecamatan != 'Kota Palu']
        tot = g[g.kecamatan == 'Kota Palu']
        if tot.empty or tot.nilai.isna().all() or ind.endswith(('_pct', '_pct_kota')) or ind in (
                'laju_pertumbuhan_pct', 'kepadatan_jiwa_km2', 'rasio_jenis_kelamin', 'tinggi_mdpl', 'jarak_ke_ibukota_km'):
            continue
        s, t = kec.nilai.sum(min_count=1), tot.nilai.iloc[0]
        if s is not None and abs(s - t) > max(0.011 * abs(t), 0.6):
            out.append(dict(tabel=tab, indikator=ind, tahun=th, jumlah_8_kecamatan=round(s, 2), total_di_buku=t,
                            selisih=round(s - t, 2)))
    return pd.DataFrame(out)

def cek_negeri_swasta(df):
    """Untuk tabel sekolah: negeri + swasta harus = total."""
    out = []
    d = df[df.indikator.str.endswith(('_negeri', '_swasta', '_total'))].copy()
    d['dasar'] = d.indikator.str.rsplit('_', n=1).str[0]
    d['grup'] = d.indikator.str.rsplit('_', n=1).str[1]
    p = d.pivot_table(index=['tabel', 'dasar', 'tahun', 'kecamatan'], columns='grup', values='nilai', aggfunc='first').reset_index()
    if {'negeri', 'swasta', 'total'} <= set(p.columns):
        bad = p[(p.negeri + p.swasta - p.total).abs() > 0.5]
        for _, r in bad.iterrows():
            out.append(dict(tabel=r.tabel, indikator=r.dasar, tahun=r.tahun, kecamatan=r.kecamatan,
                            negeri=r.negeri, swasta=r.swasta, total_di_buku=r.total))
    return pd.DataFrame(out)

def wide_terbaru(df):
    """Satu baris per kecamatan; tiap indikator diambil dari tahun terbaru yang tersedia."""
    d = df.copy()
    d['urut'] = d.tahun.str.replace('/', '').str.replace('-', '')
    d = d.sort_values('urut').groupby(['kecamatan', 'indikator']).tail(1)
    w = d.pivot(index='kecamatan', columns='indikator', values='nilai')
    th = d.drop_duplicates('indikator').set_index('indikator').tahun
    w = w.reindex(KEC)
    w.insert(0, 'ibukota_kecamatan', [IBUKOTA.get(k, '') for k in w.index])
    return w.reset_index(), th

if __name__ == '__main__':
    df, issues = main()
    OUT.mkdir(parents=True, exist_ok=True)
    df['kecamatan_kode'] = df.kecamatan.str.upper().where(df.kecamatan != 'Kota Palu', 'KOTA PALU')
    df = df[['tabel', 'judul_tabel', 'tema', 'kecamatan', 'kecamatan_kode', 'indikator', 'tahun', 'nilai',
             'nilai_asli', 'satuan', 'sumber_asli', 'halaman_pdf']]
    df.to_csv(OUT / 'bps_kecamatan_long.csv', index=False)
    w, th = wide_terbaru(df)
    w.insert(1, 'kecamatan_kode', w.kecamatan.str.upper())
    w.to_csv(OUT / 'bps_kecamatan_terbaru.csv', index=False)
    kamus = df.drop_duplicates('indikator').set_index('indikator')[['tabel', 'judul_tabel', 'tema', 'satuan', 'sumber_asli', 'halaman_pdf']]
    kamus.insert(0, 'tahun_di_tabel_terbaru', th)
    kamus.to_csv(OUT / 'kamus_indikator.csv')
    # GeoJSON per kecamatan: batas InaRISK/BNPB + semua indikator tahun terbaru (gabung lewat nama kecamatan huruf besar)
    gj = json.loads((ROOT / 'data/raw/inarisk/batas_kecamatan.geojson').read_text())
    attr = w.set_index('kecamatan_kode').drop(columns=['kecamatan'])
    feats = []
    for ft in gj['features']:
        kk = ft['properties']['NAMA_KEC']
        props = {'kecamatan': kk, 'kode_kecamatan': ft['properties']['NO_KEC']}
        props.update({c: (None if pd.isna(v) else v) for c, v in attr.loc[kk].items()})
        feats.append({'type': 'Feature', 'properties': props, 'geometry': ft['geometry']})
    (OUT / 'bps_kecamatan_terbaru.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': feats}))
    vt, vn = cek_total(df), cek_negeri_swasta(df)
    vt.to_csv(OUT / 'cek_total_kota.csv', index=False)
    vn.to_csv(OUT / 'cek_negeri_swasta.csv', index=False)
    (OUT / 'log_ekstraksi.txt').write_text('\n'.join(issues) + '\n')
    print(len(df), 'baris;', df.indikator.nunique(), 'indikator;', df.tabel.nunique(), 'tabel')
    print('selisih total kota:', len(vt), '| selisih negeri+swasta:', len(vn))
    print('\n'.join(i for i in issues if i.startswith('GAGAL')) or 'tidak ada baris gagal')
