"""Reproduction tests: every check compares a value computed here with the value in the manuscript or in
the archived result files. Run from the repository root:

    python -m pytest tests -q            (fast tests, about 1 minute)
    python -m pytest tests -q --slow     (adds the cross-validation retraining, about 3 minutes)
or without pytest:  python tests/test_reproduction.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from _common import ARCHIVED, SURVEY, SWEEP, TRAIN, VERIF, field_condition  # noqa: E402
from neurodrive import (APPROACHES, check_data, cost_J, field_movements, field_targets, load_archived_model,  # noqa: E402
                        movements_from_datacollection, predict_set, read_data, read_survey_counts, stage_A,
                        stage_B, verify)

TV, TQ, SC = field_condition()


def test_survey_reproduces_targets():                    # Table 1
    counts = read_survey_counts(str(SURVEY / "survey_counts_5min_Charitas.xlsx"))
    t = field_targets(counts)
    assert np.allclose(t.to_numpy(), TV, atol=0.01)
    m = field_movements(counts)
    assert abs(m.groupby(level=0).sum().reindex(APPROACHES).to_numpy() - TV).max() < 0.01


def test_training_data():                                 # Supplementary Table SM3
    r = check_data(read_data(TRAIN))
    assert r["points"] == 410 and r["rows"] == 1640 and r["missing_values"] == 0 and r["P1_integer"]
    assert set(r["points_outside_search_bounds"]) <= {"kv06", "kb16"}


def test_archived_network_worked_example():              # Supplementary Table SM7, hb81a
    ex = json.loads((ROOT / "results/weights/example_hb81a.json").read_text())
    net = load_archived_model(str(ARCHIVED))[("S-Sudirman", "volume")]
    x = np.array([1, 400, 10, 41.4, 20, 0, 0, 0.3, 0.2, 0.5] + list(SC))
    assert abs(net.predict(x)[0] - ex["y_ens"]) < 1e-6


def test_archived_network_cost_of_sweep_set():           # cost J of the sweep set sp1000 (P3 = 10 m, P4 = 20 m) on the MLP = 2.18 %
    sens = json.loads((ROOT / "results/stageB_search/tahapB_14-8-1_sens.json").read_text())
    m = load_archived_model(str(ARCHIVED))
    v, _ = predict_set(m, np.array([1, 400, 10, 20, 20, 0, 0, 0.3, 0.2, 0.5]), SC)
    assert abs(100 * cost_J(v, TV)[0] - sens["J_hyb"]) < 1e-6


def test_stage_B_search():                               # Table 5 / SM5
    m = load_archived_model(str(ARCHIVED))
    p3, cand = stage_B(m, SC, TV, pd.read_csv(SWEEP), maxiter=300)
    ref = pd.read_csv(ROOT / "results/stageB_search/tahapB_14-8-1_P3tetap10.csv").query("cost == 'J'")
    assert p3 == 10.0
    assert abs(cand["cost_%"].min() - ref["value_%"].min()) < 0.05
    assert (cand.P1 == 1).all() and (cand.P3 == 10).all()


def test_stage_A_search():                               # Supplementary Table SM8
    m = load_archived_model(str(ARCHIVED))
    ref = pd.read_csv(ROOT / "results/stageA_search/round2_de_candidates.csv").query("arch == '14-8-1'")
    for d4 in (False, True):
        r = stage_A(m, SC, TV, TQ, d4=d4, seeds=range(2), maxiter=300, penalty=1.0)
        assert abs(r["cost_%"].min() - ref[ref.D4 == d4]["J8_%"].min()) < 0.05


def test_verification_matches_archive():                 # Table 4
    field = pd.read_csv(SURVEY / "field_movements.csv", index_col=[0, 1]).iloc[:, 0] if (SURVEY / "field_movements.csv").exists() \
        else field_movements(read_survey_counts(str(SURVEY / "survey_counts_5min_Charitas.xlsx")))
    n = 0
    for stage in ("stageA_round1", "stageA_round2", "stageB"):
        g = pd.read_csv(VERIF / stage / "movement_discharge_runs.csv", encoding="utf-8-sig")
        ref = pd.read_csv(VERIF / stage / "verification_summary.csv").set_index("run_id")
        for rid, gr in g.groupby("run_id"):
            r = verify(movements_from_datacollection(gr), field)
            assert abs(r["total_error_%"] - ref.loc[rid, "galat_total_%"]) < 0.01
            assert r["geh_lt5"] == f"{int(ref.loc[rid, 'geh_lt5'])}/{int(ref.loc[rid, 'n_gerakan'])}"
            n += 1
    assert n == 9
    gr = pd.read_csv(VERIF / "stageB" / "movement_discharge_runs.csv", encoding="utf-8-sig").query("run_id == 'hb81a'")
    r = verify(movements_from_datacollection(gr), field)
    assert r["passed"] and round(r["total_error_%"], 2) == -2.75


def test_slow_cross_validation():                        # Table 3, 14-8-1 row (retrained from the data)
    if "--slow" not in sys.argv:
        try:
            import pytest
            pytest.skip("slow test: run with --slow")
        except ImportError:
            print("SKIP test_slow_cross_validation (use --slow)")
            return
    from neurodrive import select_architecture
    cv = select_architecture(read_data(TRAIN), {"14-8-1": (8,)}, SC, TV)
    ref = pd.read_csv(ROOT / "results/cross_validation/round2_architecture_cv.csv")
    assert abs(cv.R2_volume.mean() - 0.9505) < 0.01      # archived mean over the five splits
    assert abs(cv.R2_volume_S1.mean() - 0.347) < 0.03
    assert abs(cv.rho_J.mean() - 0.525) < 0.03


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print("PASS", name)
            except AssertionError as e:
                fails += 1; print("FAIL", name, e)
            except BaseException as e:               # pytest.skip raises Skipped outside pytest
                if type(e).__name__ != "Skipped":
                    raise
                print("SKIP", name, "(use --slow)")
    sys.exit(1 if fails else 0)
