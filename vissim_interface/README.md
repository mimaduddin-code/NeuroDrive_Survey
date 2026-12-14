# VISSIM 8 COM interface (reference code)

Code that drove VISSIM 8 for steps 4 and 12: it sets the Wiedemann 74 driving-behavior attributes through COM, applies the demand scales, runs replications and reads entry volume, queue length and data-collection counts.

- `neurodrivez3/config.py`: the intersection definition (approaches, VISSIM object names) and the parameter table.
- `neurodrivez3/vissim_com.py`: the COM layer (`win32com`).
- `runners/42_*.py`, `43_*.py`, `44_*.py`: verification runs of Stage A round 1, round 2 and Stage B. Comments are in Indonesian, as in the original work.

Needs Windows, VISSIM 8 with a licence, `pywin32`, and the network file `charitas.inpx` placed in `data/raw/` of the worktree (not distributed). Set `NEURODRIVE_WORKTREE` to the folder that holds `neurodrivez3/`, `data/` and `scripts/`. The runners also load a helper script of the original worktree (`scripts/14_run_jalur_b_desain_lebar.py`) and read its `data/dependency_study` files, which are not included, so they are given for transparency of what was run, not as a runnable tool. They were not executed while preparing this repository.
