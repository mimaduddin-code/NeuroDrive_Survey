r"""
Putaran 2: kandidat P1-P10 dari tiga arsitektur (14-8-1, 14-16-1, 14-32-16-1) dilatih ulang dengan 410 titik; biaya volume + antrean.

Kandidat (permintaan lapangan S1, parameter dibulatkan dari hasil differential evolution):
  v8a  A, tanpa batasan      P1=1, P3=5,31 m
  v8b  B, batasan D4 (benih 1) P1=2, P3=0
  v8c  B', batasan D4 (4 benih) P1=2, P3=0
n_runs = 2 dengan benih bersama, sama seperti sapuan P3 (sp0050, sp0300, sp1000), sehingga selisih terhadap
set hibrida sp1000 adalah selisih berpasangan.

Pemakaian: klik dua kali jalankan_verifikasi.bat di folder ini (any working folder).
Keluaran VISSIM dan arsip .sdf tetap disimpan di worktree NeuroDriveZ3; ringkasan disalin ke folder ini.
"""
from __future__ import annotations

import argparse
import os
import importlib.util
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

WT = Path(os.environ.get("NEURODRIVE_WORKTREE", Path(__file__).resolve().parent.parent))   # folder that contains the neurodrivez3 package, data/ and scripts/
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(WT / "scripts"))
sys.path.insert(0, str(WT))

from neurodrivez3 import vissim_com  # noqa: E402
from neurodrivez3.config import CHARITAS, PARAM_CODES, ROOT  # noqa: E402

DEP = ROOT / "data" / "dependency_study"
DEP_RAW = DEP / "raw"
POST = DEP / "posthoc"
TARGET_JSON = DEP / "lapangan_baru" / "target_lapangan_baru.json"
DESIGN_CSV = DEP / "verifikasi_r2_design.csv"
RAW_OUT = DEP / "verifikasi_r2_raw.csv"
GERAK_CSV = POST / "245_r2_gerakan.csv"
OUT_CSV = POST / "246_verifikasi_putaran2.csv"
N_RUNS = 2
SCEN = "S1"
ARMS = [a.name for a in CHARITAS.approaches]
KEY = {"Kapten A. Rivai": "Rivai", "Jend. Sudirman Utara": "Utara", "Veteran": "Veteran", "Jend. Sudirman Selatan": "Selatan"}
LG = ["Rivai", "Utara", "Veteran", "Selatan"]
GERAK = ["Kiri", "Lurus", "Kanan", "U-turn"]
DCMAP = {2 + 5 * i + j: (a, g) for i, a in enumerate(LG) for j, g in enumerate(GERAK)}

KANDIDAT = {
    "r2a": {"P1": 1, "P2": 102.6, "P3": 0.0, "P4": 134.3, "P5": 20.0, "P6": 0.07, "P7": 1.05, "P8": 0.78, "P9": 0.28, "P10": 0.50},
    "r2b": {"P1": 2, "P2": 80.1, "P3": 0.0, "P4": 92.0, "P5": 20.0, "P6": 0.0, "P7": 0.56, "P8": 0.33, "P9": 0.20, "P10": 0.50},
    "r2c": {"P1": 1, "P2": 382.8, "P3": 0.0, "P4": 138.3, "P5": 20.0, "P6": 0.0, "P7": 10.0, "P8": 0.81, "P9": 0.42, "P10": 2.22},
    "r2d": {"P1": 1, "P2": 50.0, "P3": 0.0, "P4": 20.0, "P5": 6.35, "P6": 0.0, "P7": 0.43, "P8": 0.72, "P9": 0.20, "P10": 0.50},
}
LABEL = {"r2a": "14-8-1", "r2b": "14-8-1, D4", "r2c": "14-16-1", "r2d": "14-32-16-1", "v8a": "v8a", "v8b": "v8b", "v8c": "v8c", "sp1000": "Hibrida (P3 = 10 m)"}


def targets() -> dict:
    return json.loads(TARGET_JSON.read_text(encoding="utf-8"))[SCEN]


def build_design() -> pd.DataFrame:
    tg = targets()
    df = pd.DataFrame([{"run_id": k, **{c: float(v[c]) for c in PARAM_CODES}} for k, v in KANDIDAT.items()])
    for a_ in CHARITAS.approaches:
        df[f"volume_scale_{a_.vehicle_input}"] = tg[a_.name]["volume_scale"]
    return df


def sweep(confirmed: bool, n_runs: int) -> int:
    design = pd.read_csv(DESIGN_CSV)
    spec = importlib.util.spec_from_file_location("s14", WT / "scripts" / "14_run_jalur_b_desain_lebar.py")
    s14 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s14)
    site = replace(CHARITAS, n_runs=n_runs)
    print(f"[verifikasi putaran 2] {len(design)} kandidat x {site.n_runs} replikasi, konteks {SCEN}", flush=True)
    s14.install_safeguards(design)
    res = vissim_com.sweep(design, site, DEP_RAW, RAW_OUT, confirmed=confirmed)
    print(f"\nSelesai. {len(res) if not res.empty else 'lihat out_csv'} baris ke {RAW_OUT}")
    return 0


def geh(m, c):
    return np.sqrt(2 * (m - c) ** 2 / (m + c))


def analyse() -> int:
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    tg = targets()
    lap = pd.read_csv(POST / "232_volume_gerakan_vissim_vs_lapangan.csv")
    lap_g = lap[lap.gerakan != "Total"].set_index(["lengan", "gerakan"]).lapangan
    lap_l = lap[lap.gerakan == "Total"].set_index("lengan").lapangan
    gerakan = [m for m in lap_g.index if lap_g[m] >= 50]

    s = pd.concat([pd.read_csv(GERAK_CSV, encoding="utf-8-sig"), pd.read_csv(POST / "243_v8_gerakan.csv", encoding="utf-8-sig"), pd.read_csv(POST / "230_arsip_sdf_gerakan.csv", encoding="utf-8-sig")])
    s = s[(s.kelas == "ALL") & s.object_id.isin(DCMAP) & s.run_id.isin(list(LABEL))].copy()
    s["lg"] = s.object_id.map(DCMAP); s["per_jam"] = pd.to_numeric(s.vehs, errors="coerce") * 60.0 / 45.0
    s = s[s.run.isin(range(1, N_RUNS + 1))]

    raw = pd.read_csv(RAW_OUT) if RAW_OUT.exists() else pd.DataFrame()
    rows = []
    for rid, lab in LABEL.items():
        sub = s[s.run_id == rid]
        if sub.empty:
            print(f"{rid}: belum ada data gerakan"); continue
        g = sub.groupby("lg").per_jam.mean()
        r = {"run_id": rid, "set": lab, "n_run": int(sub.run.nunique())}
        if rid in KANDIDAT:
            r.update({c: KANDIDAT[rid][c] for c in PARAM_CODES})
        tot = 0.0
        for a in LG:
            v = sum(g.get((a, x), 0.0) for x in GERAK); tot += v
            r[f"lepas_{a}"] = v; r[f"galat_{a}_%"] = (v / lap_l[a] - 1) * 100
        r["lepas_total"] = tot; r["galat_total_%"] = (tot / lap_l.sum() - 1) * 100
        r["galat_lengan_rms_%"] = float(np.sqrt(np.mean([r[f"galat_{a}_%"] ** 2 for a in LG])))
        sim = np.array([g.get(m, 0.0) for m in gerakan]); obs = np.array([lap_g[m] for m in gerakan])
        r["geh_lt5"] = int((geh(sim, obs) < 5).sum()); r["n_gerakan"] = len(gerakan)
        r["r2_jam_gerakan"] = float(1 - np.sum((obs - sim) ** 2) / np.sum((obs - obs.mean()) ** 2))
        if not raw.empty and rid in set(raw.run_id):
            q = raw[raw.run_id == rid].groupby("approach")[["volume", "queue_len"]].mean()
            for a in ARMS:
                r[f"masuk_{KEY[a]}"] = float(q.loc[a, "volume"]); r[f"antrean_{KEY[a]}"] = float(q.loc[a, "queue_len"])
            ov = np.array([tg[a]["volume"] for a in ARMS]); sv = np.array([q.loc[a, "volume"] for a in ARMS])
            r["J_masuk_vissim_%"] = float(np.sqrt(np.mean(((sv - ov) / ov) ** 2)) * 100)
        r["lolos"] = bool(abs(r["galat_total_%"]) <= 5 and r["geh_lt5"] / len(gerakan) >= 0.85)
        rows.append(r)
    out = pd.DataFrame(rows)
    out.to_csv(OUT_CSV, index=False)
    out.to_csv(HERE / OUT_CSV.name, index=False)
    cols = ["run_id", "set", "n_run"] + [f"galat_{a}_%" for a in LG] + ["galat_total_%", "galat_lengan_rms_%", "geh_lt5", "r2_jam_gerakan", "lolos"]
    print(out[[c for c in cols if c in out]].round(2).to_string(index=False))
    extra = [c for c in out.columns if c.startswith(("masuk_", "antrean_", "J_masuk"))]
    if extra:
        print(out[["run_id"] + extra].round(1).to_string(index=False))
    print(f"\nTersimpan: {OUT_CSV}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", action="store_true")
    mode.add_argument("--sweep", action="store_true")
    mode.add_argument("--analisis", action="store_true")
    ap.add_argument("--confirmed", action="store_true")
    ap.add_argument("--n-runs", type=int, default=N_RUNS)
    args = ap.parse_args()
    if args.build:
        df = build_design(); df.to_csv(DESIGN_CSV, index=False)
        pd.set_option("display.width", 250)
        print(df.round(3).to_string(index=False)); print(f"\nTersimpan {DESIGN_CSV}")
        return 0
    if args.analisis:
        return analyse()
    return sweep(args.confirmed, args.n_runs)


if __name__ == "__main__":
    raise SystemExit(main())
