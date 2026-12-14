"""NeuroDrive: two-stage calibration of VISSIM Wiedemann 74 parameters with an MLP surrogate.

Module -> step of the study flowchart (Figure 1):
  survey        step 1   field survey -> targets
  (VISSIM)      step 2   network built manually in VISSIM 8
  design        step 3   Latin hypercube design of P1-P10 and demand scales
  vissim        step 4/12 run points in VISSIM (COM function supplied by the user)
  dataset       step 5   training table
  network       step 6/8 MLP surrogate and training of the eight networks
  validation    step 7/9 grouped cross-validation, adequacy condition, costs J and J8
  interpret     step 10  Jacobian and connection weights
  search        step 11/14 Stage A and Stage B (differential evolution)
  verification  step 13  total error and GEH per movement
  workflow      steps 7-14 end to end
"""
from .archived import load_archived_model
from .config import (APPROACHES, CODES, LOWER, MOVEMENTS, OUTPUTS, PARAMETERS, SCALES, UPPER)
from .dataset import assemble_data, check_data, read_data
from .design import design_points
from .interpret import read_weights
from .network import NeuroDriveNetwork, export_scaling, export_weights, predict_set, train_all
from .search import choose_P3, stage_A, stage_B
from .survey import demand_scales, field_movements, field_targets, read_survey_counts
from .validation import cost_J, cost_J8, quality_adequate, select_architecture
from .verification import geh, movements_from_datacollection, verify
from .vissim import run_vissim
from .workflow import NeuroDriveResult, run_neurodrive

__version__ = "1.0.0"
