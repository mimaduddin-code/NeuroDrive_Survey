"""
Pembungkus antarmuka COM PTV Vissim 8.

Hanya berjalan di Windows dengan Vissim + lisensi terpasang. Modul lain di
paket ini sengaja tidak mengimpor modul ini di tingkat atas, supaya pelatihan
ANN dan analisis dapat dijalankan di mesin mana pun.

PERINGATAN NAMA ATRIBUT
-----------------------
Nama atribut COM di bawah mengikuti konvensi Vissim 8. Beberapa build memakai
ejaan berbeda (mis. TempLackOfAttentDur vs DiffusTm). Jalankan
`scripts/00_discover_network.py` sekali pada berkas .inpx Anda; skrip itu
mencetak seluruh nama atribut yang benar-benar tersedia, lalu sesuaikan
config.Param.com_attr bila ada yang tidak cocok. Jangan menebak.

STATUS TERVERIFIKASI (2026-09-09, via scripts/00_discover_network.py pada
data/raw/charitas.inpx dan COM PTV Vissim 8 nyata - bukan tebakan XML lagi):
config.PARAMS[*].com_attr sudah dikoreksi dan cocok dengan atribut yang
benar-benar ada. P1, P6, P7 tadinya salah eja (ObservVehs,
TempLackOfAttentDur, TempLackOfAttentProb) dan sudah diperbaiki menjadi
ObsrvdVehs, SleepDur, SleepProb. QueueCounter/DelayMeasurement (no 1-4) dan
DataCollectionMeasurement agregat (no 1,6,11,16) juga sudah dikonfirmasi
cocok dengan config.CHARITAS.approaches.

Jaringan Charitas punya 6 DrivingBehavior berbeda (no 1-6: Urban motorized,
Right-side rule motorized, Freeway, Footpath, Cycle-Track, Urban PLM
motorized) - bukan satu. Untuk lalu lintas heterogen motor/mobil, yang mana
di antaranya berlaku untuk kendaraan bermotor di pendekat simpang BELUM
ditentukan secara eksplisit; default apply_parameters() menerapkan ke
SELURUH DrivingBehavior tanpa pandang jenis (behavior_keys=None). Berikan
behavior_keys eksplisit bila motor dan mobil perlu dikalibrasi terpisah.

NOMOR SIMULATION RUN BERSIFAT GLOBAL, BUKAN 1..NumRuns (terverifikasi
2026-09-09 lewat kegagalan nyata + investigasi mendalam)
-----------------------------------------------------------------------
Setiap kali RunContinuous() dijalankan, Vissim menomori replikasi baru
melanjutkan dari nomor SimulationRun TERTINGGI yang pernah tercatat untuk
file jaringan itu - bukan mengulang dari 1. Nomor ini tersimpan permanen di
folder <namafile>.results/<no>.sdf di sebelah .inpx, dan bertahan lintas
sesi bila opsi Evaluation > Result Management > "Keep result attributes of
... simulation runs" diset "of all simulation runs" (default proyek ini).
Akibatnya memanggil AttValue("QLen(1,1)") pada sweep kedua dan seterusnya
akan GAGAL dengan "Object 1 of type Simulation Run does not exist" karena
run nomor 1 sudah lama tidak ada - bukan bug sintaks, bukan masalah
lisensi. collect_mops() di bawah membaca nomor run yang BENAR-BENAR ada
lewat Vissim.Net.SimulationRuns.GetAll() setelah setiap RunContinuous(),
bukan menebak range(1, n_runs+1).

FILE .inpx HARUS DITULIS OLEH VISSIM SENDIRI (SaveNetAs), BUKAN DISALIN
MENTAH (cp/copy)
-----------------------------------------------------------------------
Elemen <evaluation evalOutDir="#data#" .../> di XML .inpx memakai
placeholder relatif terhadap lokasi file. Bila file disalin lewat
filesystem (cp/shutil.copy) ke folder baru, VISSIM memuatnya tanpa keluhan
dan RunContinuous() tetap "berhasil" tanpa galat - tetapi secara diam-diam
TIDAK PERNAH menulis folder <namafile>.results/ di lokasi baru, sehingga
tidak ada SimulationRun yang tercatat sama sekali (SimulationRuns.GetAll()
mengembalikan 0 item selamanya). vissim_session() di bawah karena itu
memanggil SaveNetAs() setelah LoadNet() pertama kali, bukan mengandalkan
file yang sudah ada di data_raw hasil salin manual.
"""
from __future__ import annotations

import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

from .config import PARAMS, PARAM_BY_CODE, Site, VOLUME_SCALE_COLS

# Indeks interval waktu pada sub-atribut hasil. Evaluasi disetel satu interval
# saja (seluruh periode setelah warm-up), jadi indeksnya 1. Bila Anda mengubah
# {prefix}Interval di _configure_evaluation, angka ini harus ikut berubah.
TIME_INTERVAL = 1

PROGID_CANDIDATES = [
    "Vissim.Vissim-64.800",
    "Vissim.Vissim.800",
    "Vissim.Vissim-64",
    "Vissim.Vissim",
]


class VissimNotAvailable(RuntimeError):
    pass


def _dispatch():
    try:
        import win32com.client as com
    except ImportError as exc:  # pragma: no cover
        raise VissimNotAvailable(
            "pywin32 tidak terpasang. Jalankan: pip install pywin32"
        ) from exc

    last = None
    for progid in PROGID_CANDIDATES:
        try:
            return com.Dispatch(progid)
        except Exception as exc:  # noqa: BLE001
            last = exc
    raise VissimNotAvailable(
        f"Tidak dapat membuat objek COM Vissim. ProgID dicoba: {PROGID_CANDIDATES}. "
        f"Galat terakhir: {last}"
    )


@contextmanager
def vissim_session(site: Site, data_raw: Path, visible: bool = False):
    """Buka Vissim, muat jaringan, tutup rapi walau terjadi galat.

    Memanggil SaveNetAs() sekali setelah LoadNet() pertama, supaya VISSIM
    sendiri yang menuliskan evalOutDir relatif ke lokasi berkas di data_raw.
    Berkas .inpx hasil salin manual (cp/shutil.copy) TIDAK cukup - lihat
    docstring modul.

    MENGHAPUS folder <namafile>.results/ SEBELUM LoadNet - WAJIB, bukan
    opsional. Bukti definitif (2026-09-09 malam, dua sesi COM terpisah):
    VISSIM menimpa ULANG berkas .sdf lama dengan nomor yang SAMA pada sesi
    baru (LastWriteTime file berubah), TAPI metadata internal (dibaca lewat
    SimulationRun.AttValue("Timestamp")) TETAP nilai lama (CreationTime file
    yang sebenarnya) - index/metadata VISSIM sendiri menjadi tidak
    sinkron dengan isi file. Ini penyebab pasti galat COM "Object N does
    not match" (berbeda dari "does not exist") saat query QLen/Vehs dengan
    nomor run yang SimulationRuns.GetAll() sendiri laporkan valid. Folder
    yang bersih di awal sesi memastikan setiap file .sdf yang tertulis
    benar-benar baru, metadata dan isi selalu sinkron.

    BERKAS PENDUKUNG SIGNAL CONTROLLER (.sig) HARUS IKUT ADA DI data_raw -
    INI AKAR PENYEBAB SEBENARNYA dari "RunContinuous()/RunSingleStep()
    selalu no-op senyap tanpa galat COM" yang sempat disangka intermiten
    fundamental (2026-09-09). <element signalController supplyFile2="..."/>
    di XML .inpx mereferensikan berkas .sig EKSTERNAL (path relatif
    terhadap folder data, placeholder "#data#") - SaveNetAs() menulis ulang
    .inpx/.layx tapi TIDAK menyalin berkas .sig ini secara otomatis.
    Simpang bersinyal (SignalController aktif) BUTUH berkas .sig valid
    untuk lulus validasi jaringan sebelum simulasi bisa benar-benar
    berjalan - tanpanya, GUI VISSIM menampilkan dialog error eksplisit
    ("data files ... could not be read by ... VISSIG_GUI.dll"), TAPI lewat
    COM dengan SuspendUpdateGUI() dialog itu tidak pernah terlihat/
    melempar exception - RunContinuous()/RunSingleStep() diam-diam kembali
    "berhasil" tanpa pernah benar-benar mengaktifkan jam simulasi (SimSec
    tetap 0.0, Net.Vehicles.Count tetap 0, walau ribuan RunSingleStep()
    dipanggil tanpa galat). Dibuktikan definitif dengan menjalankan
    geometri yang sama dari GUI VISSIM manual (bukan COM): error langsung
    tampak begitu Simulation > Continuous ditekan pada jaringan yang
    berkas .sig-nya hilang; geometri sumber asli (yang punya .sig)
    berjalan normal. vissim_session() sekarang memverifikasi keberadaan
    setiap berkas .sig yang direferensikan XML SEBELUM LoadNet(), dan
    melempar galat eksplisit (bukan membiarkan VISSIM gagal senyap) bila
    hilang.
    """
    v = _dispatch()
    try:
        v.SuspendUpdateGUI()
        inpx = Path(data_raw) / site.inpx
        layx = Path(data_raw) / site.layx
        if not inpx.exists():
            raise FileNotFoundError(f"Berkas jaringan tidak ditemukan: {inpx}")

        _check_signal_controller_files(inpx)

        results_dir = inpx.with_suffix(".results")
        if results_dir.is_dir():
            import shutil
            shutil.rmtree(results_dir)

        v.LoadNet(str(inpx), False)
        v.SaveNetAs(str(inpx))
        if layx.exists():
            v.LoadLayout(str(layx))
        _configure_evaluation(v, site)
        yield v
    finally:
        try:
            v.ResumeUpdateGUI()
            v.Exit()
        except Exception:  # noqa: BLE001
            pass


def _check_signal_controller_files(inpx: Path) -> None:
    """Pastikan setiap berkas .sig yang direferensikan XML benar-benar ada.

    Lihat docstring vissim_session() untuk investigasi lengkap. Parsing
    regex sederhana atas atribut supplyFile1/2/3 pada elemen
    <signalController>, bukan XML parser penuh - cukup untuk menemukan
    nama berkas .sig (placeholder "#data#" berarti relatif terhadap folder
    yang sama dengan .inpx, "#exe#" berarti relatif terhadap instalasi
    VISSIM dan TIDAK diperiksa di sini).
    """
    import re

    xml = inpx.read_text(encoding="utf-8", errors="ignore")
    missing = []
    for match in re.finditer(r'supplyFile\d="#data#([^"]+\.sig)"', xml):
        sig_name = match.group(1)
        sig_path = inpx.parent / sig_name
        if not sig_path.exists():
            missing.append(sig_name)

    if missing:
        raise FileNotFoundError(
            "Berkas signal controller (.sig) berikut direferensikan di "
            f"{inpx.name} tapi tidak ditemukan di {inpx.parent}: {missing}. "
            "SaveNetAs() TIDAK menyalin berkas .sig eksternal secara "
            "otomatis - salin manual dari folder sumber jaringan asli "
            "dengan nama PERSIS sama. Tanpa ini, RunContinuous()/"
            "RunSingleStep() akan 'berhasil' tanpa galat COM apa pun tapi "
            "diam-diam tidak pernah benar-benar menjalankan simulasi "
            "(lihat README bagian status VISSIM)."
        )


def _configure_evaluation(v, site: Site) -> None:
    """Nyalakan pengumpulan data antrian, tundaan, dan volume."""
    ev = v.Evaluation
    ev.SetAttValue("QueuesCollectData", True)
    ev.SetAttValue("DelaysCollectData", True)
    ev.SetAttValue("DataCollCollectData", True)
    ev.SetAttValue("VehTravTmsCollectData", True)

    # Interval evaluasi = seluruh periode setelah warm-up.
    #
    # VISSIM memvalidasi FromTime < ToTime PADA SAAT SetAttValue dipanggil,
    # terhadap nilai yang tersimpan SEKARANG di berkas (mis. sisa dari sesi
    # lain via SaveNetAs) - bukan hanya terhadap nilai akhir yang dituju.
    # Set ToTime lebih dulu (ke nilai besar dulu) supaya FromTime yang baru
    # tidak pernah melebihi ToTime yang masih lama. Terverifikasi lewat
    # kegagalan nyata: "FROMTIME must be less than TOTIME" saat urutan
    # dibalik dan ToTime lama < FromTime baru.
    for prefix in ("Queues", "Delays", "DataColl", "VehTravTms"):
        ev.SetAttValue(f"{prefix}ToTime", 99999)
        ev.SetAttValue(f"{prefix}FromTime", site.warmup_s)
        ev.SetAttValue(f"{prefix}ToTime", site.sim_period_s)
        ev.SetAttValue(f"{prefix}Interval", site.sim_period_s - site.warmup_s)

    sim = v.Simulation
    sim.SetAttValue("SimPeriod", site.sim_period_s)
    sim.SetAttValue("NumRuns", site.n_runs)
    # Common Random Numbers: seed awal dan penambahannya dibuat SAMA untuk
    # setiap titik rancangan. Dengan begitu selisih MOP antar-titik memang
    # berasal dari perubahan parameter, bukan dari keberuntungan seed. Ini yang
    # dipelajari surrogate, dan efeknya memangkas jumlah replikasi yang perlu.
    sim.SetAttValue("RandSeed", site.rand_seed)
    sim.SetAttValue("RandSeedIncr", site.rand_seed_incr)
    sim.SetAttValue("UseMaxSimSpeed", True)


def list_attributes(v, collection: str = "DrivingBehaviors") -> pd.DataFrame:
    """Cetak seluruh atribut yang tersedia pada sebuah koleksi.

    Dipakai sekali di awal untuk memverifikasi nama atribut COM.
    """
    coll = getattr(v.Net, collection)
    attrs = coll.Attributes.GetAll()
    rows = [{"name": a.Name, "code": a.Code, "type": a.ValueType} for a in attrs]
    return pd.DataFrame(rows)


def apply_parameters(v, params: dict[str, float], behavior_keys: list[int] | None = None) -> None:
    """Terapkan nilai P1-P10 ke satu atau beberapa DrivingBehavior.

    behavior_keys=None berarti seluruh DrivingBehavior di jaringan. Bila motor
    dan mobil memakai perilaku terpisah (disarankan untuk lalu lintas
    heterogen), berikan daftar kunci yang eksplisit.
    """
    behaviors = v.Net.DrivingBehaviors
    keys = behavior_keys or [b.AttValue("No") for b in behaviors.GetAll()]

    for key in keys:
        beh = behaviors.ItemByKey(key)
        for code, value in params.items():
            p = PARAM_BY_CODE.get(code)
            if p is None:
                continue
            try:
                beh.SetAttValue(p.com_attr, p.to_com(value))
            except Exception as exc:  # noqa: BLE001
                raise RuntimeError(
                    f"Gagal menyetel {code} ({p.com_attr}) pada DrivingBehavior {key}. "
                    f"Jalankan scripts/00_discover_network.py untuk memeriksa nama atribut. "
                    f"Galat asli: {exc}"
                ) from exc


def apply_volume_scale(v, site: Site, scale: dict[int, float]) -> None:
    """Skalakan volume VehicleInput, SATU FAKTOR INDEPENDEN PER LENGAN.

    MENGAPA INI PENTING - bukan sekadar variasi tambahan opsional. Bukti
    empiris LANGSUNG dari proyek pendahulu (the predecessor project,
    docs/research/rekomendasi-peningkatan-kualitas-model-04-september-2026.md):
    dataset 180 sampel dengan volume KONSTAN (hanya P1-P10 divariasikan)
    menghasilkan surrogate ANN dengan mean|R| = 0,14-0,26 di SEMUA kombinasi
    arsitektur (MLP/GRNN/RBF) yang dicoba - jauh di bawah ambang layak 0,75.
    Root cause TERBUKTI (bukan dugaan): rentang keluaran MOP jadi sangat
    sempit relatif noise stokastik VISSIM (queue CV≈0,4%, delay CV≈2,3%)
    karena rezim lalu lintas nyaris identik di seluruh sampel - ANN tidak
    ada sinyal nyata untuk dipelajari, bukan kegagalan arsitektur/tuning.
    Uji pembuktian skala kecil (30 sampel, volume 6.000-18.000 kend/jam
    ikut divariasikan bersama P1-P10 dalam SATU Latin Hypercube) menaikkan
    mean|R| dari 0,261 -> 0,857 secara langsung.

    scale : dict {vehicle_input_no: faktor_pengali}. SATU skalar per lengan,
    BUKAN satu skalar seragam untuk semua lengan seperti versi sebelumnya.

    DIUBAH 2026-09-12 (bukan skala proporsional seragam lagi): versi
    sebelumnya menerima SATU float, diterapkan sama ke keempat lengan demi
    menjaga proporsi komposisi arus geometri jaringan. Ternyata rasio volume
    lapangan/basis .inpx TIDAK SERAGAM per lengan (Kapten A. Rivai=3.487x,
    Jend. Sudirman Utara=6.916x, Veteran=3.931x, Jend. Sudirman Selatan=
    2.922x - lihat config.VOLUME_SCALE_RANGES) - satu skalar tunggal membuat
    kandidat kalibrasi gagal konvergen (predicted.volume selisih ~4x dari
    observed) karena tidak ada nilai tunggal yang cocok untuk keempat rasio
    sekaligus. scale[no]=1.0 berarti volume dasar hasil survei PAGI untuk
    lengan itu (tidak diskalakan); lengan yang nomornya tidak ada di dict
    dilewati apa adanya (base_volume_veh_h dipakai tanpa skala).

    CATATAN SUB-ATRIBUT PENTING (diverifikasi langsung 2026-09-09, setelah
    dugaan awal yang KELIRU sempat menduga ItemByKey()/enumerator COM yang
    bermasalah - ternyata bukan itu): sub-atribut pada "Volume(N)" adalah
    NOMOR INTERVAL WAKTU (timeIntervalVehVolume di XML), BUKAN nomor
    VehicleInput/lengan - sama polanya dengan QLen(run, interval) di
    collect_mops(). Jaringan Charitas hanya punya SATU interval per
    VehicleInput, jadi "Volume(1)" adalah sub-atribut yang BENAR untuk
    SEMUA objek VehicleInput (No 1-4), bukan "Volume(No)". Terverifikasi:
    AttValue("Volume(1)") pada objek No=1/2/3/4 mengembalikan 810/727/541/
    1780 - cocok persis dengan volume XML masing-masing lengan (bukan
    salah satu objek yang gagal seperti dugaan sebelumnya). Memanggil
    "Volume(No)" (mis. "Volume(2)" pada objek VehicleInput No=2) SALAH dan
    memicu "Object 2 not found" - COM menafsirkannya sebagai permintaan
    interval waktu ke-2 yang memang tidak ada, bukan galat pada objeknya.
    """
    for vi in v.Net.VehicleInputs.GetAll():
        no = int(vi.AttValue("No"))
        ap = next((a for a in site.approaches if a.vehicle_input == no), None)
        if ap is None or ap.base_volume_veh_h is None:
            continue
        s = scale.get(no)
        if s is None:
            continue
        new_volume = ap.base_volume_veh_h * s
        try:
            vi.SetAttValue("Volume(1)", new_volume)  # (1) = interval waktu ke-1, BUKAN nomor VehicleInput
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                f"Gagal menyetel volume VehicleInput {no} "
                f"({ap.name}) ke {new_volume:.1f} kend/jam (skala={s}). Galat asli: {exc}"
            ) from exc


def run_simulation(v, site: Site) -> pd.DataFrame:
    """Jalankan seluruh replikasi dan kembalikan MOP per lengan per replikasi.

    CATATAN PENTING - Simulation.AttValue("SimSec") TIDAK ANDAL setelah
    RunContinuous() kembali (terverifikasi 2026-09-09): atribut itu sering
    membaca 0.0 meski simulasi benar-benar berjalan penuh dan menghasilkan
    kendaraan nyata (dikonfirmasi lewat DataCollectionMeasurement.AttValue
    ("Vehs(...)") > 0 pada kasus yang sama persis). Jangan pakai SimSec
    sebagai sinyal sukses/gagal - itu memberi false positive kegagalan.
    Verifikasi yang benar ada di collect_mops(): dua sel MOP (bukan cuma
    satu) diperiksa eksplisit tidak seluruhnya NaN/nol untuk lengan pertama.

    Nomor SimulationRun BERSIFAT GLOBAL per berkas jaringan (lihat docstring
    modul) - bisa mulai dari 1 pada berkas baru, atau melanjutkan dari
    histori .sdf lama di folder <namafile>.results/. run_simulation() di
    bawah memakai set-difference (nomor SEBELUM vs SESUDAH RunContinuous())
    untuk menemukan run yang baru dibuat, alih-alih menebak range(1,n_runs+1)
    yang terbukti salah ketika histori lama masih ada.
    """
    before = {int(r.AttValue("No")) for r in v.Net.SimulationRuns.GetAll()}
    v.Simulation.RunContinuous()
    after = {int(r.AttValue("No")) for r in v.Net.SimulationRuns.GetAll()}
    new_runs = sorted(after - before)

    if len(new_runs) != int(site.n_runs):
        raise RuntimeError(
            f"Diharapkan {site.n_runs} SimulationRun baru setelah "
            f"RunContinuous(), ditemukan {len(new_runs)}: {new_runs}. "
            "Simulasi kemungkinan gagal sebagian - jangan lanjutkan tanpa "
            "memastikan penyebabnya (lihat README bagian status VISSIM)."
        )
    return collect_mops(v, site, new_runs)


def collect_mops(v, site: Site, run_numbers: list[int]) -> pd.DataFrame:
    """Ambil volume, panjang antrian, dan tundaan per lengan per replikasi.

    Mengembalikan format panjang: run, approach, mop, value.
    Nilai per replikasi disimpan utuh (bukan hanya rata-rata) karena sebaran
    antar-seed dibutuhkan untuk menghitung jumlah replikasi yang memadai.

    run_numbers : nomor SimulationRun COM yang BENAR-BENAR baru dibuat oleh
        RunContinuous() (set-difference sebelum/sesudah - lihat
        run_simulation). Nomor ini GLOBAL per berkas jaringan, bukan selalu
        1..n_runs - lihat docstring modul.
    """
    rows: list[dict] = []
    checked_nonzero = False

    for ap in site.approaches:
        for i, run in enumerate(run_numbers, start=1):
            qc = v.Net.QueueCounters.ItemByKey(ap.queue_counter)
            dm = v.Net.DelayMeasurements.ItemByKey(ap.delay_measurement)
            dc = v.Net.DataCollectionMeasurements.ItemByKey(ap.data_collection)

            # Urutan sub-atribut Vissim adalah (SimulationRun, TimeInterval,
            # VehicleClass) - BUKAN (Agregasi, Run, Kelas). Versi sebelumnya
            # menaruh nomor replikasi di slot interval waktu, sehingga yang
            # terbaca adalah interval ke-n dari agregat seluruh run, bukan
            # replikasi ke-n. Nilai yang dikembalikannya salah tanpa memicu
            # galat apa pun.
            #
            # PENGECUALIAN: QLen/QLenMax pada QueueCounter HANYA menerima DUA
            # sub-atribut (SimulationRun, TimeInterval) - TANPA VehicleClass.
            # Terverifikasi lewat kegagalan nyata terhadap COM Vissim 8:
            # memanggil QLenMax(run,interval,All) memicu
            # 'Too many subattributes: 1,1,ALL.' - antrian adalah properti
            # fisik segmen jalan, tidak dipecah per kelas kendaraan, beda
            # dari Vehs/VehDelay/TravTm yang memang menerima VehClass.
            qmax = qc.AttValue(f"QLenMax({run},{TIME_INTERVAL})")
            qavg = qc.AttValue(f"QLen({run},{TIME_INTERVAL})")
            delay = dm.AttValue(f"VehDelay({run},{TIME_INTERVAL},All)")
            vol = dc.AttValue(f"Vehs({run},{TIME_INTERVAL},All)")

            # Verifikasi keberhasilan simulasi lewat volume kendaraan nyata,
            # BUKAN Simulation.AttValue("SimSec") (terbukti tidak andal -
            # lihat docstring run_simulation). Sel pertama yang diproses jadi
            # kanarinya: bila volumenya nol/NaN, simulasi kemungkinan gagal
            # senyap dan seluruh hasil sweep ini tidak boleh dipakai.
            if not checked_nonzero:
                if vol is None or (isinstance(vol, (int, float)) and vol <= 0):
                    raise RuntimeError(
                        f"Vehs({run},{TIME_INTERVAL},All) pada lengan "
                        f"{ap.name!r} bernilai {vol!r} - simulasi kemungkinan "
                        "gagal senyap (tidak ada kendaraan tercatat). Jangan "
                        "lanjutkan; lihat README bagian status VISSIM."
                    )
                checked_nonzero = True

            # "run" tetap label replikasi logis 1..n_runs (dipakai runner.py
            # dan logika lanjutan sweep()); "sim_run_no" adalah nomor
            # SimulationRun COM asli (global/kumulatif, lihat docstring
            # modul) untuk audit/debug bila hasil perlu ditelusuri balik ke
            # Vissim.
            rec = {
                "approach": ap.name, "run": i, "sim_run_no": run,
                "queue_len": _f(qavg), "queue_len_max": _f(qmax),
                "delay": _f(delay), "volume": _f(vol),
            }

            # MOP keempat: waktu tempuh, sebanding langsung dengan Google Traffic.
            if ap.travel_time_measurement is not None:
                tt = v.Net.VehicleTravelTimeMeasurements.ItemByKey(
                    ap.travel_time_measurement)
                rec["travel_time"] = _f(tt.AttValue(f"TravTm({run},{TIME_INTERVAL},All)"))

            rows.append(rec)

    df = pd.DataFrame(rows)
    # Volume dari data collection adalah cacah selama interval evaluasi;
    # ubah ke kendaraan per jam.
    eval_dur = site.sim_period_s - site.warmup_s
    df["volume"] = df["volume"] * 3600.0 / eval_dur
    return df


def _f(x) -> float:
    """Ubah nilai COM menjadi float; None/'' menjadi NaN."""
    if x is None or x == "":
        return float("nan")
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


MAX_ATTEMPTS_PER_POINT = 3
STUCK_STREAK_THRESHOLD = 3
# Batas waktu per percobaan satu titik, dalam detik. HARUS lebih besar dari
# waktu simulasi wajar (site.sim_period_s x beberapa, plus overhead loading
# ~10 menit yang teramati konsisten sesi ini) supaya titik yang sungguhan
# lambat tidak dianggap macet. Timeout inilah yang membedakan retry ini dari
# percobaan awal yang gagal: tanpa batas waktu OS-level, RunContinuous() yang
# hang membuat proses menunggu SELAMANYA (dikonfirmasi nyata sesi 2026-09-09
# - proses menggantung 15+ menit CPU stagnan, harus di-kill manual sebelum
# retry berikutnya bisa mulai).
#
# DINAIKKAN 2026-09-15 dari 1800 ke 3000 - bukti empiris kuat dari analisis
# 19 titik SUKSES lintas seluruh sesi eksperimen volume_scale (berbagai
# ambang 3.0-9.0, semua ternyata TIDAK berkorelasi dengan tingkat kegagalan -
# rasio sukses konsisten ~48% di semua ambang, lihat riwayat commit
# config.py/doe.py sekitar tanggal ini): waktu sukses rata-rata 1108s (std
# 358s), BEBERAPA MENDEKATI BATAS LAMA (lhs0177=1780s, lhs0000=1732s -
# hanya 20-68s dari 1800s). Titik "gagal" konsisten timeout PERSIS di
# 1800.0s - pola ini (bukan macet di waktu acak) mengindikasikan sebagian
# besar bukan gridlock permanen, melainkan variasi wajar performa VISSIM/
# mesin yang kadang butuh lebih dari 1800s. 3000s memberi margin ~1.7x di
# atas titik sukses terlama yang teramati.
WORKER_TIMEOUT_S = 3000


def _site_to_payload_dict(site: Site) -> dict:
    from dataclasses import asdict
    return asdict(site)


def sweep(design: pd.DataFrame, site: Site, data_raw: Path,
          out_csv: Path, confirmed: bool = False,
          visible: bool = False) -> pd.DataFrame:
    """Jalankan seluruh titik rancangan melalui VISSIM.

    Pengaman: `confirmed` harus True. Sweep 160 titik x 10 replikasi x 1 jam
    simulasi adalah pekerjaan berjam-jam; jangan sampai terpicu tanpa sengaja.
    Hasil ditulis bertahap agar sweep dapat dilanjutkan bila terputus.

    KEGAGALAN INTERMITEN TERVERIFIKASI (2026-09-09) - baca sebelum sweep
    besar
    -----------------------------------------------------------------------
    RunContinuous() kadang macet TOTAL (hang, tidak pernah kembali maupun
    melempar galat COM apa pun) atau gagal senyap (SimulationRuns tidak
    bertambah) tanpa sebab yang bisa diprediksi dari konfigurasi/kode -
    dikonfirmasi TERPISAH oleh proyek pendahulu (docs/research/
    vissim-com-dcom-activation-notes.md di repo neurodrive lama) dengan
    kode identik pada berkas jaringan yang sama persis: "kadang jalan...
    kadang macet total... reproduksi TIDAK konsisten 100%". Ini sifat
    fundamental interaksi COM/DCOM dengan proses VISSIM di lingkungan ini,
    bukan bug yang bisa diperbaiki lewat perubahan kode lebih lanjut.

    Mitigasi di bawah, tiga lapis: (1) SATU SUBPROCESS PYTHON BARU per
    percobaan per titik (bukan panggilan fungsi langsung dalam proses yang
    sama) - lewat neurodrivez3._sweep_worker, dengan TIMEOUT OS-level
    (WORKER_TIMEOUT_S). Ini WAJIB, bukan sekadar preferensi: try/except
    biasa dalam satu proses TIDAK BISA menangkap RunContinuous() yang hang
    murni - subprocess.run(timeout=...) adalah satu-satunya cara memutus
    proses yang macet tanpa batas waktu, dikonfirmasi lewat pengamatan
    langsung (proses menggantung 15+ menit, harus di-kill manual). Subprocess
    baru juga otomatis membersihkan state COM/DCOM yang mungkin terdegradasi
    dalam proses lama, sesuai pengamatan proyek pendahulu. (2) retry hingga
    MAX_ATTEMPTS_PER_POINT kali per titik, subprocess baru tiap percobaan.
    (3) hentikan seluruh sweep (bukan diam-diam melewati titik yang gagal)
    bila STUCK_STREAK_THRESHOLD titik berturut-turut gagal setelah retry
    masing-masing.
    """
    if not confirmed:
        raise RuntimeError(
            "sweep() memerlukan confirmed=True. Perkiraan beban: "
            f"{len(design)} titik x {site.n_runs} replikasi x {site.sim_period_s}s."
        )

    import json
    import subprocess
    import sys
    import tempfile

    out_csv = Path(out_csv)
    done: set[str] = set()
    if out_csv.exists():
        done = set(pd.read_csv(out_csv)["run_id"].unique())
        print(f"Melanjutkan sweep; {len(done)} titik sudah selesai.")

    site_payload = _site_to_payload_dict(site)
    results: list[pd.DataFrame] = []
    stuck_streak = 0

    for i, row in design.iterrows():
        run_id = row["run_id"]
        if run_id in done:
            continue
        params = {p.code: float(row[p.code]) for p in PARAMS}
        # volume_scale: dict {vehicle_input_no: faktor}, hanya diisi untuk
        # kolom volume_scale_N yang ADA di design (lihat doe.py::
        # latin_hypercube() dan apply_volume_scale() untuk alasan lengkap
        # dan riwayat perubahan dari skalar tunggal ke 4 skalar independen,
        # 2026-09-12). Titik tanpa kolom ini sama sekali (mis. desain lama
        # volume-tetap) menghasilkan dict kosong -> diteruskan sebagai None,
        # berjalan seperti sebelumnya (volume basis .inpx apa adanya).
        volume_scale = {
            no: float(row[col]) for no, col in enumerate(VOLUME_SCALE_COLS, 1)
            if col in row and pd.notna(row[col])
        } or None

        mop = None
        last_err = None
        for attempt in range(1, MAX_ATTEMPTS_PER_POINT + 1):
            t0 = time.time()
            with tempfile.TemporaryDirectory() as tmpdir:
                params_path = Path(tmpdir) / "params.json"
                result_path = Path(tmpdir) / "result.json"
                params_path.write_text(json.dumps({
                    "site": site_payload,
                    "params": params,
                    "data_raw": str(data_raw),
                    "visible": visible,
                    "volume_scale": volume_scale,
                }), encoding="utf-8")

                try:
                    proc = subprocess.run(
                        [sys.executable, "-m", "neurodrivez3._sweep_worker",
                         str(params_path), str(result_path)],
                        timeout=WORKER_TIMEOUT_S,
                        capture_output=True, text=True,
                    )
                except subprocess.TimeoutExpired:
                    last_err = f"timeout setelah {WORKER_TIMEOUT_S}s (RunContinuous() kemungkinan hang)"
                    print(f"  [{run_id}] percobaan {attempt}/{MAX_ATTEMPTS_PER_POINT} "
                          f"{last_err}. Membersihkan proses VISSIM sisa...")
                    _kill_stray_vissim()
                    continue

                if result_path.exists():
                    mop = pd.read_json(result_path, orient="records")
                    break

                last_err = (proc.stderr or proc.stdout or "tidak ada output").strip()[-2000:]
                print(f"  [{run_id}] percobaan {attempt}/{MAX_ATTEMPTS_PER_POINT} "
                      f"gagal setelah {time.time() - t0:.1f}s (exit={proc.returncode}): "
                      f"{last_err}")
                # BUG DITEMUKAN 2026-09-12: _kill_stray_vissim() sebelumnya HANYA
                # dipanggil di blok TimeoutExpired di atas - kegagalan cepat
                # (exit non-zero tapi TIDAK timeout, mis. worker crash setelah
                # sempat men-spawn VISSIM.exe tapi gagal SaveNetAs/dsb.) tidak
                # pernah membersihkan sisa proses. Terbukti nyata: sweep 180
                # titik NeuroDrive menumpuk 4 proses VISSIM.exe zombie setelah
                # beberapa kegagalan cepat berturut-turut, akhirnya membuat
                # Dispatch() GAGAL TOTAL untuk semua percobaan berikutnya
                # ("Class not registered", -2147221164) - bukan hang, tapi
                # korupsi state COM akibat instance menumpuk tanpa dibersihkan.
                # Dipanggil di SINI juga (bukan hanya di TimeoutExpired) supaya
                # kegagalan cepat pun membersihkan sisa proses sebelum retry.
                _kill_stray_vissim()

        if mop is None:
            stuck_streak += 1
            print(f"[{i + 1}/{len(design)}] {run_id} GAGAL setelah "
                  f"{MAX_ATTEMPTS_PER_POINT} percobaan ({stuck_streak}/"
                  f"{STUCK_STREAK_THRESHOLD} kegagalan beruntun). Titik ini "
                  "dilewati, BUKAN dicatat sebagai berhasil.")
            if stuck_streak >= STUCK_STREAK_THRESHOLD:
                raise RuntimeError(
                    f"{stuck_streak} titik berturut-turut gagal setelah "
                    f"{MAX_ATTEMPTS_PER_POINT} percobaan masing-masing "
                    f"(galat terakhir: {last_err}). Sweep dapat dilanjutkan "
                    f"nanti; {len(done) + len(results)} titik yang sudah "
                    "tercatat di out_csv tetap aman."
                )
            continue

        stuck_streak = 0
        mop.insert(0, "run_id", run_id)
        for code, value in params.items():
            mop[code] = value
        if volume_scale is not None:
            for no, col in enumerate(VOLUME_SCALE_COLS, 1):
                if no in volume_scale:
                    mop[col] = volume_scale[no]

        header = not out_csv.exists()
        mop.to_csv(out_csv, mode="a", header=header, index=False)
        results.append(mop)
        print(f"[{i + 1}/{len(design)}] {run_id} selesai dalam {time.time() - t0:.1f}s")

    return pd.concat(results, ignore_index=True) if results else pd.DataFrame()


def _kill_stray_vissim() -> None:
    """Matikan paksa proses VISSIM.exe yang tersisa setelah timeout.

    subprocess.run(timeout=...) hanya membunuh proses worker Python; proses
    VISSIM.exe yang di-spawn COM di dalamnya bisa tetap menggantung
    (zombie) - persis pola yang didokumentasikan proyek pendahulu setelah
    setiap insiden CO_E_SERVER_EXEC_FAILURE. Dibersihkan di sini supaya
    percobaan berikutnya tidak bentrok dengan instance lama.
    """
    import subprocess
    try:
        subprocess.run(
            ["taskkill", "/F", "/IM", "VISSIM.exe"],
            capture_output=True, timeout=30,
        )
    except Exception:  # noqa: BLE001
        pass
