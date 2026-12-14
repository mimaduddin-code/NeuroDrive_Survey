"""Run the offline workflow in order (steps 1, 5, 8, 10, 11, 13, 14) and the reproduction tests.

Steps 2, 3 and 4/12 (VISSIM network, design points, simulation) need VISSIM 8 on Windows and are
documented in docs/WORKFLOW_MAP.md; their outputs are in data/04_vissim_runs/.
    python scripts/run_all.py             about 3 minutes
    python scripts/run_all.py --with-cv   adds step 7 for 14-8-1 (about 2 more minutes)"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
steps = ["01_field_targets.py", "05_check_training_data.py", "08_train_networks.py", "10_read_weights.py",
         "11_stage_A.py", "13_verify.py", "14_stage_B.py"]
if "--with-cv" in sys.argv:
    steps.insert(2, "07_select_architecture.py")
for s in steps:
    print(f"\n=== {s} ===", flush=True)
    subprocess.run([sys.executable, str(HERE / s)], check=True, cwd=HERE)
print("\n=== tests/test_reproduction.py ===", flush=True)
subprocess.run([sys.executable, str(HERE.parent / "tests" / "test_reproduction.py")], check=True)
