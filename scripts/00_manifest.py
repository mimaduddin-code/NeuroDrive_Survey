"""Write MANIFEST.csv: path, category, step, size and SHA-256 of every file in the repository."""
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEP = {"data/01_survey": "1", "data/04_vissim_runs/training": "4-5", "data/04_vissim_runs/P3_sweep": "14",
        "data/04_vissim_runs/verification": "12-13", "results/cross_validation": "7", "results/weights": "8",
        "results/parameter_effects": "10", "results/stageA_search": "11", "results/stageB_search": "14",
        "results/verification": "13", "results/figures": "", "neurodrive": "1-14", "scripts": "1-14",
        "tests": "", "docs": "", "reference": "", "vissim_interface": "4,12"}
rows = []
for p in sorted(ROOT.rglob("*")):
    rel = p.relative_to(ROOT).as_posix()
    if not p.is_file() or rel.startswith(".git/") or "__pycache__" in rel or rel in ("MANIFEST.csv",) or ".pytest_cache" in rel:
        continue
    top = rel.split("/")[0]
    cat = {"data": "data", "results": "results", "neurodrive": "code", "scripts": "code", "tests": "code", "reference": "code",
           "vissim_interface": "code", "docs": "documentation"}.get(top, "documentation")
    step = next((v for k, v in sorted(STEP.items(), key=lambda kv: -len(kv[0])) if rel.startswith(k + "/")), "")
    rows.append([rel, cat, step, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()])
with open(ROOT / "MANIFEST.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["path", "category", "step", "bytes", "sha256"]); w.writerows(rows)
print(len(rows), "files listed")
