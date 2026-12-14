"""
NeuroDriveZ3 — konfigurasi parameter dan lokasi.

Definisi tunggal untuk P1-P10 (Wiedemann 74 + perilaku pengamatan/lateral),
rentang pencarian, dan pemetaan ke nama atribut COM PTV Vissim.

Catatan notasi: proposal disertasi memakai P1-P10. CC0-CC9 adalah notasi
Wiedemann 99 dan TIDAK dipakai di sini.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# --------------------------------------------------------------------------
# Lokasi folder
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
DATA_INTERIM = ROOT / "data" / "interim"
DATA_RESULTS = ROOT / "data" / "results"

for _d in (DATA_RAW, DATA_INTERIM, DATA_RESULTS):
    _d.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------
# Definisi parameter driving behavior
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Param:
    """Satu parameter driving behavior yang dikalibrasi."""

    code: str           # P1..P10 (notasi proposal)
    name_id: str        # nama Indonesia untuk laporan
    name_en: str        # nama VISSIM di GUI
    com_attr: str       # nama atribut COM pada objek DrivingBehavior
    default: float      # nilai default VISSIM, dalam satuan `unit` (mis. persen utk P7)
    lo: float           # batas bawah pencarian, dalam satuan `unit`
    hi: float           # batas atas pencarian, dalam satuan `unit`
    unit: str
    integer: bool = False   # True bila hanya boleh nilai bulat
    com_scale: float = 1.0  # kalikan nilai `unit` dengan ini SEBELUM SetAttValue()

    def clip(self, x: float) -> float:
        """Batasi ke rentang [lo, hi] dalam satuan `unit` (BUKAN satuan COM).

        HANYA dipakai saat MEMBANGUN rancangan (doe.py, adaptive.py) untuk
        menjamin sampel LHS tetap di dalam ruang pencarian. TIDAK dipanggil
        oleh to_com() - lihat catatan di sana soal titik jangkar
        anchor_default yang sengaja di LUAR rentang pencarian saat ini
        (P8/P9 default VISSIM=2.0m, hi pencarian=1.0m sejak 2026-09-10).
        """
        x = min(max(x, self.lo), self.hi)
        return float(round(x)) if self.integer else float(x)

    def to_com(self, x: float) -> float:
        """Konversi nilai `unit` ke satuan yang diharapkan COM.

        SENGAJA TIDAK memanggil clip() - lihat bug nyata yang ditemukan
        2026-09-10: awalnya to_com() = clip(x)*com_scale, yang diam-diam
        memotong titik jangkar anchor_default (P8/P9=2.0, nilai default
        VISSIM asli) ke hi=1.0 saat rentang pencarian dipersempit atas
        observasi lapangan (jarak henti mobil 30-50cm di Simpang Charitas).
        anchor_default WAJIB mengirim nilai default APA ADANYA ke VISSIM
        supaya tetap merepresentasikan "seberapa buruk tanpa kalibrasi" -
        bukan versi yang sudah dipotong ke ruang pencarian kalibrasi.
        Pemanggil YANG MEMBANGUN RANCANGAN (doe.py, adaptive.py) yang WAJIB
        memanggil clip() sendiri sebelum menyimpan nilai ke desain; nilai
        yang sudah tersimpan di desain (termasuk anchor_default dari
        DEFAULTS, TIDAK melalui clip()) dikirim ke to_com() apa adanya.

        WAJIB dipanggil sebelum SetAttValue() - lihat P7 di bawah. Verifikasi
        langsung terhadap COM PTV Vissim 8 nyata (2026-09-09) membuktikan
        SleepProb mengharapkan FRAKSI (0.0-1.0), BUKAN persen (0-100) meski
        nama atributnya "...probability (%)" dan GUI menampilkannya sebagai
        persen: SetAttValue("SleepProb", 5.0) GAGAL ("500% exceeds max
        100%"), SetAttValue("SleepProb", 0.05) BERHASIL dengan readback 0.05
        (bukan 5.0). Rentang lo/hi/default P7 di bawah tetap dalam satuan
        "%" yang manusiawi (0-10) untuk DOE/laporan/GUI - com_scale=0.01
        mengonversinya ke fraksi HANYA pada titik pengiriman ke COM.
        """
        x = float(round(x)) if self.integer else float(x)
        return x * self.com_scale


# Rentang di bawah ini adalah TITIK AWAL, bukan angka final.
# Sebelum sweep produksi, rentang harus dikonfirmasi terhadap:
#   - PTV Vissim 8 user manual (rentang yang diizinkan program)
#   - data lapangan Simpang Charitas (SPACE GAP -> ax; SPEEDGUN -> bx)
# Setiap perubahan rentang wajib dicatat di CHANGELOG agar sweep dapat diulang.
#
# com_attr TERVERIFIKASI langsung terhadap COM PTV Vissim 8 nyata via
# scripts/00_discover_network.py pada data/raw/charitas.inpx (2026-09-09),
# BUKAN ditebak. P1, P6, P7 tadinya salah eja (ObservVehs, TempLackOfAttentDur,
# TempLackOfAttentProb) dan sudah diperbaiki ke nama yang benar-benar ada:
# ObsrvdVehs, SleepDur, SleepProb. P2-P5, P8-P10 sudah cocok sejak awal.
PARAMS: list[Param] = [
    Param("P1",  "Jumlah kendaraan yang diamati",       "Number of observed vehicles",
          "ObsrvdVehs",            2,   1,    10,   "unit", integer=True),
    Param("P2",  "Jarak pandang depan maksimum",        "Max look ahead distance",
          "LookAheadDistMax",    250,  50,   400,   "m"),
    Param("P3",  "Jarak pandang depan minimum",         "Min look ahead distance",
          "LookAheadDistMin",      0,   0,    20,   "m"),
    Param("P4",  "Jarak pandang belakang maksimum",     "Max look back distance",
          "LookBackDistMax",     150,  20,   250,   "m"),
    Param("P5",  "Jarak pandang belakang minimum",      "Min look back distance",
          "LookBackDistMin",       0,   0,    20,   "m"),
    Param("P6",  "Durasi lengah sesaat",                "Duration of temporary lack of attention",
          "SleepDur",              0,   0,     3,   "s"),
    Param("P7",  "Peluang lengah sesaat",               "Probability of temporary lack of attention",
          "SleepProb",             0,   0,    10,   "%", com_scale=0.01),
    # Rentang atas P8/P9 dipersempit dari default awal 3.0m ke 1.0m
    # (2026-09-10, atas observasi lapangan langsung pengguna di Simpang
    # Charitas): jarak henti antar-mobil di sini SANGAT minim (30-50 cm,
    # hanya cukup untuk satu motor menyelip) - dan ini KONSISTEN meski lalu
    # lintas lengang, bukan hanya saat macet parah (pengemudi Palembang
    # cenderung memperpendek jarak henti seminim mungkin sebagai kebiasaan,
    # bukan reaksi kepadatan sesaat). Rentang lama [0.3,3.0]/[0.2,3.0] warisan
    # dari nilai wajar Eropa membuat sampling LHS TERLALU JARANG di zona
    # realistis: dari 162 titik awal, hanya 1,2% yang punya P8 DAN P9
    # keduanya <=0,5m sekaligus. Nilai default VISSIM (2.0m untuk keduanya)
    # kini di LUAR rentang pencarian aktif - tetap valid sebagai titik
    # jangkar pembanding (anchor_default di doe.py), bukan dihapus dari
    # kode, hanya tidak lagi disampling LHS sebagai kandidat kalibrasi.
    Param("P8",  "Jarak henti rata-rata (ax)",          "Average standstill distance",
          "W74ax",                 2, 0.3,   1.0,   "m"),
    Param("P9",  "Bagian aditif jarak aman (bx_add)",   "Additive part of desired safety distance",
          "W74bxAdd",              2, 0.2,   1.0,   "m"),
    Param("P10", "Bagian multiplikatif jarak aman (bx_mult)", "Multiplicative part of safety distance",
          "W74bxMult",             3, 0.5,   5.0,   "-"),
]

PARAM_CODES = [p.code for p in PARAMS]
PARAM_BY_CODE = {p.code: p for p in PARAMS}
BOUNDS_LO = [p.lo for p in PARAMS]
BOUNDS_HI = [p.hi for p in PARAMS]
DEFAULTS = {p.code: p.default for p in PARAMS}


# --------------------------------------------------------------------------
# Measures of Performance
# --------------------------------------------------------------------------
# Ketiga MOP ini adalah keluaran surrogate. Kriteria penerimaannya BERBEDA
# per MOP; lihat neurodrivez3.metrics. GEH hanya sah untuk volume.
# travel_time ditambahkan karena definisinya di VISSIM (Vehicle Travel Time
# Measurement pada segmen) dan di Google Traffic praktis identik. MOP lain
# menanggung selisih definisi antara protokol survei lapangan dan VISSIM, dan
# selisih itu - bukan akurasi ANN - adalah sumber galat terbesar pada kalibrasi
# sebelumnya.
MOPS = ["volume", "queue_len", "delay", "travel_time"]
MOP_UNITS = {"volume": "kend/jam", "queue_len": "m",
             "delay": "detik/kend", "travel_time": "detik"}


# --------------------------------------------------------------------------
# Skala volume PER LENGAN (menggantikan volume_scale skalar tunggal)
# --------------------------------------------------------------------------
# DITEMUKAN 2026-09-12: kandidat kalibrasi dari surrogate 252 titik (volume_
# scale skalar TUNGGAL, diterapkan seragam ke 4 lengan - lihat riwayat git
# vissim_com.apply_volume_scale()) gagal konvergen (predicted.volume=992 vs
# observed.volume=3795, selisih ~4x) karena rasio volume observed/basis .inpx
# TIDAK SERAGAM per lengan:
#   Kapten A. Rivai        : 2824.75/810.0  = 3.487x
#   Jend. Sudirman Utara   : 5027.75/727.0  = 6.916x
#   Veteran                : 2126.75/541.0  = 3.931x
#   Jend. Sudirman Selatan : 5200.75/1780.0 = 2.922x
# Satu skalar seragam tidak bisa mencocokkan keempat rasio ini sekaligus -
# memperlebar rentangnya hanya membuat RATA-RATA cocok, tiap lengan individual
# tetap timpang. Diganti 4 skalar independen, satu per lengan.
#
# Penamaan kolom berbasis NOMOR vehicle_input (1=Rivai, 2=Utara, 3=Veteran,
# 4=Selatan sesuai CHARITAS.approaches di bawah), BUKAN nama lengan/mata
# angin - proyek ini sudah 2x kena bug arm-mapping (04_extract_field_mop.py)
# akibat penamaan berbasis nama lengan; nomor vehicle_input adalah identifier
# yang sudah diverifikasi langsung ke COM (lihat vissim_com.apply_volume_scale
# docstring) dan tidak berubah walau ada kesalahan dokumentasi nama.
VOLUME_SCALE_COLS = ["volume_scale_1", "volume_scale_2", "volume_scale_3", "volume_scale_4"]

# Rentang per kolom: batas bawah 0.6 seragam (variasi hari-ke-hari turun dari
# basis .inpx, konsisten dengan skema lama). Batas atas = rasio_observed x 1.2
# (margin 20% supaya kalibrasi punya ruang gerak, tidak mentok persis di titik
# rasio observed). Angka konkret berbasis bukti di atas, BUKAN dipilih bebas.
VOLUME_SCALE_RANGES: dict[str, tuple[float, float]] = {
    "volume_scale_1": (0.6, 4.18),   # Kapten A. Rivai        (3.487 x 1.2)
    "volume_scale_2": (0.6, 8.30),   # Jend. Sudirman Utara   (6.916 x 1.2)
    "volume_scale_3": (0.6, 4.72),   # Veteran                (3.931 x 1.2)
    "volume_scale_4": (0.6, 3.51),   # Jend. Sudirman Selatan (2.922 x 1.2)
}

# RIWAYAT INVESTIGASI 2026-09-13/15 - KESIMPULAN AKHIR: volume_scale_2 SEMPAT
# diturunkan bertahap 8.30->4.0->3.0, dan MAX_TOTAL_VOLUME_SCALE (pembatasan
# jumlah keempat volume_scale_N) sempat ditambahkan (12.0, lalu 9.0) sebagai
# respons atas kegagalan timeout VISSIM (RunContinuous() hang) yang tinggi di
# sweep-sweep verifikasi. KEDUANYA TERBUKTI KELIRU setelah investigasi lebih
# menyeluruh (27 titik gabungan, lintas SEMUA ambang volume_scale yang pernah
# dicoba): rasio sukses KONSISTEN ~48% di SEMUA ambang, termasuk titik dengan
# volume_scale RENDAH sekalipun (mis. lhs0080, total_vs=6.86, tetap gagal).
# volume_scale (per-kolom maupun total) TIDAK berkorelasi dengan kegagalan -
# kesimpulan sebelumnya adalah jebakan sampling: tiap uji verifikasi kecil
# (5-7 titik) kebetulan menunjukkan pola yang MENGHILANG saat sampel diperluas.
#
# Akar masalah SEBENARNYA: WORKER_TIMEOUT_S (di vissim_com.py) terlalu ketat
# (1800s) relatif variabilitas waktu eksekusi VISSIM yang wajar - titik
# SUKSES sendiri sering mendekati batas itu (rata-rata 1108s, std 358s,
# beberapa sampai 1780s). Diperbaiki dengan menaikkan WORKER_TIMEOUT_S ke
# 3000s (lihat vissim_com.py), BUKAN dengan membatasi ruang sampling
# volume_scale. VOLUME_SCALE_RANGES dikembalikan ke rasio_observed x 1.2
# ASLI (termasuk volume_scale_2=8.30, mencakup rasio observed Jend. Sudirman
# Utara 6.916x sepenuhnya - tidak lagi perlu ekstrapolasi di luar rentang
# training seperti sempat dikhawatirkan). MAX_TOTAL_VOLUME_SCALE dihapus
# (constraint total juga terbukti tidak relevan, hanya membuang cakupan
# rentang yang berharga tanpa manfaat).
MAX_TOTAL_VOLUME_SCALE = None

# TITIK YANG DIKELUARKAN PERMANEN 2026-09-19: lhs0005, lhs0015, lhs0024 (dari
# lhs_design_volume4.csv, sweep 182 titik dengan rentang volume_scale asli)
# GAGAL timeout (RunContinuous() >3000s x 3 percobaan) SECARA IDENTIK di 4
# sesi resume terpisah - pola konsisten, bukan kebetulan stokastik seperti
# kegagalan titik lain di sweep ini (yang umumnya sukses setelah 1-2 retry
# ulang). Ketiganya sama-sama punya volume_scale_1 DAN volume_scale_2 TINGGI
# SEKALIGUS (~3.7-4.0 dan 4.8-8.0) - kombinasi beban dua lengan berdekatan
# (Kapten A. Rivai + Jend. Sudirman Utara) yang tampaknya secara struktural
# tidak dapat dikonvergenkan VISSIM dalam waktu wajar, berbeda dari sebagian
# besar ruang parameter lain yang sudah terbukti (lewat 27 titik uji
# sebelumnya) tidak berkorelasi dengan kegagalan. Dikeluarkan dari desain
# (bukan terus di-retry) atas keputusan eksplisit pengguna - KETERBATASAN
# yang perlu didokumentasikan di bab metodologi/hasil disertasi: kombinasi
# volume_scale_1 dan volume_scale_2 yang sama-sama ekstrem tinggi tidak
# terwakili dalam dataset kalibrasi.
#
# TAMBAHAN 2026-09-23: lhs0029, lhs0030, lhs0039 GAGAL identik di 3 sesi
# resume berturut-turut (task b35a83i86, b5yh5tjs8, bdaq18xpk) - pola sama
# persis dengan kasus di atas. Parameter: volume_scale_1 3.5-4.0 DAN
# volume_scale_2 4.5-7.1 sama-sama tinggi di ketiganya, mengonfirmasi ulang
# kombinasi Rivai+Utara ekstrem sebagai zona tidak-dapat-disimulasikan.
#
# TAMBAHAN LAGI 2026-09-23 (sesi sama): lhs0041, lhs0042, lhs0045 GAGAL
# identik di 2 sesi resume berturut (task bwa1420f5, b7om3doy7) - pola
# KETIGA yang sama: volume_scale_1=2.9-3.8 DAN volume_scale_2=4.2-7.9
# sama-sama tinggi lagi. Total 9/179 titik (5%) dikeluarkan sekarang -
# SELURUHNYA (semua 9) konsisten punya volume_scale_1 di 2.9-4.0 DAN
# volume_scale_2 di 4.2-8.0 BERSAMAAN - mengonfirmasi ulang (bukan
# merevisi) hipotesis kombinasi Rivai+Utara ekstrem sebagai pemicu,
# bukan volume_scale_2 sendirian (P1 memang bervariasi bebas 1-10 di
# kesembilan titik, tapi volume_scale_1 TIDAK - selalu tinggi juga).
#
# TAMBAHAN LAGI 2026-09-25: lhs0049, lhs0051, lhs0060 GAGAL identik di 2
# sesi resume berturut (task bvqgzb8bd, baf4y7z1j) - pola KEEMPAT yang
# sama: volume_scale_1=3.48-3.83 DAN volume_scale_2=6.47-8.21 sama-sama
# tinggi lagi (bahkan lebih ekstrem dari kasus sebelumnya). Di-drop
# setelah 2x (bukan 3x seperti kasus lama) karena pola parameternya sudah
# sangat konsisten dengan 9 titik sebelumnya - menunggu percobaan ketiga
# hanya akan membuang ~2,5 jam lagi tanpa menambah keyakinan. Total
# dikeluarkan: 12/179 (6,7%). Semua 12 titik berbagi ciri yang sama:
# volume_scale_1 tinggi (>2.9) DAN volume_scale_2 tinggi (>4.2) bersamaan.
#
# TAMBAHAN 2026-09-26: lhs0070 GAGAL setelah 3 percobaan (task bbum77e4o,
# resume tunggal - bukan pola berulang lintas-sesi seperti 12 kasus di
# atas, tapi parameternya volume_scale_1=3.595 DAN volume_scale_2=7.105
# PERSIS cocok kriteria yang sudah mapan (>2.9 dan >4.2 bersamaan,
# bahkan di rentang tengah dari 12 titik sebelumnya) - di-drop langsung
# dari 1x kegagalan karena kecocokan pola parameter, bukan menunggu
# pengulangan lintas-sesi. Total dikeluarkan: 13/179 (7,3%).
#
# CATATAN TERPISAH (BUKAN bagian pola ini): lhs0066 gagal permanen 3x
# sekarang (task b6dk0pjaw, bbum77e4o, bmsuyn01k) tapi parameternya
# (volume_scale_1=2.164, volume_scale_2=4.149) TIDAK memenuhi kriteria
# >2.9/>4.2 - kegagalannya punya penyebab lain yang belum teridentifikasi.
# TIDAK di-drop di sini; masih menunggu investigasi/keputusan terpisah
# sebelum dikeluarkan. lhs0077 juga gagal permanen 3x sekarang (task
# bbum77e4o, bmsuyn01k x2) dengan parameter borderline serupa
# (volume_scale_1=2.808, volume_scale_2=5.121, vs1 sedikit di bawah 2.9) -
# TIDAK di-drop untuk alasan yang sama.
#
# TAMBAHAN 2026-09-27: lhs0061 GAGAL setelah 3 percobaan (task bmsuyn01k,
# resume tunggal). Parameternya volume_scale_1=3.872 DAN volume_scale_2=
# 4.683 PERSIS cocok kriteria yang sudah mapan (>2.9 dan >4.2 bersamaan) -
# di-drop langsung dari 1x kegagalan seperti kasus lhs0070. Total
# dikeluarkan: 14/179 (7,8%).
#
# TAMBAHAN 2026-09-29: lhs0080, lhs0081, lhs0100, lhs0105 GAGAL setelah 3
# percobaan masing-masing (task brti2ljij, resume tunggal - stuck-streak
# akhirnya terpicu oleh lhs0105/lhs0106/lhs0107 gagal berturut-turut).
# Parameternya PERSIS cocok kriteria yang sudah mapan (>2.9 dan >4.2
# bersamaan): lhs0080 (vs1=3.605, vs2=6.357), lhs0081 (vs1=3.557,
# vs2=4.726), lhs0100 (vs1=3.760, vs2=4.344), lhs0105 (vs1=3.049,
# vs2=8.208 - vs2 tertinggi dari seluruh titik yang di-drop sejauh ini).
# lhs0106 dan lhs0107 (juga gagal 3x pada sesi yang sama, memicu stuck-
# streak) TIDAK di-drop karena parameternya tidak memenuhi kriteria
# (lhs0106: vs1=3.384/vs2=1.029; lhs0107: vs1=3.844/vs2=1.764) - masuk
# kategori sama seperti lhs0066/lhs0077, menunggu investigasi terpisah.
# Total dikeluarkan: 18/179 (10,1%).
DROPPED_UNSIMULATABLE_POINTS = [
    "lhs0005", "lhs0015", "lhs0024",
    "lhs0029", "lhs0030", "lhs0039",
    "lhs0041", "lhs0042", "lhs0045",
    "lhs0049", "lhs0051", "lhs0060",
    "lhs0070", "lhs0061",
    "lhs0080", "lhs0081", "lhs0100", "lhs0105",
]


def vehicle_input_to_col(no: int) -> str:
    """Nomor VehicleInput COM (1-4) -> nama kolom volume_scale_N."""
    return f"volume_scale_{no}"


# --------------------------------------------------------------------------
# Konfigurasi lokasi
# --------------------------------------------------------------------------
@dataclass
class Approach:
    """Satu lengan pendekat simpang."""

    name: str
    queue_counter: int          # No. Queue Counter di jaringan Vissim
    delay_measurement: int      # No. Delay Measurement
    data_collection: int        # No. Data Collection Measurement
    # Segmen pengukuran waktu tempuh. Titik awal dan akhirnya HARUS sama persis
    # dengan segmen penarikan Google Traffic; kalau tidak, MOP ini kehilangan
    # satu-satunya keunggulannya, yaitu definisi yang identik di kedua sisi.
    travel_time_measurement: int | None = None
    link_length_m: float = 500.0
    # No. VehicleInput COM (Vissim.Net.VehicleInputs.ItemByKey(n)) dan volume
    # dasar hasil survei lapangan (kend/jam, dibaca LANGSUNG dari XML .inpx
    # asli via grep <vehicleInput>...<timeIntervalVehVolume volume="...">,
    # BUKAN ditebak). Dipakai oleh vissim_com.apply_volume_scale() untuk
    # DOE volume-bervariasi - lihat catatan panjang di dekat definisi PARAMS
    # soal MENGAPA ini perlu (bukti empiris proyek pendahulu: R surrogate
    # 0,26->0,857 saat volume ikut jadi dimensi sampling, bukan cuma P1-P10).
    vehicle_input: int | None = None
    base_volume_veh_h: float | None = None


@dataclass
class Site:
    name: str
    slug: str
    inpx: str                   # path file .inpx relatif terhadap data/raw
    layx: str
    cycle_time_s: float
    approaches: list[Approach] = field(default_factory=list)
    # DICOBA DIPANGKAS lalu DIBATALKAN 2026-09-19 (3600/900 -> 1800/450 ->
    # kembali ke 3600/900): uji across-run awal (mean MOP saja) tampak
    # menjanjikan (selisih -0,3% s.d. -1,6% pada 1800s), TAPI pemeriksaan
    # susulan (WAJIB dilakukan sebelum memangkas durasi produksi, jangan
    # ulangi kelalaian ini) menemukan CV antar-replikasi naik konsisten
    # ~1,2-2,2x pada durasi lebih pendek (7/8 kombinasi lengan x MOP naik,
    # sesuai prediksi teori antrian dari rasio periode evaluasi efektif -
    # akar(2700s/1350s)=1,41x, dekat rata-rata teramati 1,54x) - replication_
    # check() pilot 1800s menuntut n_runs=41 (bukan 23) untuk presisi yang
    # sama. Beban sim-time bersih jadi 1800x41=20,5 jam vs 3600x23=23 jam -
    # penghematan HANYA ~11%, tidak sepadan kerumitan mengelola dua skema
    # data berbeda untuk satu dataset kalibrasi. Dikembalikan ke 3600/900/23
    # semula. PELAJARAN: kapan pun durasi simulasi diusulkan dipangkas,
    # WAJIB verifikasi replication_check() pada durasi baru SEBELUM
    # merekomendasikan - menguji mean MOP saja tidak cukup.
    sim_period_s: int = 3600
    warmup_s: int = 900         # dibuang dari evaluasi
    # JANGAN 2; lihat catatan di bawah. Nilai 23 berasal dari pilot run
    # scripts/02_run_vissim.py --pilot (2026-09-09) pada anchor_default,
    # 10 replikasi awal -> replication_check() merekomendasikan 23 (didorong
    # oleh CV delay & queue_len di lengan Jend. Sudirman Selatan, presisi
    # relatif 5% pada confidence 95%). Jalankan ulang pilot bila geometri/
    # parameter berubah signifikan.
    n_runs: int = 23
    rand_seed: int = 42
    rand_seed_incr: int = 1


# Simpang Charitas. Nomor counter di bawah dicocokkan terhadap jaringan asli
# "0.Sp Charitas - Vissim 8/Eksisting - Vissim 8.inpx" (dibaca langsung dari
# XML .inpx, bukan ditebak). QueueCounter, DelayMeasurement, dan
# VehicleTravelTimeMeasurement memang 1-4 per lengan, urutan A. Rivai ->
# Sudirman Utara -> Veteran -> Sudirman Selatan - cocok dengan versi lama.
#
# DataCollectionMeasurement TIDAK 1-4. Tiap lengan punya 5 measurement
# terpisah (agregat, belok kiri, lurus, belok kanan, u-turn), jadi nomor
# agregat per lengan adalah 1, 6, 11, 16 - bukan 1, 2, 3, 4. Nomor lama
# sebelumnya diam-diam membaca DataCollectionMeasurement no.2/3/4 (yaitu
# "Kapten A. Rivai (Turn Left)" / "Jend. Sudirman Utara (Turn Left)" / dst)
# untuk tiga lengan terakhir - subset gerakan, bukan volume total lengan.
# Jalankan scripts/00_discover_network.py untuk verifikasi ulang bila jaringan
# diubah.
# Nomor VehicleInput dan volume dasar (kend/jam) dibaca LANGSUNG dari XML
# .inpx asli via regex atas <vehicleInput no="N" name="...">...
# <timeIntervalVehVolume volume="...">, dikonfirmasi urutan No 1-4 SAMA
# dengan urutan Approach di atas (A. Rivai -> Sudirman Utara -> Veteran ->
# Sudirman Selatan). Terverifikasi ULANG langsung terhadap COM PTV Vissim 8
# nyata (2026-09-09) via AttValue('Volume(1)') = 810.0, cocok dengan XML.
# base_volume_veh_h dipakai vissim_com.apply_volume_scale() sebagai titik
# 100% untuk DOE volume-bervariasi.
CHARITAS = Site(
    name="Simpang Charitas",
    slug="charitas",
    inpx="charitas.inpx",
    layx="charitas.layx",
    cycle_time_s=191.0,         # PAGI. SORE perlu direkonsiliasi (lihat README).
    approaches=[
        Approach("Kapten A. Rivai",        1, 1, 1,  travel_time_measurement=1,
                  vehicle_input=1, base_volume_veh_h=810.0),
        Approach("Jend. Sudirman Utara",   2, 2, 6,  travel_time_measurement=2,
                  vehicle_input=2, base_volume_veh_h=727.0),
        Approach("Veteran",                3, 3, 11, travel_time_measurement=3,
                  vehicle_input=3, base_volume_veh_h=541.0),
        Approach("Jend. Sudirman Selatan", 4, 4, 16, travel_time_measurement=4,
                  vehicle_input=4, base_volume_veh_h=1780.0),
    ],
)

SITES = {"charitas": CHARITAS}


# --------------------------------------------------------------------------
# Catatan jumlah replikasi
# --------------------------------------------------------------------------
# Berkas Input_PTV_Vissim_Sp_Charitas_2026.xlsx menyetel Number of runs = 2.
# Dua replikasi tidak cukup untuk model stokastik: rata-rata MOP dari 2 seed
# punya galat baku yang besar, sehingga sinyal parameter tenggelam dalam derau
# seed. Default paket ini 10; jumlah minimum yang benar dihitung dari koefisien
# variasi MOP lewat neurodrivez3.runner.required_runs().
MIN_RUNS_WARNING = 10
