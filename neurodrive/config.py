"""Shared definitions: parameters P1-P10, demand scales, approaches, outputs.

The parameter table is the single place where bounds and VISSIM COM attribute names are defined.
"""
import numpy as np

# code, VISSIM 8 COM attribute (DrivingBehavior), lower bound, upper bound, integer
PARAMETERS = [
    ("P1", "ObsrvdVehs", 1, 10, True),            # number of observed vehicles ahead
    ("P2", "LookAheadDistMax", 50, 400, False),   # maximum look-ahead distance (m)
    ("P3", "LookAheadDistMin", 0, 20, False),     # minimum look-ahead distance (m)
    ("P4", "LookBackDistMax", 20, 250, False),    # maximum look-back distance (m)
    ("P5", "LookBackDistMin", 0, 20, False),      # minimum look-back distance (m)
    ("P6", "SleepDur", 0, 3, False),              # temporary lack of attention, duration (s)
    ("P7", "SleepProb", 0, 10, False),            # temporary lack of attention, probability (%)
    ("P8", "W74ax", 0.3, 1.0, False),             # average standstill distance (m)
    ("P9", "W74bxAdd", 0.2, 1.0, False),          # additive part of safety distance
    ("P10", "W74bxMult", 0.5, 5.0, False),        # multiplicative part of safety distance
]
CODES = [p[0] for p in PARAMETERS]
LOWER = np.array([p[2] for p in PARAMETERS], float)
UPPER = np.array([p[3] for p in PARAMETERS], float)

SCALES = ["sR", "sN", "sV", "sS"]                       # demand scales of the four approaches
APPROACHES = ["W-Rivai", "N-Sudirman", "E-Veteran", "S-Sudirman"]
OUTPUTS = ("volume", "queue_len")

# survey / VISSIM naming of the same four approaches
SURVEY_NAMES = {"Rivai": "W-Rivai", "Utara": "N-Sudirman", "Veteran": "E-Veteran", "Selatan": "S-Sudirman"}
VISSIM_NAMES = {"Kapten A. Rivai": "W-Rivai", "Jend. Sudirman Utara": "N-Sudirman",
                "Veteran": "E-Veteran", "Jend. Sudirman Selatan": "S-Sudirman"}
MOVEMENTS = ["Kiri", "Lurus", "Kanan", "U-turn"]       # left, through, right, U-turn
